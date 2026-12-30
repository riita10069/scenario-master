"""Parser for the 'A-sha DSL profile v0' subset of ASAM OpenSCENARIO DSL 2.2.

Parses profile-conforming .osc files (logical scenario + `extend` concretization files) into a
JSON-able model: actors, parameters with keep() ranges (normalised to SI), cross-parameter
constraints, the do-tree (serial/parallel phases, drive()/change_lane() invocations with
modifiers) and cover() directives.

Cross constraints are arithmetic comparisons over declared parameters, e.g.
    keep(initial_gap > (ego_speed - cut_in_speed) * (cut_in_start + lane_change_time) + 5m)
Physical literals are converted to SI before parsing; the expression is then checked against a
small AST whitelist (+ - * / unary minus, numbers, parameter names, one comparison) and
evaluated by walking that AST, never by eval().

Anything outside the profile is rejected with file:line, so the profile stays enforceable.
Usage: python -m factory.profile_parser file.osc
"""
import ast
import json
import operator
import re
import sys
from pathlib import Path

# --- profile vocabulary --------------------------------------------------------------------
UNITS = {  # unit -> (physical type, factor to SI) ; subset of osc.standard.types
    "m": ("length", 1.0), "km": ("length", 1000.0), "cm": ("length", 0.01),
    "s": ("time", 1.0), "ms": ("time", 0.001), "min": ("time", 60.0),
    "mps": ("speed", 1.0), "kph": ("speed", 1 / 3.6), "kmph": ("speed", 1 / 3.6),
    "mpsps": ("acceleration", 1.0),
}
PHYSICAL_TYPES = {"length", "time", "speed", "acceleration"}
ACTOR_TYPES = {"vehicle"}
ROUTE_TYPES = {"road"}
ACTIONS = {"drive", "change_lane"}
MODIFIERS = {"along", "speed", "position", "lane", "change_lane", "lateral", "acceleration"}
COMPOSITIONS = {"serial", "parallel"}
SI_UNIT = {"length": "m", "time": "s", "speed": "m/s", "acceleration": "m/s^2"}

IDENT = r"[A-Za-z_][A-Za-z0-9_]*"
UNIT_ALT = "|".join(sorted(UNITS, key=len, reverse=True))
PHYS_RE = re.compile(rf"^(-?\d+(?:\.\d+)?)\s*({UNIT_ALT})$")
PHYS_IN_EXPR_RE = re.compile(rf"(?<![\w.])(\d+(?:\.\d+)?)\s*({UNIT_ALT})(?![\w.])")
RANGE_RE = re.compile(r"^\[(.+?)\.\.(.+)\]$")

BINOPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
CMPOPS = {ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
          ast.Eq: operator.eq, ast.NotEq: operator.ne}
EPS = 1e-9


class ProfileError(Exception):
    pass


# --- lexical layer: logical lines + indentation tree --------------------------------------
def strip_comment(line):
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


def build_tree(path):
    """Return nested nodes {'text', 'line', 'children'} from indentation (4-space multiples)."""
    root = {"text": "<file>", "line": 0, "children": [], "indent": -1}
    stack = [root]
    for no, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if "\t" in raw:
            raise ProfileError(f"{path}:{no}: tabs are not allowed in profile v0")
        text = strip_comment(raw)
        if not text.strip():
            continue
        if text.rstrip().endswith("\\") or text.count("(") != text.count(")") or text.count("[") != text.count("]"):
            raise ProfileError(f"{path}:{no}: profile v0 requires one statement per physical line")
        indent = len(text) - len(text.lstrip(" "))
        if indent % 4:
            raise ProfileError(f"{path}:{no}: indentation must be a multiple of 4 spaces")
        node = {"text": text.strip(), "line": no, "children": [], "indent": indent}
        while stack[-1]["indent"] >= indent:
            stack.pop()
        parent = stack[-1]
        if indent > parent["indent"] + 4 and parent is not root:
            raise ProfileError(f"{path}:{no}: unexpected indentation")
        parent["children"].append(node)
        stack.append(node)
    return root


# --- expressions ---------------------------------------------------------------------------
def split_top(s, sep=","):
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


def value(s, where):
    s = s.strip()
    m = PHYS_RE.match(s)
    if m:
        ptype, f = UNITS[m.group(2)]
        return {"kind": "physical", "type": ptype, "src": s, "si": float(m.group(1)) * f}
    m = RANGE_RE.match(s)
    if m:
        lo, hi = value(m.group(1), where), value(m.group(2), where)
        return {"kind": "range", "min": lo, "max": hi}
    if s.startswith("[") and s.endswith("]"):
        return {"kind": "list", "items": [value(x, where) for x in split_top(s[1:-1])]}
    if re.fullmatch(r"-?\d+(\.\d+)?", s):
        return {"kind": "number", "value": float(s)}
    if re.fullmatch(r'"[^"]*"', s):
        return {"kind": "string", "value": s[1:-1]}
    if re.fullmatch(rf"{IDENT}(\.{IDENT})*", s):
        return {"kind": "ref", "name": s}
    raise ProfileError(f"{where}: expression '{s}' is outside profile v0")


def arguments(argstr, where):
    pos, named = [], {}
    for a in split_top(argstr):
        m = re.fullmatch(rf"({IDENT})\s*:\s*(.+)", a)
        if m:
            named[m.group(1)] = value(m.group(2), where)
        else:
            if named:
                raise ProfileError(f"{where}: positional argument after named argument")
            pos.append(value(a, where))
    return pos, named


def _check_operand(node, where):
    if isinstance(node, ast.BinOp) and type(node.op) in BINOPS:
        _check_operand(node.left, where)
        _check_operand(node.right, where)
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        _check_operand(node.operand, where)
    elif isinstance(node, ast.Constant) and type(node.value) in (int, float):
        pass
    elif not isinstance(node, ast.Name):
        raise ProfileError(f"{where}: '{ast.unparse(node)}' is outside the profile v0 arithmetic subset")


def parse_arith(src, where, subject=None):
    """keep() body -> {'src', 'si', 'names'}; 'si' is the comparison with literals in SI units."""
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
    return {"src": text.strip(), "si": si.strip(), "names": names, "where": where}


def _eval(node, values):
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        return values[node.id]
    if isinstance(node, ast.UnaryOp):
        return -_eval(node.operand, values)
    if isinstance(node, ast.BinOp):
        return BINOPS[type(node.op)](_eval(node.left, values), _eval(node.right, values))
    return CMPOPS[type(node.ops[0])](_eval(node.left, values), _eval(node.comparators[0], values))


_AST_CACHE = {}


def _node(si):
    node = _AST_CACHE.get(si)
    if node is None:
        node = _AST_CACHE[si] = ast.parse(si, mode="eval").body
    return node


def holds(constraint, values):
    """Evaluate an arithmetic constraint over SI values (AST walk; whitelisted at parse time)."""
    return _eval(_node(constraint["si"]), values)


def derive(sc, pins):
    """Full SI assignment: pinned independent parameters plus derived ones (keep(x == expr)), in dependency order."""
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


def independent(sc):
    """Parameters that are sampled / pinned (everything that is not derived)."""
    return [n for n in sc["parameters"] if n not in sc["derived"]]


def violations(sc, values):
    """Range and cross-constraint violations of a full SI assignment (empty list = inside the space)."""
    issues = []
    for name, p in sc["parameters"].items():
        if "min_si" in p and not (p["min_si"] - EPS <= values[name] <= p["max_si"] + EPS):
            issues.append(f"{name} outside {p['src']}")
    issues += [f"keep({c['src']})" for c in sc["constraints"] if not holds(c, values)]
    return issues


CALL_RE = re.compile(rf"^(?:({IDENT})\s*:\s*)?(?:({IDENT})\.)?({IDENT})\s*\((.*)\)\s*(with)?\s*:?$")


# --- structure -----------------------------------------------------------------------------
def parse_do_member(node, path):
    where = f"{path}:{node['line']}"
    m = CALL_RE.match(node["text"])
    if not m:
        m2 = re.fullmatch(rf"(?:({IDENT})\s*:\s*)?({IDENT})\s*:", node["text"])
        if not m2:
            raise ProfileError(f"{where}: do-member '{node['text']}' is outside profile v0")
        label, actor, name, args = m2.group(1), None, m2.group(2), ""
    else:
        label, actor, name, args, _ = m.groups()
    if name in COMPOSITIONS:
        _, named = arguments(args, where)
        return {"label": label, "composition": name, "args": named,
                "members": [parse_do_member(c, path) for c in node["children"]]}
    if name not in ACTIONS or actor is None:
        raise ProfileError(f"{where}: '{name}' is not a profile v0 action (allowed: {sorted(ACTIONS)})")
    pos, named = arguments(args, where)
    mods = []
    for c in node["children"]:
        cw = f"{path}:{c['line']}"
        mm = re.fullmatch(rf"({IDENT})\s*\((.*)\)", c["text"])
        if not mm or mm.group(1) not in MODIFIERS:
            raise ProfileError(f"{cw}: modifier '{c['text']}' is outside profile v0")
        mpos, mnamed = arguments(mm.group(2), cw)
        if mpos:
            raise ProfileError(f"{cw}: profile v0 requires named modifier arguments")
        mods.append({"modifier": mm.group(1), "args": mnamed, "line": c["line"]})
    return {"label": label, "actor": actor, "action": name, "args": named, "modifiers": mods,
            "line": node["line"]}


def parse_param(name, typ, keeps, sc):
    p = {"type": typ, "si_unit": SI_UNIT[typ]}
    for src, kw in keeps:
        m = re.fullmatch(r"it\s+in\s+(\[.+\])", src.strip())
        if not m:
            sc["constraints"].append(parse_arith(src, kw, subject=name))
            continue
        rng = value(m.group(1), kw)
        if rng["kind"] != "range":
            raise ProfileError(f"{kw}: keep(it in ...) needs a [lo..hi] range")
        lo, hi = rng["min"], rng["max"]
        for b in (lo, hi):
            if b.get("type") != typ:
                raise ProfileError(f"{kw}: range bound {b.get('src')} is not a {typ}")
        unit = PHYS_RE.match(lo["src"]).group(2)
        p.update(min_si=lo["si"], max_si=hi["si"], src=f"[{lo['src']}..{hi['src']}]", unit=unit)
    sc["parameters"][name] = p


def split_derived(sc):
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
            sc["derived"][lhs.id] = {"src": c["src"], "si": ast.unparse(rhs), "names": names, "where": c["where"]}
            sc["constraints"].remove(c)
    for name, p in sc["parameters"].items():
        if "min_si" not in p and name not in sc["derived"]:
            raise ProfileError(f"parameter '{name}' needs keep(it in [lo..hi]) or a defining keep({name} == ...)")


def parse_road(name, keeps, sc):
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


def parse_scenario_body(children, path, sc):
    for n in children:
        where = f"{path}:{n['line']}"
        t = n["text"]
        if t.startswith("keep("):
            sc["constraints"].append(parse_arith(t[5:-1], where))
        elif t.startswith("cover("):
            pos, named = arguments(t[6:-1], where)
            if len(pos) != 1 or pos[0]["kind"] != "ref":
                raise ProfileError(f"{where}: cover() needs the item name as first positional argument")
            sc["cover"].append({"name": pos[0]["name"], **named})
        elif t.startswith("do "):
            if sc["do"] is not None:
                raise ProfileError(f"{where}: profile v0 allows exactly one do directive")
            sc["do"] = parse_do_member({**n, "text": t[3:]}, path)
        else:
            m = re.fullmatch(rf"({IDENT})\s*:\s*({IDENT})(\s+with\s*:)?", t)
            if not m:
                raise ProfileError(f"{where}: member '{t}' is outside profile v0")
            name, typ, _ = m.groups()
            if any(not c["text"].startswith("keep(") for c in n["children"]):
                raise ProfileError(f"{where}: only keep() is allowed inside a parameter with-block")
            keeps = [(c["text"][5:-1], f"{path}:{c['line']}") for c in n["children"]]
            if typ in ACTOR_TYPES:
                sc["actors"][name] = {"type": typ}
            elif typ in ROUTE_TYPES:
                parse_road(name, keeps, sc)
            elif typ in PHYSICAL_TYPES:
                parse_param(name, typ, keeps, sc)
            else:
                raise ProfileError(f"{where}: type '{typ}' is outside profile v0")
    for c in sc["constraints"]:
        unknown = [x for x in c["names"] if x not in sc["parameters"]]
        if unknown:
            raise ProfileError(f"{c['where']}: keep({c['src']}) uses undeclared parameter(s) {unknown}")
    split_derived(sc)


def parse_file(path):
    path = Path(path)
    tree = build_tree(path)
    model = {"file": str(path), "imports": [], "namespace": None, "scenarios": {}, "extends": []}
    for n in tree["children"]:
        where = f"{path}:{n['line']}"
        t = n["text"]
        if t.startswith("import "):
            model["imports"].append(t[7:].strip())
        elif t.startswith("namespace "):
            model["namespace"] = t[10:].strip()
        elif m := re.fullmatch(rf"scenario\s+({IDENT})\s*:", t):
            sc = {"actors": {}, "roads": {}, "parameters": {}, "derived": {}, "constraints": [], "do": None, "cover": []}
            parse_scenario_body(n["children"], path, sc)
            model["scenarios"][m.group(1)] = sc
        elif m := re.fullmatch(rf"extend\s+({IDENT})\s*:", t):
            pins = {}
            for c in n["children"]:
                cw = f"{path}:{c['line']}"
                km = re.fullmatch(rf"keep\(\s*({IDENT})\s*==\s*(.+)\)", c["text"])
                if not km:
                    raise ProfileError(f"{cw}: profile v0 extend may only contain keep(<param> == <value>)")
                v = value(km.group(2), cw)
                if v["kind"] != "physical":
                    raise ProfileError(f"{cw}: extend pin needs a physical value")
                pins[km.group(1)] = v["si"]
            model["extends"].append({"scenario": m.group(1), "pins": pins})
        else:
            raise ProfileError(f"{where}: top-level statement '{t}' is outside profile v0")
    return model


# --- semantics -----------------------------------------------------------------------------
def phase_duration(sc, values):
    """Sum of the serial phase durations of the do-tree (SI seconds), e.g. approach + cut_in + observe."""
    root = sc["do"]
    if root is None or root.get("composition") != "serial":
        raise ProfileError("profile v0 needs a top-level 'do serial:' to derive the scenario duration")
    total = 0.0
    for ph in root["members"]:
        d = ph.get("args", {}).get("duration")
        if d is None:
            raise ProfileError(f"phase '{ph.get('label')}' has no duration")
        total += values[d["name"]] if d["kind"] == "ref" else d["si"]
    return total


def resolve(model):
    """Merge `import "x.osc"` + `extend` pins into concrete parameter values and verify them."""
    base = {}
    for imp in model["imports"]:
        if imp.startswith('"'):
            base.update(parse_file(Path(model["file"]).parent / imp.strip('"'))["scenarios"])
    base.update(model["scenarios"])
    out = []
    for ext in model["extends"]:
        sc = base.get(ext["scenario"])
        if sc is None:
            raise ProfileError(f"extend of unknown scenario '{ext['scenario']}'")
        unknown = sorted(set(ext["pins"]) - set(independent(sc)))
        if unknown:
            raise ProfileError(f"extend pins {unknown}: only independent (non-derived) parameters can be pinned")
        missing = sorted(set(independent(sc)) - set(ext["pins"]))
        values = {} if missing else derive(sc, ext["pins"])
        issues = violations(sc, values) if values else []
        out.append({"scenario": ext["scenario"], "concrete_si": values or ext["pins"], "unbound": missing,
                    "valid": not issues and not missing, "issues": issues})
    return out


if __name__ == "__main__":
    try:
        m = parse_file(sys.argv[1])
        if m["extends"]:
            m["concretization"] = resolve(m)
        print(json.dumps(m, indent=1, ensure_ascii=False))
    except ProfileError as e:
        print(f"PROFILE ERROR: {e}", file=sys.stderr)
        sys.exit(2)
