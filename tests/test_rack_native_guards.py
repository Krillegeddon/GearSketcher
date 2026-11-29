"""Exercise backend guards with null-returning API objects, without a solver.

These tests run the actual backend function. They verify Python/API boundary
handling, not whether Fusion accepts the resulting sketch constraints.
"""

import importlib.util
from pathlib import Path
from types import ModuleType,SimpleNamespace
import unittest
from unittest.mock import patch

from GearSketcher.constraint_graph import connected,optional_items


class Point:
    def __init__(self,x,y):
        self.geometry = SimpleNamespace(x=x,y=y,z=0)
        self.connectedEntities = None
        self.geometricConstraints = None
        self.isFixed = False


def load_backend():
    adsk,core,fusion = (ModuleType(name) for name in ("adsk","adsk.core","adsk.fusion"))
    adsk.core,adsk.fusion = core,fusion
    fusion.SketchPoint = SimpleNamespace(cast=lambda value:value if isinstance(value,Point) else None)
    fusion.CoincidentConstraint = SimpleNamespace(cast=lambda value:None)
    fusion.MidPointConstraint = SimpleNamespace(cast=lambda value:None)
    fusion.PerpendicularConstraint = SimpleNamespace(cast=lambda value:None)
    shared = ModuleType("GearSketcher.fusion_backend")
    shared.ATTRIBUTE_GROUP = "GearSketcher"
    shared.create_input_parameters = lambda *args:None
    spec = importlib.util.spec_from_file_location("GearSketcher._native_guard_test",
        Path(__file__).resolve().parents[1]/"GearSketcher"/"rack_backend.py")
    backend = importlib.util.module_from_spec(spec)
    with patch.dict("sys.modules",{"adsk":adsk,"adsk.core":core,"adsk.fusion":fusion,
                                  "GearSketcher.fusion_backend":shared}):
        spec.loader.exec_module(backend)
    return backend


class NativeGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.backend = load_backend()

    def setUp(self):
        self.line = SimpleNamespace(startSketchPoint=Point(0,0),endSketchPoint=Point(10,0),isFixed=False)
        self.point = Point(2,0)

    def test_null_connected_entities_and_constraints_can_create_coincidence(self):
        calls = []
        constraints = SimpleNamespace(addCoincident=lambda point,line:calls.append((point,line)))
        self.backend._constrain_start(constraints,self.point,self.line)
        self.assertEqual(calls,[(self.point,self.line)])

    def test_reported_already_applied_error_is_handled_after_null_collection_checks(self):
        def add(point,line):
            raise RuntimeError("3 : failed to create offset: Constraint has already been applied to the selected sketch object.")
        self.backend._constrain_start(SimpleNamespace(addCoincident=add),self.point,self.line)

    def test_null_connected_entities_do_not_hide_an_unrelated_solver_error(self):
        def add(point,line):
            raise RuntimeError("Other solver failure")
        with self.assertRaisesRegex(RuntimeError,"Other solver failure"):
            self.backend._constrain_start(SimpleNamespace(addCoincident=add),self.point,self.line)

    def test_null_line_constraints_can_create_perpendicular_relation(self):
        calls = []
        line = SimpleNamespace(geometricConstraints=None)
        reference = object()
        constraints = SimpleNamespace(addPerpendicular=lambda a,b:calls.append((a,b)))
        self.backend._perpendicular(constraints,line,reference)
        self.assertEqual(calls,[(line,reference)])

    def test_null_neighbor_array_is_a_leaf_in_the_constraint_graph(self):
        self.assertFalse(connected("start","line",lambda node:None))
        self.assertEqual(tuple(optional_items(None)),())


if __name__ == "__main__":
    unittest.main()
