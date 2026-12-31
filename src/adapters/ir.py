"""Scenario IR "ir/1": the only input of the adapters.

build_ir() turns a parsed logical scenario (src.parser.profile), one concrete SI assignment and the
grounding result (src.grounding.ground) into absolute, simulator-neutral facts: entities with
bounding boxes, initial lane positions and speeds, and timed phases with lane-change / keep-speed
actions taken from the DSL `do serial:` tree. Everything is JSON-serialisable and deterministic.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any, Literal

from src.parser.profile import phases as profile_phases

IR_VERSION = "ir/1"
EGO_ACTOR = "ego"                      # DSL actor name of the vehicle under test
ENTITY_OF_ROLE = {"ego": "Ego", "actor": "Target"}
CATALOG_OF_ENTITY = {"Ego": "car_white", "Target": "car_red"}
LANE_CHANGE_SHAPE = "sinusoidal"       # esmini y = D/2 (1 - cos(pi t / T)); F5/R157 kinematics assume it
INTERVENTIONS = ("no_lane_change",)


@dataclass(frozen=True)
class BBox:
    length: float
    width: float
    height: float
    center_x: float
    center_y: float
    center_z: float


# Copied from esmini v3.13.0 resources/xosc/Catalogs/Vehicles/VehicleCatalog.xosc (BoundingBox, Performance).
# Reference point = rear axle centre, so center_x is the box centre ahead of it.
CATALOG_BBOX: dict[str, BBox] = {
    "car_white": BBox(length=5.04, width=2.0, height=1.5, center_x=1.4, center_y=0.0, center_z=0.75),
    "car_red": BBox(length=5.04, width=2.0, height=1.5, center_x=1.45, center_y=0.0, center_z=0.75),
}


@dataclass(frozen=True)
class MapRef:
    xodr_path: str
    sha256: str
    rule: str
    road_id: int
    lanes: dict[str, int]


@dataclass(frozen=True)
class Entity:
    name: str
    role: str
    catalog: str
    bbox: BBox


@dataclass(frozen=True)
class InitState:
    entity: str
    road_id: int
    lane_id: int
    s: float
    offset: float
    speed_mps: float


@dataclass(frozen=True)
class LaneChange:
    entity: str
    target_lane_id: int
    duration_s: float
    shape: str = LANE_CHANGE_SHAPE
    kind: Literal["lane_change"] = "lane_change"


@dataclass(frozen=True)
class KeepSpeed:
    entity: str
    speed_mps: float
    kind: Literal["keep_speed"] = "keep_speed"


Action = LaneChange | KeepSpeed


@dataclass(frozen=True)
class Phase:
    name: str
    start_s: float
    duration_s: float
    actions: list[Action]


@dataclass(frozen=True)
class Parameter:
    value_si: float
    unit: str
    range_si: list[float] | None
    derived: bool


@dataclass(frozen=True)
class ScenarioIR:
    family: str
    concrete_id: str
    seed: int
    map: MapRef
    entities: list[Entity]
    init: list[InitState]
    phases: list[Phase]
    stop_time_s: float
    parameters: dict[str, Parameter]
    controller: dict[str, dict[str, str | None]]
    counterfactual: str | None = None
    ir_version: str = IR_VERSION

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def entity(self, name: str) -> Entity:
        return next(e for e in self.entities if e.name == name)


def vehicle_geometry() -> dict[str, dict[str, float]]:
    """Ego/Target overhangs from the esmini reference point: {entity: {front, rear, width, length}}."""
    out = {}
    for name, catalog in CATALOG_OF_ENTITY.items():
        b = CATALOG_BBOX[catalog]
        out[name] = {"front": b.center_x + b.length / 2, "rear": b.length / 2 - b.center_x,
                     "width": b.width, "length": b.length}
    return out


def _value(node: dict[str, Any], values: dict[str, float]) -> float:
    if node["kind"] == "ref":
        return float(values[node["name"]])
    if node["kind"] == "physical":
        return float(node["si"])
    raise ValueError(f"profile v0 value node {node} is not a parameter or physical literal")


def _entity_names(logical: dict[str, Any]) -> dict[str, str]:
    """DSL actor -> IR entity name ("ego" -> Ego, the single other vehicle -> Target)."""
    actors = sorted(logical["actors"])
    others = [a for a in actors if a != EGO_ACTOR]
    if EGO_ACTOR not in actors or len(others) != 1:
        raise ValueError(f"profile v0 IR needs actors 'ego' plus exactly one other vehicle, got {actors}")
    return {EGO_ACTOR: ENTITY_OF_ROLE["ego"], others[0]: ENTITY_OF_ROLE["actor"]}


def build_ir(logical: dict[str, Any], concrete: dict[str, float], grounding: dict[str, Any],
             sut_variant: str | None, *, family: str, concrete_id: str, seed: int) -> ScenarioIR:
    """IR of one concrete. `sut_variant` None/"passive" = Ego without controller, else a sut/*.yaml id."""
    names = _entity_names(logical)
    geo = vehicle_geometry()
    road_id = int(grounding["road_id"])
    lane_of = {"Ego": int(grounding["lanes"]["ego"]), "Target": int(grounding["lanes"]["target_start"])}
    ego_s0 = float(grounding["ego_s0"])
    offset_of = {"Ego": float(grounding["lateral_offsets"]["ego"]),
                 "Target": float(grounding["lateral_offsets"]["target_start"])}
    start = {"Ego": {"s": ego_s0}, "Target": {}}
    phases: list[Phase] = []
    for ph in profile_phases(logical, concrete):
        actions: list[Action] = []
        for member in ph["members"]:
            entity = names[member["actor"]]
            for mod in member["modifiers"]:
                kind, args = mod["modifier"], mod["args"]
                at = args.get("at", {}).get("name")
                if kind == "along":
                    continue  # route binding is resolved by grounding (road_id)
                if kind == "speed" and at == "start":
                    start[entity]["speed"] = _value(args["speed"], concrete)
                elif kind == "speed":
                    speed = _value(args["speed"], concrete)
                    start[entity].setdefault("speed", speed)
                    actions.append(KeepSpeed(entity=entity, speed_mps=speed))
                elif kind == "lane" and at == "start" and "side_of" in args:
                    continue  # the start lane is grounded (lanes.target_start)
                elif kind == "position" and at == "start":
                    ref = names[args["ahead_of"]["name"]]
                    gap = _value(args["distance"], concrete)    # bumper-to-bumper
                    start[entity]["s"] = start[ref]["s"] + gap + geo[ref]["front"] + geo[entity]["rear"]
                elif kind == "lane" and at == "end" and "same_as" in args:
                    actions.append(LaneChange(entity=entity, target_lane_id=lane_of[names[args["same_as"]["name"]]],
                                              duration_s=float(ph["duration_s"])))
                else:
                    raise ValueError(f"modifier {kind}({sorted(args)}) is outside profile v0 IR")
        phases.append(Phase(name=ph["name"], start_s=float(ph["start_s"]), duration_s=float(ph["duration_s"]),
                            actions=actions))
    init = []
    for entity in ("Ego", "Target"):
        st = start[entity]
        if "s" not in st or "speed" not in st:
            raise ValueError(f"{entity}: the do-tree gives no initial position/speed")
        init.append(InitState(entity=entity, road_id=road_id, lane_id=lane_of[entity], s=st["s"],
                              offset=offset_of[entity], speed_mps=st["speed"]))
    parameters = {}
    for name, p in sorted(logical["parameters"].items()):
        rng = [p["min_si"], p["max_si"]] if "min_si" in p else None
        parameters[name] = Parameter(value_si=float(concrete[name]), unit=p["si_unit"], range_si=rng,
                                     derived=name in logical["derived"])
    passive = sut_variant in (None, "passive")
    return ScenarioIR(
        family=family, concrete_id=concrete_id, seed=seed,
        map=MapRef(xodr_path=grounding["xodr_path"], sha256=grounding["sha256"], rule=grounding["rule"],
                   road_id=road_id, lanes={"ego": lane_of["Ego"], "target_start": lane_of["Target"]}),
        entities=[Entity(name=n, role=r, catalog=CATALOG_OF_ENTITY[n], bbox=CATALOG_BBOX[CATALOG_OF_ENTITY[n]])
                  for r, n in ENTITY_OF_ROLE.items()],
        init=init, phases=phases, stop_time_s=sum(p.duration_s for p in phases), parameters=parameters,
        controller={"Ego": {"variant": "passive" if passive else "sut", "sut": None if passive else sut_variant}},
    )


def counterfactual(ir: ScenarioIR, intervention: str) -> ScenarioIR:
    """`no_lane_change`: drop every non-Ego lane change; the Target keeps its start lane."""
    if intervention not in INTERVENTIONS:
        raise ValueError(f"unknown intervention '{intervention}' (supported: {list(INTERVENTIONS)})")
    phases = [Phase(name=p.name, start_s=p.start_s, duration_s=p.duration_s,
                    actions=[a for a in p.actions if not (isinstance(a, LaneChange) and a.entity != "Ego")])
              for p in ir.phases]
    d = ir.to_dict()
    d["phases"] = [asdict(p) for p in phases]
    d["counterfactual"] = intervention
    return ir_from_dict(d)


def with_controller(ir: ScenarioIR, sut_variant: str | None) -> ScenarioIR:
    """Same scenario with another Ego controller variant (passive validity run vs SUT/reference runs)."""
    d = ir.to_dict()
    passive = sut_variant in (None, "passive")
    d["controller"] = {"Ego": {"variant": "passive" if passive else "sut", "sut": None if passive else sut_variant}}
    return ir_from_dict(d)


def _action(d: dict[str, Any]) -> Action:
    return LaneChange(**d) if d["kind"] == "lane_change" else KeepSpeed(**d)


def ir_from_dict(d: dict[str, Any]) -> ScenarioIR:
    if d.get("ir_version") != IR_VERSION:
        raise ValueError(f"unsupported IR version {d.get('ir_version')!r} (expected {IR_VERSION})")
    return ScenarioIR(
        family=d["family"], concrete_id=d["concrete_id"], seed=int(d["seed"]), map=MapRef(**d["map"]),
        entities=[Entity(**{**e, "bbox": BBox(**e["bbox"])}) for e in d["entities"]],
        init=[InitState(**i) for i in d["init"]],
        phases=[Phase(**{**p, "actions": [_action(a) for a in p["actions"]]}) for p in d["phases"]],
        stop_time_s=float(d["stop_time_s"]),
        parameters={k: Parameter(**v) for k, v in sorted(d["parameters"].items())},
        controller=d["controller"], counterfactual=d.get("counterfactual"), ir_version=d["ir_version"],
    )


def ir_to_json(ir: ScenarioIR) -> bytes:
    return (json.dumps(ir.to_dict(), sort_keys=True, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def ir_from_json(data: bytes | str) -> ScenarioIR:
    return ir_from_dict(json.loads(data))


__all__ = ["BBox", "CATALOG_BBOX", "ScenarioIR", "LaneChange", "KeepSpeed", "build_ir", "counterfactual",
           "with_controller", "ir_from_dict", "ir_from_json", "ir_to_json", "vehicle_geometry"]
