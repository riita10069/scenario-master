"""Parser for the A-sha DSL profile v0, a subset of ASAM OpenSCENARIO DSL 2.2 (spec: profile/PROFILE.md).

Three file kinds share one grammar subset:
- logical  `<family>.osc`: one `scenario`, its parameters with keep() ranges, cross constraints,
  derived parameters (keep(x == expr)), route requirements, one `do serial:` tree and cover();
- concrete `concrete/<ID>.osc`: `import "../<family>.osc"` + `extend <family>:` with keep(p == v) pins;
- testcase `tests/<name>.osc`: `import "../<family>.osc"` + `extend <family>:` with fixed-value
  evaluation parameters (`p: time with: keep(it == 2s)`) and `record(<kpi>, unit: .., text: "..")`.

Arithmetic keep() bodies are converted to SI, checked against an AST whitelist (+ - * / unary minus,
numbers, parameter names, exactly one comparison) and evaluated by walking that AST, never by eval().
Every constraint also carries `expr`, a JSON tree for interval arithmetic:
    {"num": x} | {"ref": name} | {"op": "+"|"-"|"*"|"/", "args": [a, b]} | {"op": "neg", "args": [a]}
    constraint root: {"cmp": "<"|"<="|">"|">="|"=="|"!=", "lhs": e, "rhs": e}; derived: the rhs tree.
Anything outside the profile raises ProfileError with file:line.
"""
import ast
import operator
import re
from pathlib import Path
from typing import Any, Callable

from src.common.paths import rel
from src.common.units import PHYSICAL_TYPES, SI_UNIT, UNITS

ACTOR_TYPES = frozenset({"vehicle"})
ROUTE_TYPES = frozenset({"road"})
ACTIONS = frozenset({"drive"})
SIDES = frozenset({"left", "right"})
EPS = 1e-9

# Supported modifier signatures (PROFILE.md §5): (modifier, argument names) -> required `at:` value or None.
MODIFIER_SIGNATURES: dict[tuple[str, frozenset[str]], str | None] = {
    ("along", frozenset({"route"})): None,
    ("speed", frozenset({"speed", "at"})): "start",
    ("speed", frozenset({"speed"})): None,
    ("lane", frozenset({"side_of", "side", "at"})): "start",
    ("position", frozenset({"distance", "ahead_of", "at"})): "start",
    ("lane", frozenset({"same_as", "at"})): "end",
}
# modifier argument -> what it must reference
ARG_KIND = {"route": "road", "side_of": "actor", "ahead_of": "actor", "same_as": "actor",
            "speed": "speed", "distance": "length"}

IDENT = r"[A-Za-z_][A-Za-z0-9_]*"
UNIT_ALT = "|".join(sorted(UNITS, key=len, reverse=True))
PHYS_RE = re.compile(rf"^(-?\d+(?:\.\d+)?)\s*({UNIT_ALT})$")
PHYS_IN_EXPR_RE = re.compile(rf"(?<![\w.])(\d+(?:\.\d+)?)\s*({UNIT_ALT})(?![\w.])")
RANGE_RE = re.compile(r"^\[(.+?)\.\.(.+)\]$")
CALL_RE = re.compile(rf"^(?:({IDENT})\s*:\s*)?(?:({IDENT})\.)?({IDENT})\s*\((.*)\)\s*(with)?\s*:?$")
DECL_RE = re.compile(rf"({IDENT})\s*:\s*({IDENT})(\s+with\s*:)?")

BINOPS: dict[type, Callable[[float, float], float]] = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
BINOP_SYMBOL = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/"}
CMPOPS: dict[type, Callable[[float, float], bool]] = {
    ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
    ast.Eq: operator.eq, ast.NotEq: operator.ne}
CMP_SYMBOL = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}

Node = dict[str, Any]


class ProfileError(Exception):
    pass


# --- lexical layer: logical lines + indentation tree -----------------------------------------
def strip_comment(line: str) -> str:
    out, quote = [], None
    for ch in line:
        if quote:
            out.append(ch)
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            out.append(ch)
        elif ch == "#":
            break
        else:
            out.append(ch)
    return "".join(out).rstrip()


def build_tree(path: Path) -> Node:
    """Nested nodes {'text', 'line', 'children', 'indent'} from indentation (4-space multiples)."""
    root: Node = {"text": "<file>", "line": 0, "children": [], "indent": -1}
    stack = [root]
    shown = rel(path)
    for no, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if "\t" in raw:
            raise ProfileError(f"{shown}:{no}: tabs are not allowed in profile v0")
        text = strip_comment(raw)
        if not text.strip():
            continue
        if text.endswith("\\") or text.count("(") != text.count(")") or text.count("[") != text.count("]"):
            raise ProfileError(f"{shown}:{no}: profile v0 requires one statement per physical line")
        indent = len(text) - len(text.lstrip(" "))
        if indent % 4:
            raise ProfileError(f"{shown}:{no}: indentation must be a multiple of 4 spaces")
        node = {"text": text.strip(), "line": no, "children": [], "indent": indent}
        while stack[-1]["indent"] >= indent:
            stack.pop()
        parent = stack[-1]
        if indent > parent["indent"] + 4 and parent is not root:
            raise ProfileError(f"{shown}:{no}: unexpected indentation")
        parent["children"].append(node)
        stack.append(node)
    return root


# --- values ------------------------------------------------------------------------------------
def split_top(s: str, sep: str = ",") -> list[str]:
    parts, depth, cur, quote = [], 0, [], None
    for ch in s:
        if quote:
            cur.append(ch)
            quote = None if ch == quote else quote
            continue
        if ch in "\"'":
            quote = ch
        elif ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == sep and depth == 0:
            parts.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if "".join(cur).strip():
        parts.append("".join(cur).strip())
    return parts


def value(s: str, where: str) -> Node:
    s = s.strip()
    m = PHYS_RE.match(s)
    if m:
        ptype, f = UNITS[m.group(2)]
        return {"kind": "physical", "type": ptype, "src": s, "si": float(m.group(1)) * f}
    m = RANGE_RE.match(s)
    if m:
        return {"kind": "range", "min": value(m.group(1), where), "max": value(m.group(2), where)}
    if s.startswith("[") and s.endswith("]"):
        return {"kind": "list", "items": [value(x, where) for x in split_top(s[1:-1])]}
    if re.fullmatch(r"-?\d+(\.\d+)?", s):
        return {"kind": "number", "value": float(s)}
    if re.fullmatch(r'"[^"]*"', s):
        return {"kind": "string", "value": s[1:-1]}
    if re.fullmatch(rf"{IDENT}(\.{IDENT})*", s):
        return {"kind": "ref", "name": s}
    raise ProfileError(f"{where}: expression '{s}' is outside profile v0")


def arguments(argstr: str, where: str) -> tuple[list[Node], dict[str, Node]]:
    pos: list[Node] = []
    named: dict[str, Node] = {}
    for a in split_top(argstr):
        m = re.fullmatch(rf"({IDENT})\s*:\s*(.+)", a)
        if m:
            if m.group(1) in named:
                raise ProfileError(f"{where}: duplicate argument '{m.group(1)}'")
            named[m.group(1)] = value(m.group(2), where)
        else:
            if named:
                raise ProfileError(f"{where}: positional argument after named argument")
            pos.append(value(a, where))
    return pos, named


# --- arithmetic ----------------------------------------------------------------------------------
def _to_expr(node: ast.expr) -> Node:
    if isinstance(node, ast.Constant):
        return {"num": float(node.value)}
    if isinstance(node, ast.Name):
        return {"ref": node.id}
    if isinstance(node, ast.UnaryOp):
        return {"op": "neg", "args": [_to_expr(node.operand)]}
    if isinstance(node, ast.BinOp):
        return {"op": BINOP_SYMBOL[type(node.op)], "args": [_to_expr(node.left), _to_expr(node.right)]}
    raise AssertionError(f"unwhitelisted node {ast.dump(node)}")


def _check_operand(node: ast.expr, where: str) -> None:
    if isinstance(node, ast.BinOp) and type(node.op) in BINOPS:
        _check_operand(node.left, where)
        _check_operand(node.right, where)
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        _check_operand(node.operand, where)
    elif isinstance(node, ast.Constant) and type(node.value) in (int, float):
        pass
    elif not isinstance(node, ast.Name):
        raise ProfileError(f"{where}: '{ast.unparse(node)}' is outside the profile v0 arithmetic subset")


def parse_arith(src: str, where: str, subject: str | None = None) -> Node:
    """keep() body -> {'src', 'si', 'names', 'where', 'expr'}; 'si' has literals converted to SI."""
    text = re.sub(r"\bit\b", subject, src) if subject else src
    si = PHYS_IN_EXPR_RE.sub(lambda m: repr(float(m.group(1)) * UNITS[m.group(2)][1]), text)
    try:
        node = ast.parse(si, mode="eval").body
    except SyntaxError:
        raise ProfileError(f"{where}: keep({src}) is not a valid profile v0 expression") from None
    if not (isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in CMPOPS):
        raise ProfileError(f"{where}: keep({src}) must be exactly one comparison")
    for side in (node.left, node.comparators[0]):
        _check_operand(side, where)
    names = sorted({n.id for n in ast.walk(node) if isinstance(n, ast.Name)})
    expr = {"cmp": CMP_SYMBOL[type(node.ops[0])], "lhs": _to_expr(node.left), "rhs": _to_expr(node.comparators[0])}
    return {"src": text.strip(), "si": si.strip(), "names": names, "where": where, "expr": expr}


def _eval(node: ast.expr, values: dict[str, float]) -> Any:
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        return values[node.id]
    if isinstance(node, ast.UnaryOp):
        return -_eval(node.operand, values)
    if isinstance(node, ast.BinOp):
        return BINOPS[type(node.op)](_eval(node.left, values), _eval(node.right, values))
    assert isinstance(node, ast.Compare)
    return CMPOPS[type(node.ops[0])](_eval(node.left, values), _eval(node.comparators[0], values))


_AST_CACHE: dict[str, ast.expr] = {}


def _node(si: str) -> ast.expr:
    node = _AST_CACHE.get(si)
    if node is None:
        node = _AST_CACHE[si] = ast.parse(si, mode="eval").body
    return node


def holds(constraint: Node, values: dict[str, float]) -> bool:
    """Evaluate an arithmetic constraint over SI values (AST walk; whitelisted at parse time)."""
    return bool(_eval(_node(constraint["si"]), values))


def derive(sc: Node, pins: dict[str, float]) -> dict[str, float]:
    """Full SI assignment: pinned independent parameters plus derived ones, in dependency order."""
    values = dict(pins)
    todo = [d for d in sc["derived"] if d not in values]
    while todo:
        ready = [d for d in todo if all(n in values for n in sc["derived"][d]["names"])]
        if not ready:
            raise ProfileError(f"derived parameter(s) {todo} cannot be computed (cycle or unbound input)")
        for d in ready:
            values[d] = _eval(_node(sc["derived"][d]["si"]), values)
            todo.remove(d)
    return values


def independent(sc: Node) -> list[str]:
    """Parameters that are sampled / pinned (everything that is not derived), in declaration order."""
    return [n for n in sc["parameters"] if n not in sc["derived"]]


def violations(sc: Node, values: dict[str, float]) -> list[str]:
    """Range and cross-constraint violations of a full SI assignment (empty list = inside the space)."""
    issues = []
    for name, p in sc["parameters"].items():
        if "min_si" in p and not (p["min_si"] - EPS <= values[name] <= p["max_si"] + EPS):
            issues.append(f"{name} outside {p['src']}")
    issues += [f"keep({c['src']})" for c in sc["constraints"] if not holds(c, values)]
    return issues


# --- do tree -----------------------------------------------------------------------------------
def _check_ref(arg: str, v: Node, sc: Node, where: str) -> None:
    kind = ARG_KIND[arg]
    if kind in ("road", "actor"):
        pool = sc["roads"] if kind == "road" else sc["actors"]
        if v["kind"] != "ref" or v["name"] not in pool:
            raise ProfileError(f"{where}: '{arg}:' must name a declared {kind}")
        return
    if v["kind"] == "physical" and v["type"] == kind:
        return
    if v["kind"] == "ref" and sc["parameters"].get(v["name"], {}).get("type") == kind:
        return
    raise ProfileError(f"{where}: '{arg}:' must be a {kind} parameter or literal")


def _parse_modifier(c: Node, path: str, sc: Node) -> Node:
    cw = f"{path}:{c['line']}"
    mm = re.fullmatch(rf"({IDENT})\s*\((.*)\)", c["text"])
    if not mm or c["children"]:
        raise ProfileError(f"{cw}: modifier '{c['text']}' is outside profile v0")
    pos, named = arguments(mm.group(2), cw)
    sig = (mm.group(1), frozenset(named))
    if pos or sig not in MODIFIER_SIGNATURES:
        raise ProfileError(f"{cw}: modifier '{c['text']}' is outside profile v0 (see PROFILE.md §5)")
    at = MODIFIER_SIGNATURES[sig]
    if at is not None and named["at"] != {"kind": "ref", "name": at}:
        raise ProfileError(f"{cw}: '{mm.group(1)}' requires 'at: {at}' in profile v0")
    if "side" in named and (named["side"]["kind"] != "ref" or named["side"]["name"] not in SIDES):
        raise ProfileError(f"{cw}: 'side:' must be one of {sorted(SIDES)}")
    for arg, v in named.items():
        if arg in ARG_KIND:
            _check_ref(arg, v, sc, cw)
    return {"modifier": mm.group(1), "args": named, "line": c["line"]}


def _parse_action(node: Node, path: str, sc: Node) -> Node:
    where = f"{path}:{node['line']}"
    m = CALL_RE.match(node["text"])
    if not m or m.group(3) not in ACTIONS or m.group(2) is None:
        raise ProfileError(f"{where}: '{node['text']}' is not a profile v0 action (allowed: <actor>.drive())")
    label, actor, name, args, with_kw = m.groups()
    if actor not in sc["actors"]:
        raise ProfileError(f"{where}: actor '{actor}' is not declared")
    if args.strip():
        raise ProfileError(f"{where}: {name}() takes no arguments in profile v0; use modifiers")
    if bool(with_kw) != bool(node["children"]):
        raise ProfileError(f"{where}: modifiers need '{name}() with:' and an indented block")
    return {"label": label, "actor": actor, "action": name, "args": {}, "line": node["line"],
            "modifiers": [_parse_modifier(c, path, sc) for c in node["children"]]}


def _parse_phase(node: Node, path: str, sc: Node) -> Node:
    where = f"{path}:{node['line']}"
    m = CALL_RE.match(node["text"])
    if not m or m.group(3) != "parallel" or m.group(2) or not m.group(1):
        raise ProfileError(f"{where}: a serial member must be '<label>: parallel(duration: ..):'")
    pos, named = arguments(m.group(4), where)
    if pos or set(named) != {"duration"}:
        raise ProfileError(f"{where}: parallel() takes exactly 'duration:' in profile v0")
    d = named["duration"]
    ok = (d["kind"] == "physical" and d["type"] == "time") or \
         (d["kind"] == "ref" and sc["parameters"].get(d["name"], {}).get("type") == "time")
    if not ok:
        raise ProfileError(f"{where}: duration must be a time parameter or literal")
    if not node["children"]:
        raise ProfileError(f"{where}: phase '{m.group(1)}' has no actions")
    return {"label": m.group(1), "composition": "parallel", "args": named, "line": node["line"],
            "members": [_parse_action(c, path, sc) for c in node["children"]]}


def parse_do(node: Node, path: str, sc: Node) -> Node:
    where = f"{path}:{node['line']}"
    if node["text"] != "serial:":
        raise ProfileError(f"{where}: profile v0 requires 'do serial:' with parallel phases")
    if not node["children"]:
        raise ProfileError(f"{where}: 'do serial:' has no phases")
    phases_ = [_parse_phase(c, path, sc) for c in node["children"]]
    labels = [p["label"] for p in phases_]
    if len(set(labels)) != len(labels):
        raise ProfileError(f"{where}: phase labels must be unique")
    return {"label": None, "composition": "serial", "args": {}, "line": node["line"], "members": phases_}


def phases(sc: Node, values: dict[str, float]) -> list[Node]:
    """Serial phases with absolute start and SI duration: [{name, start_s, duration_s, members}]."""
    out, t = [], 0.0
    for ph in sc["do"]["members"]:
        d = ph["args"]["duration"]
        dur = values[d["name"]] if d["kind"] == "ref" else d["si"]
        out.append({"name": ph["label"], "start_s": t, "duration_s": dur, "members": ph["members"]})
        t += dur
    return out


def phase_duration(sc: Node, values: dict[str, float]) -> float:
    """Total scenario duration: the sum of the serial phase durations (SI seconds)."""
    return sum(p["duration_s"] for p in phases(sc, values))


# --- declarations ----------------------------------------------------------------------------
def _keeps(n: Node, path: str) -> list[tuple[str, str]]:
    for c in n["children"]:
        if not (c["text"].startswith("keep(") and c["text"].endswith(")")) or c["children"]:
            raise ProfileError(f"{path}:{c['line']}: only keep() is allowed inside a parameter with-block")
    return [(c["text"][5:-1], f"{path}:{c['line']}") for c in n["children"]]


def parse_param(name: str, typ: str, keeps: list[tuple[str, str]], where: str, sc: Node) -> None:
    p: Node = {"type": typ, "si_unit": SI_UNIT[typ], "where": where}
    for src, kw in keeps:
        m = re.fullmatch(r"it\s+in\s+(\[.+\])", src.strip())
        if not m:
            sc["constraints"].append(parse_arith(src, kw, subject=name))
            continue
        if "min_si" in p:
            raise ProfileError(f"{kw}: parameter '{name}' has more than one range")
        rng = value(m.group(1), kw)
        if rng["kind"] != "range":
            raise ProfileError(f"{kw}: keep(it in ...) needs a [lo..hi] range")
        lo, hi = rng["min"], rng["max"]
        for b in (lo, hi):
            if b.get("type") != typ:
                raise ProfileError(f"{kw}: range bound {b.get('src')} is not a {typ}")
        if lo["si"] > hi["si"]:
            raise ProfileError(f"{kw}: empty range [{lo['src']}..{hi['src']}]")
        p.update(min_si=lo["si"], max_si=hi["si"], src=f"[{lo['src']}..{hi['src']}]",
                 unit=PHYS_RE.match(lo["src"]).group(2))
    sc["parameters"][name] = p


def split_derived(sc: Node) -> None:
    """keep(x == expr) on a parameter without a range defines x as derived; every other parameter needs a range."""
    for c in list(sc["constraints"]):
        node = _node(c["si"])
        lhs = node.left
        if isinstance(node.ops[0], ast.Eq) and isinstance(lhs, ast.Name) and lhs.id in sc["parameters"] \
                and "min_si" not in sc["parameters"][lhs.id] and lhs.id not in sc["derived"]:
            rhs = node.comparators[0]
            names = sorted({n.id for n in ast.walk(rhs) if isinstance(n, ast.Name)})
            if lhs.id in names:
                raise ProfileError(f"{c['where']}: keep({c['src']}) defines {lhs.id} in terms of itself")
            sc["derived"][lhs.id] = {"src": c["src"], "si": ast.unparse(rhs), "names": names,
                                     "where": c["where"], "expr": c["expr"]["rhs"]}
            sc["constraints"].remove(c)
    for name, p in sc["parameters"].items():
        if "min_si" not in p and name not in sc["derived"]:
            raise ProfileError(f"{p['where']}: parameter '{name}' needs keep(it in [lo..hi]) "
                               f"or a defining keep({name} == ...)")
    derive(sc, {n: sc["parameters"][n]["min_si"] for n in independent(sc)})  # rejects cycles early


def parse_road(name: str, keeps: list[tuple[str, str]], sc: Node) -> None:
    cons = []
    for src, kw in keeps:
        m = re.fullmatch(rf"it\.({IDENT})\s*(<=|>=|==|<|>)\s*(.+)", src.strip())
        if not m:
            raise ProfileError(f"{kw}: road keep({src}) must be 'it.<attr> <op> <value>'")
        v = value(m.group(3), kw)
        if v["kind"] not in ("physical", "number"):
            raise ProfileError(f"{kw}: road keep({src}) needs a number or physical value")
        cons.append({"attr": m.group(1), "op": m.group(2), "value": v.get("si", v.get("value")), "src": src.strip()})
    sc["roads"][name] = {"type": "road", "constraints": cons}


def _parse_cover(t: str, where: str) -> Node:
    pos, named = arguments(t[6:-1], where)
    if len(pos) != 1 or pos[0]["kind"] != "ref":
        raise ProfileError(f"{where}: cover() needs the item name as first positional argument")
    return {"name": pos[0]["name"], **named}


def parse_scenario_body(children: list[Node], path: str, sc: Node) -> None:
    do_node = None
    for n in children:
        where = f"{path}:{n['line']}"
        t = n["text"]
        if t.startswith("keep(") and t.endswith(")"):
            sc["constraints"].append(parse_arith(t[5:-1], where))
        elif t.startswith("cover(") and t.endswith(")"):
            sc["cover"].append(_parse_cover(t, where))
        elif t.startswith("do "):
            if do_node is not None:
                raise ProfileError(f"{where}: profile v0 allows exactly one do directive")
            do_node = {**n, "text": t[3:].strip()}
        else:
            m = DECL_RE.fullmatch(t)
            if not m:
                raise ProfileError(f"{where}: member '{t}' is outside profile v0")
            name, typ, with_kw = m.groups()
            if name in sc["actors"] or name in sc["roads"] or name in sc["parameters"]:
                raise ProfileError(f"{where}: '{name}' is declared twice")
            if bool(with_kw) != bool(n["children"]):
                raise ProfileError(f"{where}: 'with:' needs an indented keep() block")
            keeps = _keeps(n, path)
            if typ in ACTOR_TYPES:
                if keeps:
                    raise ProfileError(f"{where}: actor constraints are outside profile v0")
                sc["actors"][name] = {"type": typ}
            elif typ in ROUTE_TYPES:
                parse_road(name, keeps, sc)
            elif typ in PHYSICAL_TYPES:
                parse_param(name, typ, keeps, where, sc)
            else:
                raise ProfileError(f"{where}: type '{typ}' is outside profile v0")
    for c in sc["constraints"]:
        unknown = [x for x in c["names"] if x not in sc["parameters"]]
        if unknown:
            raise ProfileError(f"{c['where']}: keep({c['src']}) uses undeclared parameter(s) {unknown}")
    split_derived(sc)
    for cv in sc["cover"]:
        items = [cv["name"]] if "buckets" in cv else [i["name"] for i in cv.get("items", {}).get("items", [])]
        unknown = [i for i in items if i not in sc["parameters"]]
        if unknown or ("buckets" not in cv and "items" not in cv):
            raise ProfileError(f"{path}: cover({cv['name']}) needs buckets: or items: over declared parameters")
    if do_node is None:
        raise ProfileError(f"{path}: profile v0 needs one 'do serial:' directive")
    sc["do"] = parse_do(do_node, path, sc)


def _parse_extend(n: Node, path: str) -> Node:
    pins: dict[str, float] = {}
    criteria: dict[str, Node] = {}
    kpis: list[Node] = []
    for c in n["children"]:
        cw = f"{path}:{c['line']}"
        t = c["text"]
        if km := re.fullmatch(rf"keep\(\s*({IDENT})\s*==\s*(.+)\)", t):
            v = value(km.group(2), cw)
            if v["kind"] != "physical" or c["children"]:
                raise ProfileError(f"{cw}: extend pin needs a physical value")
            pins[km.group(1)] = v["si"]
        elif t.startswith("record(") and t.endswith(")"):
            pos, named = arguments(t[7:-1], cw)
            if len(pos) != 1 or pos[0]["kind"] != "ref" or not set(named) <= {"unit", "text"} or "text" not in named:
                raise ProfileError(f"{cw}: record() needs '<kpi>, [unit: <u>,] text: \"..\"'")
            unit = named.get("unit")
            if unit is not None and (unit["kind"] != "ref" or unit["name"] not in UNITS):
                raise ProfileError(f"{cw}: record() unit must be one of {sorted(UNITS)}")
            if named["text"]["kind"] != "string":
                raise ProfileError(f"{cw}: record() text must be a string")
            kpis.append({"name": pos[0]["name"], "unit": unit and unit["name"], "text": named["text"]["value"]})
        elif (m := DECL_RE.fullmatch(t)) and m.group(3):
            name, typ = m.group(1), m.group(2)
            keeps = _keeps(c, path)
            if typ not in PHYSICAL_TYPES or len(keeps) != 1:
                raise ProfileError(f"{cw}: testcase parameter needs a physical type and one keep(it == <value>)")
            km = re.fullmatch(r"it\s*==\s*(.+)", keeps[0][0].strip())
            v = value(km.group(1), keeps[0][1]) if km else None
            if v is None or v["kind"] != "physical" or v["type"] != typ:
                raise ProfileError(f"{keeps[0][1]}: testcase parameter '{name}' needs keep(it == <{typ} literal>)")
            criteria[name] = {"type": typ, "si": v["si"], "src": v["src"], "line": c["line"]}
        else:
            raise ProfileError(f"{cw}: '{t}' is outside a profile v0 extend (pins, testcase params, record())")
    if pins and (criteria or kpis):
        raise ProfileError(f"{path}:{n['line']}: an extend is either a concrete (pins) or a testcase, not both")
    return {"scenario": n["text"].split()[1].rstrip(":"), "pins": pins, "criteria": criteria, "kpis": kpis,
            "kind": "testcase" if criteria or kpis else "concrete", "line": n["line"]}


def parse_file(path: Path | str) -> Node:
    """Parse one profile file; error locations use the repo-relative path (`rel`)."""
    path = Path(path)
    tree = build_tree(path)
    shown = rel(path)
    model: Node = {"file": str(path), "imports": [], "namespace": None, "scenarios": {}, "extends": []}
    for n in tree["children"]:
        where = f"{shown}:{n['line']}"
        t = n["text"]
        if t.startswith("import ") and not n["children"]:
            model["imports"].append(t[7:].strip())
        elif t.startswith("namespace ") and not n["children"]:
            model["namespace"] = t[10:].strip()
        elif m := re.fullmatch(rf"scenario\s+({IDENT})\s*:", t):
            if model["scenarios"]:
                raise ProfileError(f"{where}: profile v0 allows one scenario per file")
            sc: Node = {"actors": {}, "roads": {}, "parameters": {}, "derived": {}, "constraints": [],
                        "do": None, "cover": []}
            parse_scenario_body(n["children"], shown, sc)
            model["scenarios"][m.group(1)] = sc
        elif re.fullmatch(rf"extend\s+({IDENT})\s*:", t):
            model["extends"].append(_parse_extend(n, shown))
        else:
            raise ProfileError(f"{where}: top-level statement '{t}' is outside profile v0")
    return model


# --- file-kind entry points ----------------------------------------------------------------------
def _imported(model: Node) -> dict[str, Node]:
    base: dict[str, Node] = {}
    for imp in model["imports"]:
        if imp.startswith('"'):
            base.update(parse_file(Path(model["file"]).parent / imp.strip('"'))["scenarios"])
    base.update(model["scenarios"])
    return base


def load_logical(path: Path | str) -> tuple[str, Node]:
    model = parse_file(path)
    if len(model["scenarios"]) != 1 or model["extends"]:
        raise ProfileError(f"{rel(path)}: a logical file holds exactly one scenario and no extend")
    return next(iter(model["scenarios"].items()))


def resolve(model: Node) -> list[Node]:
    """Concrete extends: imported scenario + pins -> {scenario, concrete_si, unbound, valid, issues}."""
    base = _imported(model)
    out = []
    for ext in model["extends"]:
        if ext["kind"] != "concrete":
            continue
        sc = base.get(ext["scenario"])
        where = f"{rel(model['file'])}:{ext['line']}"
        if sc is None:
            raise ProfileError(f"{where}: extend of unknown scenario '{ext['scenario']}'")
        unknown = sorted(set(ext["pins"]) - set(independent(sc)))
        if unknown:
            raise ProfileError(f"{where}: extend pins {unknown}: only independent (non-derived) parameters can be pinned")
        missing = sorted(set(independent(sc)) - set(ext["pins"]))
        values = {} if missing else derive(sc, ext["pins"])
        issues = violations(sc, values) if values else []
        out.append({"scenario": ext["scenario"], "concrete_si": values or ext["pins"], "unbound": missing,
                    "valid": not issues and not missing, "issues": issues})
    return out


def parse_testcase(path: Path | str) -> Node:
    """Testcase file -> {scenario, criteria: {name: si}, kpis: [{name, unit, text}]}."""
    model = parse_file(path)
    shown = rel(path)
    exts = model["extends"]
    if model["scenarios"] or len(exts) != 1 or exts[0]["kind"] != "testcase":
        raise ProfileError(f"{shown}: a testcase file holds exactly one extend with testcase params / record()")
    ext = exts[0]
    sc = _imported(model).get(ext["scenario"])
    if sc is None:
        raise ProfileError(f"{shown}:{ext['line']}: extend of unknown scenario '{ext['scenario']}'")
    clash = sorted(set(ext["criteria"]) & set(sc["parameters"]))
    if clash:
        raise ProfileError(f"{shown}:{ext['line']}: testcase parameters {clash} shadow scenario parameters")
    names = [k["name"] for k in ext["kpis"]]
    if len(set(names)) != len(names):
        raise ProfileError(f"{shown}:{ext['line']}: duplicate record() KPI")
    return {"scenario": ext["scenario"], "criteria": {n: c["si"] for n, c in ext["criteria"].items()},
            "kpis": ext["kpis"]}


def primary_cover(sc: Node) -> Node:
    """The safety team's primary metric: the one cross cover with target -> {name, target, dims[{name, unit, edges}]}."""
    buckets = {c["name"]: c for c in sc["cover"] if "buckets" in c}
    primary = [c for c in sc["cover"] if "items" in c and "target" in c]
    if len(primary) != 1:
        raise ProfileError("profile v0 needs exactly one cross cover with target: (the primary coverage metric)")
    dims = []
    for item in primary[0]["items"]["items"]:
        b = buckets.get(item["name"])
        if b is None or "unit" not in b:
            raise ProfileError(f"cover({primary[0]['name']}) item {item['name']} needs cover(<item>, unit:, buckets:)")
        edges = [x["value"] for x in b["buckets"]["items"]]
        unit = b["unit"]["name"]
        if len(edges) < 2 or edges != sorted(edges) or UNITS.get(unit, ("",))[0] != sc["parameters"][item["name"]]["type"]:
            raise ProfileError(f"cover({item['name']}) needs ascending buckets in a unit of its type")
        dims.append({"name": item["name"], "unit": unit, "edges": edges})
    return {"name": primary[0]["name"], "target": int(primary[0]["target"]["value"]), "dims": dims}
