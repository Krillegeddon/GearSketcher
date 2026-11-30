"""Sketched Timing Distance Line: existing line plus independent pitch/count inputs."""
import traceback
import adsk.core
import adsk.fusion
from .distance_backend import check_line,line_definition,create_distance_line
from .distance_geometry import DISTANCE_INPUT_KEYS,distance_from_inputs
from .sketch_storage import read_inputs

COMMAND_ID='SketchedGears_TimingDistanceLine'
_handlers=[]
_sessions=[]


def connect(event,handler,storage):
    event.add(handler)
    storage.append(handler)


def log():
    adsk.core.Application.get().log(traceback.format_exc())


class Session:
    def __init__(self,command,sketch,design,selected):
        self.command,self.sketch,self.design,self.selected=command,sketch,design,selected
        self.handlers=[]
        self.loading=True
        command.setDialogInitialSize(430,430)
        ui=command.commandInputs
        self.line=ui.addSelectionInput('line','Distance Line','Select a locally drawn straight line in the active sketch')
        self.line.addSelectionFilter('SketchLines')
        self.line.setSelectionLimits(1,1)
        self.line.tooltip='Only the length is driven. Keep one endpoint and direction constrained as needed. Construction state is preserved.'
        self.entries={}
        for key,label,unit,default in (
                ('module','Module','mm','5 mm / PI'),
                ('belt_teeth','Belt Number Of Teeth','','64'),
                ('wheel_one_teeth','Wheel 1 Number Of Teeth','','12'),
                ('wheel_two_teeth','Wheel 2 Number Of Teeth','','24')):
            self.entries[key]=ui.addValueInput(key,label,unit,adsk.core.ValueInput.createByString(default))
        ui.addTextBoxCommandInput('model','','Open belt · Independent inputs · No idler or pretension.\nUse matching values or shared User Parameter expressions.',2,True)
        self.status=ui.addTextBoxCommandInput('status','','Select a line and enter module and tooth counts.',4,True)
        self.loading=False
        connect(command.activate,Activate(self),self.handlers)
        connect(command.preSelect,PreSelect(self),self.handlers)
        connect(command.inputChanged,Changed(self),self.handlers)
        connect(command.validateInputs,Validate(self),self.handlers)
        connect(command.execute,Execute(self),self.handlers)
        connect(command.destroy,Destroy(self),self.handlers)

    def restore_line_inputs(self):
        if self.line.selectionCount!=1:return
        line=adsk.fusion.SketchLine.cast(self.line.selection(0).entity)
        saved=line_definition(self.sketch,line) if line else None
        if not saved:return
        self.loading=True
        try:
            _,expressions=read_inputs(self.design,self.sketch,saved)
            for key,entry in self.entries.items():entry.expression=expressions[key]
        finally:
            self.loading=False

    def read(self):
        if self.line.selectionCount!=1:raise ValueError('Select a distance line in the active sketch.')
        line=adsk.fusion.SketchLine.cast(self.line.selection(0).entity)
        if not line:raise ValueError('Select a straight sketch line.')
        check_line(self.sketch,line)
        values,expressions=[],{}
        units=self.design.unitsManager
        for key in DISTANCE_INPUT_KEYS:
            entry=self.entries[key]
            unit='mm' if key=='module' else ''
            if not entry.isValidExpression or not units.isValidExpression(entry.expression,unit):
                raise ValueError('Enter a valid expression for '+entry.name+'.')
            values.append(units.evaluateExpression(entry.expression,unit))
            expressions[key]=entry.expression
        result=distance_from_inputs(values)
        return line,values,expressions,result

    def validate(self):
        try:
            _,_,_,result=self.read()
            self.status.text=f'Centre Distance: {result.centre*10:.6g} mm\nDriven by pitch length and pitch diameters.\nNo allowance for TPU stretch or belt tension.'
            return True
        except ValueError as error:
            self.status.text=str(error)
        except Exception:
            self.status.text='Could not validate distance line. Check the Fusion log.'
            log()
        return False


class Activate(adsk.core.CommandEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):
        selected,self.s.selected=self.s.selected,None
        if selected and selected.isValid and self.s.line.selectionCount==0:
            self.s.loading=True
            try:self.s.line.addSelection(selected)
            finally:self.s.loading=False
            self.s.restore_line_inputs()
        self.s.validate()


class PreSelect(adsk.core.SelectionEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):
        line=adsk.fusion.SketchLine.cast(args.selection.entity)
        args.isSelectable=bool(line and line.parentSketch==self.s.sketch)


class Changed(adsk.core.InputChangedEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):
        if self.s.loading or not args.input:return
        try:
            if args.input.id=='line':self.s.restore_line_inputs()
            if args.input.id in (*DISTANCE_INPUT_KEYS,'line'):self.s.validate()
        except Exception:log()


class Validate(adsk.core.ValidateInputsEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):args.areInputsValid=False if self.s.loading else self.s.validate()


class Execute(adsk.core.CommandEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):
        try:
            line,values,expressions,_=self.s.read()
            create_distance_line(self.s.design,self.s.sketch,line,values,expressions)
        except Exception as error:
            args.executeFailed=True
            args.executeFailedMessage=str(error)
            log()
            # Fusion's transient notification can fade before the user reads it.
            adsk.core.Application.get().userInterface.messageBox(
                str(error)+'\n\nFull traceback: Text Commands (Ctrl + Alt + C).',
                'Sketched Timing Distance Line')


class Destroy(adsk.core.CommandEventHandler):
    def __init__(self,s):super().__init__();self.s=s
    def notify(self,args):
        if self.s in _sessions:_sessions.remove(self.s)
        self.s.handlers.clear()


class Created(adsk.core.CommandCreatedEventHandler):
    def notify(self,args):
        try:
            app=adsk.core.Application.get()
            sketch=adsk.fusion.Sketch.cast(app.activeEditObject)
            design=adsk.fusion.Design.cast(app.activeProduct)
            if not sketch or not design:raise ValueError('Start editing a sketch before creating a Timing Distance Line.')
            if design.designType!=adsk.fusion.DesignTypes.ParametricDesignType:raise ValueError('Enable Capture Design History first.')
            active=app.userInterface.activeSelections
            selected=adsk.fusion.SketchLine.cast(active.item(0).entity) if active.count==1 else None
            if selected and selected.parentSketch!=sketch:selected=None
            _sessions.append(Session(args.command,sketch,design,selected))
        except Exception as error:
            args.command.isOKButtonVisible=False
            args.command.commandInputs.addTextBoxCommandInput('error','',str(error),4,True)
            log()


def register(ui,panel):
    definition=ui.commandDefinitions.itemById(COMMAND_ID)
    if not definition:
        definition=ui.commandDefinitions.addButtonDefinition(COMMAND_ID,'Sketched Timing Distance Line','Drive a line from module, belt tooth count and two wheel tooth counts.')
    connect(definition.commandCreated,Created(),_handlers)
    if not panel.controls.itemById(COMMAND_ID):
        panel.controls.addCommand(definition,'SketchedGears_CreateTimingCogwheel',False)


def unregister(ui,panel):
    if panel:
        control=panel.controls.itemById(COMMAND_ID)
        if control:control.deleteMe()
    definition=ui.commandDefinitions.itemById(COMMAND_ID)
    if definition:definition.deleteMe()
    _sessions.clear();_handlers.clear()
