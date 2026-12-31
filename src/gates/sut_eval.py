"""Mock-SUT verdict per gate-valid concrete against its R157 expectation class (port of factory/sut.py).

- preventable_r157 / cc_driver: FAIL on any collision (R157 §5.2.5.2 / §5.2.7).
- unpreventable: FAIL if the SUT's impact speed exceeds the reference driver's by more than
  sut.impact_tol_mps (R157 §5.2.5.4: mitigate at least as well as the reference driver).
F11 simulator artefacts of SUT runs are flagged in the KPI dict, never discarded.
"""
from pathlib import Path

from src.common.paths import ROOT
from src.common.yamlio import gate, load

AVOID_CLASSES = ("preventable_r157", "cc_driver")


def load_sut(sut_id: str) -> dict:
    path = ROOT / "sut" / f"{sut_id}.yaml"
    sut = load(path)
    if not isinstance(sut, dict) or sut.get("name") != sut_id or not sut.get("controller") or \
            not isinstance(sut.get("properties"), dict):
        raise ValueError(f"{Path('sut', f'{sut_id}.yaml')} needs name: {sut_id}, controller and properties")
    return sut


def verdict(cls: str, kpis: dict, reference: dict, gates: dict) -> str:
    if cls in AVOID_CLASSES:
        return "FAIL" if kpis["collision"] else "PASS"
    ref = reference["impact_speed_mps"] or 0.0
    tol = gate(gates, "sut.impact_tol_mps")
    return "FAIL" if kpis["collision"] and (kpis["impact_speed_mps"] or 0.0) > ref + tol else "PASS"
