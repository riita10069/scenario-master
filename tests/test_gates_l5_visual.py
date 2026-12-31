"""L5 visual audit: deterministic selection, credential handling and L3/L5 comparison via an injected client."""
import json
from types import SimpleNamespace

import pytest

from src.common.paths import ROOT
from src.common.yamlio import load
from src.gates import l5_visual

GATES = load(ROOT / "profile" / "gates.yaml")
L3 = {"cut_in_visible": True, "target_starts_adjacent_lane": True, "target_ends_in_ego_lane": True,
      "target_ahead_of_ego_at_lane_entry": True, "actors_on_drivable_road": True, "overlap_at_start": False}


class FakeResponses:
    def __init__(self, answer: dict) -> None:
        self.answer, self.calls = answer, []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(output_text=json.dumps(self.answer))


def fake_factory(answer: dict, seen: list):
    def factory(key: str):
        seen.append(key)
        return SimpleNamespace(responses=FakeResponses(answer))
    return factory


def verdict(**over) -> dict:
    return {**L3, "anomalies": [], "overall": "consistent", "confidence": 0.9, **over}


@pytest.fixture
def png(tmp_path):
    p = tmp_path / "c1.png"
    p.write_bytes(b"\x89PNG fake")
    return p


def test_select_is_stratified_capped_and_deterministic():
    cands = [{"id": f"c{i:02d}", "cell_label": f"cell{i % 3}", "l3_passed": i % 4 != 0} for i in range(20)]
    sample = {"rejected_by_l3_max": 2, "valid_per_cell": 1, "max_total": 4}
    picked = l5_visual.select(cands, sample)
    assert picked == l5_visual.select(list(reversed(cands)), sample)
    assert picked == ["c01", "c02", "c03", "c00"]  # one valid per cell (lowest ids), then rejected, cap 4


def test_no_key_records_skipped_no_credentials(png):
    item = [{"id": "c1", "png": png, "title": "t", "l3": L3}]
    res = l5_visual.audit(item, GATES, fake_factory(verdict(), []), env={})
    assert res["status"] == "skipped:no_credentials" and res["records"] == {}


def test_no_l5_flag_skips_without_client(png):
    res = l5_visual.audit([{"id": "c1", "png": png, "title": "t", "l3": L3}], GATES, None, env={"SF_OPENAI_KEY": "k"})
    assert res["status"] == "skipped:--no-l5"


def test_agreement_uses_gates_model_detail_and_strict_schema(png):
    seen: list = []
    factory = fake_factory(verdict(), seen)
    res = l5_visual.audit([{"id": "c1", "png": png, "title": "t", "l3": L3}], GATES, factory,
                          env={"SF_OPENAI_KEY": "secret"})
    assert seen == ["secret"] and res["status"] == "done"
    rec = res["records"]["c1"]
    assert rec["agree"] and rec["model"] == GATES["l5"]["model"]["value"]
    assert rec["prompt_sha256"] == l5_visual.PROMPT_SHA256 and len(rec["image_sha256"]) == 64
    assert res["rows"][0]["verdict"] == "pass"


def test_request_shape(png):
    responses = FakeResponses(verdict())
    l5_visual.ask(SimpleNamespace(responses=responses), png, "t", "m", "original")
    call = responses.calls[0]
    image = call["input"][0]["content"][1]
    assert image["type"] == "input_image" and image["detail"] == "original"
    assert image["image_url"].startswith("data:image/png;base64,")
    fmt = call["text"]["format"]
    assert fmt["type"] == "json_schema" and fmt["strict"] is True
    assert set(fmt["schema"]["required"]) == set(l5_visual.BOOLEANS) | {"anomalies", "overall", "confidence"}


def test_boolean_mismatch_is_disagreement(png):
    res = l5_visual.audit([{"id": "c1", "png": png, "title": "t", "l3": L3}], GATES,
                          fake_factory(verdict(target_ends_in_ego_lane=False), []), env={"SF_OPENAI_KEY": "k"})
    rec = res["records"]["c1"]
    assert not rec["agree"] and rec["mismatches"] == ["target_ends_in_ego_lane"]
    assert res["rows"][0]["verdict"] == "disagreement"


def test_confidence_below_floor_is_disagreement(png):
    floor = GATES["l5"]["confidence_floor"]["value"]
    low = l5_visual.compare(L3, verdict(confidence=floor - 0.01), floor)
    at = l5_visual.compare(L3, verdict(confidence=floor), floor)
    assert low["low_confidence"] and not low["agree"]
    assert at["agree"]
