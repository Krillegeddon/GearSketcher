"""Canvas handle lifecycle at the Python/API boundary (no Fusion rendering)."""
import importlib.util
from pathlib import Path
import sys
from types import ModuleType,SimpleNamespace
import unittest
from unittest.mock import patch


class Handler:
    pass


class Group:
    def __init__(self):
        self.isValid = True
        self.deleted = False

    def addPointSet(self,*args):
        return SimpleNamespace()

    def deleteMe(self):
        self.deleted = True
        self.isValid = False


class EditorLifecycleTests(unittest.TestCase):
    def setUp(self):
        adsk,core,fusion = (ModuleType(n) for n in ('adsk','adsk.core','adsk.fusion'))
        adsk.core,adsk.fusion = core,fusion
        for name in ('CustomEventHandler','ActiveSelectionEventHandler','ApplicationCommandEventHandler',
                     'DocumentEventHandler','InputChangedEventHandler','ValidateInputsEventHandler',
                     'CommandEventHandler','CommandCreatedEventHandler'):
            setattr(core,name,Handler)
        self.groups = []
        def group():
            g = Group();self.groups.append(g);return g
        self.sketch = SimpleNamespace(isValid=True,sketchToModelSpace=lambda p:p,
                parentComponent=SimpleNamespace(customGraphicsGroups=SimpleNamespace(add=group)))
        self.anchor = SimpleNamespace(geometry=SimpleNamespace(x=1,y=2,z=0))
        self.queued = []
        self.app = SimpleNamespace(activeEditObject=self.sketch,activeProduct=object(),
            activeViewport=SimpleNamespace(refresh=lambda:None),log=lambda t:None,
            fireCustomEvent=lambda event,info:self.queued.append(info))
        core.Application = SimpleNamespace(get=lambda:self.app)
        fusion.Sketch = SimpleNamespace(cast=lambda value:value)
        fusion.Design = SimpleNamespace(cast=lambda value:value)
        fusion.CustomGraphicsCoordinates = SimpleNamespace(create=lambda values:values)
        fusion.CustomGraphicsPointTypes = SimpleNamespace(UserDefinedCustomGraphicsPointType=1)
        store = ModuleType('GearSketcher.sketch_storage')
        store.objects = lambda sketch:[{'anchorToken':'token','prefix':'Cog','name':'Cog'}]
        store.resolve = lambda *a:self.anchor
        for name in ('load_object','read_inputs','build_edited_shape','edit_object'):
            setattr(store,name,lambda *a:None)
        spec = importlib.util.spec_from_file_location('GearSketcher._editor_under_test',
            Path(__file__).resolve().parents[1]/'GearSketcher'/'sketch_editor.py')
        self.editor = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules,{'adsk':adsk,'adsk.core':core,'adsk.fusion':fusion,
                                    'GearSketcher.sketch_storage':store}):
            spec.loader.exec_module(self.editor)

    def test_refresh_replaces_transient_icons_and_leaving_sketch_removes_them(self):
        e = self.editor
        e.refresh_icons()
        self.assertEqual(len(e._icons),1)
        old = self.groups[0]
        e.refresh_icons()
        self.assertTrue(old.deleted)
        self.assertEqual(len(e._icons),1)
        self.app.activeEditObject = None
        e.refresh_icons()
        self.assertEqual(e._icons,{})
        self.assertTrue(self.groups[-1].deleted)

    def test_only_our_selected_icon_queues_one_edit_and_never_changes_model(self):
        e = self.editor
        e.refresh_icons()
        identifier = next(iter(e._icons))
        selection = SimpleNamespace(entity=SimpleNamespace(id='OtherAddin'))
        self.app.userInterface = SimpleNamespace(activeSelections=SimpleNamespace(count=1,item=lambda i:selection))
        handler = e.SelectionChanged()
        handler.notify(None)
        self.assertEqual(self.queued,[])
        selection.entity.id = identifier
        handler.notify(None)
        handler.notify(None)
        self.assertEqual(self.queued,['edit'])
        self.assertEqual(e._pending,(self.sketch,'Cog'))

    def test_refresh_requests_are_coalesced_and_stop_blocks_new_events(self):
        e = self.editor
        e.request_refresh();e.request_refresh()
        self.assertEqual(self.queued,['refresh'])
        e._refresh_pending = False
        e._stopping = True
        e.request_refresh()
        self.assertEqual(self.queued,['refresh'])
