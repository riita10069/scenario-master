"""`evidence/requests/REQ-n/manifest.json`: sha256 of every input and output of one run plus run metadata."""
import json
import subprocess
from pathlib import Path

from src.common.hashing import sha256_file
from src.common.paths import ROOT, rel, request_dir

MANIFEST = "manifest.json"
LLM_FILES = ("request.yaml", "rationale.md", "validity.yaml", "verdict.yaml")  # written by the AI: inputs
REVIEW_DIRS = ("video",)  # review material for humans (GPU-rendered viewer captures), not evidence


def factory_git_sha() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def write_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def request_outputs(request_id: str) -> list[Path]:
    """Every generated file of the request directory (not the manifest itself, not the LLM-written inputs)."""
    d = request_dir(request_id)
    return sorted(p for p in d.rglob("*") if p.is_file() and p.name != MANIFEST
                  and p.relative_to(d).as_posix() not in LLM_FILES and p.relative_to(d).parts[0] not in REVIEW_DIRS)


def build(request_id: str, meta: dict, inputs: list[Path], outputs: list[Path]) -> dict:
    """meta: family, seed, esmini_version, sut ids, ...; inputs/outputs are hashed by repo-relative path."""
    return {**meta, "request": request_id, "factory_git_sha": factory_git_sha(),
            "inputs": {rel(p): sha256_file(p) for p in sorted(set(inputs))},
            "outputs": {rel(p): sha256_file(p) for p in sorted(set(outputs))}}


def write(request_id: str, manifest: dict) -> Path:
    path = request_dir(request_id) / MANIFEST
    write_json(path, manifest)
    return path


def load(request_id: str) -> dict:
    return json.loads((request_dir(request_id) / MANIFEST).read_text(encoding="utf-8"))


def verify_files(manifest: dict, sections: tuple[str, ...] = ("inputs", "outputs")) -> list[str]:
    """Problems (Japanese): files listed in the manifest that are missing or whose bytes changed."""
    problems = []
    for section in sections:
        for path, digest in sorted(manifest.get(section, {}).items()):
            p = ROOT / path
            if not p.exists():
                problems.append(f"{path}: manifest の {section} にあるファイルがありません")
            elif sha256_file(p) != digest:
                problems.append(f"{path}: sha256 が manifest と一致しません（改ざんまたは未再生成）")
    return problems
