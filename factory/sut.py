"""Mock-SUT measurement runs (sut/*.yaml) for gate-valid concretes, and the per-class verdict."""
from pathlib import Path

from . import miniyaml
from .esmini import measures, run_parallel, scene, simulate

IMPACT_TOL_MPS = 0.1


def load_sut(name):
    sut = miniyaml.loads(Path("sut", f"{name}.yaml").read_text(encoding="utf-8"))
    if not isinstance(sut, dict) or sut.get("name") != name or not sut.get("controller") or \
            not isinstance(sut.get("properties"), dict):
        raise miniyaml.YamlError(f"sut/{name}.yaml needs name: {name}, controller and properties")
    return sut


def verdict(cls, m, reference):
    """FAIL/PASS against the class expectation (gate.CLASS_EXPECTATION)."""
    if cls in ("preventable_r157", "cc_driver"):
        return "FAIL" if m["collision"] else "PASS"
    ref = reference["impact_speed_mps"] or 0.0
    return "FAIL" if m["collision"] and m["impact_speed_mps"] > ref + IMPACT_TOL_MPS else "PASS"


def measure(template: Path, sc, concretes, sut_names, gate_by_id):
    """Returns ({sut: {id: measures + verdict}}, {sut: {id: trajectories}}); F11 artefacts are flagged, not discarded."""
    suts = {n: load_sut(n) for n in sut_names}
    geo = scene(template)["vehicles"]
    jobs = [(n, c) for n in sut_names for c in concretes]
    trajs = run_parallel(lambda j: simulate(template, sc, j[1]["values"], suts[j[0]]), jobs)
    results, rows = {n: {} for n in sut_names}, {n: {} for n in sut_names}
    for (n, c), r in zip(jobs, trajs):
        g = gate_by_id[c["id"]]
        m = measures(geo, r)
        m["verdict"] = verdict(g["class"], m, g["reference"])
        results[n][c["id"]] = m
        rows[n][c["id"]] = r
    return results, rows
