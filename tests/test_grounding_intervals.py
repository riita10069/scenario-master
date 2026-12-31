"""Interval arithmetic: soundness against point evaluation, and always/never/maybe detection."""
import random

import pytest

from src.common.paths import logical_path
from src.grounding.intervals import ALWAYS, MAYBE, NEVER, Interval, evaluate, judge, logical_box
from src.parser.profile import derive, holds, independent, load_logical, parse_arith

OPS = ("+", "-", "*", "/", "min", "max", "neg")
POINT = {"+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b, "/": lambda a, b: a / b,
         "min": min, "max": max}


def _random_expr(rng: random.Random, names: list[str], depth: int) -> dict:
    if depth == 0 or rng.random() < 0.25:
        return {"ref": rng.choice(names)} if rng.random() < 0.7 else {"num": rng.uniform(-5, 5)}
    op = rng.choice(OPS)
    if op == "neg":
        return {"op": op, "args": [_random_expr(rng, names, depth - 1)]}
    return {"op": op, "args": [_random_expr(rng, names, depth - 1), _random_expr(rng, names, depth - 1)]}


def _point(expr: dict, values: dict[str, float]) -> float:
    if "num" in expr:
        return expr["num"]
    if "ref" in expr:
        return values[expr["ref"]]
    if expr["op"] == "neg":
        return -_point(expr["args"][0], values)
    return POINT[expr["op"]](*(_point(a, values) for a in expr["args"]))


def test_interval_contains_point_evaluations_of_random_expressions():
    rng = random.Random(20261231)
    names = ["a", "b", "c"]
    for _ in range(300):
        expr = _random_expr(rng, names, 4)
        box = {}
        for n in names:
            lo = rng.uniform(-10, 10)
            box[n] = Interval(lo, lo + rng.uniform(0, 5))
        enclosure = evaluate(expr, box)
        for _ in range(30):
            values = {n: rng.uniform(iv.lo, iv.hi) for n, iv in box.items()}
            try:
                x = _point(expr, values)
            except ZeroDivisionError:
                continue
            assert enclosure.lo <= x <= enclosure.hi, (expr, box, values, x, enclosure)


def test_logical_box_contains_derived_values_of_the_real_space():
    _, sc = load_logical(logical_path("highway/cut_in_lht"))
    box = logical_box(sc)
    rng = random.Random(7)
    for _ in range(500):
        pins = {n: rng.uniform(sc["parameters"][n]["min_si"], sc["parameters"][n]["max_si"]) for n in independent(sc)}
        values = derive(sc, pins)
        for name, x in values.items():
            assert box[name].lo <= x <= box[name].hi, name
        for c in sc["constraints"]:
            verdict = judge(c, box)
            assert verdict == MAYBE or (verdict == ALWAYS) == holds(c, values)


@pytest.mark.parametrize("src, verdict", [
    ("x <= 10m", NEVER), ("x < 20m", NEVER), ("x >= 10m", ALWAYS), ("x <= 80m", ALWAYS), ("x >= 50m", MAYBE),
    ("x == 100m", NEVER), ("x != 100m", ALWAYS), ("x * 2 > y", ALWAYS), ("x - y >= 30m", MAYBE),
    ("x + y <= 20m", NEVER),
])
def test_never_always_maybe(src, verdict):
    box = {"x": Interval(20.0, 80.0), "y": Interval(5.0, 10.0)}
    assert judge(parse_arith(src, "test"), box) == verdict


def test_point_equality_is_always_and_boundary_touch_is_maybe():
    point = {"x": Interval.point(3.5), "y": Interval(0.0, 20.0)}
    assert judge(parse_arith("x == 3.5m", "test"), point) == ALWAYS
    assert judge(parse_arith("y >= 20m", "test"), point) == MAYBE
    assert judge(parse_arith("y > 20m", "test"), point) == NEVER


def test_division_by_interval_containing_zero_is_unbounded():
    enclosure = evaluate({"op": "/", "args": [{"num": 1.0}, {"ref": "y"}]}, {"y": Interval(-1.0, 1.0)})
    assert enclosure.lo == float("-inf") and enclosure.hi == float("inf")
