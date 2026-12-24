#!/usr/bin/env python3
"""Find the nearest change in request value that exposes a capacity error.

    python3 OptiCheck_Demo.py
    python3 OptiCheck_Demo.py --grid
    python3 OptiCheck_Demo.py --json case.json
    python3 OptiCheck_Demo.py --replay case.json
    python3 OptiCheck_Demo.py --repair

Python 3.10+, standard library only. The reader accepts one LaTeX sum and
one explicit Python constraint. Neither input is executed.
"""
# SPDX-License-Identifier: MIT

import argparse
import json
import re
from collections import Counter
from itertools import combinations, permutations
from pathlib import Path
from typing import NamedTuple

REQUESTS = "ABC"
BANDWIDTH = (40, 50, 60)
EQUATION = r"\sum_{i \in D} b_i x_i \le L"
ORIGINAL = "m.addConstr(40*x[0] + 50*x[1] + 50*x[2] <= 100)"
CORRECTED = "m.addConstr(40*x[0] + 50*x[1] + 60*x[2] <= 100)"
RESCALED = "m.addConstr(6*x[2] + 4*x[0] + 5*x[1] <= 10)"


class Row(NamedTuple):
    weights: tuple[int, ...]
    limit: int

    def load(self, plan):
        return sum(self.weights[i] for i in plan)

    def feasible(self):
        indices = range(len(self.weights))
        return {p for size in range(len(indices) + 1)
                for p in combinations(indices, size) if self.load(p) <= self.limit}


def paper_row(equation, capacity, demand=BANDWIDTH):
    pattern = r"\\sum_\{([a-z])\s*\\in\s+D\}\s*b_\1\s*x_\1\s*\\leq?\s+L"
    if not re.fullmatch(pattern, equation.strip()):
        raise ValueError("Expected the indexed bandwidth sum in the example")
    if type(capacity) is not int or capacity < 0:
        raise ValueError("Expected a nonnegative integer capacity")
    if len(demand) != 3 or any(type(d) is not int or d < 0 for d in demand):
        raise ValueError("Three nonnegative integer demands required")
    return Row(tuple(demand), capacity)


def code_row(source):
    row = re.fullmatch(r"m\.addConstr\(([^<]+)<=\s*(\d+)\)", source.strip())
    if not row:
        raise ValueError("Expected one m.addConstr call with a <= bound")
    weights = [0] * len(REQUESTS)
    for term in row[1].split("+"):
        match = re.fullmatch(r"(\d+)\s*\*\s*x\[(\d+)\]", term.strip())
        if not match or int(match[2]) >= len(weights):
            raise ValueError(f"Unknown term {term!r}")
        weights[int(match[2])] += int(match[1])
    return Row(tuple(weights), int(row[2]))


def optimum(plans, values):
    scores = {p: sum(values[i] for i in p) for p in plans}
    best = max(scores.values())
    # A solver can return either plan at a tie. Keep every maximizer.
    return best, {p for p in plans if scores[p] == best}


def names(plans):
    return ["+".join(REQUESTS[i] for i in p) or "empty" for p in sorted(plans)]


def nearest(paper, code, values, indices, domain):
    """Minimize the absolute change to a single value, including zero."""
    edits = sorted((abs(t - values[i]), i, t) for i in indices for t in domain)
    found = {}
    for step, i, t in edits:
        changed = list(values)
        changed[i] = t
        p, paper_best = optimum(paper, changed)
        q, code_best = optimum(code, changed)
        illegal = code_best - paper
        if not illegal and p == q:
            continue
        case = dict(request=REQUESTS[i], value=t, distance=step,
                    paper_score=p, code_score=q, paper_plans=names(paper_best),
                    code_plans=names(code_best), invalid=names(illegal))
        if illegal:
            found.setdefault("invalid_winner", case)
        if p != q:
            found.setdefault("different_score", case)
        if len(found) == 2:
            break
    return found


def compare(equation, capacity, source, values, demand=BANDWIDTH):
    if len(values) != 3 or any(type(v) is not int for v in values):
        raise ValueError("Expected three integer values")
    left = paper_row(equation, capacity, demand)
    right = code_row(source)
    paper, code = left.feasible(), right.feasible()
    p, p_best = optimum(paper, values)
    q, q_best = optimum(code, values)
    differences = [
        dict(plan=names([x])[0], paper_load=left.load(x), paper_limit=left.limit,
             code_load=right.load(x), code_limit=right.limit,
             allowed_by="paper" if x in paper else "code")
        for x in sorted(paper ^ code)
    ]
    return dict(paper=equation, link_capacity=capacity, python=source,
                demand=list(demand), benefits=list(values), paper_optimum=p, code_optimum=q,
                paper_plans=names(p_best), code_plans=names(q_best),
                differences=differences,
                range_C=[1, 8], varying_C=nearest(paper, code, values, [2], range(1, 9)))


def grid():
    """Run the same 96 inputs on each row. Only the faulty row changes behavior."""
    rows = (("original", ORIGINAL, 1), ("corrected", CORRECTED, 1),
            ("rescaled", RESCALED, 10))
    counts = Counter()
    distances = Counter()
    for capacity in range(0, 151, 10):
        paper = paper_row(EQUATION, capacity).feasible()
        for label, src, scale in rows:
            code = code_row(src)._replace(limit=capacity // scale).feasible()
            for values in permutations((3, 4, 5)):
                if paper == code:
                    counts[label, "same"] += 1
                elif optimum(paper, values)[0] != optimum(code, values)[0]:
                    counts[label, "visible"] += 1
                else:
                    counts[label, "hidden"] += 1
                    result = nearest(paper, code, values, range(3), range(1, 9))
                    a = result.get("invalid_winner", {}).get("distance")
                    b = result.get("different_score", {}).get("distance")
                    distances[label, a, b] += 1
    return counts, distances


def print_grid():
    counts, distances = grid()
    print("\nRow          Same plans   Hidden   Different score")
    for label in ("original", "corrected", "rescaled"):
        same, hidden, visible = (counts[label, k] for k in ("same", "hidden", "visible"))
        print(f"{label:12} {same:10} {hidden:8} {visible:17}")
    print("\nHidden cases only, changing A, B or C one at a time (1 to 8)")
    for (label, a, b), n in distances.items():
        print(f"{label}: {n} cases, distance to invalid winner {a}, to score change {b}")


def show(report):
    for side in ("paper", "code"):
        plans = ", ".join(report[side + "_plans"])
        print(f"{side:5}   best value {report[side + '_optimum']} with {plans}")
    for d in report["differences"]:
        print(f"{d['plan']} allowed by {d['allowed_by']} only. "
              f"Paper {d['paper_load']}/{d['paper_limit']}, "
              f"code {d['code_load']}/{d['code_limit']}.")
    if not report["differences"]:
        print("Both rows allow the same plans on this input.")
        return
    print("\nVarying C from its original value, integer range 1 to 8")
    for key, label in (("invalid_winner", "An invalid plan can win"),
                       ("different_score", "Best scores differ")):
        case = report["varying_C"].get(key)
        if case is None:
            print(f"{label}: no example in range")
            continue
        print(f"{label} at C={case['value']} (distance {case['distance']})")
        for side in ("paper", "code"):
            plans = ", ".join(case[side + "_plans"])
            print(f"  {side:5}  {case[side + '_score']} with {plans}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--grid", action="store_true", help="print the pilot counts")
    parser.add_argument("--repair", action="store_true", help="restore the 60 Gbit/s term")
    files = parser.add_mutually_exclusive_group()
    files.add_argument("--json", type=Path, help="save a new example")
    files.add_argument("--replay", type=Path, help="check a saved example")
    args = parser.parse_args()
    if args.replay and args.repair:
        parser.error("--repair and --replay are separate runs")
    if args.replay:
        old = json.loads(args.replay.read_text(encoding="utf-8"))
        report = compare(old["paper"], old["link_capacity"], old["python"],
                         old["benefits"], old["demand"])
        if report != old:
            raise SystemExit("The saved results could not be reproduced.")
    else:
        source = CORRECTED if args.repair else ORIGINAL
        report = compare(EQUATION, 100, source, (4, 5, 3))
    show(report)
    if args.json:
        with args.json.open("x", encoding="utf-8") as file:
            json.dump(report, file, indent=2)
            file.write("\n")
    if args.grid:
        print_grid()


if __name__ == "__main__":
    main()
