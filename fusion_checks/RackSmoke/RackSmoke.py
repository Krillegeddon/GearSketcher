"""Run inside Fusion; creates and leaves open a NEW unsaved test document."""

import math
from pathlib import Path
import sys
import traceback

import adsk.core
import adsk.fusion


def expected_volume(values,height,depth):
    from SketchedGears.rack_geometry import build_rack_from_inputs
    rack = build_rack_from_inputs(values,height)
    pitch = rack.values[rack.name("linear_pitch")]
    seed = [rack.xy(p) for p in rack.points]
    contour = [(x+i*pitch,y) for i in range(int(values[0])) for x,y in seed[:-1]]
    contour += [rack.xy(rack.back_points[-1]),rack.xy(rack.back_points[1]),rack.xy(rack.back_points[0])]
    area = abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(contour,contour[1:]+contour[:1]))/2)
    return area*depth


def run(context):
    app = adsk.core.Application.get()
    repo = str(Path(__file__).resolve().parents[2])
    sys.path.insert(0,repo)
    try:
        from SketchedGears.rack_backend import create_rack
        from SketchedGears.rack_geometry import RACK_INPUT_KEYS
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.ParametricDesignType
        component = design.rootComponent
        depth = .2
        reports = []
        for index,(degrees,along,across) in enumerate(((0,.4,.5),(0,-.4,.5),(0,.4,-.5),(0,-.4,-.5),
                                                      (30,.4,.5),(90,.4,.5))):
            sketch = component.sketches.add(component.xYConstructionPlane)
            sketch.name = f"Rack check {index+1}"
            angle = math.radians(degrees)
            u = (math.cos(angle),math.sin(angle))
            v = (-u[1],u[0])
            line = sketch.sketchCurves.sketchLines.addByTwoPoints(
                adsk.core.Point3D.create(0,0,0),adsk.core.Point3D.create(5*u[0],5*u[1],0))
            line.isConstruction = True
            line.isFixed = True
            # Reproduce the user's layout: a separate point INSIDE the pitch
            # line, already constrained to it, rather than its endpoint.
            anchor = sketch.sketchPoints.add(adsk.core.Point3D.create(.8*u[0],.8*u[1],0))
            sketch.geometricConstraints.addCoincident(anchor,line)
            sketch.sketchDimensions.addDistanceDimension(
                line.startSketchPoint,anchor,adsk.fusion.DimensionOrientations.AlignedDimensionOrientation,anchor.geometry)
            start = anchor
            if index == 1:
                start = sketch.sketchPoints.add(anchor.geometry)
                if start != anchor:
                    sketch.geometricConstraints.addCoincident(start,anchor)
            back = sketch.sketchPoints.add(adsk.core.Point3D.create(
                start.geometry.x+along*u[0]+across*v[0],start.geometry.y+along*u[1]+across*v[1],0))
            orientations = adsk.fusion.DimensionOrientations
            sketch.sketchDimensions.addDistanceDimension(start,back,orientations.HorizontalDimensionOrientation,back.geometry)
            back_y = sketch.sketchDimensions.addDistanceDimension(start,back,orientations.VerticalDimensionOrientation,back.geometry)
            initial = (3,.1,math.radians(20),.005)
            prefix = create_rack(design,sketch,line,start,back,initial,
                {"teeth":"3","module":"1 mm","pressure_angle":"20 deg","backlash":"0.05 mm"},
                f"RackTest{index+1}",local_inputs=False)
            if len([p for p in design.userParameters if p.name.startswith(prefix+"_")]) != 4:
                raise AssertionError("A rack must create exactly four User Parameters.")
            if design.userParameters.itemByName(prefix+"_fillet"):
                raise AssertionError("A rack must not create a fillet User Parameter.")
            if not line.isConstruction:
                raise AssertionError("The input pitch line's construction state was changed.")
            design.computeAll()
            if sketch.profiles.count != 1:
                raise AssertionError(f"Expected one rack profile, got {sketch.profiles.count} at direction case {index+1}.")
            extrudes = component.features.extrudeFeatures
            ext_input = extrudes.createInput(sketch.profiles.item(0),adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
            extent = adsk.fusion.DistanceExtentDefinition.create(adsk.core.ValueInput.createByString(f"{depth} cm"))
            ext_input.setOneSideExtent(extent,adsk.fusion.ExtentDirections.PositiveExtentDirection)
            extrude = extrudes.add(ext_input)
            cases = ((1,.1,math.radians(20),.005),(5,.15,math.radians(25),.01))
            for values in cases:
                parameters = [design.userParameters.itemByName(prefix+"_"+k) for k in RACK_INPUT_KEYS]
                expressions = [str(values[0]),f"{values[1]} cm",f"{values[2]} rad",f"{values[3]} cm"]
                if not design.modifyParameters(parameters,[adsk.core.ValueInput.createByString(e) for e in expressions]):
                    raise AssertionError("Fusion rejected a rack parameter update.")
                design.computeAll()
                if extrude.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
                    raise AssertionError(extrude.errorOrWarningMessage)
                expected = expected_volume(values,abs(across),depth)
                if not math.isclose(extrude.bodies.item(0).volume,expected,rel_tol=1e-5,abs_tol=1e-8):
                    raise AssertionError("Rack volume does not match the expected tooth count/direction/profile.")
            if index == 0:
                back_y.parameter.expression = "7 mm"
                design.computeAll()
                expected = expected_volume(cases[-1],.7,depth)
                if not math.isclose(extrude.bodies.item(0).volume,expected,rel_tol=1e-5,abs_tol=1e-8):
                    raise AssertionError("Moving Back Point did not update the rack backing and Extrude.")
            sketch.isVisible = False
            reports.append(f"Direction case {index+1}: OK")
        app.userInterface.messageBox("Rack integration checks passed:\n"+"\n".join(reports)
                                    +"\nThe new unsaved document remains open for inspection.")
    except Exception:
        app.userInterface.messageBox("Rack integration check failed:\n"+traceback.format_exc())
    finally:
        sys.path.remove(repo)
