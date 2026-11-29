"""Experimental canvas cog handles and dialog for sketch-local GearSketcher inputs.

Graphics are transient and reconstructed from persistent sketch attributes. They
never form sketch profiles. All actual edits happen in a command transaction.
"""
from pathlib import Path
import traceback
import uuid

import adsk.core
import adsk.fusion

from .sketch_storage import (objects,load_object,read_inputs,build_edited_shape,
                             edit_object,resolve)

COMMAND_ID = 'GearSketcher_EditSketchObject'
EVENT_ID = 'GearSketcher_SketchEditor_Idle_v1'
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
            identifier = 'GearSketcher.edit.'+uuid.uuid4().hex
            group.id = identifier
            group.name = 'Edit '+metadata['name']
            group.isChildrenSelectable = False
            group.isSelectable = True
            icon = group.addPointSet(coords,[],
                adsk.fusion.CustomGraphicsPointTypes.UserDefinedCustomGraphicsPointType,image)
            if not icon:
                raise RuntimeError('Fusion could not display a GearSketcher edit icon.')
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


class SelectionChanged(adsk.core.ActiveSelectionEventHandler):
    def notify(self,args):
        global _pending
        if _stopping or _pending or _sessions:
            return
        try:
            app = adsk.core.Application.get()
            selections = app.userInterface.activeSelections
            if selections.count != 1:
                return
            entity = selections.item(0).entity
            target = _icons.get(getattr(entity,'id',''))
            if target:
                _pending = target
                # Queue the edit after the Select event, avoiding nested UI edits.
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
            raise ValueError('No sketch-local GearSketcher objects in this sketch. Create a new object with this experimental version first.')
        inputs = command.commandInputs
        self.chooser = inputs.addDropDownCommandInput('object','Object',adsk.core.DropDownStyles.TextListDropDownStyle)
        for i,metadata in enumerate(self.available):
            selected = metadata['prefix'] == preferred if preferred else i == 0
            self.chooser.listItems.add(metadata['name']+' — '+_LABELS[metadata['kind']],selected)
        inputs.addTextBoxCommandInput('localInfo','','Experimental · Inputs belong to this sketch.\nOriginal geometry and references are retained.',2,True)
        self.status = inputs.addTextBoxCommandInput('editStatus','','',3,True)
        self.load_fields()
        _connect(command.inputChanged,InputChanged(self),self.handlers)
        _connect(command.validateInputs,Validate(self),self.handlers)
        _connect(command.execute,Execute(self),self.handlers)
        _connect(command.destroy,Destroy(self),self.handlers)

    def current(self):
        selected = self.chooser.selectedItem
        if not selected:
            raise ValueError('Select an object.')
        return load_object(self.sketch,self.available[selected.index]['prefix'])

    def load_fields(self):
        self.loading = True
        try:
            for entry in self.entries.values():
                entry.deleteMe()
            self.entries.clear()
            metadata = self.current()
            _,expressions = read_inputs(self.design,self.sketch,metadata)
            for key,record in metadata['inputRecords'].items():
                label,unit = _FIELDS[key]
                self.entries[key] = self.command.commandInputs.addValueInput('edit_'+key,label,unit,
                    adsk.core.ValueInput.createByString(expressions[key]))
            self.validate()
        finally:
            self.loading = False

    def read(self):
        metadata = self.current()
        values,expressions = {},{}
        for key,entry in self.entries.items():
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
                raise ValueError('Start editing a sketch before editing a GearSketcher object.')
            if design.designType != adsk.fusion.DesignTypes.ParametricDesignType:
                raise ValueError('Enable Capture Design History to edit a GearSketcher object.')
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
        definition = ui.commandDefinitions.addButtonDefinition(COMMAND_ID,'Edit GearSketcher Object',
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
