"""IR -> ASAM OpenSCENARIO XML 1.3 for esmini, built programmatically with lxml (no template).

- ParameterDeclarations: every IR parameter (SI value) with a ConstraintGroup for its logical range.
- Vehicles are inlined (bbox/performance/axles copied from the esmini catalog) so the file is
  self-contained; LogicFile is the repo-relative xodr path (the runner passes the repo as --path).
- Ego controller: passive = no controller (constant initial speed, SUT-independent validity run,
  collision does not stop the run so the whole observation window is recorded); otherwise the
  ALKS_R157SM_Controller of sut/<id>.yaml with exactly its properties, and a collision stop trigger.
- Each IR phase action becomes an Event started by SimulationTime > phase start.
"""
from __future__ import annotations

from pathlib import Path

from lxml import etree

from src.adapters.base import Adapter
from src.adapters.ir import KeepSpeed, LaneChange, ScenarioIR
from src.adapters.xsd import schema_path
from src.common import yamlio
from src.common.paths import ROOT

OSC_REV = (1, 3)
FILE_DATE = "1970-01-01T00:00:00"      # fixed: no timestamps in hashed content
AUTHOR = "scenario-factory"
# esmini v3.13.0 VehicleCatalog.xosc: Performance and Axles of car_white / car_red
# (BoundingBox lives in ir.CATALOG_BBOX)
PERFORMANCE = {"car_white": {"maxSpeed": 250 / 3.6, "maxDeceleration": 10.0, "maxAcceleration": 5.0},
               "car_red": {"maxSpeed": 70.0, "maxDeceleration": 10.0, "maxAcceleration": 5.0}}
AXLES = {"FrontAxle": {"maxSteering": 0.523598775598, "wheelDiameter": 0.8, "trackWidth": 1.68, "positionX": 2.98,
                       "positionZ": 0.4},
         "RearAxle": {"maxSteering": 0.523598775598, "wheelDiameter": 0.8, "trackWidth": 1.68, "positionX": 0.0,
                      "positionZ": 0.4}}


def _num(x: float) -> str:
    return repr(float(x))


def _el(parent: etree._Element, tag: str, **attrs: object) -> etree._Element:
    return etree.SubElement(parent, tag, {k: (_num(v) if isinstance(v, float) else str(v)) for k, v in attrs.items()})


def _sim_time_trigger(parent: etree._Element, tag: str, name: str, value: float, edge: str) -> None:
    group = _el(_el(parent, tag), "ConditionGroup")
    cond = _el(group, "Condition", name=name, delay=0.0, conditionEdge=edge)
    _el(_el(cond, "ByValueCondition"), "SimulationTimeCondition", value=value, rule="greaterThan")


def _speed_action(parent: etree._Element, speed: float) -> None:
    sa = _el(_el(_el(parent, "PrivateAction"), "LongitudinalAction"), "SpeedAction")
    _el(sa, "SpeedActionDynamics", dynamicsShape="step", dynamicsDimension="time", value=0.0)
    _el(_el(sa, "SpeedActionTarget"), "AbsoluteTargetSpeed", value=speed)


def load_sut(sut_id: str) -> dict:
    return yamlio.load(ROOT / "sut" / f"{sut_id}.yaml")


class XoscEsmini(Adapter):
    name = "xosc_esmini"
    osc_version = "1.3"

    def xsd(self) -> Path:
        return schema_path("OpenSCENARIOv1.3.xsd")

    def emit(self, ir: ScenarioIR) -> bytes:
        ctrl = ir.controller["Ego"]
        sut = load_sut(ctrl["sut"]) if ctrl["variant"] == "sut" else None
        root = etree.Element("OpenSCENARIO")
        _el(root, "FileHeader", revMajor=OSC_REV[0], revMinor=OSC_REV[1], date=FILE_DATE, author=AUTHOR,
            description=f"{ir.family} {ir.concrete_id} ({ir.ir_version}, seed {ir.seed}"
                        f"{', counterfactual ' + ir.counterfactual if ir.counterfactual else ''})")
        decls = _el(root, "ParameterDeclarations")
        for pname, p in sorted(ir.parameters.items()):
            d = _el(decls, "ParameterDeclaration", name=pname, parameterType="double", value=p.value_si)
            if p.range_si is not None:
                group = _el(d, "ConstraintGroup")
                _el(group, "ValueConstraint", rule="greaterOrEqual", value=float(p.range_si[0]))
                _el(group, "ValueConstraint", rule="lessOrEqual", value=float(p.range_si[1]))
        _el(root, "CatalogLocations")
        _el(_el(root, "RoadNetwork"), "LogicFile", filepath=ir.map.xodr_path)
        self._entities(_el(root, "Entities"), ir, sut)
        board = _el(root, "Storyboard")
        self._init(_el(_el(board, "Init"), "Actions"), ir, sut)
        self._story(board, ir)
        self._stop(board, ir, sut)
        return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)

    @staticmethod
    def _entities(parent: etree._Element, ir: ScenarioIR, sut: dict | None) -> None:
        for ent in ir.entities:
            obj = _el(parent, "ScenarioObject", name=ent.name)
            veh = _el(obj, "Vehicle", name=ent.catalog, vehicleCategory="car")
            bb = _el(veh, "BoundingBox")
            _el(bb, "Center", x=ent.bbox.center_x, y=ent.bbox.center_y, z=ent.bbox.center_z)
            _el(bb, "Dimensions", width=ent.bbox.width, length=ent.bbox.length, height=ent.bbox.height)
            _el(veh, "Performance", **PERFORMANCE[ent.catalog])
            axles = _el(veh, "Axles")
            for tag, attrs in AXLES.items():
                _el(axles, tag, **attrs)
            if ent.name == "Ego" and sut is not None:
                c = _el(_el(obj, "ObjectController"), "Controller", name=sut["controller"])
                props = _el(c, "Properties")
                for k, v in sorted(sut["properties"].items()):
                    _el(props, "Property", name=k, value=v)

    @staticmethod
    def _init(parent: etree._Element, ir: ScenarioIR, sut: dict | None) -> None:
        for st in ir.init:
            priv = _el(parent, "Private", entityRef=st.entity)
            pos = _el(_el(_el(priv, "PrivateAction"), "TeleportAction"), "Position")
            _el(pos, "LanePosition", roadId=st.road_id, laneId=st.lane_id, offset=st.offset, s=st.s)
            _speed_action(priv, st.speed_mps)
            if st.entity == "Ego" and sut is not None:
                _el(_el(_el(priv, "PrivateAction"), "ControllerAction"), "ActivateControllerAction",
                    longitudinal="true", lateral="false")

    @staticmethod
    def _story(board: etree._Element, ir: ScenarioIR) -> None:
        speed = {st.entity: st.speed_mps for st in ir.init}
        events: dict[str, list[tuple[str, float, LaneChange | KeepSpeed]]] = {}
        for ph in ir.phases:
            for a in ph.actions:
                if isinstance(a, KeepSpeed):
                    if a.speed_mps == speed[a.entity]:
                        continue  # already at that speed: no event needed
                    speed[a.entity] = a.speed_mps
                events.setdefault(a.entity, []).append((ph.name, ph.start_s, a))
        if not events:
            return
        act = _el(_el(board, "Story", name="Story"), "Act", name="Act")
        for entity in sorted(events):
            mg = _el(act, "ManeuverGroup", maximumExecutionCount=1, name=f"{entity}Group")
            _el(_el(mg, "Actors", selectTriggeringEntities="false"), "EntityRef", entityRef=entity)
            man = _el(mg, "Maneuver", name=f"{entity}Maneuver")
            for phase, start, a in events[entity]:
                name = f"{phase}_{entity}_{a.kind}"
                ev = _el(man, "Event", name=name, priority="override", maximumExecutionCount=1)
                action = _el(ev, "Action", name=name)
                if isinstance(a, LaneChange):
                    lc = _el(_el(_el(action, "PrivateAction"), "LateralAction"), "LaneChangeAction")
                    _el(lc, "LaneChangeActionDynamics", dynamicsShape=a.shape, value=a.duration_s,
                        dynamicsDimension="time")
                    _el(_el(lc, "LaneChangeTarget"), "AbsoluteTargetLane", value=a.target_lane_id)
                else:
                    _speed_action(action, a.speed_mps)
                _sim_time_trigger(ev, "StartTrigger", f"{name}_start", start, "rising")
        _sim_time_trigger(act, "StartTrigger", "ActStart", 0.0, "none")

    @staticmethod
    def _stop(board: etree._Element, ir: ScenarioIR, sut: dict | None) -> None:
        _sim_time_trigger(board, "StopTrigger", "TimeUp", ir.stop_time_s, "rising")
        if sut is None:
            return
        stop = board.find("StopTrigger")
        cond = _el(_el(stop, "ConditionGroup"), "Condition", name="Collision", delay=0.0, conditionEdge="rising")
        bec = _el(cond, "ByEntityCondition")
        _el(_el(bec, "TriggeringEntities", triggeringEntitiesRule="any"), "EntityRef", entityRef="Ego")
        _el(_el(_el(bec, "EntityCondition"), "CollisionCondition"), "EntityRef", entityRef="Target")
