"""Closed-interval arithmetic over the profile's keep() expression trees (src.parser.profile `expr`).

Expression nodes: {"num": x} | {"ref": name} | {"op": "+"|"-"|"*"|"/"|"min"|"max", "args": [a, b]}
| {"op": "neg", "args": [a]}; a constraint root is {"cmp": op, "lhs": e, "rhs": e}.
Every result bound is rounded outwards by one ulp, so an interval always contains the point
evaluation of any assignment inside the box (soundness). A comparison over a box is
"always" (holds for every point), "never" (holds for none) or "maybe" (cannot tell).
Comparisons are exact, like `holds()`: with outward-rounded bounds a `never` is a proof that no
point of the box satisfies the constraint.
"""
import math
from dataclasses import dataclass

ALWAYS, NEVER, MAYBE = "always", "never", "maybe"


@dataclass(frozen=True)
class Interval:
    lo: float
    hi: float

    @staticmethod
    def point(x: float) -> "Interval":
        return Interval(x, x)

    def __post_init__(self) -> None:
        if not self.lo <= self.hi:
            raise ValueError(f"empty interval [{self.lo}, {self.hi}]")


def _out(lo: float, hi: float) -> Interval:
    return Interval(math.nextafter(lo, -math.inf), math.nextafter(hi, math.inf))


def add(a: Interval, b: Interval) -> Interval:
    return _out(a.lo + b.lo, a.hi + b.hi)


def sub(a: Interval, b: Interval) -> Interval:
    return _out(a.lo - b.hi, a.hi - b.lo)


def neg(a: Interval) -> Interval:
    return Interval(-a.hi, -a.lo)


def mul(a: Interval, b: Interval) -> Interval:
    p = [a.lo * b.lo, a.lo * b.hi, a.hi * b.lo, a.hi * b.hi]
    if any(math.isnan(x) for x in p):  # 0 × ∞ from an unbounded quotient
        return Interval(-math.inf, math.inf)
    return _out(min(p), max(p))


def div(a: Interval, b: Interval) -> Interval:
    if b.lo <= 0.0 <= b.hi:
        return Interval(-math.inf, math.inf)
    return mul(a, _out(1.0 / b.hi, 1.0 / b.lo))


def minimum(a: Interval, b: Interval) -> Interval:
    return Interval(min(a.lo, b.lo), min(a.hi, b.hi))


def maximum(a: Interval, b: Interval) -> Interval:
    return Interval(max(a.lo, b.lo), max(a.hi, b.hi))


BINARY = {"+": add, "-": sub, "*": mul, "/": div, "min": minimum, "max": maximum}


def evaluate(expr: dict, box: dict[str, Interval]) -> Interval:
    """Enclosure of an expression tree over a box {name: Interval}."""
    if "num" in expr:
        return Interval.point(expr["num"])
    if "ref" in expr:
        return box[expr["ref"]]
    if expr["op"] == "neg":
        return neg(evaluate(expr["args"][0], box))
    a, b = (evaluate(x, box) for x in expr["args"])
    return BINARY[expr["op"]](a, b)


def compare(op: str, a: Interval, b: Interval) -> str:
    """Truth of `a op b` over every pair of points of the two intervals."""
    if op in ("<", "<="):
        return compare(">" if op == "<" else ">=", b, a)
    if op == ">":
        return ALWAYS if a.lo > b.hi else NEVER if a.hi <= b.lo else MAYBE
    if op == ">=":
        return ALWAYS if a.lo >= b.hi else NEVER if a.hi < b.lo else MAYBE
    disjoint = a.lo > b.hi or b.lo > a.hi
    same_point = a.lo == a.hi == b.lo == b.hi
    if op == "==":
        return NEVER if disjoint else ALWAYS if same_point else MAYBE
    if op == "!=":
        return ALWAYS if disjoint else NEVER if same_point else MAYBE
    raise ValueError(f"unknown comparison '{op}'")


def judge(constraint: dict, box: dict[str, Interval]) -> str:
    """always / never / maybe of one parsed constraint ({"expr": {"cmp", "lhs", "rhs"}, ...}) over a box."""
    e = constraint["expr"]
    return compare(e["cmp"], evaluate(e["lhs"], box), evaluate(e["rhs"], box))


def full_box(sc: dict, bounds: dict[str, Interval]) -> dict[str, Interval]:
    """`bounds` (one interval per independent parameter) extended with enclosures of the derived ones."""
    box = dict(bounds)
    todo = [d for d in sc["derived"] if d not in box]
    while todo:
        for d in [d for d in todo if all(n in box for n in sc["derived"][d]["names"])]:
            box[d] = evaluate(sc["derived"][d]["expr"], box)
            todo.remove(d)
    return box


def logical_box(sc: dict) -> dict[str, Interval]:
    """The whole logical space: every independent range plus the derived enclosures."""
    return full_box(sc, {n: Interval(p["min_si"], p["max_si"]) for n, p in sc["parameters"].items() if "min_si" in p})
