"""Experimental canvas cog handles and dialog for sketch-local SketchedGears inputs.

Graphics are transient and reconstructed from persistent sketch attributes. They
never form sketch profiles. All actual edits happen in a command transaction.
"""
from pathlib import Path
import traceback
import uuid

import adsk.core
import adsk.fusion

from .sketch_storage import (ATTRIBUTE_GROUP,objects,load_object,read_inputs,build_edited_shape,
                             edit_object,resolve)

COMMAND_ID = 'SketchedGears_EditSketchObject'
EVENT_ID = 'SketchedGears_SketchEditor_Idle_v1'
_LABELS = {'spur-gear':'Cogwheel','rack':'Rack','belt':'Belt','internal-gear':'Internal Gear'}
_FIELDS = {'teeth':('Number Of Teeth',''),'module':('Module','mm'),
           'fillet':('Root Fillet Radius','mm'),'pressure_angle':('Pressure Angle','deg'),
           'backlash':('Backlash','mm'),'back_thickness':('Back Thickness','mm')}
_handlers = []
_sessions = []
_groups = []
_icons = {}
_pending = None
_refresh_pending = False
_stopping = False
_registered = False


def _log():
    adsk.core.Application.get().log(traceback.format_exc())


def _connect(event,handler,storage):
    event.add(handler)
    storage.append((event,handler))


def clear_icons():
    _icons.clear()
    for group in _groups:
        try:
            if group.isValid:
                group.deleteMe()
        except Exception:
            _log()
    _groups.clear()


def request_refresh():
    global _refresh_pending
    if _stopping or _refresh_pending:
        return
    _refresh_pending = True
    adsk.core.Application.get().fireCustomEvent(EVENT_ID,'refresh')


def refresh_icons():
    clear_icons()
    app = adsk.core.Application.get()
    sketch = adsk.fusion.Sketch.cast(app.activeEditObject)
    design = adsk.fusion.Design.cast(app.activeProduct)
    if not sketch or not design:
        return
    image = str(Path(__file__).resolve().parent/'resources'/'editor'/'cog.png')
    for metadata in objects(sketch):
        try:
            anchor = resolve(design,sketch,metadata['anchorToken'])
            native_sketch = getattr(sketch,'nativeObject',None) or sketch
            location = native_sketch.sketchToModelSpace(anchor.geometry)
            coords = adsk.fusion.CustomGraphicsCoordinates.create([location.x,location.y,location.z])
            group = sketch.parentComponent.customGraphicsGroups.add()
            _groups.append(group)
            identifier = 'SketchedGears.edit.'+uuid.uuid4().hex
            group.id = identifier
            group.name = 'Edit '+metadata['name']
            group.isChildrenSelectable = True
            group.isSelectable = False
            icon = group.addPointSet(coords,[],
                adsk.fusion.CustomGraphicsPointTypes.UserDefinedCustomGraphicsPointType,image)
            if not icon:
                raise RuntimeError('Fusion could not display a SketchedGears edit icon.')
            icon.isSelectable = True
            icon.id = identifier
            icon.name = group.name
            icon.depthPriority = 100
            _icons[identifier] = (sketch,metadata['prefix'])
        except Exception:
            # An object whose anchor was deleted must not disable other handles.
            _log()
    app.activeViewport.refresh()


class Idle(adsk.core.CustomEventHandler):
    def notify(self,args):
        global _refresh_pending,_pending
        if _stopping:
            return
        try:
            if args.additionalInfo == 'refresh':
                _refresh_pending = False
                refresh_icons()
            elif args.additionalInfo == 'edit' and _pending:
                sketch,_ = _pending
                app = adsk.core.Application.get()
                if not sketch.isValid or app.activeEditObject != sketch:
                    _pending = None
                    return
                definition = app.userInterface.commandDefinitions.itemById(COMMAND_ID)
                if not definition or not definition.execute():
                    _pending = None
        except Exception:
            _pending = None
            _log()


def _target_for_entity(entity,anchors_only=False):
    """Resolve typed graphics/parents or a tagged sketch reference under an icon.

    Selection.entity is a Base in the API. Do not assume the Python wrapper
    exposes the derived graphics id without a cast.
    """
    if entity is None:
        return None
    candidates = [entity]
    for name in ('CustomGraphicsGroup','CustomGraphicsPointSet','SketchPoint','SketchCurve'):
        cls = getattr(adsk.fusion,name,None)
        if cls:
            typed = cls.cast(entity)
            if typed:
                candidates.append(typed)
    for candidate in candidates:
        for _ in range(3):
            identifier = getattr(candidate,'id','')
            if identifier in _icons:
                return _icons[identifier]
            candidate = getattr(candidate,'parent',None)
            if not candidate:
                break
    app = adsk.core.Application.get()
    sketch = adsk.fusion.Sketch.cast(app.activeEditObject)
    entity = next((c for c in candidates if getattr(c,'parentSketch',None) is not None),entity)
    parent = getattr(entity,'parentSketch',None)
    native_sketch = getattr(sketch,'nativeObject',None) or sketch
    native_parent = getattr(parent,'nativeObject',None) or parent
    attributes = getattr(entity,'attributes',None)
    if not sketch or native_parent != native_sketch:
        return None
    allowed = {m['prefix'] for m in objects(sketch)}
    tagged = (attributes.itemsByGroup(ATTRIBUTE_GROUP) or []) if attributes else []
    for attr in tagged:
        if attr.name not in allowed:
            continue
        if anchors_only:
            if attr.value not in ('center','rack-start'):
                continue
            if not any(target == (sketch,attr.name) for target in _icons.values()):
                continue
        return sketch,attr.name
    # Fusion may pick a coincident endpoint rather than the tagged start point
    # underneath the image. It still represents a click at the visible handle.
    cls = getattr(adsk.fusion,'SketchPoint',None)
    point = cls.cast(entity) if cls else None
    if point:
        for target in _icons.values():
            if target[0] != sketch:
                continue
            metadata = load_object(sketch,target[1])
            anchor = resolve(adsk.fusion.Design.cast(app.activeProduct),sketch,metadata['anchorToken'])
            p,a = point.geometry,anchor.geometry
            if (p.x-a.x)**2+(p.y-a.y)**2+(p.z-a.z)**2 <= 1e-12:
                return target
    return None


def _selection_target(selections,anchors_only=False):
    if len(selections) != 1:
        return None
    entity = getattr(selections[0],'entity',selections[0])
    return _target_for_entity(entity,anchors_only)


class SelectionChanged(adsk.core.ActiveSelectionEventHandler):
    def notify(self,args):
        global _pending
        if _stopping or _pending or _sessions:
            return
        try:
            app = adsk.core.Application.get()
            # Use the event snapshot; the global selection can be cleared again
            # as the native sketch Select command transitions between states.
            current = getattr(args,'currentSelection',None)
            if current is None:
                active = app.userInterface.activeSelections
                current = [active.item(i) for i in range(active.count)]
            target = _selection_target(current,anchors_only=True)
            if target:
                _pending = target
                app.fireCustomEvent(EVENT_ID,'edit')
        except Exception:
            _log()


class CommandEnded(adsk.core.ApplicationCommandEventHandler):
    def notify(self,args):
        request_refresh()


class DocumentChanged(adsk.core.DocumentEventHandler):
    def notify(self,args):
        request_refresh()


class Session:
    def __init__(self,command,sketch,design,preferred):
        self.command,self.sketch,self.design = command,sketch,design
        self.handlers = []
        self.entries = {}
        self.loading = False
        self.available = objects(sketch)
        if not self.available:
            raise ValueError('No sketch-local SketchedGears objects in this sketch. Create a new object with this experimental version first.')
        inputs = command.commandInputs
        command.setDialogInitialSize(410,560)
        self.chooser = inputs.addDropDownCommandInput('object',f'Object ({len(self.available)})',adsk.core.DropDownStyles.TextListDropDownStyle)
        self.chooser.tooltip = 'Choose the cogwheel, rack, belt or internal gear to edit.'
        for i,metadata in enumerate(self.available):
            selected = metadata['prefix'] == preferred if preferred else i == 0
            self.chooser.listItems.add(metadata['name']+' — '+_LABELS[metadata['kind']],selected)
        self.pick = inputs.addSelectionInput('pickObject','Pick Object','Select a cog icon, its centre/start point, or tagged SketchedGears geometry')
        for selection_filter in ('CustomGraphics','SketchPoints','SketchCurves'):
            self.pick.addSelectionFilter(selection_filter)
        self.pick.setSelectionLimits(0,1)
        inputs.addTextBoxCommandInput('localInfo','','Choose an object above or pick its cog icon in the sketch.\nInputs belong to this sketch.',2,True)
        self.status = inputs.addTextBoxCommandInput('editStatus','','',3,True)
        self.load_fields()
        _connect(command.preSelect,PreSelect(self),self.handlers)
        _connect(command.select,Picked(self),self.handlers)
        _connect(command.inputChanged,InputChanged(self),self.handlers)
        _connect(command.validateInputs,Validate(self),self.handlers)
        _connect(command.execute,Execute(self),self.handlers)
        _connect(command.destroy,Destroy(self),self.handlers)

    def current(self):
        selected = self.chooser.selectedItem
        if not selected:
            raise ValueError('Select an object.')
        return load_object(self.sketch,self.available[selected.index]['prefix'])

    def choose(self,prefix):
        for i,metadata in enumerate(self.available):
            if metadata['prefix'] == prefix:
                self.loading = True
                try:
                    self.chooser.listItems.item(i).isSelected = True
                finally:
                    self.loading = False
                self.load_fields()
                return
        raise ValueError('The selected object is no longer available.')

    def load_fields(self):
        self.loading = True
        try:
            metadata = self.current()
            _,expressions = read_inputs(self.design,self.sketch,metadata)
            # Fusion can reject deleting and recreating identical input ids in
            # inputChanged. Create each field once and only switch visibility.
            for key,entry in self.entries.items():
                entry.isVisible = key in metadata['inputRecords']
            for key in metadata['inputRecords']:
                if key in self.entries:
                    self.entries[key].expression = expressions[key]
                else:
                    label,unit = _FIELDS[key]
                    self.entries[key] = self.command.commandInputs.addValueInput('edit_'+key,label,unit,
                        adsk.core.ValueInput.createByString(expressions[key]))
            self.validate()
        finally:
            self.loading = False

    def read(self):
        metadata = self.current()
        values,expressions = {},{}
        for key in metadata['inputRecords']:
            entry = self.entries[key]
            unit = _FIELDS[key][1]
            units = self.design.unitsManager
            if not entry.isValidExpression or not units.isValidExpression(entry.expression,unit):
                raise ValueError('Enter a valid expression for '+entry.name+'.')
            values[key] = units.evaluateExpression(entry.expression,unit)
            expressions[key] = units.standardizeExpression(entry.expression,unit) if unit else entry.expression
        shape = build_edited_shape(self.design,self.sketch,metadata,values)
        return metadata,expressions,shape

    def validate(self):
        try:
            metadata,_,shape = self.read()
            if metadata['kind'] == 'rack':
                span = shape.values[shape.name('linear_pitch')]*shape.values[shape.name('teeth')]*10
                text = f'Pattern span: {span:.6g} mm.'
            else:
                text = f"Pitch Diameter: {shape.values[shape.name('pitch')]*10:.6g} mm."
            if shape.name('fillet_limit') in shape.values:
                text += f"\nRoot fillet must be below {shape.values[shape.name('fillet_limit')]*10:.5g} mm."
            self.status.text = text
            return True
        except ValueError as error:
            self.status.text = str(error)
        except Exception:
            self.status.text = 'Could not validate this object. Check the Fusion Text Commands log.'
            _log()
        return False


class PreSelect(adsk.core.SelectionEventHandler):
    def __init__(self,session):
        super().__init__()
        self.session = session

    def notify(self,args):
        try:
            args.isSelectable = _target_for_entity(args.selection.entity) is not None
        except Exception:
            args.isSelectable = False
            _log()


class Picked(adsk.core.SelectionEventHandler):
    def __init__(self,session):
        super().__init__()
        self.session = session

    def notify(self,args):
        if self.session.loading:
            return
        try:
            target = _target_for_entity(args.selection.entity)
            if target and target[0] == self.session.sketch:
                self.session.choose(target[1])
                self.session.pick.clearSelection()
        except Exception:
            _log()


class InputChanged(adsk.core.InputChangedEventHandler):
    def __init__(self,session):
        super().__init__()
        self.session = session

    def notify(self,args):
        if self.session.loading:
            return
        try:
            if args.input and args.input.id == 'object':
                self.session.load_fields()
            elif args.input and args.input.id.startswith('edit_'):
                self.session.validate()
        except Exception:
            _log()


class Validate(adsk.core.ValidateInputsEventHandler):
    def __init__(self,session):
        super().__init__()
        self.session = session

    def notify(self,args):
        args.areInputsValid = False if self.session.loading else self.session.validate()


class Execute(adsk.core.CommandEventHandler):
    def __init__(self,session):
        super().__init__()
        self.session = session

    def notify(self,args):
        try:
            metadata,expressions,_ = self.session.read()
            edit_object(self.session.design,self.session.sketch,metadata['prefix'],expressions)
        except Exception as error:
            args.executeFailed = True
            args.executeFailedMessage = str(error)
            _log()


class Destroy(adsk.core.CommandEventHandler):
    def __init__(self,session):
        super().__init__()
        self.session = session

    def notify(self,args):
        if self.session in _sessions:
            _sessions.remove(self.session)
        for event,handler in self.session.handlers:
            event.remove(handler)
        self.session.handlers.clear()
        request_refresh()


class Created(adsk.core.CommandCreatedEventHandler):
    def notify(self,args):
        global _pending
        target,_pending = _pending,None
        try:
            app = adsk.core.Application.get()
            sketch = adsk.fusion.Sketch.cast(app.activeEditObject)
            design = adsk.fusion.Design.cast(app.activeProduct)
            if not sketch or not design:
                raise ValueError('Start editing a sketch before editing a SketchedGears object.')
            if design.designType != adsk.fusion.DesignTypes.ParametricDesignType:
                raise ValueError('Enable Capture Design History to edit a SketchedGears object.')
            if not target:
                active = app.userInterface.activeSelections
                target = _selection_target([active.item(i) for i in range(active.count)])
            preferred = target[1] if target and target[0] == sketch else None
            _sessions.append(Session(args.command,sketch,design,preferred))
        except Exception as error:
            args.command.isOKButtonVisible = False
            args.command.commandInputs.addTextBoxCommandInput('editError','',str(error),4,True)
            _log()


def register(ui,panel):
    global _stopping,_registered
    _stopping = False
    app = adsk.core.Application.get()
    definition = ui.commandDefinitions.itemById(COMMAND_ID)
    if not definition:
        definition = ui.commandDefinitions.addButtonDefinition(COMMAND_ID,'Edit SketchedGears Object',
            'Edit a sketch-local cogwheel, rack, belt or internal gear.')
    _connect(definition.commandCreated,Created(),_handlers)
    if not panel.controls.itemById(COMMAND_ID):
        panel.controls.addCommand(definition)
    _connect(app.registerCustomEvent(EVENT_ID),Idle(),_handlers)
    _registered = True
    _connect(ui.activeSelectionChanged,SelectionChanged(),_handlers)
    _connect(ui.commandTerminated,CommandEnded(),_handlers)
    _connect(app.documentActivated,DocumentChanged(),_handlers)
    _connect(app.documentClosed,DocumentChanged(),_handlers)
    request_refresh()


def unregister(ui,panel):
    global _stopping,_pending,_refresh_pending,_registered
    _stopping = True
    _pending = None
    _refresh_pending = False
    clear_icons()
    for session in list(_sessions):
        for event,handler in session.handlers:
            event.remove(handler)
        session.handlers.clear()
    _sessions.clear()
    for event,handler in _handlers:
        event.remove(handler)
    _handlers.clear()
    if _registered:
        adsk.core.Application.get().unregisterCustomEvent(EVENT_ID)
        _registered = False
    if panel:
        control = panel.controls.itemById(COMMAND_ID)
        if control:
            control.deleteMe()
    definition = ui.commandDefinitions.itemById(COMMAND_ID)
    if definition:
        definition.deleteMe()
