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
                     'CommandEventHandler','CommandCreatedEventHandler','SelectionEventHandler'):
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
        store = ModuleType('SketchedGears.sketch_storage')
        store.ATTRIBUTE_GROUP = 'SketchedGears'
        store.objects = lambda sketch:[{'anchorToken':'token','prefix':'Cog','name':'Cog'}]
        store.resolve = lambda *a:self.anchor
        for name in ('load_object','read_inputs','build_edited_shape','edit_object'):
            setattr(store,name,lambda *a:None)
        spec = importlib.util.spec_from_file_location('SketchedGears._editor_under_test',
            Path(__file__).resolve().parents[1]/'SketchedGears'/'sketch_editor.py')
        self.editor = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules,{'adsk':adsk,'adsk.core':core,'adsk.fusion':fusion,
                                    'SketchedGears.sketch_storage':store}):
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

    def test_event_snapshot_and_base_graphics_cast_resolve_rack_not_first_object(self):
        e = self.editor
        e._icons['rack-icon'] = (self.sketch,'Rack')
        typed = SimpleNamespace(id='rack-icon')
        wrapper = SimpleNamespace(typed=typed)
        e.adsk.fusion.CustomGraphicsPointSet = SimpleNamespace(cast=lambda value:getattr(value,'typed',None))
        # The event snapshot contains the current click; the global list is empty.
        self.app.userInterface = SimpleNamespace(activeSelections=SimpleNamespace(count=0))
        e.SelectionChanged().notify(SimpleNamespace(currentSelection=[wrapper]))
        self.assertEqual(e._pending,(self.sketch,'Rack'))
        self.assertEqual(self.queued,['edit'])

    def test_anchor_under_icon_works_when_graphics_are_filtered_out(self):
        e = self.editor
        e._icons['rack-icon'] = (self.sketch,'Cog')
        attributes = SimpleNamespace(itemsByGroup=lambda g:[SimpleNamespace(name='Cog',value='rack-start')])
        anchor = SimpleNamespace(parentSketch=self.sketch,attributes=attributes)
        e.SelectionChanged().notify(SimpleNamespace(currentSelection=[anchor]))
        self.assertEqual(e._pending,(self.sketch,'Cog'))

    def make_session(self):
        e = self.editor
        from test_local_parameters import calculate
        class Event:
            def add(self,handler):
                pass
            def remove(self,handler):
                pass
        class Entry:
            def __init__(self,name='',expression=''):
                self.name,self.expression = name,expression
                self.isValidExpression = True
                self.isVisible = True
                self.text = ''
            def deleteMe(self):
                raise AssertionError('Switching objects must reuse command inputs.')
        class Items:
            def __init__(self):
                self.items = []
            def add(self,name,selected):
                owner = self
                class Item:
                    def __init__(self):
                        self.index = len(owner.items)
                        self.name = name
                        self._selected = False
                    @property
                    def isSelected(self):
                        return self._selected
                    @isSelected.setter
                    def isSelected(self,value):
                        if value:
                            for other in owner.items:
                                other._selected = False
                        self._selected = value
                item = Item();self.items.append(item);item.isSelected = selected
                return item
            def item(self,index):
                return self.items[index]
        class Chooser:
            def __init__(self):
                self.listItems = Items()
            @property
            def selectedItem(self):
                return next((v for v in self.listItems.items if v.isSelected),None)
        class Inputs:
            def __init__(self):
                self.created = {}
            def addDropDownCommandInput(self,*args):
                self.chooser = Chooser();return self.chooser
            def addSelectionInput(self,*args):
                return SimpleNamespace(addSelectionFilter=lambda s:None,setSelectionLimits=lambda a,b:None,
                                       clearSelection=lambda:None)
            def addTextBoxCommandInput(self,*args):
                return Entry()
            def addValueInput(self,id,name,unit,value):
                if id in self.created:
                    raise AssertionError('Duplicate command input id: '+id)
                entry = Entry(name,value);self.created[id] = entry;return entry
        core = e.adsk.core
        core.ValueInput = SimpleNamespace(createByString=lambda s:s)
        core.DropDownStyles = SimpleNamespace(TextListDropDownStyle=0)
        keys = ['teeth','module','fillet','pressure_angle','backlash']
        metadata = [dict(name='Cog',prefix='Cog',kind='spur-gear',inputRecords={k:{} for k in keys}),
                    dict(name='Rack',prefix='Rack',kind='rack',inputRecords={k:{} for k in keys if k != 'fillet'}),
                    dict(name='Belt',prefix='Belt',kind='belt',inputRecords={k:{} for k in keys+['back_thickness']}),
                    dict(name='Ring',prefix='Ring',kind='internal-gear',inputRecords={k:{} for k in keys+['back_thickness']})]
        e.objects = lambda sketch:metadata
        e.load_object = lambda sketch,prefix:next(m for m in metadata if m['prefix'] == prefix)
        sources = dict(teeth='12',module='1 mm',fillet='0.15 mm',pressure_angle='20 deg',backlash='0 mm',back_thickness='2 mm')
        e.read_inputs = lambda design,sketch,m:({}, {k:sources[k] for k in m['inputRecords']})
        self.values_seen = []
        def build(design,sketch,m,values):
            self.values_seen.append((m['prefix'],values))
            return SimpleNamespace(name=lambda k:m['prefix']+'_'+k,
                values={m['prefix']+'_teeth':values['teeth'],m['prefix']+'_pitch':values['teeth']*values['module'],
                        m['prefix']+'_linear_pitch':3.14159*values['module']})
        e.build_edited_shape = build
        design = SimpleNamespace(unitsManager=SimpleNamespace(isValidExpression=lambda s,u:True,
                evaluateExpression=lambda s,u:calculate(s,{}),standardizeExpression=lambda s,u:s))
        command = SimpleNamespace(commandInputs=Inputs(),setDialogInitialSize=lambda w,h:None,
            **{k:Event() for k in ('preSelect','select','inputChanged','validateInputs','execute','destroy')})
        session = e.Session(command,self.sketch,design,None)
        return e,session,command

    def test_dropdown_switches_cogwheel_rack_belt_ring_without_duplicate_input_ids(self):
        e,s,command = self.make_session()
        fillet = s.entries['fillet']
        s.chooser.listItems.item(1).isSelected = True
        e.InputChanged(s).notify(SimpleNamespace(input=SimpleNamespace(id='object')))
        metadata,expressions,_ = s.read()
        self.assertEqual(metadata['prefix'],'Rack')
        self.assertNotIn('fillet',expressions)
        self.assertFalse(fillet.isVisible)
        self.assertIn('Pattern span',s.status.text)
        s.choose('Belt')
        self.assertTrue(fillet.isVisible)
        self.assertIn('back_thickness',s.read()[1])
        s.choose('Ring');s.choose('Cog');s.choose('Rack');s.choose('Belt')
        self.assertEqual(len(command.commandInputs.created),6)
        self.assertIs(s.entries['fillet'],fillet)

    def test_selecting_rack_icon_inside_dialog_changes_object_and_execute_target(self):
        e,s,_ = self.make_session()
        e._icons['rack-icon'] = (self.sketch,'Rack')
        e.Picked(s).notify(SimpleNamespace(selection=SimpleNamespace(entity=SimpleNamespace(id='rack-icon'))))
        self.assertEqual(s.current()['prefix'],'Rack')
        calls = []
        e.edit_object = lambda *args:calls.append(args)
        args = SimpleNamespace(executeFailed=False)
        e.Execute(s).notify(args)
        self.assertFalse(args.executeFailed)
        self.assertEqual(calls[0][2],'Rack')
        self.assertNotIn('fillet',calls[0][3])

    def test_coincident_endpoint_under_rack_handle_resolves_without_attributes(self):
        e = self.editor
        e._icons['rack-icon'] = (self.sketch,'Cog')
        point = SimpleNamespace(parentSketch=self.sketch,geometry=SimpleNamespace(x=1,y=2,z=0))
        e.adsk.fusion.SketchPoint = SimpleNamespace(cast=lambda value:point if value is point else None)
        e.load_object = lambda sketch,prefix:{'anchorToken':'token'}
        self.assertEqual(e._target_for_entity(point,anchors_only=True),(self.sketch,'Cog'))
        point.geometry.x = 3
        self.assertIsNone(e._target_for_entity(point,anchors_only=True))
