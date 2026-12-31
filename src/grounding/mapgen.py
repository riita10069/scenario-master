"""Deterministic OpenDRIVE 1.6 writer for `maps/highway_lht_2lane.xodr` (`python -m src map gen`).

One straight road (id 1, 3000 m, rule="LHT"). Each direction, from the median outwards:
lane ±1 border 0.5 m (the two together form the 1.0 m median border), ±2 overtaking lane
3.5 m, ±3 travel lane 3.5 m, ±4 shoulder 2.5 m. Positive lanes travel +s (LHT).

Road marks sit on the outer edge of their lane: ±1 solid (median-side edge line),
±2 broken (lane line between overtaking and travel lane), ±3 solid (outer edge line).
Mark widths are 0.15 m 【仮定】 (a typical 区画線 width; map geometry, not a gate threshold).

The bytes depend only on the constants below (no dates, fixed attribute order), so CI can
regenerate the map and compare hashes. `validate()` checks the result against the
OpenDRIVE 1.6 core XSD fetched by scripts/bootstrap.sh (sha256-pinned in scripts/schemas.sha256).
"""
from dataclasses import dataclass
from pathlib import Path

from lxml import etree

from src.common.hashing import sha256_file
from src.common.paths import ROOT

MAP_PATH = ROOT / "maps" / "highway_lht_2lane.xodr"
SCHEMA_DIR = ROOT / ".cache" / "schemas"
SCHEMA_PINS = ROOT / "scripts" / "schemas.sha256"
CORE_XSD = "OpenDRIVE_1.6/opendrive_16_core.xsd"

MAP_NAME = "highway_lht_2lane"
ROAD_ID = 1
ROAD_LENGTH_M = 3000.0
SPEED_LIMIT_KPH = 120.0       # 道交法 §22-1 sign-designated expressway sections (F8 upper bound)
MARK_WIDTH_M = 0.15


@dataclass(frozen=True)
class LaneSpec:
    index: int                # |lane id|; the sign gives the side
    type: str
    width_m: float
    mark: str                 # roadMark type on the outer edge ("none" = no mark)


LANES = (
    LaneSpec(1, "border", 0.5, "solid"),
    LaneSpec(2, "driving", 3.5, "broken"),
    LaneSpec(3, "driving", 3.5, "solid"),
    LaneSpec(4, "shoulder", 2.5, "none"),
)


def _num(x: float) -> str:
    return f"{x:g}"


def _lane(parent: etree._Element, lane_id: int, spec: LaneSpec) -> None:
    lane = etree.SubElement(parent, "lane", id=str(lane_id), type=spec.type, level="false")
    etree.SubElement(lane, "link")
    etree.SubElement(lane, "width", sOffset="0", a=_num(spec.width_m), b="0", c="0", d="0")
    mark = {"sOffset": "0", "type": spec.mark, "weight": "standard", "color": "standard",
            "width": _num(MARK_WIDTH_M if spec.mark != "none" else 0.0), "laneChange": "both"}
    if spec.mark == "solid":
        mark["laneChange"] = "none"
    etree.SubElement(lane, "roadMark", mark)


def build() -> bytes:
    """The map as UTF-8 bytes (pretty-printed, trailing newline)."""
    root = etree.Element("OpenDRIVE")
    half_width = sum(spec.width_m for spec in LANES)
    etree.SubElement(root, "header", revMajor="1", revMinor="6", name=MAP_NAME, version="1",
                     north=_num(half_width), south=_num(-half_width), east=_num(ROAD_LENGTH_M), west="0",
                     vendor="A-sha scenario factory")
    road = etree.SubElement(root, "road", name="expressway_main", length=_num(ROAD_LENGTH_M), id=str(ROAD_ID),
                            junction="-1", rule="LHT")
    etree.SubElement(road, "link")
    rtype = etree.SubElement(road, "type", s="0", type="motorway")
    etree.SubElement(rtype, "speed", max=_num(SPEED_LIMIT_KPH), unit="km/h")
    plan = etree.SubElement(road, "planView")
    geom = etree.SubElement(plan, "geometry", s="0", x="0", y="0", hdg="0", length=_num(ROAD_LENGTH_M))
    etree.SubElement(geom, "line")
    etree.SubElement(road, "elevationProfile")
    etree.SubElement(road, "lateralProfile")
    lanes = etree.SubElement(road, "lanes")
    etree.SubElement(lanes, "laneOffset", s="0", a="0", b="0", c="0", d="0")
    section = etree.SubElement(lanes, "laneSection", s="0", singleSide="false")
    left = etree.SubElement(section, "left")
    for spec in sorted(LANES, key=lambda x: -x.index):
        _lane(left, spec.index, spec)
    center = etree.SubElement(etree.SubElement(section, "center"), "lane", id="0", type="none", level="false")
    etree.SubElement(center, "link")
    etree.SubElement(center, "roadMark", sOffset="0", type="none", weight="standard", color="standard",
                     width="0", laneChange="none")
    right = etree.SubElement(section, "right")
    for spec in LANES:
        _lane(right, -spec.index, spec)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def write(path: Path = MAP_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(build())
    return path


def schema_pins() -> dict[str, str]:
    """{path under .cache/schemas: sha256} from scripts/schemas.sha256 (`shasum -a 256 -c` format)."""
    pins = {}
    for line in SCHEMA_PINS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, name = line.split(maxsplit=1)
            pins[name.strip()] = digest
    return pins


def schema_path() -> Path | None:
    """Core XSD if every pinned OpenDRIVE 1.6 file is present and matches its pin; None if not fetched."""
    pins = {n: d for n, d in schema_pins().items() if n.startswith("OpenDRIVE_1.6/")}
    if not all((SCHEMA_DIR / n).is_file() for n in pins):
        return None
    bad = sorted(n for n, d in pins.items() if sha256_file(SCHEMA_DIR / n) != d)
    if bad:
        raise ValueError(f"OpenDRIVE XSD sha256 mismatch: {bad} (re-run scripts/bootstrap.sh)")
    return SCHEMA_DIR / CORE_XSD


def validate(data: bytes, xsd: Path) -> list[str]:
    """XSD errors as 'line N: message' (empty = valid)."""
    schema = etree.XMLSchema(etree.parse(str(xsd)))
    if schema.validate(etree.fromstring(data)):
        return []
    return [f"line {e.line}: {e.message}" for e in schema.error_log]
