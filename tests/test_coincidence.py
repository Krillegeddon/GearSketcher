"""Regression for the exact native solver error reported by the user."""

import unittest

from SketchedGears.constraint_graph import apply_coincidence


REPORTED_ERROR = "3 : failed to create offset: Constraint has already been applied to the selected sketch object."


class CoincidenceTests(unittest.TestCase):
    def test_reported_error_does_not_abort_an_already_bound_on_line_point(self):
        def add():
            raise RuntimeError(REPORTED_ERROR)
        self.assertIsNone(apply_coincidence(add,lambda:True))

    def test_already_applied_error_is_not_accepted_if_point_is_off_line(self):
        def add():
            raise RuntimeError(REPORTED_ERROR)
        with self.assertRaisesRegex(RuntimeError,"already been applied"):
            apply_coincidence(add,lambda:False)

    def test_generic_offset_failure_is_not_swallowed(self):
        def add():
            raise RuntimeError("3 : failed to create offset: solver failed")
        with self.assertRaisesRegex(RuntimeError,"solver failed"):
            apply_coincidence(add,lambda:True)

    def test_unrelated_constraint_error_is_not_swallowed(self):
        def add():
            raise RuntimeError("The sketch is over-constrained")
        with self.assertRaisesRegex(RuntimeError,"over-constrained"):
            apply_coincidence(add,lambda:True)

    def test_successful_creation_returns_the_native_constraint(self):
        constraint = object()
        def must_not_check():
            self.fail("A successful constraint addition needs no redundancy fallback")
        self.assertIs(apply_coincidence(lambda:constraint,must_not_check),constraint)


if __name__ == "__main__":
    unittest.main()
