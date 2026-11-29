"""Run in Fusion; creates a NEW unsaved document and tests a belt Extrude."""
import math
from pathlib import Path
import sys
import traceback

import adsk.core
import adsk.fusion


def expected_area(values):
    from SketchedGears.belt_geometry import build_belt_from_inputs
    belt = build_belt_from_inputs(values)
    seed = [belt.xy(p) for p in belt.points]
    outline = []
    for i in range(int(values[0])):
        c,s = math.cos(i*2*math.pi/values[0]),math.sin(i*2*math.pi/values[0])
        outline.extend((x*c-y*s,x*s+y*c) for x,y in seed[:-1])
    inner = abs(sum(a[0]*b[1]-b[0]*a[1]
                    for a,b in zip(outline,outline[1:]+outline[:1]))/2)
    return math.pi*belt.values[belt.name('outer_radius')]**2-inner


def run(context):
    app = adsk.core.Application.get()
    repo = str(Path(__file__).resolve().parents[2])
    sys.path.insert(0,repo)
    try:
        from SketchedGears.belt_backend import create_belt
        from SketchedGears.belt_geometry import BELT_INPUT_KEYS
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        component = design.rootComponent
        sketch = component.sketches.add(component.xYConstructionPlane)
        sketch.name = 'Sketched Belt integration check'
        center = sketch.sketchPoints.add(adsk.core.Point3D.create(1,2,0))
        initial = (64,.1,.015,math.radians(20),0,.2)
        prefix = create_belt(design,sketch,center,initial,{},'DriveBelt',local_inputs=False)
        parameters = [design.userParameters.itemByName(prefix+'_'+key) for key in BELT_INPUT_KEYS]
        if len([p for p in design.userParameters if p.name.startswith(prefix+'_')]) != 6:
            raise AssertionError('Expected exactly six belt User Parameters.')
        design.computeAll()
        rings = [p for p in sketch.profiles if p.profileLoops.count == 2]
        if len(rings) != 1:
            raise AssertionError('Expected one annular belt profile with two loops.')
        ext_input = component.features.extrudeFeatures.createInput(
            rings[0],adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        extent = adsk.fusion.DistanceExtentDefinition.create(adsk.core.ValueInput.createByString('10 mm'))
        ext_input.setOneSideExtent(extent,adsk.fusion.ExtentDirections.PositiveExtentDirection)
        extrude = component.features.extrudeFeatures.add(ext_input)
        cases = (initial,(48,.1,.01,math.radians(25),.005,.15),
                 (64,.15,.02,math.radians(20),.01,.3),initial)
        for values in cases:
            expressions = [str(values[0]),f'{values[1]} cm',f'{values[2]} cm',
                           f'{values[3]} rad',f'{values[4]} cm',f'{values[5]} cm']
            if not design.modifyParameters(parameters,[adsk.core.ValueInput.createByString(e) for e in expressions]):
                raise AssertionError('Fusion rejected a belt parameter update.')
            design.computeAll()
            if extrude.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
                raise AssertionError('Belt Extrude failed: '+extrude.errorOrWarningMessage)
            if extrude.bodies.count != 1 or not math.isclose(
                    extrude.bodies.item(0).volume,expected_area(values),rel_tol=1e-5,abs_tol=1e-7):
                raise AssertionError('Belt Extrude volume does not match the annular contour.')
        app.userInterface.messageBox('Belt integration checks passed. The new unsaved document remains open.')
    except Exception:
        app.userInterface.messageBox('Belt integration check failed:\n'+traceback.format_exc())
    finally:
        sys.path.remove(repo)
