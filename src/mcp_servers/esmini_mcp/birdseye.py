"""Deterministic bird's-eye PNG of one run: odrplot road geometry + matplotlib (Agg).

Determinism: Agg backend, bundled DejaVu Sans, fixed figure size/dpi, PNG metadata stripped
(no Software/date chunks), fixed draw order. Same inputs + same matplotlib/freetype -> same bytes;
the evidence stores the sha256. Titles should be ASCII (DejaVu Sans has no CJK glyphs).

Footprints (bounding boxes) of Ego and Target are drawn at t0, at the Target lane-change start
and end, at the minimum bumper gap, at the first contact (marked with a cross) and at the end;
the traces are coloured by time. The y axis is scaled independently of x (highway scenes are ~30:1),
as stated in the axis label. Labels alternate above/below so neighbouring key frames stay legible.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Polygon  # noqa: E402

from src.common import yamlio  # noqa: E402
from src.common.hashing import sha256_file  # noqa: E402
from src.common.paths import rel  # noqa: E402
from src.mcp_servers.esmini_mcp.kpis import (SCENARIO_FILE, Row, conflict, first_contact, gates, geometry,  # noqa: E402
                                             load_trajectory)
from src.mcp_servers.esmini_mcp.runner import esmini_bin, resolve_path  # noqa: E402

FIG_SIZE_IN = (16.0, 5.0)
DPI = 100
ODRPLOT_STEP_M = 1.0
VIEW_MARGIN_M = 20.0
VIEW_MARGIN_Y_M = 1.0
COLORS = {"Ego": "#1f4e9c", "Target": "#c0141c"}
DRIVING_FILL = "#d9d9d9"
RC = {"font.family": "DejaVu Sans", "font.size": 10.0, "path.simplify": False,
      "axes.unicode_minus": False}


def _road_lanes(xodr_path: Path) -> list[tuple[int, int, str, np.ndarray]]:
    """odrplot lane borders: [(road, lane_id, type, Nx2 outer-border points)]."""
    with tempfile.TemporaryDirectory(prefix="odrplot-") as tmp:
        out = Path(tmp) / "track.csv"
        subprocess.run([str(esmini_bin() / "odrplot"), str(xodr_path), str(out), repr(ODRPLOT_STEP_M)],
                       check=True, capture_output=True)
        lanes, cur = [], None
        for line in out.read_text().splitlines():
            cells = [c.strip() for c in line.split(",")]
            if cells[0] == "lane":
                cur = (int(cells[1]), int(cells[3]), cells[4], [])
                lanes.append(cur)
            elif cur is not None and len(cells) >= 2:
                cur[3].append((float(cells[0]), float(cells[1])))
    return [(road, lid, typ, np.array(pts)) for road, lid, typ, pts in lanes]


def _footprint(row: Row, box: dict[str, float]) -> np.ndarray:
    c, s = np.cos(row["h"]), np.sin(row["h"])
    hw = box["width"] / 2
    local = np.array([[box["front"], hw], [box["front"], -hw], [-box["rear"], -hw], [-box["rear"], hw]])
    return np.column_stack([row["x"] + local[:, 0] * c - local[:, 1] * s, row["y"] + local[:, 0] * s + local[:, 1] * c])


def key_frames(rows: dict[str, list[Row]], geo: dict[str, dict[str, float]], lat_eps: float) -> dict[str, int]:
    """Frame indices: t0, Target lane-change start/end (lateral motion beyond eps), min bumper gap, first
    contact, end."""
    ego, tgt = rows["Ego"], rows["Target"]
    lat0, lat_end = tgt[0]["lat"], tgt[-1]["lat"]
    moving = [i for i, r in enumerate(tgt) if abs(r["lat"] - lat0) > lat_eps and abs(r["lat"] - lat_end) > lat_eps]
    frames = {"t0": 0}
    if moving:
        frames["lane_change_start"] = moving[0]
        frames["lane_change_end"] = min(moving[-1] + 1, len(tgt) - 1)
    conf = conflict(geo, ego, tgt)
    if conf:
        t_min = min(conf, key=lambda f: f[1])[0]
        frames["min_gap"] = next(i for i, r in enumerate(ego) if r["t"] == t_min)
    contact = first_contact(geo, ego, tgt)
    if contact:
        frames["contact"] = next(i for i, r in enumerate(ego) if r["t"] == contact[0]["t"])
    frames["end"] = len(ego) - 1
    return frames


def render_birdseye_png(trajectory_csv: Path | str, xodr_path: Path | str, out_png: Path | str,
                        title: str) -> dict[str, Any]:
    csv_path, xodr, png = resolve_path(trajectory_csv), resolve_path(xodr_path), resolve_path(out_png)
    rows = load_trajectory(csv_path)
    geo = geometry(csv_path.parent / SCENARIO_FILE)
    frames = key_frames(rows, geo, yamlio.gate(gates(), "kpi.lane_change_lat_eps_m"))
    xs = [r["x"] for traj in rows.values() for r in traj]
    ys = [r["y"] for traj in rows.values() for r in traj]
    x_lo, x_hi = min(xs) - VIEW_MARGIN_M, max(xs) + VIEW_MARGIN_M
    with plt.rc_context(RC):
        fig, ax = plt.subplots(figsize=FIG_SIZE_IN, dpi=DPI)
        lanes = _road_lanes(xodr)
        border = {(road, lid): pts for road, lid, _, pts in lanes}
        y_road = []
        for road, lid, typ, pts in lanes:
            keep = (pts[:, 0] >= x_lo) & (pts[:, 0] <= x_hi)
            inner = border.get((road, lid - int(np.sign(lid))))
            if lid != 0 and typ == "driving" and inner is not None:
                ik = (inner[:, 0] >= x_lo) & (inner[:, 0] <= x_hi)
                ax.fill(np.concatenate([pts[keep, 0], inner[ik, 0][::-1]]),
                        np.concatenate([pts[keep, 1], inner[ik, 1][::-1]]), color=DRIVING_FILL, zorder=0)
            ax.plot(pts[keep, 0], pts[keep, 1], color="black" if lid == 0 else "#555555",
                    linewidth=1.2 if lid == 0 else 0.8, linestyle="-" if typ != "driving" or lid == 0 else "--",
                    zorder=1)
            y_road.extend(pts[keep, 1].tolist())
        t_max = max(r["t"] for traj in rows.values() for r in traj)
        for name in sorted(rows):
            traj = rows[name]
            ax.plot([r["x"] for r in traj], [r["y"] for r in traj], color=COLORS[name], linewidth=0.8,
                    label=name, zorder=2)
            sc = ax.scatter([r["x"] for r in traj], [r["y"] for r in traj], c=[r["t"] for r in traj],
                            cmap="viridis", vmin=0.0, vmax=t_max, s=4, zorder=2)
            for n, (label, i) in enumerate(sorted(frames.items(), key=lambda kv: kv[1])):
                ax.add_patch(Polygon(_footprint(traj[i], geo[name]), closed=True, fill=False,
                                     edgecolor=COLORS[name], linewidth=2.0 if label == "contact" else 1.2, zorder=3))
                if name == "Target":
                    ax.annotate(f"{label} t={traj[i]['t']:.2f}s", (traj[i]["x"], traj[i]["y"]),
                                textcoords="offset points", xytext=(0, 12 if n % 2 == 0 else -18), fontsize=8,
                                ha="center", zorder=4, fontweight="bold" if label == "contact" else "normal")
        if "contact" in frames:
            e, t = rows["Ego"][frames["contact"]], rows["Target"][frames["contact"]]
            ax.scatter([(e["x"] + t["x"]) / 2], [(e["y"] + t["y"]) / 2], marker="X", s=180, color="#c0141c",
                       edgecolors="black", linewidths=0.8, zorder=5, label="contact")
        fig.colorbar(sc, ax=ax, label="t [s]", pad=0.01)
        ax.set_xlim(x_lo, x_hi)
        ax.set_ylim(min(y_road + ys) - VIEW_MARGIN_Y_M, max(y_road + ys) + VIEW_MARGIN_Y_M)
        ax.set_xlabel("x [m]")
        ax.set_ylabel("y [m] (scale exaggerated)")
        ax.set_title(title)
        ax.legend(loc="lower right", title="footprints / traces")
        fig.tight_layout()
        png.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(png, format="png", dpi=DPI, metadata={"Software": None})
        plt.close(fig)
    return {"png": rel(png), "sha256": sha256_file(png)}
