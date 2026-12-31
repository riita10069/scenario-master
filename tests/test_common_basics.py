"""src.common: deterministic hashing / YAML dump, exit codes, manifest ↔ taxonomy references."""
from src.common.exits import CREDENTIAL_STALE, ExitCode
from src.common.hashing import canonical_json, sha256_json
from src.common.paths import ROOT, manifest_path
from src.common.units import to_si
from src.common.yamlio import dump, load, loads


def test_canonical_json_is_order_independent():
    assert canonical_json({"b": 1, "a": "車"}) == '{"a":"車","b":1}'.encode()
    assert sha256_json({"a": 1, "b": 2}) == sha256_json({"b": 2, "a": 1})


def test_yaml_dump_roundtrip_sorted():
    text = dump({"z": 1, "a": [2, 1]})
    assert text == "a:\n- 2\n- 1\nz: 1\n" and loads(text) == {"a": [2, 1], "z": 1}


def test_exit_codes_and_units():
    assert [int(c) for c in ExitCode] == [0, 1, 2, 3, 4, 5] and CREDENTIAL_STALE == 5
    assert to_si(36, "kph") == 10.0


def test_manifest_refs_exist_in_taxonomy():
    m = load(manifest_path("highway/cut_in_lht"))
    tags = load(ROOT / "taxonomy" / "tags.yaml")["tags"]
    odd = load(ROOT / "taxonomy" / "odd.yaml")["attributes"]
    assert set(m["tags"]) <= set(tags)
    assert all(o["value"] in odd[o["attribute"]]["values"] for o in m["odd"])
    assert sum(c["weight"] for c in m["exposure"]["cells"]) == 1.0
    assert m["safety_case"] == ["S-HW-03", "S-HW-11", "S-HW-19", "S-HW-26"]
