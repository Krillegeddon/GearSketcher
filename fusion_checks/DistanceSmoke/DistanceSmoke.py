"""Fusion-only check: standalone distance lines driven by shared User Parameters.

Creates a NEW unsaved document, no belt or wheel objects. No callbacks used.
"""
import math
from pathlib import Path
import sys
import traceback
import adsk.core
import adsk.fusion


def run(context):
    app=adsk.core.Application.get()
    repo=str(Path(__file__).resolve().parents[2]);sys.path.insert(0,repo)
    try:
        from SketchedGears.distance_backend import create_distance_line
        from SketchedGears.distance_geometry import distance_from_inputs
        from SketchedGears.sketch_storage import objects,edit_object
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design=adsk.fusion.Design.cast(app.activeProduct)
        design.designType=adsk.fusion.DesignTypes.ParametricDesignType
        comp=design.rootComponent
        definitions=(('DriveModule','mm','2 mm'),('BeltTeeth','','64'),('WheelOneTeeth','','12'),('WheelTwoTeeth','','24'))
        user=[design.userParameters.add(n,adsk.core.ValueInput.createByString(e),u,'Distance smoke check') for n,u,e in definitions]
        expressions=dict(module='DriveModule',belt_teeth='BeltTeeth',wheel_one_teeth='WheelOneTeeth',wheel_two_teeth='WheelTwoTeeth')
        targets=[]
        for index,degrees in enumerate((0,90,35)):
            sketch=comp.sketches.add(comp.xYConstructionPlane);sketch.name=f'Standalone distance {degrees} degrees'
            a=sketch.sketchPoints.add(adsk.core.Point3D.create(index*25,-15,0));a.isFixed=True
            angle=math.radians(degrees)
            line=sketch.sketchCurves.sketchLines.addByTwoPoints(a,adsk.core.Point3D.create(a.geometry.x+5*math.cos(angle),a.geometry.y+5*math.sin(angle),0))
            line.isConstruction=True
            if degrees==0:sketch.geometricConstraints.addHorizontal(line)
            elif degrees==90:sketch.geometricConstraints.addVertical(line)
            create_distance_line(design,sketch,line,(.2,64,12,24),expressions)
            targets.append((sketch,line,sketch.sketchDimensions.count))
        for values in ((.2,64,12,24),(.2,80,20,30),(.15,96,20,30)):
            encoded=[f'{values[0]} cm']+[str(v) for v in values[1:]]
            if not design.modifyParameters(user,[adsk.core.ValueInput.createByString(v) for v in encoded]):
                raise AssertionError('Shared User Parameter update failed.')
            design.computeAll()
            expected=distance_from_inputs(values).centre
            for sketch,line,count in targets:
                if not math.isclose(line.length,expected,rel_tol=1e-8,abs_tol=1e-7):
                    raise AssertionError(f'{sketch.name}: {line.length} != {expected} cm')
                if not line.isConstruction or sketch.sketchDimensions.count!=count:
                    raise AssertionError('Update recreated dimensions or changed construction state.')
            if design.userParameters.count!=4:raise AssertionError('Addin created unexpected User Parameters.')
        sketch,line,count=targets[0]
        create_distance_line(design,sketch,line,values,expressions)
        if sketch.sketchDimensions.count!=count:raise AssertionError('Editing duplicated helpers.')
        metadata=next(m for m in objects(sketch) if m['kind']=='timing-distance-line')
        edit_object(design,sketch,metadata['prefix'],expressions)
        design.computeAll()
        if sketch.sketchDimensions.count!=count:raise AssertionError('Object editor duplicated helpers.')
        app.userInterface.messageBox('Standalone distance checks passed: no source objects; shared User Parameters update all three lines.\nNew unsaved document remains open.')
    except Exception:
        app.userInterface.messageBox('Distance check failed:\n'+traceback.format_exc())
    finally:
        sys.path.remove(repo)
