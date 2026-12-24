"""Run with python3 -m unittest -v test_opticheck."""
# SPDX-License-Identifier: MIT

import unittest
from collections import Counter
from itertools import permutations

import OptiCheck_Demo as oc


# All eight subsets, written out independently of the two readers.
LOADS = {
    (): 0, (0,): 40, (1,): 50, (2,): 60,
    (0, 1): 90, (0, 2): 100, (1, 2): 110, (0, 1, 2): 150,
}


class LinkExample(unittest.TestCase):
    def test_tie_precedes_wrong_score(self):
        r = oc.compare(oc.EQUATION, 100, oc.ORIGINAL, (4, 5, 3))
        self.assertEqual(r["paper_plans"], ["A+B"])
        self.assertEqual(r["code_plans"], ["A+B"])
        self.assertEqual(r["differences"][0]["plan"], "B+C")
        tie = r["varying_C"]["invalid_winner"]
        self.assertEqual((tie["value"], tie["code_plans"]), (4, ["A+B", "B+C"]))
        gap = r["varying_C"]["different_score"]
        self.assertEqual((gap["value"], gap["paper_score"], gap["code_score"]), (5, 9, 10))
        self.assertEqual(gap["paper_plans"], ["A+B", "A+C"])
        self.assertEqual(gap["code_plans"], ["B+C"])

    def test_range_can_end_at_tie(self):
        paper = oc.Row(oc.BANDWIDTH, 100).feasible()
        code = oc.code_row(oc.ORIGINAL).feasible()
        found = oc.nearest(paper, code, (4, 5, 3), [2], range(1, 5))
        self.assertIn("invalid_winner", found)
        self.assertNotIn("different_score", found)

    def test_input_outside_grammar(self):
        with self.assertRaises(ValueError):
            oc.paper_row(oc.EQUATION.replace("x_i", "x_j"), 100)
        for src in ("m.addConstr(f(x) <= 100)", "m.addConstr(2*x[3] <= 100)",
                    "m.addConstr(4*x[0] >= 100)"):
            with self.subTest(source=src), self.assertRaises(ValueError):
                oc.code_row(src)

    def test_every_capacity_and_value_order(self):
        counts, thresholds = oc.grid()
        observations = Counter()
        for limit in range(0, 151, 10):
            paper = {p for p, d in LOADS.items() if d <= limit}
            code = {p for p, d in LOADS.items() if d - 10 * (2 in p) <= limit}
            for src, factor, expected in [(oc.ORIGINAL, 1, code), (oc.CORRECTED, 1, paper),
                                          (oc.RESCALED, 10, paper)]:
                row = oc.code_row(src)._replace(limit=limit // factor)
                self.assertEqual(row.feasible(), expected)
            if code == paper:
                continue

            # At these capacities the code admits exactly one extra plan.
            # Its deficit to the best legal plan is the distance to a tie.
            self.assertEqual(len(code - paper), 1)
            for a, b, c in permutations((3, 4, 5)):
                gap = {50: max(a, b) - c, 90: b - c,
                       100: a - min(b, c), 140: -min(a, b, c)}[limit]
                if gap < 0:
                    continue
                found = oc.nearest(paper, code, (a, b, c), range(3), range(1, 9))
                self.assertEqual(found["invalid_winner"]["distance"], gap)
                self.assertEqual(found["different_score"]["distance"], gap + 1)
                observations["original", gap, gap + 1] += 1
        self.assertEqual(observations, thresholds)
        self.assertEqual(thresholds, {("original", 1, 2): 6, ("original", 2, 3): 5})
        self.assertEqual(counts, {("original", "same"): 72, ("original", "hidden"): 11,
                                  ("original", "visible"): 13, ("corrected", "same"): 96,
                                  ("rescaled", "same"): 96})


if __name__ == "__main__":
    unittest.main()
