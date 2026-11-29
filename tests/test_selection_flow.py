import unittest

from SketchedGears.selection_flow import next_rack_selection
from SketchedGears.constraint_graph import connected


class SelectionFlowTests(unittest.TestCase):
    def test_line_and_start_selections_advance_to_back_point(self):
        self.assertEqual(next_rack_selection({"pitchLine":0,"startPoint":0,"backPoint":0}),"pitchLine")
        self.assertEqual(next_rack_selection({"pitchLine":1,"startPoint":0,"backPoint":0},"pitchLine"),"startPoint")
        self.assertEqual(next_rack_selection({"pitchLine":1,"startPoint":1,"backPoint":0},"startPoint"),"backPoint")

    def test_partial_preselection_focuses_the_missing_back_point(self):
        self.assertEqual(next_rack_selection({"pitchLine":1,"startPoint":1,"backPoint":0}),"backPoint")

    def test_complete_preselection_does_not_force_focus_back_to_pitch_line(self):
        self.assertIsNone(next_rack_selection({"pitchLine":1,"startPoint":1,"backPoint":1}))

    def test_editing_values_or_clearing_an_input_does_not_steal_focus(self):
        counts = {"pitchLine":1,"startPoint":1,"backPoint":0}
        for changed in ("module","status","backPoint"):
            self.assertIsNone(next_rack_selection(counts,changed))
        self.assertIsNone(next_rack_selection({"pitchLine":1,"startPoint":0,"backPoint":1},"startPoint"))


class ConstraintGraphTests(unittest.TestCase):
    def test_point_to_point_coincidence_reaches_pitch_line_transitively(self):
        graph = {"start":["other"],"other":["start","endpoint"],"endpoint":["pitch"],"pitch":[]}
        self.assertTrue(connected("start","pitch",graph.__getitem__))

    def test_unrelated_point_is_not_treated_as_constrained_just_because_it_overlaps(self):
        graph = {"start":["other"],"other":["start"],"pitch":[]}
        self.assertFalse(connected("start","pitch",graph.__getitem__))

    def test_parallel_constraint_cycles_terminate(self):
        graph = {"a":["b"],"b":["c","a"],"c":["b"]}
        self.assertTrue(connected("a","c",graph.__getitem__))
        self.assertFalse(connected("a","other",graph.__getitem__))


if __name__ == "__main__":
    unittest.main()
