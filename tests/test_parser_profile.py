"""Profile v0 parser: file kinds, rejections with line numbers, derived params, arithmetic constraints."""
from pathlib import Path

import pytest

from src.common import paths
from src.parser.profile import (
    ProfileError, derive, holds, independent, load_logical, parse_file, parse_testcase, phases,
    primary_cover, resolve, violations,
)

FAMILY = "highway/cut_in_lht"
LOGICAL = paths.ROOT / "tests" / "fixtures" / "cut_in_lht_v0.osc"
PINS = ("keep(ego_speed == 95kph)", "keep(rel_speed == 19kph)", "keep(initial_gap == 38m)",
        "keep(lateral_speed == 1.55mps)", "keep(cut_in_start == 2.9s)")


def _write(tmp: Path, name: str, body: str) -> Path:
    p = tmp / name
    p.write_text(body, encoding="utf-8")
    return p


def _concrete(tmp: Path, pins: tuple[str, ...] = PINS) -> Path:
    body = f'import "{LOGICAL.as_posix()}"\n\nextend cut_in_lht:\n' + "".join(f"    {k}\n" for k in pins)
    return _write(tmp, "c.osc", body)


def _logical_with(tmp: Path, old: str, new: str) -> Path:
    text = LOGICAL.read_text(encoding="utf-8")
    assert old in text
    return _write(tmp, "l.osc", text.replace(old, new, 1))


def _line_of(path: Path, needle: str) -> int:
    return next(i for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1) if needle in line)


def test_logical_parses_with_derived_and_cover():
    name, sc = load_logical(LOGICAL)
    assert name == "cut_in_lht"
    assert set(sc["derived"]) == {"cut_in_speed", "lane_offset", "lane_change_time"}
    assert independent(sc) == ["ego_speed", "rel_speed", "initial_gap", "lateral_speed", "cut_in_start"]
    assert sc["roads"]["road1"]["constraints"][1] == {"attr": "length", "op": ">=", "value": 1000.0,
                                                       "src": "it.length >= 1000m"}
    assert primary_cover(sc) == {"name": "gap_x_ego", "target": 3, "dims": [
        {"name": "initial_gap", "unit": "m", "edges": [20.0, 40.0, 60.0, 80.0]},
        {"name": "ego_speed", "unit": "kph", "edges": [80.0, 100.0, 120.0]}]}


def test_concrete_resolves_derived_params(tmp_path):
    (r,) = resolve(parse_file(_concrete(tmp_path)))
    v = r["concrete_si"]
    assert r["valid"] and not r["issues"]
    assert v["cut_in_speed"] == pytest.approx((95 - 19) / 3.6)
    assert v["lane_offset"] == pytest.approx(3.5)
    assert v["lane_change_time"] == pytest.approx(3.5 * 1.5708 / 1.55)


def test_phases_have_starts_and_durations(tmp_path):
    _, sc = load_logical(LOGICAL)
    v = resolve(parse_file(_concrete(tmp_path)))[0]["concrete_si"]
    ph = phases(sc, v)
    assert [p["name"] for p in ph] == ["approach", "cut_in", "observe"]
    assert [p["start_s"] for p in ph] == pytest.approx([0.0, 2.9, 2.9 + v["lane_change_time"]])
    assert ph[2]["duration_s"] == 5.0
    mods = {m["modifier"] for m in ph[0]["members"][1]["modifiers"]}
    assert mods == {"along", "lane", "position", "speed"}


def test_arithmetic_constraint_boundary():
    _, sc = load_logical(LOGICAL)
    (c,) = [k for k in sc["constraints"] if k["names"][0] == "cut_in_start"]
    assert c["expr"]["cmp"] == "<="
    base = {"ego_speed": 100 / 3.6, "rel_speed": 10 / 3.6, "lateral_speed": 1.0, "cut_in_start": 1.0}
    v = derive(sc, {**base, "initial_gap": 0.0})
    limit = v["rel_speed"] * (1.0 + v["lane_change_time"] + 4.0)
    assert holds(c, {**v, "initial_gap": limit})
    assert not holds(c, {**v, "initial_gap": limit + 1e-6})


def test_violations_report_range_and_derived_constraint(tmp_path):
    # rel 40 kph at ego 80 kph -> cut_in_speed 40 kph < 50 kph statutory minimum
    pins = ("keep(ego_speed == 80kph)", "keep(rel_speed == 40kph)", "keep(initial_gap == 30m)",
            "keep(lateral_speed == 1.0mps)", "keep(cut_in_start == 1s)")
    (r,) = resolve(parse_file(_concrete(tmp_path, pins)))
    assert not r["valid"]
    assert r["issues"] == ["keep(cut_in_speed >= 50kph)"]
    _, sc = load_logical(LOGICAL)
    v = derive(sc, {"ego_speed": 130 / 3.6, "rel_speed": 10 / 3.6, "initial_gap": 20.0,
                    "lateral_speed": 1.8, "cut_in_start": 1.0})
    assert "ego_speed outside [80kph..120kph]" in violations(sc, v)


def test_unbound_and_derived_pins(tmp_path):
    (r,) = resolve(parse_file(_concrete(tmp_path, PINS[:-1])))
    assert r["unbound"] == ["cut_in_start"] and not r["valid"]
    with pytest.raises(ProfileError, match="only independent"):
        resolve(parse_file(_concrete(tmp_path, (*PINS, "keep(lane_offset == 3.5m)"))))


def test_testcase_parses():
    tc = parse_testcase(paths.tests_dir(FAMILY) / "acc_safety.osc")
    assert tc["criteria"] == {"danger_ttc": 2.0, "danger_thw": 0.5, "critical_ttc": 4.0, "r157_decel": 6.0}
    assert [k["name"] for k in tc["kpis"]] == ["min_ttc", "min_gap", "min_thw", "max_decel", "collision"]
    assert tc["kpis"][0]["unit"] == "s" and tc["kpis"][4]["unit"] is None


@pytest.mark.parametrize("old,new,needle,message", [
    ("    ego.drive() with:\n                along", "    ego.change_lane() with:\n                along",
     "ego.change_lane()", "not a profile v0 action"),
    ("speed(speed: cut_in_speed)\n        cut_in:", "acceleration(acceleration: 1mpsps)\n        cut_in:",
     "acceleration(", "outside profile v0"),
    ("lane(same_as: ego, at: end)", "lane(same_as: ego, at: start)", "lane(same_as: ego", "at: end"),
    ("keep(it in [0.8mps..1.8mps])", "keep(it in [0.8mps..1.8m])", "[0.8mps..1.8m]", "not a speed"),
    ("keep(it == ego_speed - rel_speed)", "keep(it == max(ego_speed, rel_speed))", "max(", "arithmetic subset"),
    ("    keep(initial_gap <= rel_speed", "    keep(initial_gap <= foo_speed", "foo_speed", "undeclared"),
    ("    ego: vehicle", "    ego: pedestrian", "ego: pedestrian", "outside profile v0"),
    ("approach: parallel(duration: cut_in_start):", "approach: serial(duration: cut_in_start):",
     "approach: serial", "parallel(duration"),
    ("    cut_in_start: time with:\n        keep(it in [1s..3s])", "    cut_in_start: time",
     "cut_in_start: time", "needs keep(it in"),
])
def test_out_of_profile_rejected_with_line(tmp_path, old, new, needle, message):
    path = _logical_with(tmp_path, old, new)
    with pytest.raises(ProfileError) as e:
        parse_file(path)
    assert f"{paths.rel(path)}:{_line_of(path, needle)}:" in str(e.value)
    assert message in str(e.value)


def test_derived_cycle_rejected(tmp_path):
    path = _logical_with(tmp_path, "keep(it == 3.5m)", "keep(it == lane_change_time * 1mps)")
    with pytest.raises(ProfileError, match="cycle"):
        parse_file(path)


def test_testcase_rejects_bad_record_and_mixed_extend(tmp_path):
    head = f'import "{LOGICAL.as_posix()}"\n\nextend cut_in_lht:\n'
    bad = _write(tmp_path, "t.osc", head + '    record(min_ttc, unit: furlong, text: "x")\n')
    with pytest.raises(ProfileError, match=rf"{paths.rel(bad)}:4: record\(\) unit"):
        parse_testcase(bad)
    mixed = _write(tmp_path, "m.osc", head + "    keep(ego_speed == 95kph)\n" + '    record(min_ttc, text: "x")\n')
    with pytest.raises(ProfileError, match="not both"):
        parse_file(mixed)
