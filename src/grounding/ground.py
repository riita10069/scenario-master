"""Ground the DSL route and lane semantics onto an OpenDRIVE map.

Lane semantics (A社 profile v0, Japanese expressways, left-hand traffic):
- LHT: lanes with positive ids travel +s (OpenDRIVE `rule="LHT"`);
- the travel lane (走行車線) is the outermost driving lane, the overtaking lane (追越車線) the
  driving lane next to the median;
- `lane(side_of: ego, side: right)` means one lane toward the median, `side: left` one lane away.

The do-tree gives the roles: the actor with `lane(side_of: X, ...)` is the target and X the ego;
`along(route: R)` names the DSL road whose keep(it.<attr> ...) requirements select the map road.
"""
import operator
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from src.common.paths import rel
from src.common.yamlio import gate
from src.grounding.xodr import Road, load

ROAD_OPS = {">=": operator.ge, "<=": operator.le, ">": operator.gt, "<": operator.lt, "==": operator.eq}
REQUIRED_RULE = "LHT"


class GroundingError(ValueError):
    """The DSL route/lane requirements cannot be placed on the map (Japanese message)."""


@dataclass(frozen=True)
class Roles:
    ego: str
    target: str
    route: str                       # DSL road name
    side: str                        # "right" | "left": target start lane relative to ego
    ego_speed: dict                  # modifier argument nodes ({"kind": "ref", "name"} | physical)
    target_speed: dict
    gap: dict                        # position(distance:) of the target ahead of ego (bumper-to-bumper)
    lane_change_phase: str           # phase whose end has the target in the ego lane


@dataclass(frozen=True)
class Grounding:
    xodr_path: str                   # repo-relative
    sha256: str
    rule: str
    road_id: int
    lanes: dict[str, int]            # {"ego": id, "target_start": id}
    lane_offset: float               # centre-to-centre distance of the two lanes (m)
    s_range: tuple[float, float]     # s interval on which both lanes are driving lanes
    ego_s0: float
    road_length: float
    min_lanes: int
    mark_width: float                # road mark between the two lanes (m)
    lateral_offsets: dict[str, float]  # initial offset from the lane centre {"ego", "target_start"}

    def as_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["s_range"] = list(self.s_range)
        return d


def arg_value(node: dict, values: dict[str, float]) -> float:
    """SI value of a modifier argument: a parameter reference or a physical literal."""
    return values[node["name"]] if node["kind"] == "ref" else node["si"]


def _modifiers(sc: dict) -> list[tuple[str, str, dict]]:
    """(phase label, actor, modifier) in do-tree order."""
    return [(ph["label"], act["actor"], m) for ph in sc["do"]["members"] for act in ph["members"]
            for m in act["modifiers"]]


def roles(sc: dict) -> Roles:
    mods = _modifiers(sc)
    side_of = [(a, m) for _, a, m in mods if m["modifier"] == "lane" and "side_of" in m["args"]]
    if len(side_of) != 1:
        raise GroundingError("lane(side_of:, side:) を持つ割り込み車両が do ツリーに 1 台だけ必要です")
    target, lane_mod = side_of[0]
    ego = lane_mod["args"]["side_of"]["name"]

    def one(actor: str, name: str, arg: str, pred=lambda m: True) -> tuple[str, dict]:
        found = [(ph, m) for ph, a, m in mods if a == actor and m["modifier"] == name and arg in m["args"] and pred(m)]
        if not found:
            raise GroundingError(f"{actor}.drive() に {name}({arg}:) がありません")
        return found[0][0], found[0][1]["args"]

    _, along = one(ego, "along", "route")
    _, ego_speed = one(ego, "speed", "speed", lambda m: "at" in m["args"])
    _, tgt_speed = one(target, "speed", "speed")
    _, pos = one(target, "position", "distance", lambda m: m["args"]["ahead_of"]["name"] == ego)
    lc_phase, _ = one(target, "lane", "same_as", lambda m: m["args"]["same_as"]["name"] == ego)
    return Roles(ego=ego, target=target, route=along["route"]["name"], side=lane_mod["args"]["side"]["name"],
                 ego_speed=ego_speed["speed"], target_speed=tgt_speed["speed"], gap=pos["distance"],
                 lane_change_phase=lc_phase)


def road_attribute(road: Road, attr: str) -> float | None:
    """Map value of a DSL road attribute (`keep(it.<attr> ...)`); None if the profile does not know it."""
    return {"length": road.length, "min_lanes": float(road.min_lanes)}.get(attr)


def route_issues(constraints: list[dict], road: Road) -> list[str]:
    """Unmet DSL road requirements on one map road (Japanese)."""
    issues = []
    for rc in constraints:
        actual = road_attribute(road, rc["attr"])
        if actual is None or not ROAD_OPS[rc["op"]](actual, rc["value"]):
            issues.append(f"keep({rc['src']}) 不成立 (道路 {road.id}: 実際 {actual})")
    return issues


def _lane_pair(road: Road, side: str) -> tuple[int, int]:
    sign = road.forward_sign
    forward = sorted((i for i, ln in road.sections[0].lanes.items() if i * sign > 0 and ln.type == "driving"),
                     key=abs)
    if len(forward) < 2:
        raise GroundingError(f"道路 {road.id} の進行方向に走行車線が 2 本ありません")
    travel, overtaking = forward[-1], forward[0]
    toward_median = -sign
    if side == "right":
        return travel, travel + toward_median
    return overtaking, overtaking - toward_median


def _s_range(road: Road, lanes: tuple[int, int]) -> tuple[float, float]:
    end = road.sections[0].s
    for sec in road.sections:
        if any(sec.lanes.get(i) is None or sec.lanes[i].type != "driving" for i in lanes):
            break
        end = sec.s_end
    return road.sections[0].s, end


def ground(sc: dict, xodr_path: Path, gates: dict) -> Grounding:
    """Pick the first map road (by id) meeting the route requirements and place ego/target lanes on it."""
    rl = roles(sc)
    net = load(xodr_path)
    constraints = sc["roads"][rl.route]["constraints"]
    issues: list[str] = []
    for road in net.roads.values():
        bad = route_issues(constraints, road) + ([] if road.rule == REQUIRED_RULE else
                                                 [f"道路 {road.id} は rule={road.rule}（{REQUIRED_RULE} が必要）"])
        if bad:
            issues += bad
            continue
        ego, target = _lane_pair(road, rl.side)
        lanes = road.sections[0].lanes
        if lanes.get(target) is None or lanes[target].type != "driving":
            issues.append(f"道路 {road.id}: Ego 車線 {ego} の {rl.side} 側 (lane {target}) が走行車線でない")
            continue
        s_range = _s_range(road, (ego, target))
        return Grounding(
            xodr_path=rel(net.path), sha256=net.sha256, rule=road.rule, road_id=road.id,
            lanes={"ego": ego, "target_start": target},
            lane_offset=(lanes[ego].width + lanes[target].width) / 2, s_range=s_range,
            ego_s0=s_range[0] + gate(gates, "l1.s0_m"), road_length=road.length, min_lanes=road.min_lanes,
            mark_width=lanes[min(ego, target, key=abs)].mark_width,
            lateral_offsets={"ego": 0.0, "target_start": 0.0})
    raise GroundingError(f"route {rl.route} を {rel(net.path)} に割り当てられません: " + "; ".join(issues))
