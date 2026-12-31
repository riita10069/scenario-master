"""maps/highway_lht_2lane.xodr: deterministic bytes, OpenDRIVE 1.6 XSD, reader facts, esmini/odrplot smoke."""
import csv
import os
import subprocess
from pathlib import Path

import pytest

from src.grounding import mapgen
from src.grounding.xodr import load

ESMINI_BIN = Path(os.environ.get("ESMINI_BIN", mapgen.ROOT / ".esmini" / "bin"))
SMOKE_XOSC = """<?xml version="1.0" encoding="UTF-8"?>
<OpenSCENARIO>
  <FileHeader revMajor="1" revMinor="3" date="2026-01-01T00:00:00" description="map smoke" author="test"/>
  <ParameterDeclarations/>
  <CatalogLocations/>
  <RoadNetwork><LogicFile filepath="{xodr}"/></RoadNetwork>
  <Entities>
    <ScenarioObject name="Ego">
      <Vehicle name="car" vehicleCategory="car">
        <Performance maxSpeed="70" maxAcceleration="5" maxDeceleration="10"/>
        <BoundingBox><Center x="1.4" y="0" z="0.75"/><Dimensions width="2" length="5.04" height="1.5"/></BoundingBox>
        <Axles>
          <FrontAxle maxSteering="0.5" wheelDiameter="0.8" trackWidth="1.68" positionX="2.98" positionZ="0.4"/>
          <RearAxle maxSteering="0" wheelDiameter="0.8" trackWidth="1.68" positionX="0" positionZ="0.4"/>
        </Axles>
        <Properties/>
      </Vehicle>
    </ScenarioObject>
  </Entities>
  <Storyboard>
    <Init><Actions><Private entityRef="Ego">
      <PrivateAction><TeleportAction><Position>
        <LanePosition roadId="1" laneId="3" offset="0" s="50"/>
      </Position></TeleportAction></PrivateAction>
      <PrivateAction><LongitudinalAction><SpeedAction>
        <SpeedActionDynamics dynamicsShape="step" dynamicsDimension="time" value="0"/>
        <SpeedActionTarget><AbsoluteTargetSpeed value="25"/></SpeedActionTarget>
      </SpeedAction></LongitudinalAction></PrivateAction>
    </Private></Actions></Init>
    <StopTrigger><ConditionGroup><Condition name="end" delay="0" conditionEdge="rising">
      <ByValueCondition><SimulationTimeCondition value="2" rule="greaterThan"/></ByValueCondition>
    </Condition></ConditionGroup></StopTrigger>
  </Storyboard>
</OpenSCENARIO>
"""


def test_committed_map_is_the_deterministic_generator_output():
    assert mapgen.build() == mapgen.build()
    assert mapgen.MAP_PATH.read_bytes() == mapgen.build()


def test_map_validates_against_pinned_opendrive_16_xsd():
    xsd = mapgen.schema_path()
    if xsd is None:
        pytest.skip("OpenDRIVE 1.6 XSD not fetched (scripts/bootstrap.sh)")
    assert mapgen.validate(mapgen.build(), xsd) == []


def test_reader_facts():
    net = load(mapgen.MAP_PATH)
    road = net.roads[1]
    assert net.rev == (1, 6)
    assert (road.rule, road.length, road.min_lanes, road.has_successor) == ("LHT", 3000.0, 2, False)
    lanes = road.sections[0].lanes
    assert {i: (ln.type, ln.width) for i, ln in lanes.items() if i > 0} == {
        1: ("border", 0.5), 2: ("driving", 3.5), 3: ("driving", 3.5), 4: ("shoulder", 2.5)}
    assert lanes[1].width + lanes[-1].width == pytest.approx(1.0)        # median border
    assert road.driving_lanes == frozenset({-3, -2, 2, 3})


@pytest.mark.skipif(not (ESMINI_BIN / "esmini").exists(), reason="esmini not installed (set ESMINI_BIN)")
def test_esmini_and_odrplot_load_the_map(tmp_path):
    xosc = tmp_path / "smoke.xosc"
    xosc.write_text(SMOKE_XOSC.format(xodr=mapgen.MAP_PATH), encoding="utf-8")
    subprocess.run([str(ESMINI_BIN / "esmini"), "--headless", "--osc", str(xosc), "--fixed_timestep", "0.05",
                    "--record", "sim.dat"], cwd=tmp_path, check=True, capture_output=True, timeout=60)
    subprocess.run([str(ESMINI_BIN / "dat2csv"), "sim.dat", "--extended"], cwd=tmp_path, check=True,
                   capture_output=True, timeout=60)
    with open(tmp_path / "sim.csv") as f:
        rows = list(csv.DictReader(f, skipinitialspace=True))
    first, last = rows[0], rows[-1]
    assert (int(first["roadId"]), int(first["laneId"])) == (1, 3)
    assert float(first["t"]) == pytest.approx(0.5 + 3.5 + 1.75)          # border + overtaking + half travel lane
    assert float(last["s"]) > float(first["s"])                          # positive lane travels +s (LHT)
    subprocess.run([str(ESMINI_BIN / "odrplot"), str(mapgen.MAP_PATH), "track.csv"], cwd=tmp_path, check=True,
                   capture_output=True, timeout=60)
    assert (tmp_path / "track.csv").stat().st_size > 0
