"""Analytic and whole-contour checks, runnable without a Fusion installation."""

import math
import unittest

from SketchedGears.geometry import (
    build_tooth, build_tooth_from_inputs, build_legacy_tooth_from_inputs,
    MIN_TEETH, MAX_TEETH, FLANK_SEGMENTS, FILLET_SEGMENTS, INPUT_KEYS,
)


def rotate(p, angle):
    x, y = p
    c, s = math.cos(angle), math.sin(angle)
    return (x*c-y*s, x*s+y*c)


def intersects(a, b, c, d):
    def cross(p, q, r):
        return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    return cross(a, b, c)*cross(a, b, d) < -1e-18 and cross(c, d, a)*cross(c, d, b) < -1e-18


class GeometryTests(unittest.TestCase):
    def test_module_and_tooth_count_define_pitch_diameter(self):
        for z in (8,10,15,24,128):
            gear = build_tooth(z,.1,.004)
            self.assertAlmostEqual(gear.values[gear.name("pitch")],.1*z)
            self.assertAlmostEqual(gear.values[gear.name("rp")],.1*z/2)
            self.assertEqual(gear.parameters[1].name,gear.name("module"))
            self.assertEqual(gear.parameters[1].unit,"mm")
            self.assertNotIn(gear.name("pitch"),[p.name for p in gear.parameters[:len(INPUT_KEYS)]])

    def test_gears_with_shared_module_have_equal_pitch_tooth_thickness(self):
        module = .2
        backlash = .01
        thicknesses = []
        for z in (10,15,30):
            gear = build_tooth(z,module,.004,backlash=backlash)
            pitch = gear.values[gear.name("pitch")]
            half_angle_at_pitch = math.pi/(2*z)-backlash/pitch
            thicknesses.append(pitch*half_angle_at_pitch)
        for thickness in thicknesses:
            self.assertAlmostEqual(thickness,math.pi*module/2-backlash)

    def test_standard_dimensions_and_pitch_tooth_thickness(self):
        g = build_tooth(24, 4/24, .015)
        value = lambda key: g.values[g.name(key)]
        self.assertAlmostEqual(value("module"), 4/24)
        self.assertAlmostEqual(value("ra"), 2+4/24)
        self.assertAlmostEqual(value("rf"), 2-1.25*4/24)
        self.assertAlmostEqual(value("rb"), 2*math.cos(math.radians(20)))
        # At the pitch radius, inv(alpha_r) cancels inv(alpha). Therefore
        # arc tooth thickness = r * (2 * half angle) = pi * module / 2.
        alpha = math.acos(value("rb")/value("rp"))
        inv = math.tan(alpha)-alpha
        half = math.pi/(2*24)+value("inv_alpha")-inv
        self.assertAlmostEqual(2*value("rp")*half, math.pi*value("module")/2)

    def test_flank_samples_follow_analytic_involute(self):
        for z in (8, 10, 18, 24, 40, 42, 64, 128):
            g = build_tooth(z, 4/z, .4/z)
            rb = g.values[g.name("rb")]
            for i in range(1, FLANK_SEGMENTS+1):
                x, y = g.xy((g.name(f"flank{i}_x"), g.name(f"flank{i}_y")))
                r = math.hypot(x, y)
                alpha = math.acos(rb/r)
                expected = math.pi/4 - (math.pi/(2*z) + math.tan(math.radians(20))
                    - math.radians(20) - (math.tan(alpha)-alpha))
                self.assertAlmostEqual(math.atan2(y, x), expected, places=12)

    def test_root_rounding_has_requested_radius_and_tangency(self):
        g = build_tooth(24, 4/24, .015)
        center = g.xy((g.name("root_cx"), g.name("root_cy")))
        points = [g.xy(p) for p in g.fillet_points]
        self.assertEqual(len(points), FILLET_SEGMENTS+1)
        for p in points:
            self.assertAlmostEqual(math.dist(p, center), .015, places=12)
        for point, direction in ((points[0], ("root_ux", "root_uy")),
                                 (points[-1], ("root_vx", "root_vy"))):
            dot = sum((p-c)*g.values[g.name(axis)] for p, c, axis in zip(point, center, direction))
            self.assertAlmostEqual(dot, 0, places=12)

    def test_every_supported_tooth_count_closes_and_stays_in_its_sector(self):
        for z in range(MIN_TEETH, MAX_TEETH+1):
            g = build_tooth(z, 4/z, .4/z)
            pts = [g.xy(p) for p in g.points]
            self.assertLess(math.dist(rotate(pts[0], 2*math.pi/z), pts[-1]), 1e-12)
            for p in pts:
                self.assertGreater(min(p), 0)  # Unsigned Fusion coordinate dimensions.
                self.assertLessEqual(abs(math.atan2(p[1], p[0])-math.pi/4), math.pi/z+1e-12)
            for a, b in zip(pts, pts[1:]):
                self.assertGreater(math.dist(a, b), 1e-9)
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                for c, d in zip(pts[i+2:], pts[i+3:]):
                    self.assertFalse(intersects(a, b, c, d), f"Self intersection at z={z}")

    def test_full_pattern_has_one_continuous_outline(self):
        for z in (8, 10, 24):
            with self.subTest(teeth=z):
                self.assert_full_pattern(z)

    def assert_full_pattern(self, z, pressure_angle=math.radians(20), backlash=0):
        g = build_tooth(z, 4/z, .015, pressure_angle=pressure_angle, backlash=backlash)
        pts = [g.xy(p) for p in g.points]
        outline = [rotate(p, i*2*math.pi/z) for i in range(z) for p in pts[:-1]]
        edges = list(zip(outline, outline[1:]+outline[:1]))
        for i, (a, b) in enumerate(edges):
            for j in range(i+2, len(edges)):
                if i == 0 and j == len(edges)-1:
                    continue
                self.assertFalse(intersects(a, b, *edges[j]))
        area = sum(a[0]*b[1]-b[0]*a[1] for a, b in edges)/2
        rf, ra = (g.values[g.name(k)] for k in ("rf", "ra"))
        self.assertGreater(area, math.pi*rf*rf*.98)
        self.assertLess(area, math.pi*ra*ra)

    def test_full_patterns_with_pressure_angle_and_backlash(self):
        for z in (8,10,24):
            for degrees in (14.5,25,30):
                with self.subTest(teeth=z,degrees=degrees):
                    self.assert_full_pattern(z,math.radians(degrees),backlash=.04*4/z)

    def test_pressure_angle_controls_base_circle_and_involute(self):
        for degrees in (14.5,20,25,30):
            angle = math.radians(degrees)
            g = build_tooth(24,4/24,.015,pressure_angle=angle)
            rb = 2*math.cos(angle)
            self.assertAlmostEqual(g.values[g.name("rb")],rb)
            self.assertAlmostEqual(g.values[g.name("pressure_angle")],angle)
            for i in range(1,FLANK_SEGMENTS+1):
                x,y = g.xy((g.name(f"flank{i}_x"),g.name(f"flank{i}_y")))
                local_angle = math.acos(rb/math.hypot(x,y))
                half = math.pi/(2*24) + math.tan(angle)-angle - (math.tan(local_angle)-local_angle)
                self.assertAlmostEqual(math.atan2(y,x),math.pi/4-half,places=12)

    def test_backlash_thins_both_flanks_without_changing_radii(self):
        b = .02
        for degrees in (14.5,20,25,30):
            angle = math.radians(degrees)
            original = build_tooth(24,4/24,.015,pressure_angle=angle)
            thinned = build_tooth(24,4/24,.015,pressure_angle=angle,backlash=b)
            for key in ("rp","rb","rf","ra"):
                self.assertEqual(original.values[original.name(key)],thinned.values[thinned.name(key)])
            for i in range(1,FLANK_SEGMENTS+1):
                pair = (original.name(f"flank{i}_x"),original.name(f"flank{i}_y"))
                x0,y0 = original.xy(pair)
                x1,y1 = thinned.xy(pair)
                # Each flank shifts by b/d radians; total pitch-circle arc
                # thickness decreases by 2*(d/2)*(b/d) = b.
                self.assertAlmostEqual(math.atan2(y1,x1)-math.atan2(y0,x0),b/4,places=12)
            delta_half = original.values[original.name("tip_a")]-thinned.values[thinned.name("tip_a")]
            self.assertAlmostEqual(2*2*delta_half,b)
            self.assertEqual(original.points,thinned.points)
            self.assertEqual(original.wedge,thinned.wedge)
            self.assertEqual(original.parameters[len(INPUT_KEYS):],thinned.parameters[len(INPUT_KEYS):])

    def test_extra_inputs_do_not_change_master_topology(self):
        original = build_tooth(10,4/10,.015)
        changed = build_tooth(10,4/10,.015,pressure_angle=math.radians(25),backlash=.01)
        self.assertEqual(original.points,changed.points)
        self.assertEqual(original.wedge,changed.wedge)
        self.assertEqual(len(original.fillet_points),len(changed.fillet_points))
        self.assertEqual(original.parameters[len(INPUT_KEYS):],changed.parameters[len(INPUT_KEYS):])

    def test_invalid_angles_and_excessive_backlash_are_rejected(self):
        for angle in (0,-.1,math.pi/4,math.pi/2,math.inf,math.nan):
            with self.subTest(angle=angle), self.assertRaises(ValueError):
                build_tooth(24,4/24,.015,pressure_angle=angle)
        for backlash in (-.01,math.inf,math.nan,1):
            with self.subTest(backlash=backlash), self.assertRaises(ValueError):
                build_tooth(24,4/24,.015,backlash=backlash)
        with self.assertRaisesRegex(ValueError,"tooth thickness at the tip"):
            build_tooth(8,4/8,.015,pressure_angle=math.radians(30),backlash=.1)

    def test_three_input_legacy_calls_keep_the_same_default_geometry(self):
        legacy = build_legacy_tooth_from_inputs((10,4,.015),"Legacy")
        current = build_tooth_from_inputs((10,.4,.015,math.radians(20),0),"Legacy")
        self.assertEqual(legacy.points,current.points)
        for a,b in zip(legacy.points,current.points):
            for v1,v2 in zip(legacy.xy(a),current.xy(b)):
                self.assertAlmostEqual(v1,v2,places=12)
        self.assertEqual(legacy.values[legacy.name("pitch")],4)
        self.assertEqual(current.values[current.name("module")],.4)
        with self.assertRaises(ValueError):
            build_tooth_from_inputs((10,4,.015,.2))

    def test_uniform_scaling_and_fixed_topology(self):
        a = build_tooth(24, 4/24, .015)
        b = build_tooth(24, 40/24, .15)
        self.assertEqual([p.expression for p in a.parameters[len(INPUT_KEYS):]],
                         [p.expression for p in b.parameters[len(INPUT_KEYS):]])
        for pa, pb in zip(a.points, b.points):
            for va, vb in zip(a.xy(pa), b.xy(pb)):
                self.assertAlmostEqual(10*va, vb)
        # z can change without adding/deleting any master-tooth entities or
        # changing its expression graph (only the input and pattern quantity).
        for z in (8, 10, 64):
            c = build_tooth(z, 4/24, .006)
            self.assertEqual(a.points, c.points)
            self.assertEqual(a.parameters[len(INPUT_KEYS):], c.parameters[len(INPUT_KEYS):])

    def test_invalid_inputs_and_unfittable_fillet_are_rejected(self):
        for inputs in ((7,.1,.01), (129,.1,.01), (24.5,.1,.01), (24,0,.01), (24,-.1,.01),
                       (24,.1,0), (24,.1,-1), (24,.1,1), (24,math.inf,.01),
                       (math.nan,4,.01)):
            with self.subTest(inputs=inputs), self.assertRaises(ValueError):
                build_tooth(*inputs)
        with self.assertRaises(ValueError):
            build_tooth(24,4,.01,prefix="not a valid name")


if __name__ == "__main__":
    unittest.main()
