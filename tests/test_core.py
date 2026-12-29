"""Plain tests for the parts everything else rests on. These don't use claim-check to judge claim-check."""
import unittest
from collections import deque
from dataclasses import dataclass, field

from claim_check.core import (COULD_NOT_RUN, FAILED, PASSED, Context, Result, combine, equal, judge)


@dataclass
class Price:
    amount: object
    note: str = field(default="", compare=False)


nan = float("nan")


class Equal(unittest.TestCase):
    def test_same(self):
        for value in (None, True, 0, 1.5, "a", b"a", [1, [2]], (1, 2), {"a": [1, {"b": nan}]}, nan, {1: "x", "1": "y"}, {1, "a", (1, 2)}, frozenset({nan}),
                      deque([1]), Price(1), set()):
            self.assertTrue(equal(value, value), value)
        self.assertTrue(equal({"a": 1, "b": 2}, {"b": 2, "a": 1}))
        self.assertTrue(equal({(1, 2), "a"}, {"a", (1, 2)}))
        self.assertTrue(equal(Price(1, "x"), Price(1, "y")))

    def test_different(self):
        for a, b in [(1, True), (1, 1.0), (0, False), ("1", 1), ([1], (1,)), ([1], [1, 1]), ([1, 2], [2, 1]), ({"a": 1}, {}),
                     ({"a": 1}, {"b": 1}), ({"a": 1}, {"a": True}), ({1: "x"}, {True: "x"}), (0.0, -0.0), (nan, 1.0),
                     (1.0, nan), (None, 0), ([[1]], [[1.0]]), ({"a": 1}, {"a": 1, "b": 2}), ("a", "b"), (1.0, 2.0),
                     ({1}, {True}), (frozenset({1}), frozenset({1.0})), ({1}, {1, 2}), ({(1,)}, {(True,)}), ({(1,): 0}, {(True,): 0}),
                     (deque([1]), deque([True])), (Price(1), Price(True)), (Price([1]), Price([1.0])), (Price(1), Price(2))]:
            self.assertFalse(equal(a, b), (a, b))
            self.assertFalse(equal(b, a), (b, a))


class Judge(unittest.TestCase):
    def verdict(self, check):
        return judge(check, {})

    def test_pass_needs_a_case(self):
        self.assertEqual(self.verdict(lambda ctx: ctx.case()), Result(PASSED, "", 1))
        nothing = self.verdict(lambda ctx: None)
        self.assertEqual((nothing.verdict, nothing.cases), (COULD_NOT_RUN, 0))
        self.assertEqual(Result(PASSED).cases, 0)

    def test_fail_and_no_answer(self):
        def fails(ctx):
            ctx.case()
            ctx.case()
            ctx.fail("because")

        def stops(ctx):
            ctx.case()
            ctx.cannot_run("no way")

        def breaks(ctx):
            ctx.case()
            raise KeyError("x")

        self.assertEqual(self.verdict(fails), Result(FAILED, "because", 2))
        self.assertEqual(self.verdict(stops), Result(COULD_NOT_RUN, "no way", 1))
        self.assertEqual(self.verdict(breaks).verdict, COULD_NOT_RUN)
        self.assertIn("KeyError", self.verdict(breaks).detail)
        self.assertEqual(self.verdict(breaks).cases, 1)

    def test_arguments_are_passed(self):
        self.assertEqual(judge(lambda ctx, n: [ctx.case() for _ in range(n)], {"n": 3}).cases, 3)
        self.assertEqual(Context().cases, 0)

    def test_combine(self):
        p, f, c = (Result(v) for v in (PASSED, FAILED, COULD_NOT_RUN))
        for results, wanted in [([p], PASSED), ([p, p], PASSED), ([p, f], FAILED), ([c, f], FAILED), ([p, c], COULD_NOT_RUN),
                                ([], COULD_NOT_RUN)]:
            self.assertEqual(combine(results), wanted)

    def test_unknown_verdict(self):
        self.assertRaises(ValueError, Result, "fine")


if __name__ == "__main__":
    unittest.main()
