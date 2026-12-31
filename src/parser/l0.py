"""L0: the A-sha profile v0 parser plus two independent ANTLR renderings of the DSL grammar.

Rows follow the gate report schema {level, check, concrete_id, passed, verdict, detail, source}.
A grammar error on a construct listed in KNOWN_LIMITATIONS is reported as verdict "limitation"
(passed): the construct is valid DSL 2.2 per PROFILE.md §9 and the grammar predates it.
"""
from pathlib import Path

from antlr4 import CommonTokenStream, FileStream
from antlr4.error.ErrorListener import ErrorListener

from src.common.paths import rel
from src.parser.antlr.carla.OpenSCENARIO2Lexer import OpenSCENARIO2Lexer
from src.parser.antlr.carla.OpenSCENARIO2Parser import OpenSCENARIO2Parser
from src.parser.antlr.pyosc2.openscenario2Lexer import openscenario2Lexer
from src.parser.antlr.pyosc2.openscenario2Parser import openscenario2Parser
from src.parser.profile import ProfileError, parse_file, parse_testcase, resolve

GRAMMARS = (
    ("py-osc2", openscenario2Lexer, openscenario2Parser,
     "py-osc2 openscenario2.g4 (PMSF, MPL-2.0; DSL 2.1 draft), ANTLR 4.13.2"),
    ("carla", OpenSCENARIO2Lexer, OpenSCENARIO2Parser,
     "CARLA scenario_runner OpenSCENARIO2.g4 (MIT; DSL 2.0), ANTLR 4.13.2"),
)
PROFILE_SOURCE = "profile/PROFILE.md (A社 DSL profile v0, ASAM OpenSCENARIO DSL 2.2 subset)"
# grammar -> {construct keyword: reason}; a syntax error on a line starting with the keyword is a limitation.
# Verified: with the `namespace` line removed, carla accepts every library file (incl. record()).
KNOWN_LIMITATIONS: dict[str, dict[str, str]] = {
    "py-osc2": {},
    "carla": {"namespace": "carla grammar (DSL 2.0 era) has no 'namespace' statement (added in DSL 2.1); "
                           "error recovery skips only that line (PROFILE.md §9)"},
}


class _Collect(ErrorListener):
    def __init__(self) -> None:
        self.errors: list[tuple[int, int, str]] = []

    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):  # noqa: N802 (ANTLR API)
        self.errors.append((line, column, msg))


def antlr_errors(path: Path, lexer_cls: type, parser_cls: type) -> list[tuple[int, int, str]]:
    errs = _Collect()
    lexer = lexer_cls(FileStream(str(path), encoding="utf-8"))
    lexer.removeErrorListeners()
    lexer.addErrorListener(errs)
    parser = parser_cls(CommonTokenStream(lexer))
    parser.removeErrorListeners()
    parser.addErrorListener(errs)
    parser.osc_file()
    return errs.errors


def _profile_row(path: Path) -> dict:
    try:
        model = parse_file(path)
        kinds = sorted({e["kind"] for e in model["extends"]})
        if kinds == ["testcase"]:
            parse_testcase(path)
            detail = "testcase OK"
        elif kinds == ["concrete"]:
            bad = [r for r in resolve(model) if not r["valid"]]
            if bad:
                raise ProfileError(f"{rel(path)}: concrete outside the logical space: "
                                   f"{'; '.join(bad[0]['issues']) or 'unbound ' + str(bad[0]['unbound'])}")
            detail = "concrete OK"
        else:
            detail = "logical OK"
        return {"passed": True, "verdict": "pass", "detail": detail}
    except ProfileError as e:
        return {"passed": False, "verdict": "fail", "detail": str(e)}


def _grammar_row(path: Path, name: str, lexer_cls: type, parser_cls: type) -> dict:
    errors = antlr_errors(path, lexer_cls, parser_cls)
    if not errors:
        return {"passed": True, "verdict": "pass", "detail": "OK"}
    lines = path.read_text(encoding="utf-8").splitlines()
    limits = KNOWN_LIMITATIONS[name]
    reasons = []
    for line, col, msg in errors:
        text = lines[line - 1].strip() if 0 < line <= len(lines) else ""
        hit = next((k for k in limits if text.startswith(k)), None)
        if hit is None:
            return {"passed": False, "verdict": "fail", "detail": f"{rel(path)}:{line}:{col}: {msg}"}
        reasons.append(f"{rel(path)}:{line}: {limits[hit]}")
    return {"passed": True, "verdict": "limitation", "detail": "; ".join(sorted(set(reasons)))}


def run_l0(paths: list[Path]) -> list[dict]:
    """Profile parse + both ANTLR grammars for every file, in repo-relative path order.

    Every `detail` names files repo-relative (`rel`), so rows hash identically in any checkout."""
    rows = []
    for path in sorted((Path(p) for p in paths), key=rel):
        cid = path.stem
        rows.append({"level": "L0", "check": "profile", "concrete_id": cid, "source": PROFILE_SOURCE,
                     **_profile_row(path)})
        for name, lexer_cls, parser_cls, source in GRAMMARS:
            rows.append({"level": "L0", "check": f"antlr:{name}", "concrete_id": cid, "source": source,
                         **_grammar_row(path, name, lexer_cls, parser_cls)})
    return rows
