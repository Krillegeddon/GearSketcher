"""Run in Fusion while editing a legacy gear sketch. One undoable transaction."""

from pathlib import Path
import sys
import traceback

import adsk.core
import adsk.fusion


COMMAND_ID = "SketchedGears_InlineLegacyParameters"
_handlers = []
_sketch = None
_design = None
_compact = None


class Execute(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            results = _compact(_design, _sketch)
            message = "\n".join(f"{prefix}: removed {count} calculation User Parameters"
                                + (f"; retained {len(remaining)} still in use" if remaining else "")
                                for prefix, count, remaining in results)
            adsk.core.Application.get().userInterface.messageBox(message or "No legacy SketchedGears gears found in this sketch.")
        except Exception as error:
            args.executeFailed = True
            args.executeFailedMessage = str(error)
            adsk.core.Application.get().log(traceback.format_exc())


class Destroy(adsk.core.CommandEventHandler):
    def notify(self, args):
        _handlers.clear()
        adsk.terminate()


class Created(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        command = args.command
        command.commandInputs.addTextBoxCommandInput(
            "explanation", "", "Inline calculations for all legacy SketchedGears gears in the active sketch. "
            "Keep the three input User Parameters. Existing gear curves and patterns are retained. "
            "The operation can be undone.", 5, True)
        execute, destroy = Execute(), Destroy()
        command.execute.add(execute)
        command.destroy.add(destroy)
        _handlers.extend([execute, destroy])


def run(context):
    global _sketch, _design, _compact
    app = adsk.core.Application.get()
    repo = str(Path(__file__).resolve().parents[2])
    sys.path.insert(0, repo)
    try:
        from SketchedGears.fusion_backend import compact_sketch_parameters
        _compact = compact_sketch_parameters
        _sketch = adsk.fusion.Sketch.cast(app.activeEditObject)
        _design = adsk.fusion.Design.cast(app.activeProduct)
        if not _sketch or not _design:
            raise ValueError("Start editing the gear sketch before running this script.")
        ui = app.userInterface
        old = ui.commandDefinitions.itemById(COMMAND_ID)
        if old:
            old.deleteMe()
        definition = ui.commandDefinitions.addButtonDefinition(
            COMMAND_ID, "Clean Up SketchedGears Parameters", "Inline calculation parameters in the active sketch.")
        handler = Created()
        definition.commandCreated.add(handler)
        _handlers.append(handler)
        definition.execute()
        adsk.autoTerminate(False)
    except Exception:
        app.userInterface.messageBox("SketchedGears cleanup could not start:\n" + traceback.format_exc())
    finally:
        sys.path.remove(repo)
