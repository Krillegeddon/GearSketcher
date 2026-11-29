import math
import unittest

from SketchedGears.internal_geometry import (build_internal_gear,build_internal_gear_from_inputs,
                                            INTERNAL_INPUT_KEYS)
from SketchedGears.geometry import build_tooth,InlineExpressions
from test_inline_expressions import evaluate
from test_geometry import intersects


class InternalGearTests(unittest.TestCase):
    def test_radii_and_material_thickness(self):
        for z,m,wall in ((34,.1,.2),(64,.2,.3),(128,.05,.1)):
            gear = build_internal_gear(z,m,.004,back_thickness=wall)
            val = lambda key:gear.values[gear.name(key)]
            self.assertAlmostEqual(val('pitch'),z*m)
            self.assertAlmostEqual(val('rb'),z*m/2*math.cos(math.radians(20)))
            self.assertAlmostEqual(val('tip_radius'),z*m/2-m)
            self.assertAlmostEqual(val('root_radius'),z*m/2+1.25*m)
            self.assertAlmostEqual(val('outer_radius')-val('root_radius'),wall)
            radii = [math.hypot(*gear.xy(p)) for p in gear.points]
            self.assertAlmostEqual(min(radii),val('tip_radius'))
            self.assertAlmostEqual(max(radii),val('root_radius'))
            self.assertEqual(len(gear.points)-1,42)
            self.assertEqual([p.name for p in gear.parameters[:6]],[gear.name(k) for k in INTERNAL_INPUT_KEYS])

    def test_involute_thickens_outwards_and_backlash_thins_teeth(self):
        for backlash in (0,.005):
            g = build_internal_gear(64,.1,.004,backlash=backlash)
            c = InlineExpressions(g.parameters,[g.name(k) for k in INTERNAL_INPUT_KEYS])
            c.bind(g.name('flank1_r'),'radius')
            expr = c.expression(g.name('flank1_a'))
            env = {g.name(k):g.values[g.name(k)] for k in INTERNAL_INPUT_KEYS}
            rp = g.values[g.name('rp')]
            env['radius'] = rp
            pitch_half = evaluate(expr,env)
            self.assertAlmostEqual(2*rp*pitch_half,math.pi*.1/2-backlash)
            env['radius'] = g.values[g.name('tip_radius')]
            self.assertLess(evaluate(expr,env),pitch_half)
            env['radius'] = g.values[g.name('root_radius')]
            self.assertGreater(evaluate(expr,env),pitch_half)

    def test_external_and_internal_involutes_share_rolling_contact(self):
        # Independent contact construction on the common line of action.
        # Contact phases must produce the same base-circle rolling distance.
        for degrees in (20,25):
            alpha = math.radians(degrees)
            spur = build_tooth(24,.1,.004,pressure_angle=alpha)
            ring = build_internal_gear(64,.1,.004,pressure_angle=alpha)
            r,R = 1.2,3.2
            compilers = []
            for g in (spur,ring):
                keys = INTERNAL_INPUT_KEYS if g is ring else INTERNAL_INPUT_KEYS[:5]
                c = InlineExpressions(g.parameters,[g.name(k) for k in keys])
                c.bind(g.name('flank1_r'),'contact_radius')
                inputs = {g.name(k):g.values[g.name(k)] for k in keys}
                compilers.append((c.expression(g.name('flank1_a')),inputs))
            for distance in (-.1,-.05,0,.05,.1):
                x,y = distance*math.sin(alpha),distance*math.cos(alpha)
                deltas = []
                for index,(radius,z) in enumerate(((r,24),(R,64))):
                    expression,inputs = compilers[index]
                    theta = math.atan2(y,radius+x)
                    half = evaluate(expression,inputs|{'contact_radius':math.hypot(radius+x,y)})
                    pitch_half = math.pi/(2*z)
                    delta = theta-half+pitch_half if index == 0 else theta+half-pitch_half
                    deltas.append(delta)
                self.assertAlmostEqual(r*deltas[0],R*deltas[1],places=12)

    def test_sectors_join_without_crossings(self):
        for z,angle in ((34,20),(64,14.5),(64,20),(100,25),(128,20)):
            gear = build_internal_gear(z,.1,.004,pressure_angle=math.radians(angle))
            seed = [gear.xy(p) for p in gear.points]
            def rotate(p,a):
                x,y = p
                return x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)
            self.assertLess(math.dist(seed[-1],rotate(seed[0],2*math.pi/z)),1e-12)
            outline = [rotate(p,i*2*math.pi/z) for i in range(3) for p in seed[:-1]]
            segments = list(zip(outline,outline[1:]))
            for i,(a,b) in enumerate(segments):
                for c,d in segments[i+2:]:
                    self.assertFalse(intersects(a,b,c,d))

    def test_saved_native_expressions_update_without_regeneration(self):
        initial = build_internal_gear(64,.1,.015,prefix='RingGear')
        compiler = InlineExpressions(initial.parameters,[initial.name(k) for k in INTERNAL_INPUT_KEYS])
        order = {p.name:i for i,p in enumerate(initial.parameters)}
        formulas = []
        for pair in sorted(set(initial.helper_points+initial.points),key=lambda p:order[p[0]]):
            for name in pair:
                expr = compiler.expression(name)
                self.assertLess(len(expr),5000)
                self.assertGreater(initial.values[name],0)
                model = 'd'+str(len(formulas))
                formulas.append((name,expr,model))
                compiler.bind(name,model)
        circles = [compiler.expression(initial.name(k)) for k in ('rp','outer_radius')]
        for values in ((34,.1,.004,math.radians(20),0,.1),
                       (64,.2,.01,math.radians(14.5),.005,.3),
                       (128,.15,.015,math.radians(25),.01,.2)):
            expected = build_internal_gear_from_inputs(values,initial.prefix)
            env = {initial.name(k):v for k,v in zip(INTERNAL_INPUT_KEYS,values)}
            for name,expr,model in formulas:
                value = evaluate(expr,env)
                self.assertAlmostEqual(value,expected.values[name],places=11)
                env[model] = value
            for key,expr in zip(('rp','outer_radius'),circles):
                self.assertAlmostEqual(evaluate(expr,env),expected.values[expected.name(key)])

    def test_invalid_values_and_below_base_tips_are_rejected(self):
        valid = [64,.1,.004,math.radians(20),0,.2]
        for index,bad in ((0,8),(0,33),(0,64.5),(0,129),(1,0),(2,0),(2,1),
                          (3,0),(3,math.pi/4),(3,math.radians(40)),(4,-.1),(4,1),(5,0),(1,float('nan'))):
            values = valid.copy();values[index] = bad
            with self.subTest(index=index,bad=bad),self.assertRaises(ValueError):
                build_internal_gear_from_inputs(values)
        with self.assertRaisesRegex(ValueError,'at least 63 teeth'):
            build_internal_gear(60,.1,.004,pressure_angle=math.radians(14.5))
