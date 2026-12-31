"""Hash-chained run ledger `evidence/index.jsonl`.

One JSON line per accepted run: {seq, request_id, family, manifest_sha256, prev_chain_sha256, chain_sha256,
recorded_at}. The content hash covers every field except `recorded_at` and `chain_sha256`; the chain hash
covers the content hash, the previous chain hash and `recorded_at`, so editing any line (including its date)
or any manifest breaks every later link.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from src.common.hashing import sha256_file, sha256_json
from src.common.paths import evidence_dir, rel, request_dir

GENESIS = "0" * 64
CONTENT_FIELDS = ("seq", "request_id", "family", "manifest_sha256", "prev_chain_sha256")


def index_path() -> Path:
    return evidence_dir() / "index.jsonl"


def manifest_file(request_id: str) -> Path:
    return request_dir(request_id) / "manifest.json"


def content_sha256(record: dict) -> str:
    return sha256_json({k: record[k] for k in CONTENT_FIELDS})


def chain_sha256(record: dict) -> str:
    return sha256_json({"content_sha256": content_sha256(record), "prev_chain_sha256": record["prev_chain_sha256"],
                        "recorded_at": record["recorded_at"]})


def read(path: Path | None = None) -> list[dict]:
    p = path or index_path()
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def append(request_id: str, family: str, path: Path | None = None, recorded_at: str | None = None) -> dict:
    """Append the current manifest of `request_id` to the chain and return the new record."""
    p = path or index_path()
    records = read(p)
    rec = {"seq": len(records) + 1, "request_id": request_id, "family": family,
           "manifest_sha256": sha256_file(manifest_file(request_id)),
           "prev_chain_sha256": records[-1]["chain_sha256"] if records else GENESIS,
           "recorded_at": recorded_at or datetime.now(timezone.utc).replace(microsecond=0).isoformat()}
    rec["chain_sha256"] = chain_sha256(rec)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n")
    return rec


def verify_chain(path: Path | None = None) -> list[str]:
    """Problems (Japanese) of the chain itself and of the latest manifest of every request."""
    records = read(path)
    problems, prev, latest = [], GENESIS, {}
    for i, rec in enumerate(records, start=1):
        if rec.get("seq") != i:
            problems.append(f"index.jsonl {i} 行目: seq {rec.get('seq')} が連番ではありません")
        if rec.get("prev_chain_sha256") != prev:
            problems.append(f"index.jsonl {i} 行目: prev_chain_sha256 が直前の chain_sha256 と一致しません")
        if rec.get("chain_sha256") != chain_sha256(rec):
            problems.append(f"index.jsonl {i} 行目: chain_sha256 が内容と一致しません（改ざん）")
        prev = rec.get("chain_sha256", "")
        latest[rec["request_id"]] = rec
    for req_id, rec in sorted(latest.items()):
        mf = manifest_file(req_id)
        if not mf.exists():
            problems.append(f"{rel(mf)} がありません")
        elif sha256_file(mf) != rec["manifest_sha256"]:
            problems.append(f"{rel(mf)}: index.jsonl の manifest_sha256 と一致しません（改ざん）")
    return problems


def latest_records(path: Path | None = None) -> dict[str, dict]:
    """request_id -> its latest ledger record."""
    out: dict[str, dict] = {}
    for rec in read(path):
        out[rec["request_id"]] = rec
    return out
