"""R157 expectation classes of gate-valid concretes (port of factory/gate.py; not pass/fail).

- preventable_r157: R157 §5.2.5.2 (a)(b)(c) all hold -> the system shall avoid the collision.
- cc_driver: (a)-(c) fail but the R157 Annex 3 performance model 1 (esmini ALKS_R157SM_Controller,
  model=ReferenceDriver, default parameters; sut/reference.yaml) avoids it -> at least C&C driver (§5.2.7).
- unpreventable: the reference driver collides -> mitigate (impact speed <= reference), no deactivation
  (§5.2.5.4).
The lane-intrusion kinematics (t_int, t_vis, ttc_int) come from src.grounding.l1.kinematics.
"""
from src.common.yamlio import gate

CLASS_EXPECTATION = {
    "preventable_r157": ("衝突しないこと", "R157 §5.2.5.2"),
    "cc_driver": ("衝突しないこと（C&C ドライバー以上）", "R157 §5.2.7 / Annex 3 PM1"),
    "unpreventable": ("被害軽減（衝突速度 ≤ 基準ドライバー）・非作動にしない", "R157 §5.2.5.4"),
}
REFERENCE_SUT = "reference"


def r157_conditions(values: dict, kin: dict, gates: dict) -> dict:
    """R157 §5.2.5.2 (a)(b)(c) with their numbers (gates.yaml r157.*)."""
    visible = gate(gates, "r157.visible_s")
    thr = values["rel_speed"] / (2 * gate(gates, "r157.decel_mps2")) + gate(gates, "r157.ttc_add_s")
    vis = kin["t_int"] - kin["t_vis"]
    return {
        "a": {"ok": values["rel_speed"] > 0, "detail": f"一定速度で自車より {values['rel_speed'] * 3.6:.0f} km/h 遅い"},
        "b": {"ok": vis >= visible, "detail": f"横移動の可視時間 {vis:.2f}s（≥ {visible:g}s）"},
        "c": {"ok": kin["ttc_int"] > thr, "detail": f"TTC_LaneIntrusion {kin['ttc_int']:.2f}s（> {thr:.2f}s）"},
    }


def classify(conditions: dict, reference_kpis: dict) -> str:
    if all(x["ok"] for x in conditions.values()):
        return "preventable_r157"
    return "unpreventable" if reference_kpis["collision"] else "cc_driver"
