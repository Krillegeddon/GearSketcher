import math
import unittest

from SketchedGears.geometry import InlineExpressions
from SketchedGears.rack_geometry import build_rack,build_rack_from_inputs,rack_frame,RACK_INPUT_KEYS
from test_geometry import intersects
from test_inline_expressions import evaluate


class RackGeometryTests(unittest.TestCase):
    def test_back_point_selects_all_four_horizontal_directions(self):
        for back,travel,side in (((2,3),(1,0),(0,-1)),((-2,3),(-1,0),(0,-1)),
                                ((2,-3),(1,0),(0,1)),((-2,-3),(-1,0),(0,1))):
            frame = rack_frame((-5,0),(5,0),(0,0),back)
            self.assertEqual(frame.travel,travel)
            self.assertEqual(frame.tooth_side,side)
            self.assertEqual(frame.back_height,3)
            self.assertEqual(frame.back_projection,2)
            reversed_line = rack_frame((5,0),(-5,0),(0,0),back)
            self.assertEqual(frame,reversed_line)

    def test_vertical_and_rotated_line_frames(self):
        for angle in (math.pi/2,math.radians(30),math.radians(137)):
            u = (math.cos(angle),math.sin(angle))
            v = (-u[1],u[0])
            origin = (3,-2)
            end = tuple(o+10*a for o,a in zip(origin,u))
            back = tuple(o+2*a+3*b for o,a,b in zip(origin,u,v))
            frame = rack_frame(origin,end,origin,back)
            for a,b in zip(frame.travel,u):
                self.assertAlmostEqual(a,b)
            for a,b in zip(frame.tooth_side,v):
                self.assertAlmostEqual(a,-b)
            self.assertAlmostEqual(frame.back_height,3)
            self.assertAlmostEqual(math.dist(frame.world((0,0)),origin),0)
            self.assertAlmostEqual(math.dist(frame.world((2,-3)),back),0)

    def test_first_flank_passes_through_the_selected_start(self):
        rack = build_rack(10,.1,.4)
        self.assertEqual(rack.xy(rack.anchor),(0,0))
        tangent = rack.xy(rack.points[0])
        top = rack.xy((rack.name("top_left_x"),rack.name("top_left_y")))
        self.assertLess(tangent[1],0)
        self.assertGreater(top[1],0)
        self.assertAlmostEqual(tangent[0],tangent[1]*math.tan(math.radians(20)))
        self.assertAlmostEqual(top[0],top[1]*math.tan(math.radians(20)))
        self.assertLess(rack.xy(rack.points[0])[0],0)

    def test_rack_pitch_and_thickness_match_the_spur_gear_convention(self):
        for angle in (14.5,20,25,30):
            rack = build_rack(15,.2,.6,pressure_angle=math.radians(angle),backlash=.01)
            self.assertAlmostEqual(rack.values[rack.name("linear_pitch")],math.pi*.2)
            self.assertAlmostEqual(rack.values[rack.name("tooth_thickness")],math.pi*.2/2-.01)
            self.assertAlmostEqual(rack.values[rack.name("dedendum")],1.25*.2)

    def test_sharp_roots_have_no_fillet_parameters_or_calculations(self):
        rack = build_rack(10,.1,.4)
        self.assertEqual(len(rack.points)-1,6)
        self.assertEqual(rack.helper_points,[])
        self.assertFalse(hasattr(rack,"fillet_points"))
        self.assertEqual([p.name for p in rack.parameters[:4]],[rack.name(k) for k in RACK_INPUT_KEYS])
        for spec in rack.parameters:
            self.assertNotIn("fillet",spec.name)
            self.assertNotIn("fillet",spec.expression)
            self.assertNotIn("round",spec.name)
            self.assertNotIn("root_c",spec.name)
        thickness = rack.values[rack.name("tooth_thickness")]
        left = rack.xy(rack.points[0])
        right = rack.xy(rack.points[-2])
        self.assertAlmostEqual(left[1],-1.25*.1)
        self.assertAlmostEqual(right[0],thickness-left[0])
        self.assertEqual(left[1],right[1])

    def test_whole_rack_is_closed_without_self_intersections(self):
        for teeth in (1,2,10,15):
            for degrees in (14.5,20,25,30):
                rack = build_rack(teeth,.1,.4,pressure_angle=math.radians(degrees),backlash=.005)
                pitch = rack.values[rack.name("linear_pitch")]
                pts = [rack.xy(p) for p in rack.points]
                self.assertAlmostEqual(pts[-1][0]-pts[0][0],pitch)
                self.assertEqual(pts[-1][1],pts[0][1])
                normal = [(x+i*pitch,y) for i in range(teeth) for x,y in pts[:-1]]
                normal += [rack.xy(rack.back_points[-1])]
                outline = normal + [rack.xy(rack.back_points[1]),rack.xy(rack.back_points[0])]
                edges = list(zip(outline,outline[1:]+outline[:1]))
                for i,(a,b) in enumerate(edges):
                    self.assertGreater(math.dist(a,b),1e-8)
                    for j in range(i+2,len(edges)):
                        if i==0 and j==len(edges)-1:
                            continue
                        self.assertFalse(intersects(a,b,*edges[j]),(teeth,degrees,i,j))
                self.assertAlmostEqual(outline[-1][1],-.4)

    def test_inline_formulas_follow_all_four_inputs_and_back_height(self):
        initial = build_rack(10,.1,.4)
        compiler = InlineExpressions(initial.parameters,[initial.name(k) for k in RACK_INPUT_KEYS])
        compiler.bind(initial.name("height"),"back_height")
        for name in initial.anchor:
            compiler.bind(name,"0 cm")
        zero = {p.name for p in initial.parameters if p.expression=="0 cm"}
        order = {p.name:i for i,p in enumerate(initial.parameters)}
        formulas = []
        for pair in sorted(set(initial.points+initial.helper_points+initial.back_points),key=lambda p:order[p[0]]):
            if pair==initial.anchor:
                continue
            for name in pair:
                if name in zero:
                    compiler.bind(name,"0 cm")
                    continue
                formula = compiler.expression(name)
                self.assertLess(len(formula),10000)
                sign = 1 if initial.values[name]>0 else -1
                model = "d"+str(len(formulas)+1)
                compiler.bind(name,f"({sign}*{model})")
                formulas.append((name,model,sign,formula))
        for z,module,angle,backlash,height in ((1,.1,14.5,0,.4),(15,.15,25,.01,.8),
                                              (128,.1,30,.005,.5)):
            angle = math.radians(angle)
            expected = build_rack(z,module,height,initial.prefix,pressure_angle=angle,backlash=backlash)
            values = {initial.name(k):v for k,v in zip(RACK_INPUT_KEYS,(z,module,angle,backlash))}
            values["back_height"] = height
            for name,model,sign,formula in formulas:
                signed = evaluate(formula,values)
                self.assertAlmostEqual(signed,expected.values[name],places=11)
                values[model] = sign*signed

    def test_back_width_changes_only_the_closure_not_the_teeth(self):
        first = build_rack(10,.1,.4)
        deeper = build_rack(10,.1,.8)
        self.assertEqual([first.xy(p) for p in first.points],[deeper.xy(p) for p in deeper.points])
        self.assertEqual(first.points,deeper.points)
        self.assertEqual(first.back_points,deeper.back_points)
        self.assertEqual(deeper.xy(deeper.back_points[0])[1],-.8)

    def test_invalid_selections_and_geometry_are_rejected(self):
        for line_start,line_end,start,back in (((0,0),(0,0),(0,0),(1,1)),
                 ((0,0),(5,0),(0,1),(1,2)),((0,0),(5,0),(0,0),(0,2)),
                 ((0,0),(5,0),(0,0),(2,0))):
            with self.assertRaises(ValueError):
                rack_frame(line_start,line_end,start,back)
        for values in ((0,.1,.4),(129,.1,.4),(1.5,.1,.4),(10,0,.4),
                       (10,.1,0),(10,.1,.125),(10,.1,math.inf)):
            with self.subTest(values=values),self.assertRaises(ValueError):
                build_rack(*values)
        with self.assertRaises(ValueError):
            build_rack(10,.1,.4,backlash=.2)
        with self.assertRaises(ValueError):
            build_rack(10,.1,.4,pressure_angle=math.radians(40))
        with self.assertRaises(ValueError):
            build_rack_from_inputs((10,.1,.01),.4)


if __name__ == "__main__":
    unittest.main()
