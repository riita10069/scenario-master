"""L2: XML schema validation of adapter output (lxml). Schemas are fetched by scripts/bootstrap.sh
into .cache/schemas/ with pinned sha256 (scripts/schemas.sha256); they are not vendored (ASAM licence)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol

from lxml import etree

from src.common.paths import ROOT

SCHEMA_DIR = ROOT / ".cache" / "schemas"
SOURCE = "ASAM OpenSCENARIO XML {version} XSD (esmini v3.13.0 resources/schema, sha256-pinned)"


class _Emitter(Protocol):
    name: str
    osc_version: str

    def xsd(self) -> Path: ...


def schema_path(name: str) -> Path:
    return SCHEMA_DIR / name


@lru_cache(maxsize=None)
def _schema(xsd_path: Path) -> etree.XMLSchema:
    if not xsd_path.is_file():
        raise FileNotFoundError(f"{xsd_path} missing: run scripts/bootstrap.sh to fetch the pinned schemas")
    return etree.XMLSchema(etree.parse(str(xsd_path)))


def validate(xml_bytes: bytes, xsd_path: Path) -> list[str]:
    """Schema errors as 'line N: message' (empty list = valid)."""
    schema = _schema(Path(xsd_path).resolve())
    try:
        doc = etree.fromstring(xml_bytes)
    except etree.XMLSyntaxError as e:
        return [f"line {e.lineno}: {e.msg}"]
    if schema.validate(doc):
        return []
    return [f"line {e.line}: {e.message}" for e in schema.error_log]


def l2_rows(concrete_id: str, xml_bytes: bytes, adapter: _Emitter) -> list[dict[str, Any]]:
    """One gate report row for the adapter output of one concrete."""
    errors = validate(xml_bytes, adapter.xsd())
    return [{
        "level": "L2", "check": f"xsd_{adapter.name}", "concrete_id": concrete_id, "passed": not errors,
        "verdict": "pass" if not errors else "reject",
        "detail": f"{adapter.xsd().name} に適合" if not errors else "; ".join(errors),
        "source": SOURCE.format(version=adapter.osc_version),
    }]
