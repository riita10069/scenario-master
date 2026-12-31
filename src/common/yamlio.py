"""PyYAML safe load and deterministic dump; gates.yaml accessor."""
from pathlib import Path
from typing import Any

import yaml


def loads(text: str) -> Any:
    return yaml.safe_load(text)


def load(path: Path | str) -> Any:
    return loads(Path(path).read_text(encoding="utf-8"))


def dump(obj: Any) -> str:
    """Sorted keys, block style, Unicode kept: identical input gives identical bytes."""
    return yaml.safe_dump(obj, sort_keys=True, allow_unicode=True, default_flow_style=False, width=1000)


def dump_file(path: Path | str, obj: Any) -> None:
    Path(path).write_text(dump(obj), encoding="utf-8")


def gate(gates: dict, key: str) -> Any:
    """Threshold value of a dotted gates.yaml key, e.g. gate(g, "l1.road_margin_m")."""
    node: Any = gates
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            raise KeyError(f"gates.yaml has no '{key}'")
        node = node[part]
    if not isinstance(node, dict) or "value" not in node:
        raise KeyError(f"gates.yaml '{key}' is not a threshold entry")
    return node["value"]
