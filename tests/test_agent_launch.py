"""agent/launch.py: artifact path allow-list, final-JSON extraction, pseudonymisation."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("launch", ROOT / "agent" / "launch.py")
launch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(launch)


@pytest.mark.parametrize("rel,ok", [
    ("evidence/requests/REQ-41/report.json", True),
    ("evidence/index.jsonl", True),
    ("library/highway/cut_in_lht/concrete/REQ-41-c001.osc", True),
    ("coverage/SUMMARY.md", True),
    ("evidence/requests/REQ-42/report.json", False),
    ("src/cli.py", False),
    (".github/workflows/gate.yml", False),
    ("library/../src/cli.py", False),
    ("/etc/passwd", False),
])
def test_allowed(rel: str, ok: bool) -> None:
    assert launch.allowed(rel, "REQ-41") is ok


def test_final_json_takes_last_object_with_req_id() -> None:
    text = 'ログ {"x": 1}\n結果:\n{"req_id": "REQ-41", "publish": {"exit_code": 5, "pr_url": null}}\n'
    assert launch.final_json(text)["publish"]["exit_code"] == 5
    with pytest.raises(SystemExit):
        launch.final_json('{"x": 1}')


def test_pseudonymise_whole_words_only() -> None:
    assert launch.pseudonymise("E2E と ProPilot、E2Ex") == "SUT-A と PRODUCT-X、E2Ex"
