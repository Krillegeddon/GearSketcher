import math
import unittest

from SketchedGears.belt_geometry import build_belt,build_belt_from_inputs,BELT_INPUT_KEYS
from SketchedGears.geometry import InlineExpressions
from test_inline_expressions import evaluate
from test_geometry import intersects


class BeltGeometryTests(unittest.TestCase):
    def test_pitch_length_and_radial_material_thickness(self):
        for z,m,thickness in ((8,.1,.2),(24,.2,.1),(64,.1,.2),(128,.05,.3)):
            b = build_belt(z,m,.004,back_thickness=thickness)
            v = lambda key:b.values[b.name(key)]
            self.assertAlmostEqual(2*math.pi*v('rp'),z*math.pi*m)
            self.assertAlmostEqual(v('outer_radius')-v('root_radius'),thickness)
            self.assertEqual([p.name for p in b.parameters[:6]],[b.name(k) for k in BELT_INPUT_KEYS])
            radii = [math.hypot(*b.xy(p)) for p in b.points]
            self.assertAlmostEqual(min(radii),v('rp')-m)
            self.assertAlmostEqual(max(radii),v('rp')+1.25*m)
            self.assertGreater(v('outer_radius'),max(radii))

    def test_wrap_preserves_pitch_line_tooth_thickness(self):
        b = build_belt(64,.1,.015,backlash=.005)
        s = b.values[b.name('tooth_thickness')]
        self.assertAlmostEqual(s,math.pi*.1/2-.005)
        rp = b.values[b.name('rp')]
        # At flat y=0 the wrap maps arc length x to x/rp exactly.
        self.assertAlmostEqual((s/rp)*rp,s)
        for flat,wrapped in zip(b.flat_points,b.points):
            x,y = b.xy(flat)
            u,v = b.xy(wrapped)
            self.assertAlmostEqual(math.hypot(u,v),rp-y)
            self.assertAlmostEqual(math.atan2(v,u),math.pi/4+x/rp)

    def test_pattern_seams_close_and_contour_does_not_cross_itself(self):
        for z in (8,10,24,64,128):
            b = build_belt(z,.1,.015)
            seed = [b.xy(p) for p in b.points]
            def rotate(p,a):
                x,y = p
                return (x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a))
            self.assertLess(math.dist(seed[-1],rotate(seed[0],2*math.pi/z)),1e-12)
            # Check three adjacent sectors including both pattern junctions.
            contour = [rotate(p,i*2*math.pi/z) for i in range(3) for p in seed[:-1]]
            segments = list(zip(contour,contour[1:]))
            for i,(a,bp) in enumerate(segments):
                for c,d in segments[i+2:]:
                    self.assertFalse(intersects(a,bp,c,d))

    def test_saved_dimension_expressions_recompute_for_all_six_inputs(self):
        initial = build_belt(64,.1,.015,prefix='DriveBelt')
        compiler = InlineExpressions(initial.parameters,[initial.name(k) for k in BELT_INPUT_KEYS])
        formulas = []
        for pair in initial.helper_points+initial.points:
            for name in pair:
                expression = compiler.expression(name)
                self.assertLess(len(expression),5000)
                sign = 1 if initial.values[name] > 0 else -1
                model = 'd'+str(len(formulas))
                formulas.append((name,expression,sign,model))
                compiler.bind(name,f'({sign}*{model})')
        circle_formulas = [compiler.expression(initial.name(k)) for k in ('rp','outer_radius')]
        for values in ((8,.1,.004,math.radians(14.5),0,.1),
                       (24,.2,.025,math.radians(25),.01,.3),
                       (128,.15,.01,math.radians(20),.005,.2)):
            expected = build_belt_from_inputs(values,initial.prefix)
            bindings = {initial.name(k):v for k,v in zip(BELT_INPUT_KEYS,values)}
            for name,expression,sign,model in formulas:
                actual = evaluate(expression,bindings)
                self.assertAlmostEqual(actual,expected.values[name],places=10)
                self.assertGreater(actual*sign,0)
                bindings[model] = abs(actual)
            for key,expression in zip(('rp','outer_radius'),circle_formulas):
                self.assertAlmostEqual(evaluate(expression,bindings),expected.values[expected.name(key)])

    def test_invalid_inputs_are_rejected(self):
        for values in ((7,.1,.015,.35,0,.2),(8.5,.1,.015,.35,0,.2),
                       (64,0,.015,.35,0,.2),(64,.1,0,.35,0,.2),
                       (64,.1,.015,0,0,.2),(64,.1,.015,.8,0,.2),
                       (64,.1,.015,.35,-.1,.2),(64,.1,.015,.35,0,0),
                       (64,.1,.015,.35,1,.2),(64,.1,1,.35,0,.2),
                       (64,float('nan'),.015,.35,0,.2)):
            with self.subTest(values=values),self.assertRaises(ValueError):
                build_belt_from_inputs(values)
