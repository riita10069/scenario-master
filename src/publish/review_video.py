"""Review videos for the PR: esmini's own viewer for each evaluated concrete, three runs stacked in sync.

Rows: the passive Ego (is there a hazard?), the baseline SUT and the candidate SUT (what did each do?). Runs that
stop at a collision hold their last frame. Each row keeps the carriageway and esmini's info line (time, Ego speed)
and drops the empty sky. Written to evidence/requests/REQ-n/video/<id>.mp4 for every evaluated concrete, plus an
animated <id>.gif (shown inline in the PR) for the concretes where a SUT failed or the two SUTs disagree. These are
pictures for the human reviewer, not evidence: they are not in manifest.json and verify does not replay them (the
trajectories they show are the hashed ones).
"""
import json
import subprocess
import tempfile
from pathlib import Path

import matplotlib
import yaml

from src.common.paths import ROOT, rel, request_dir
from src.gates.engine import PASSIVE, RUNS_DIR, SUT_FACTS
from src.gates.judgement import VERDICT
from src.mcp_clients import get_client

VIDEO_DIR = "video"
WIDTH = 960             # px of each stacked row
FPS = 20                # one frame per 0.05 s simulation step: real time
GIF_WIDTH = 720
GIF_FPS = 10
LABEL_H = 28
# esmini top view in the 1280x240 viewer window (runner.VIDEO_WINDOW): the road band and the info text line,
# as fractions of the frame height.
ROAD_BAND = (0.10, 0.64)
INFO_BAND = (0.88, 1.00)
FONT = Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans-Bold.ttf"


def _run(cmd: list[str]) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode:
        raise RuntimeError(f"{cmd[0]} failed: {res.stderr[-800:]}")


def _frames(mp4: Path) -> int:
    out = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                          "stream=nb_read_frames", "-of", "csv=p=0", str(mp4)], capture_output=True, text=True, check=True)
    return int(out.stdout.strip())


def stack(rows: list[tuple[Path, str]], mp4: Path, gif: Path | None) -> None:
    """Stack the row videos (label bar, road band, info line) in sync; shorter rows hold their last frame."""
    longest = max(_frames(p) for p, _ in rows)
    (r0, r1), (i0, i1) = ROAD_BAND, INFO_BAND
    parts, inputs = [], []
    for i, (p, label) in enumerate(rows):
        inputs += ["-i", str(p)]
        text = label.replace(":", r"\:").replace("'", "")
        parts.append(f"[{i}:v]tpad=stop_mode=clone:stop={longest},trim=end_frame={longest},split[a{i}][b{i}];"
                     f"[a{i}]crop=iw:ih*{r1 - r0}:0:ih*{r0}[road{i}];[b{i}]crop=iw:ih*{i1 - i0}:0:ih*{i0}[info{i}];"
                     f"[road{i}][info{i}]vstack,scale={WIDTH}:-2,pad=iw:ih+{LABEL_H}:0:{LABEL_H}:color=0x0f172a,"
                     f"drawtext=fontfile='{FONT}':text='{text}':x=12:y=6:fontsize=16:fontcolor=white[r{i}]")
    graph = ";".join(parts) + ";" + "".join(f"[r{i}]" for i in range(len(rows))) + f"vstack=inputs={len(rows)}[v]"
    _run(["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", graph, "-map", "[v]", "-r", str(FPS),
          "-c:v", "libx264", "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4)])
    if gif is not None:
        _run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(mp4), "-filter_complex",
              f"fps={GIF_FPS},scale={GIF_WIDTH}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=48[p];"
              "[b][p]paletteuse=dither=bayer:bayer_scale=4", str(gif)])


def render(req_id: str) -> dict:
    """Review videos of every evaluated concrete of a finalized request (run after `finalize`)."""
    d = request_dir(req_id)
    sut_facts = json.loads((d / SUT_FACTS).read_text(encoding="utf-8"))
    verdict = yaml.safe_load((d / VERDICT).read_text(encoding="utf-8"))
    baseline, candidate = sut_facts["suts"]
    out_dir = d / VIDEO_DIR
    out_dir.mkdir(exist_ok=True)
    for old in out_dir.glob("*"):
        old.unlink()
    runs = ROOT / RUNS_DIR / req_id
    done, inline, failed = [], [], {}
    with get_client("esmini") as client, tempfile.TemporaryDirectory(prefix="review-video-", dir=ROOT / ".cache") as tmp:
        for cid in sut_facts["evaluated"]:
            rows = []
            for variant, label in ((PASSIVE, f"{cid}   passive ego (no control): is there a hazard?"),
                                   (baseline, f"SUT {baseline} (baseline)"), (candidate, f"SUT {candidate} (candidate)")):
                res = client.record_video(rel(runs / cid / variant / "input.xosc"), rel(Path(tmp) / f"{cid}.{variant}.mp4"))
                if not res["ok"]:
                    failed[cid] = f"{variant}: {res['detail']}"
                    break
                rows.append((ROOT / res["mp4"], label))
            if cid in failed:
                continue
            r = verdict["results"][cid]
            notable = "fail" in (r[baseline]["result"], r[candidate]["result"]) or r[baseline]["result"] != r[candidate]["result"]
            stack(rows, out_dir / f"{cid}.mp4", out_dir / f"{cid}.gif" if notable else None)
            done.append(cid)
            if notable:
                inline.append(cid)
    return {"id": req_id, "videos": [rel(out_dir / f"{c}.mp4") for c in done],
            "inline_gifs": [rel(out_dir / f"{c}.gif") for c in inline], "failed": failed}
