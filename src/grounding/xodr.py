"""OpenDRIVE reader: roads, lane sections, lane types/widths/road marks, lengths, links and `rule`."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from lxml import etree

from src.common.hashing import sha256_file


@dataclass(frozen=True)
class Lane:
    id: int
    type: str
    width: float              # width at the start of the lane section (polynomial term a + sOffset 0)
    mark_type: str
    mark_width: float


@dataclass(frozen=True)
class LaneSection:
    s: float
    s_end: float
    lanes: dict[int, Lane]


@dataclass(frozen=True)
class Link:
    element_type: str
    element_id: int
    contact_point: str | None


@dataclass(frozen=True)
class Road:
    id: int
    length: float
    rule: str                 # "RHT" (OpenDRIVE default) or "LHT"
    sections: tuple[LaneSection, ...]
    predecessor: Link | None
    successor: Link | None

    @property
    def has_successor(self) -> bool:
        return self.successor is not None

    @property
    def forward_sign(self) -> int:
        """Sign of the lane ids that travel +s: LHT drives on the left, i.e. positive lanes."""
        return 1 if self.rule == "LHT" else -1

    @property
    def driving_lanes(self) -> frozenset[int]:
        return frozenset(i for sec in self.sections for i, ln in sec.lanes.items() if i != 0 and ln.type == "driving")

    @property
    def min_lanes(self) -> int:
        """Driving lanes in the +s direction, minimum over lane sections."""
        return min(sum(1 for i, ln in sec.lanes.items() if i * self.forward_sign > 0 and ln.type == "driving")
                   for sec in self.sections)


@dataclass(frozen=True)
class RoadNetwork:
    path: Path
    sha256: str
    rev: tuple[int, int]
    roads: dict[int, Road]


def _link(el: etree._Element | None) -> Link | None:
    if el is None:
        return None
    return Link(el.get("elementType"), int(el.get("elementId")), el.get("contactPoint"))


def _lane(el: etree._Element) -> Lane:
    width = el.find("width")
    mark = el.find("roadMark")
    return Lane(id=int(el.get("id")), type=el.get("type"),
                width=float(width.get("a")) if width is not None else 0.0,
                mark_type=mark.get("type") if mark is not None else "none",
                mark_width=float(mark.get("width", "0")) if mark is not None else 0.0)


def _road(el: etree._Element) -> Road:
    length = float(el.get("length"))
    raw = [(float(sec.get("s")), {ln.id: ln for ln in map(_lane, sec.iter("lane"))})
           for sec in el.iterfind("lanes/laneSection")]
    ends = [s for s, _ in raw[1:]] + [length]
    link = el.find("link")
    return Road(id=int(el.get("id")), length=length, rule=el.get("rule", "RHT"),
                sections=tuple(LaneSection(s, e, lanes) for (s, lanes), e in zip(raw, ends)),
                predecessor=_link(link.find("predecessor")) if link is not None else None,
                successor=_link(link.find("successor")) if link is not None else None)


@lru_cache(maxsize=None)
def _load(path: Path) -> RoadNetwork:
    root = etree.parse(str(path)).getroot()
    header = root.find("header")
    roads = {r.id: r for r in map(_road, root.iterfind("road"))}
    return RoadNetwork(path=path, sha256=sha256_file(path),
                       rev=(int(header.get("revMajor")), int(header.get("revMinor"))),
                       roads=dict(sorted(roads.items())))


def load(path: Path | str) -> RoadNetwork:
    return _load(Path(path).resolve())
