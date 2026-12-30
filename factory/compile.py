"""Concrete DSL values (SI) -> ASAM OpenSCENARIO XML 1.x for esmini.

The XML side is a hand-validated, parameterised template (ParameterDeclarations); this module
binds concrete values through the BINDING table, derives SimDuration from the DSL phases, swaps
the Ego controller and makes resource paths absolute.

Controller variants:
- passive: Ego has no controller and keeps its initial speed (SUT-independent validity run).
  The collision stop trigger is removed too: the passive Ego is a ghost observer, so a
  collision must not truncate the observation window.
- SUT: the Ego ObjectController becomes `controller` with exactly the given properties.
"""
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

from .profile_parser import phase_duration


@lru_cache(maxsize=None)
def geometry(template: Path):
    """Catalog bounding boxes of Ego/Target relative to their esmini reference point (rear axle)."""
    root = ET.parse(template).getroot()
    cat_dir = template.parent / root.find("CatalogLocations/VehicleCatalog/Directory").get("path")
    vehicles = {v.get("name"): v for v in ET.parse(cat_dir / "VehicleCatalog.xosc").getroot().iter("Vehicle")}
    out = {}
    for obj in root.iter("ScenarioObject"):
        v = vehicles[obj.find("CatalogReference").get("entryName")]
        cx = float(v.find("BoundingBox/Center").get("x"))
        dim = v.find("BoundingBox/Dimensions")
        length, width = float(dim.get("length")), float(dim.get("width"))
        out[obj.get("name")] = {"front": cx + length / 2, "rear": length / 2 - cx, "width": width, "length": length}
    return out


def bumper_to_ref(template: Path):
    """Reference-point distance minus bumper gap: Ego front overhang + Target rear overhang."""
    g = geometry(template)
    return g["Ego"]["front"] + g["Target"]["rear"]


# XML ParameterDeclaration -> value from the full SI assignment (template units: km/h, m, s)
BINDING = {
    "EgoSpeedKmh": lambda v, sc, tpl: v["ego_speed"] * 3.6,
    "TargetSpeedKmh": lambda v, sc, tpl: v["cut_in_speed"] * 3.6,
    "TargetGap": lambda v, sc, tpl: v["initial_gap"] + bumper_to_ref(tpl),   # dx0 is bumper-to-bumper
    "CutInTime": lambda v, sc, tpl: v["cut_in_start"],
    "CutInDuration": lambda v, sc, tpl: v["lane_change_time"],
    "SimDuration": lambda v, sc, tpl: phase_duration(sc, v),
}


def xml_parameters(template, sc, values):
    return {name: fn(values, sc, template) for name, fn in BINDING.items()}


def template_param(template: Path, name):
    root = ET.parse(template).getroot()
    return float(next(p for p in root.iter("ParameterDeclaration") if p.get("name") == name).get("value"))


def compile_xosc(template: Path, sc, values, sut, out: Path):
    """Write the esmini scenario for one concrete; `sut` is None (passive) or a sut/*.yaml dict."""
    tree = ET.parse(template)
    root = tree.getroot()
    decls = {p.get("name"): p for p in root.iter("ParameterDeclaration")}
    for name, v in xml_parameters(template, sc, values).items():
        decls[name].set("value", f"{v:.6g}")
    for el in root.iter():
        for attr in ("filepath", "path"):
            if el.get(attr) and not Path(el.get(attr)).is_absolute():
                el.set(attr, str((template.parent / el.get(attr)).resolve()))
    ego = root.find("Entities/ScenarioObject[@name='Ego']")
    oc = ego.find("ObjectController")
    if sut is None:
        ego.remove(oc)
        for priv in root.iter("Private"):
            if priv.get("entityRef") == "Ego":
                for action in [a for a in priv if a.find("ControllerAction") is not None]:
                    priv.remove(action)
        stop = root.find("Storyboard/StopTrigger")
        for group in [g for g in stop if g.find(".//CollisionCondition") is not None]:
            stop.remove(group)
    else:
        ctrl = oc.find("Controller")
        ctrl.set("name", sut["controller"])
        props = ctrl.find("Properties")
        for p in list(props):
            props.remove(p)
        for k, v in sut["properties"].items():
            ET.SubElement(props, "Property", name=k, value=str(v))
    out.parent.mkdir(parents=True, exist_ok=True)
    tree.write(out, encoding="UTF-8", xml_declaration=True)
    return out
