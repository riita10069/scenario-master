"""L5: visual audit of birdseye PNGs by a vision model (OpenAI Responses API, structured output).

The model only reads the picture and fills a fixed JSON schema; L3 maps the same passive run onto the same
booleans deterministically (l3_intent.booleans). Any boolean mismatch, or a confidence below
l5.confidence_floor, is an L3/L5 disagreement (exit 4, needs_human). Model, image detail, sample and floor
come from gates.yaml l5.*. Credentials: env SF_OPENAI_KEY; absent -> `skipped:no_credentials`.
The client is injected (`client_factory`) so tests run without network.
"""
import base64
import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol

from src.common.hashing import sha256_bytes, sha256_file
from src.common.yamlio import gate

KEY_ENV = "SF_OPENAI_KEY"
BOOLEANS = ("cut_in_visible", "target_starts_adjacent_lane", "target_ends_in_ego_lane",
            "target_ahead_of_ego_at_lane_entry", "actors_on_drivable_road", "overlap_at_start")
SCHEMA: dict = {
    "type": "object",
    "additionalProperties": False,
    "required": [*BOOLEANS, "anomalies", "overall", "confidence"],
    "properties": {
        **{b: {"type": "boolean"} for b in BOOLEANS},
        "anomalies": {"type": "array", "items": {"type": "string"}},
        "overall": {"type": "string", "enum": ["consistent", "inconsistent"]},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
    },
}
PROMPT = """You audit a bird's-eye plot of one simulated highway cut-in scenario (left-hand traffic, Japan).
The plot shows the road from OpenDRIVE, the Ego vehicle (blue) and the Target vehicle (red) as footprints at
t0, at lane-change start and end, and at minimum gap, with a time-coloured trace.
The Ego is PASSIVE (constant speed, no controller) so that scenario validity does not depend on the system under
test: footprints that overlap AFTER the Target has entered the Ego lane are the expected sign of a critical cut-in,
not an anomaly. Overlap at t0, before the lane change, is an anomaly.
Judge ONLY from the picture. Answer every field:
- cut_in_visible: the Target visibly changes lane.
- target_starts_adjacent_lane: at t0 the Target is in the lane next to the Ego's lane (same direction).
- target_ends_in_ego_lane: at the end the Target is in the Ego's lane.
- target_ahead_of_ego_at_lane_entry: when the Target enters the Ego's lane it is in front of the Ego.
- actors_on_drivable_road: both vehicles stay on driving lanes (not shoulder, median or off-road).
- overlap_at_start: the two footprints overlap at t0.
- anomalies: anything physically implausible (teleport, overlap, off-road, reversed travel); empty if none.
- overall: "consistent" if the picture shows a plausible cut-in in front of the Ego, else "inconsistent".
- confidence: 0..1, your confidence in the booleans.
Scenario: """
PROMPT_SHA256 = sha256_bytes(PROMPT.encode("utf-8"))


class ResponsesClient(Protocol):
    """The subset of `openai.OpenAI` used here: `client.responses.create(...)` returning `.output_text`."""
    responses: Any


ClientFactory = Callable[[str], ResponsesClient]


def openai_client(api_key: str) -> ResponsesClient:
    from openai import OpenAI
    return OpenAI(api_key=api_key)


def select(candidates: list[dict], sample: dict) -> list[str]:
    """candidates: [{id, cell_label, l3_passed}] of concretes with a passive run -> concrete ids to audit.

    valid_per_cell L3-valid concretes per cell (lowest ids), then up to rejected_by_l3_max L3-rejected ones,
    capped at max_total. Deterministic for the same candidates.
    """
    picked: list[str] = []
    per_cell: dict[str, int] = {}
    for c in sorted(candidates, key=lambda c: c["id"]):
        if c["l3_passed"] and per_cell.get(c["cell_label"], 0) < sample["valid_per_cell"]:
            per_cell[c["cell_label"]] = per_cell.get(c["cell_label"], 0) + 1
            picked.append(c["id"])
    rejected = sorted(c["id"] for c in candidates if not c["l3_passed"])[:sample["rejected_by_l3_max"]]
    return (picked + rejected)[:sample["max_total"]]


def ask(client: ResponsesClient, png: Path, title: str, model: str, detail: str) -> dict:
    image = base64.b64encode(png.read_bytes()).decode("ascii")
    resp = client.responses.create(
        model=model,
        input=[{"role": "user", "content": [
            {"type": "input_text", "text": PROMPT + title},
            {"type": "input_image", "image_url": f"data:image/png;base64,{image}", "detail": detail},
        ]}],
        text={"format": {"type": "json_schema", "name": "l5_birdseye_audit", "schema": SCHEMA, "strict": True}},
    )
    return json.loads(resp.output_text)


def compare(l3: dict[str, bool], verdict: dict, floor: float) -> dict:
    mismatches = sorted(b for b in BOOLEANS if bool(verdict[b]) != bool(l3[b]))
    low = verdict["confidence"] < floor
    return {"mismatches": mismatches, "low_confidence": low, "agree": not mismatches and not low}


def audit(items: list[dict], gates: dict, client_factory: ClientFactory | None = openai_client,
          env: dict[str, str] | None = None) -> dict:
    """items: [{id, png, title, l3}] -> {status, records:{id: record}, rows}.

    status: "done" | "skipped:no_credentials" | "skipped:--no-l5" (client_factory None).
    """
    if client_factory is None:
        return {"status": "skipped:--no-l5", "records": {}, "rows": []}
    key = (os.environ if env is None else env).get(KEY_ENV)
    if not key:
        return {"status": "skipped:no_credentials", "records": {}, "rows": []}
    client = client_factory(key)
    model, detail = gate(gates, "l5.model"), gate(gates, "l5.detail")
    floor = gate(gates, "l5.confidence_floor")
    source = gates["l5"]["model"]["source"]
    records, rows = {}, []
    for it in sorted(items, key=lambda i: i["id"]):
        verdict = ask(client, it["png"], it["title"], model, detail)
        cmp = compare(it["l3"], verdict, floor)
        records[it["id"]] = {"concrete_id": it["id"], "model": model, "detail": detail,
                             "prompt_sha256": PROMPT_SHA256, "image_sha256": sha256_file(it["png"]),
                             "l3": it["l3"], "verdict": verdict, **cmp}
        why = ([f"不一致: {', '.join(cmp['mismatches'])}"] if cmp["mismatches"] else []) + \
              ([f"確信度 {verdict['confidence']:.2f} < {floor:g}"] if cmp["low_confidence"] else [])
        rows.append({"level": "L5", "check": "visual_audit", "concrete_id": it["id"], "passed": cmp["agree"],
                     "verdict": "pass" if cmp["agree"] else "disagreement",
                     "detail": "; ".join(why) or f"L3 と一致（{verdict['overall']}, 確信度 {verdict['confidence']:.2f}）",
                     "source": source})
    return {"status": "done", "records": records, "rows": rows}
