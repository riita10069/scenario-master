"""IR construction, counterfactual, xosc_esmini emission and L2 XSD validation."""
from pathlib import Path

import pytest
from lxml import etree

from src.adapters.base import ADAPTERS, get_adapter
from src.adapters.ir import (LaneChange, build_ir, counterfactual, ir_from_json, ir_to_json, vehicle_geometry,
                             with_controller)
from src.adapters.xsd import l2_rows, validate
from src.common import yamlio
from src.common.paths import ROOT
from src.grounding.ground import ground
from src.parser.profile import derive, load_logical

FAMILY = "highway/cut_in_lht"
LOGICAL = ROOT / "library/highway/cut_in_lht/cut_in_lht.osc"
# demo-baseline families/cut_in_lht/concrete/cut_in_lht-b001.osc (95 kph, 19 kph, 38 m, 1.55 m/s, 2.9 s)
B001_PINS = {"ego_speed": 95 / 3.6, "rel_speed": 19 / 3.6, "initial_gap": 38.0, "lateral_speed": 1.55,
             "cut_in_start": 2.9}


def make_ir(sut_variant: str | None = None):
    _, sc = load_logical(LOGICAL)
    g = ground(sc, ROOT / "maps/highway_lht_2lane.xodr", yamlio.load(ROOT / "profile/gates.yaml")).as_dict()
    return build_ir(sc, derive(sc, B001_PINS), g, sut_variant, family=FAMILY, concrete_id="b001", seed=1), g


def test_build_ir_places_target_by_bumper_gap_and_lane_change_from_phases() -> None:
    ir, g = make_ir()
    geo = vehicle_geometry()
    ego, tgt = ir.init
    assert (ego.entity, ego.lane_id, ego.s) == ("Ego", g["lanes"]["ego"], g["ego_s0"])
    assert tgt.lane_id == g["lanes"]["target_start"]
    assert tgt.s == pytest.approx(ego.s + 38.0 + geo["Ego"]["front"] + geo["Target"]["rear"])
    assert tgt.speed_mps == pytest.approx((95 - 19) / 3.6)
    lcs = [(p.name, p.start_s, a) for p in ir.phases for a in p.actions if isinstance(a, LaneChange)]
    assert len(lcs) == 1
    name, start, lc = lcs[0]
    assert (name, start, lc.entity, lc.target_lane_id) == ("cut_in", 2.9, "Target", g["lanes"]["ego"])
    assert lc.duration_s == pytest.approx(ir.parameters["lane_change_time"].value_si)
    assert ir.stop_time_s == pytest.approx(sum(p.duration_s for p in ir.phases))
    assert ir.controller == {"Ego": {"variant": "passive", "sut": None}}


def test_ir_json_round_trip_is_byte_stable() -> None:
    ir, _ = make_ir("v3.3")
    data = ir_to_json(ir)
    assert ir_to_json(ir_from_json(data)) == data
    assert ir_from_json(data) == ir


def test_counterfactual_drops_target_lane_change_only() -> None:
    ir, _ = make_ir()
    cf = counterfactual(ir, "no_lane_change")
    assert cf.counterfactual == "no_lane_change"
    assert not [a for p in cf.phases for a in p.actions if isinstance(a, LaneChange)]
    assert [p.name for p in cf.phases] == [p.name for p in ir.phases] and cf.init == ir.init
    with pytest.raises(ValueError):
        counterfactual(ir, "no_brake")


@pytest.mark.parametrize("variant", [None, "v3.3", "reference"])
def test_emit_validates_against_osc13_xsd(variant: str | None) -> None:
    ir, _ = make_ir(variant)
    adapter = get_adapter("xosc_esmini")
    xml = adapter.emit(ir)
    assert validate(xml, adapter.xsd()) == []
    assert adapter.emit(ir) == xml  # deterministic
    row = l2_rows("b001", xml, adapter)[0]
    assert row["passed"] and row["level"] == "L2" and row["concrete_id"] == "b001"


def test_emit_controller_and_constraints() -> None:
    adapter = ADAPTERS["xosc_esmini"]
    passive, _ = make_ir()
    root = etree.fromstring(adapter.emit(passive))
    assert root.find(".//ObjectController") is None
    assert root.find(".//CollisionCondition") is None
    gap = root.find(".//ParameterDeclaration[@name='initial_gap']")
    assert [(c.get("rule"), float(c.get("value"))) for c in gap.iter("ValueConstraint")] == \
        [("greaterOrEqual", 20.0), ("lessOrEqual", 80.0)]
    assert root.find(".//ParameterDeclaration[@name='lane_offset']/ConstraintGroup") is None  # derived: no range
    sut = etree.fromstring(adapter.emit(with_controller(passive, "v3.4")))
    ctrl = sut.find(".//ScenarioObject[@name='Ego']/ObjectController/Controller")
    assert ctrl.get("name") == "ALKS_R157SM_Controller"
    assert {p.get("name"): p.get("value") for p in ctrl.iter("Property")}["lateralTrigDistance"] == "2.0"
    assert sut.find(".//ActivateControllerAction").get("longitudinal") == "true"
    assert sut.find(".//CollisionCondition") is not None


def test_validate_reports_schema_errors() -> None:
    ir, _ = make_ir()
    adapter = get_adapter("xosc_esmini")
    root = etree.fromstring(adapter.emit(ir))
    root.remove(root.find("RoadNetwork"))
    errors = validate(etree.tostring(root), adapter.xsd())
    assert errors and "RoadNetwork" in " ".join(errors)
    row = l2_rows("b001", etree.tostring(root), adapter)[0]
    assert not row["passed"] and row["verdict"] == "reject"


def test_missing_schema_points_to_bootstrap(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="bootstrap"):
        validate(b"<x/>", tmp_path / "absent.xsd")
