"""Fusion entry points and the Sketch > Create > SketchedGears command."""

import traceback
import math

import adsk.core
import adsk.fusion

from .fusion_backend import create_gear, next_prefix
from .geometry import build_tooth_from_inputs, MIN_TEETH, MAX_TEETH
from .naming import validate_gear_name
from . import rack_command, belt_command, internal_command, sketch_editor


COMMAND_ID = "SketchedGears_Create"
PANEL_ID = "SketchCreatePanel"
_handlers = []
_sessions = []


def _connect(event, handler, storage):
    event.add(handler)
    storage.append(handler)


class Session:
    def __init__(self, command, sketch, design, selected):
        self.command = command
        self.sketch = sketch
        self.design = design
        self.selected = selected
        self.handlers = []
        inputs = command.commandInputs
        self.gear_name = inputs.addStringValueInput("gearName", "Name", next_prefix(design))
        self.gear_name.tooltip = "Object name, for example RockerGear. Use letters, digits and underscores; start with a letter."
        self.center = inputs.addSelectionInput("center", "Center Point", "Select a point in the active sketch")
        self.center.addSelectionFilter("SketchPoints")
        self.center.setSelectionLimits(1, 1)
        self.teeth = inputs.addValueInput("teeth", "Number Of Teeth", "", adsk.core.ValueInput.createByString("24"))
        self.module = inputs.addValueInput("module", "Module", "mm", adsk.core.ValueInput.createByString("1 mm"))
        self.pitch_info = inputs.addTextBoxCommandInput("pitchInfo", "Pitch Diameter", "—", 1, True)
        self.fillet = inputs.addValueInput("fillet", "Root Fillet Radius", "mm", adsk.core.ValueInput.createByString("0.15 mm"))
        self.pressure = inputs.addValueInput("pressure_angle", "Pressure Angle", "deg", adsk.core.ValueInput.createByString("20 deg"))
        self.backlash = inputs.addValueInput("backlash", "Backlash", "mm", adsk.core.ValueInput.createByString("0 mm"))
        inputs.addTextBoxCommandInput("fixed", "", "Sketch-local inputs · Edit using the cog icon\nBacklash = tooth thinning for this gear.", 2, True)
        self.status = inputs.addTextBoxCommandInput("status", "", "", 3, True)
        self.teeth.tooltip = f"Integer {MIN_TEETH}–{MAX_TEETH}. Inputs are stored in this sketch. Edit using the cog icon."
        self.module.tooltip = "Metric module in mm. Pitch Diameter = Module × Number Of Teeth. Expressions may reference a shared module parameter."
        self.pitch_info.tooltip = "Calculated reference diameter. Controlled by Module and Number Of Teeth."
        self.fillet.tooltip = "Positive radius of the sampled tangent root rounding. Must fit the neighbouring segments."
        self.pressure.tooltip = "Greater than 0° and less than 45°. Must leave a valid tooth tip and root for this tooth count."
        self.backlash.tooltip = "Tooth thickness reduction along the pitch circle for THIS gear, shared equally between both flanks. Not the total allowance for a gear pair. Zero or greater."
        _connect(command.activate, Activate(self), self.handlers)
        _connect(command.preSelect, PreSelect(self), self.handlers)
        _connect(command.validateInputs, Validate(self), self.handlers)
        _connect(command.execute, Execute(self), self.handlers)
        _connect(command.destroy, Destroy(self), self.handlers)

    def read(self):
        name = validate_gear_name(self.gear_name.value, (p.name for p in self.design.allParameters))
        if self.center.selectionCount != 1:
            raise ValueError("Select one center point in the active sketch.")
        center = adsk.fusion.SketchPoint.cast(self.center.selection(0).entity)
        if not center or center.parentSketch != self.sketch:
            raise ValueError("The center point must belong to the active sketch.")
        if abs(center.geometry.z) > 1e-6:
            raise ValueError("Select a center point on the sketch plane.")
        units = self.design.unitsManager
        values, expressions = [], {}
        for key, entry, unit in (("teeth", self.teeth, ""), ("module", self.module, "mm"), ("fillet", self.fillet, "mm"),
                                 ("pressure_angle", self.pressure, "deg"), ("backlash", self.backlash, "mm")):
            if not entry.isValidExpression or not units.isValidExpression(entry.expression, unit):
                raise ValueError(f"Enter a valid expression for {entry.name}.")
            values.append(units.evaluateExpression(entry.expression, unit))
            expressions[key] = entry.expression
        tooth = build_tooth_from_inputs(values, prefix=name)
        return center, values, expressions, tooth


class Activate(adsk.core.CommandEventHandler):
    def __init__(self, session):
        super().__init__()
        self.session = session

    def notify(self, args):
        s = self.session
        if s.selected and s.selected.isValid and s.center.selectionCount == 0:
            s.center.addSelection(s.selected)
        s.selected = None


class PreSelect(adsk.core.SelectionEventHandler):
    def __init__(self, session):
        super().__init__()
        self.session = session

    def notify(self, args):
        point = adsk.fusion.SketchPoint.cast(args.selection.entity)
        args.isSelectable = bool(point and point.parentSketch == self.session.sketch)


class Validate(adsk.core.ValidateInputsEventHandler):
    def __init__(self, session):
        super().__init__()
        self.session = session

    def notify(self, args):
        try:
            # Keep the read-only diameter current even before a point is selected.
            s = self.session
            s.pitch_info.text = "—"
            if s.teeth.isValidExpression and s.module.isValidExpression:
                units = s.design.unitsManager
                teeth = units.evaluateExpression(s.teeth.expression, "")
                module = units.evaluateExpression(s.module.expression, "mm")
                diameter = teeth * module
                if math.isfinite(diameter) and teeth > 0 and module > 0:
                    s.pitch_info.text = f"{diameter*10:.6g} mm"
            _, values, _, tooth = self.session.read()
            limit = tooth.values[tooth.name("fillet_limit")] * 10
            self.session.status.text = f"Root fillet must be below {limit:.4g} mm.\nLine-approximated involute and root rounding."
            if values[0] < 2 / math.sin(values[3])**2:
                self.session.status.text += "\nLow tooth count: generated undercut is not modelled."
            args.areInputsValid = True
        except ValueError as error:
            self.session.status.text = str(error)
            args.areInputsValid = False
        except Exception:
            self.session.status.text = "Could not validate inputs. Check the Fusion Text Commands log."
            adsk.core.Application.get().log(traceback.format_exc())
            args.areInputsValid = False


class Execute(adsk.core.CommandEventHandler):
    def __init__(self, session):
        super().__init__()
        self.session = session

    def notify(self, args):
        try:
            s = self.session
            center, values, expressions, tooth = s.read()
            create_gear(s.design, s.sketch, center, values, expressions, name=tooth.prefix)
        except Exception as error:
            # Aborts the entire Fusion command transaction, including any user
            # parameters created before an API/solver failure.
            args.executeFailed = True
            args.executeFailedMessage = str(error)
            adsk.core.Application.get().log(traceback.format_exc())


class Destroy(adsk.core.CommandEventHandler):
    def __init__(self, session):
        super().__init__()
        self.session = session

    def notify(self, args):
        if self.session in _sessions:
            _sessions.remove(self.session)
        self.session.handlers.clear()


class CommandCreated(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        try:
            app = adsk.core.Application.get()
            sketch = adsk.fusion.Sketch.cast(app.activeEditObject)
            design = adsk.fusion.Design.cast(app.activeProduct)
            if not sketch or not design:
                raise ValueError("Start editing a sketch before running SketchedGears.")
            if design.designType != adsk.fusion.DesignTypes.ParametricDesignType:
                raise ValueError("Enable Capture Design History before running SketchedGears.")
            selected = None
            selections = app.userInterface.activeSelections
            if selections.count == 1:
                candidate = adsk.fusion.SketchPoint.cast(selections.item(0).entity)
                if candidate and candidate.parentSketch == sketch:
                    selected = candidate
            _sessions.append(Session(args.command, sketch, design, selected))
        except Exception as error:
            args.command.isOKButtonVisible = False
            args.command.commandInputs.addTextBoxCommandInput("error", "", str(error), 4, True)
            adsk.core.Application.get().log(traceback.format_exc())


def run(context):
    app = adsk.core.Application.get()
    try:
        ui = app.userInterface
        panel = ui.allToolbarPanels.itemById(PANEL_ID)
        if not panel:
            raise RuntimeError("Fusion's Sketch Create panel could not be found.")
        definition = ui.commandDefinitions.itemById(COMMAND_ID)
        if not definition:
            definition = ui.commandDefinitions.addButtonDefinition(COMMAND_ID, "Sketched Cogwheel", "Create a parametric metric cogwheel around a sketch point.")
        _connect(definition.commandCreated, CommandCreated(), _handlers)
        if not panel.controls.itemById(COMMAND_ID):
            panel.controls.addCommand(definition)
        rack_command.register(ui,panel)
        belt_command.register(ui,panel)
        internal_command.register(ui,panel)
        sketch_editor.register(ui,panel)
    except Exception:
        app.userInterface.messageBox("SketchedGears could not start:\n" + traceback.format_exc())


def stop(context):
    ui = adsk.core.Application.get().userInterface
    panel = ui.allToolbarPanels.itemById(PANEL_ID)
    sketch_editor.unregister(ui,panel)
    internal_command.unregister(ui,panel)
    belt_command.unregister(ui,panel)
    rack_command.unregister(ui,panel)
    if panel:
        control = panel.controls.itemById(COMMAND_ID)
        if control:
            control.deleteMe()
    definition = ui.commandDefinitions.itemById(COMMAND_ID)
    if definition:
        definition.deleteMe()
    _sessions.clear()
    _handlers.clear()
