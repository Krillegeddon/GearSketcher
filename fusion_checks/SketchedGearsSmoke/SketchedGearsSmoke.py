"""Run from Fusion Scripts and Add-Ins; leaves a NEW unsaved test document open."""

import math
from pathlib import Path
import sys
import traceback

import adsk.core
import adsk.fusion


def expected_volume(z, module, fillet, depth, degrees=20, backlash=0):
    from SketchedGears.geometry import build_tooth
    tooth = build_tooth(z, module, fillet, pressure_angle=math.radians(degrees),backlash=backlash)
    seed = [tooth.xy(p) for p in tooth.points]
    outline = []
    for i in range(z):
        c, s = math.cos(i*2*math.pi/z), math.sin(i*2*math.pi/z)
        outline.extend((x*c-y*s, x*s+y*c) for x, y in seed[:-1])
    edges = zip(outline, outline[1:]+outline[:1])
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a, b in edges)/2)*depth


def run(context):
    app = adsk.core.Application.get()
    repo = str(Path(__file__).resolve().parents[2])
    sys.path.insert(0, repo)
    try:
        from SketchedGears.fusion_backend import create_gear
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        component = design.rootComponent
        sketch = component.sketches.add(component.xYConstructionPlane)
        sketch.name = "SketchedGears integration check"
        center = sketch.sketchPoints.add(adsk.core.Point3D.create(1, 2, 0))
        prefix = create_gear(design, sketch, center, (24, .1, .004, math.radians(20), 0),
                             {"teeth": "24", "module": "1 mm", "fillet": "0.04 mm",
                              "pressure_angle": "20 deg", "backlash": "0 mm"}, name="RockerGear",local_inputs=False)
        if prefix != "RockerGear":
            raise AssertionError("The user-specified gear name was not preserved.")
        user_parameters = [p for p in design.userParameters if p.name.startswith(prefix+"_")]
        if len(user_parameters) != 5:
            raise AssertionError(f"Expected exactly five User Parameters, got {len(user_parameters)}.")
        if design.userParameters.itemByName(prefix+"_pitch"):
            raise AssertionError("Pitch Diameter must not be an input User Parameter.")
        design.computeAll()
        if sketch.profiles.count != 1:
            raise AssertionError(f"Expected one closed profile, got {sketch.profiles.count}.")
        ext_input = component.features.extrudeFeatures.createInput(
            sketch.profiles.item(0), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        extent = adsk.fusion.DistanceExtentDefinition.create(adsk.core.ValueInput.createByString("10 mm"))
        ext_input.setOneSideExtent(extent, adsk.fusion.ExtentDirections.PositiveExtentDirection)
        extrude = component.features.extrudeFeatures.add(ext_input)
        results = []
        cases = [(z,m,f,20,0) for z,m,f in ((24,.1,.004),(8,.1,.004),(10,.1,.004),(15,.1,.004),
                                          (28,.1,.004),(40,.1,.004),(42,.1,.004),(64,.1,.004),
                                          (24,.2,.006),(24,.1,.004))]
        cases += [(10,.1,.004,14.5,.01),(10,.1,.004,25,.02),(24,.1,.004,30,.01),(24,.1,.004,20,0)]
        for z, module, fillet, degrees, backlash in cases:
            parameters = [design.userParameters.itemByName(prefix+"_"+key)
                          for key in ("teeth", "module", "fillet", "pressure_angle", "backlash")]
            expressions = [str(z), f"{module} cm", f"{fillet} cm", f"{degrees} deg", f"{backlash} cm"]
            if not design.modifyParameters(parameters, [adsk.core.ValueInput.createByString(e) for e in expressions]):
                raise AssertionError("Fusion rejected a parameter update.")
            design.computeAll()
            if extrude.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
                raise AssertionError(f"Extrude failed at z={z}: {extrude.errorOrWarningMessage}")
            if extrude.bodies.count != 1:
                raise AssertionError("Extrude must still produce one body.")
            actual = extrude.bodies.item(0).volume
            expected = expected_volume(z, module, fillet, 1.0, degrees, backlash)
            if not math.isclose(actual, expected, rel_tol=1e-5, abs_tol=1e-7):
                raise AssertionError(f"Wrong volume at z={z}: got {actual}, expected {expected} cm³.")
            results.append(f"z={z}, m={module*10:g} mm, d={module*z*10:g} mm, PA={degrees:g}°, b={backlash*10:g} mm: OK")

        shared = design.userParameters.add("SharedModule",adsk.core.ValueInput.createByString("1 mm"),"mm","Shared module integration check")
        design.userParameters.itemByName(prefix+"_module").expression = "SharedModule"
        mate = component.sketches.add(component.xYConstructionPlane)
        mate.name = "SketchedGears shared module check"
        mate_center = mate.sketchPoints.add(adsk.core.Point3D.create(6,2,0))
        create_gear(design,mate,mate_center,(15,.1,.004,math.radians(20),0),
                    {"teeth":"15","module":"SharedModule","fillet":"0.04 mm",
                     "pressure_angle":"20 deg","backlash":"0 mm"},name="MateGear",local_inputs=False)
        design.computeAll()
        if mate.profiles.count != 1:
            raise AssertionError("The second gear must have one closed profile.")
        mate_input = component.features.extrudeFeatures.createInput(
            mate.profiles.item(0),adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        mate_extent = adsk.fusion.DistanceExtentDefinition.create(adsk.core.ValueInput.createByString("10 mm"))
        mate_input.setOneSideExtent(mate_extent,adsk.fusion.ExtentDirections.PositiveExtentDirection)
        mate_extrude = component.features.extrudeFeatures.add(mate_input)
        for module in (.1,.15):
            shared.expression = f"{module} cm"
            design.computeAll()
            for z,gear_sketch,feature in ((24,sketch,extrude),(15,mate,mate_extrude)):
                if feature.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
                    raise AssertionError("A shared-module Extrude failed: "+feature.errorOrWarningMessage)
                actual_pitch = 2*gear_sketch.sketchCurves.sketchCircles.item(0).geometry.radius
                if not math.isclose(actual_pitch,z*module,rel_tol=1e-8):
                    raise AssertionError("Pitch circle did not follow the shared module.")
                expected = expected_volume(z,module,.004,1.0)
                if not math.isclose(feature.bodies.item(0).volume,expected,rel_tol=1e-5,abs_tol=1e-7):
                    raise AssertionError("A shared-module gear did not update to the expected volume.")
            results.append(f"Two gears, shared module {module*10:g} mm: OK")
        app.userInterface.messageBox("SketchedGears integration checks passed:\n"+"\n".join(results)
                                    +"\n\nThe new unsaved document remains open for inspection.")
    except Exception:
        app.userInterface.messageBox("SketchedGears integration check failed:\n"+traceback.format_exc())
    finally:
        sys.path.remove(repo)
