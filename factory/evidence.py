"""Evidence: manifest.json (sha256 of inputs and deterministic outputs) and pure-Python SVG plots."""
import hashlib
import json
import math
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

from .esmini import bumper_gap, first_contact

FONT = 'font-family="Hiragino Sans, Noto Sans JP, sans-serif"'
COLORS = {"ego": "#1f77b4", "target": "#d62728", "base": "#1f77b4", "cand": "#d62728"}


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_json(obj):
    return sha256_bytes(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode())


def factory_git_sha():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=Path(__file__).parent, capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


# --- SVG primitives -------------------------------------------------------------------------
def _text(x, y, s, size=12, anchor="start", weight="normal", fill="#222"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" '
            f'fill="{fill}" {FONT}>{escape(str(s))}</text>')


def _svg(w, h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n'
            f'<rect width="{w}" height="{h}" fill="white"/>\n' + "\n".join(body) + "\n</svg>\n")


def _ticks(lo, hi, n=5):
    span = hi - lo or 1.0
    raw = span / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 5, 10) if m * mag >= raw)
    k = int(lo // step)
    out = []
    while k * step <= hi + 1e-9:
        if k * step >= lo - 1e-9:
            out.append(round(k * step, 6))
        k += 1
    return out


def _line_panel(x0, y0, w, h, series, xlabel, ylabel, title, hlines=(), vlines=(), marks=()):
    """series: [(points [(x, y)], color, label, dashed)]; marks: [(x, y, label, color)] -> SVG elements of one axes box."""
    xs = [p[0] for s in series for p in s[0]] + [v for v, _ in vlines]
    ys = [p[1] for s in series for p in s[0]] + [v for v, _ in hlines]
    xlo, xhi, ylo, yhi = min(xs), max(xs), min(ys), max(ys)
    pad = (yhi - ylo) * 0.08 or 1.0
    ylo, yhi = ylo - pad, yhi + pad

    def px(x):
        return x0 + (x - xlo) / ((xhi - xlo) or 1) * w

    def py(y):
        return y0 + h - (y - ylo) / ((yhi - ylo) or 1) * h

    out = [f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="none" stroke="#888"/>',
           _text(x0 + w / 2, y0 - 10, title, 13, "middle", "bold")]
    for t in _ticks(xlo, xhi):
        out += [f'<line x1="{px(t):.1f}" y1="{y0 + h}" x2="{px(t):.1f}" y2="{y0 + h + 4}" stroke="#888"/>',
                _text(px(t), y0 + h + 16, f"{t:g}", 10, "middle")]
    for t in _ticks(ylo, yhi):
        out += [f'<line x1="{x0 - 4}" y1="{py(t):.1f}" x2="{x0 + w}" y2="{py(t):.1f}" stroke="#eee"/>',
                _text(x0 - 6, py(t) + 3, f"{t:g}", 10, "end")]
    out += [_text(x0 + w / 2, y0 + h + 32, xlabel, 11, "middle"),
            f'<g transform="translate({x0 - 38},{y0 + h / 2}) rotate(-90)">{_text(0, 0, ylabel, 11, "middle")}</g>']
    for v, label in hlines:
        out += [f'<line x1="{x0}" y1="{py(v):.1f}" x2="{x0 + w}" y2="{py(v):.1f}" stroke="#555" stroke-dasharray="4 3"/>',
                _text(x0 + w - 4, py(v) - 4, label, 10, "end", fill="#555")]
    for v, label in vlines:
        out += [f'<line x1="{px(v):.1f}" y1="{y0}" x2="{px(v):.1f}" y2="{y0 + h}" stroke="#999" stroke-dasharray="2 3"/>',
                _text(px(v) + 3, y0 + h - 6, label, 10, fill="#666")]
    for i, (pts, color, label, dashed) in enumerate(series):
        d = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in pts)
        dash = ' stroke-dasharray="6 4"' if dashed else ""
        out += [f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="2"{dash}/>',
                f'<line x1="{x0 + 10}" y1="{y0 + 14 + 16 * i}" x2="{x0 + 30}" y2="{y0 + 14 + 16 * i}" '
                f'stroke="{color}" stroke-width="2"{dash}/>',
                _text(x0 + 34, y0 + 18 + 16 * i, label, 11)]
    for x, y, label, color in marks:
        anchor = "end" if px(x) > x0 + w / 2 else "start"
        dx = -10 if anchor == "end" else 10
        out += [f'<circle cx="{px(x):.1f}" cy="{py(y):.1f}" r="6" fill="{color}" stroke="white" stroke-width="2"/>',
                _text(px(x) + dx, py(y) - 10, label, 12, anchor, "bold", color)]
    return out


# --- plots ----------------------------------------------------------------------------------
def coverage_svg(before, after, requested_labels):
    """Heatmaps (gap × ego cells) before vs after; valid hits only; requested cells outlined."""
    gx, gy = after["items"][0], after["items"][1]
    cols, rows = list(zip(gx["buckets"], gx["buckets"][1:])), list(zip(gy["buckets"], gy["buckets"][1:]))
    cw, ch, x_pad, y_pad = 78, 44, 90, 70
    pw = cw * len(cols)
    w, h = x_pad + 2 * pw + 90, y_pad + ch * len(rows) + 70
    body = [_text(w / 2, 22, f"カバレッジ（有効な具体シナリオのみ, 目標 {after['target']} 件/セル）", 15, "middle", "bold")]
    for k, (title, tab) in enumerate((("変更前", before), ("変更後", after))):
        x0 = x_pad + k * (pw + 60)
        hits = {c["label"]: c for c in tab["cells"]}
        body.append(_text(x0 + pw / 2, y_pad - 26, title, 13, "middle", "bold"))
        for j, (ylo, yhi) in enumerate(reversed(rows)):
            y = y_pad + j * ch
            if k == 0:
                body.append(_text(x0 - 8, y + ch / 2 + 4, f"{ylo:g}–{yhi:g} {gy['unit']}", 11, "end"))
            for i, (xlo, xhi) in enumerate(cols):
                x = x0 + i * cw
                label = f"{gx['name']} {xlo:g}–{xhi:g} {gx['unit']} × {gy['name']} {ylo:g}–{yhi:g} {gy['unit']}"
                c = hits[label]
                if not c["in_space"]:
                    fill, txt = "#e6e6e6", "範囲外"
                else:
                    r = min(c["hits"] / c["target"], 1.0)
                    fill = "#4caf50" if r >= 1 else ("#ffd54f" if r > 0 else "#ef9a9a")
                    txt = f"{c['hits']}/{c['target']}"
                stroke = 'stroke="#1a237e" stroke-width="3"' if label in requested_labels else 'stroke="white"'
                body += [f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" fill="{fill}" {stroke}/>',
                         _text(x + cw / 2, y + ch / 2 + 4, txt, 12, "middle", "bold")]
        for i, (xlo, xhi) in enumerate(cols):
            body.append(_text(x0 + i * cw + cw / 2, y_pad + ch * len(rows) + 16, f"{xlo:g}–{xhi:g}", 11, "middle"))
        body.append(_text(x0 + pw / 2, y_pad + ch * len(rows) + 34, f"{gx['name']} [{gx['unit']}]", 11, "middle"))
    body.append(_text(x_pad, h - 12, f"縦軸: {gy['name']} [{gy['unit']}]　太枠: 要求セル　灰: その時点の論理空間の範囲外", 11))
    return _svg(w, h, body)


def _topdown(geo, rows, x0, y0, title, caption, color):
    """Top-down view in an Ego-fixed frame: Target path (s relative to Ego, lateral t), Ego as a box."""
    ego, tgt = rows["Ego"], rows["Target"]
    lat, front, rear, half = ego[0]["lat"], geo["Ego"]["front"], geo["Ego"]["rear"], geo["Ego"]["width"] / 2
    box = [(-rear, lat - half), (front, lat - half), (front, lat + half), (-rear, lat + half), (-rear, lat - half)]
    series = [(box, COLORS["ego"], "Ego（原点に固定）", False),
              ([(g["s"] - e["s"], g["lat"]) for e, g in zip(ego, tgt)], COLORS["target"],
               "Target（時間とともに右から左へ移動）", False)]
    boundary = (lat + tgt[0]["lat"]) / 2
    body = _line_panel(x0, y0, 620, 150, series, "Ego から見た前後位置 s_target − s_ego [m]（正 = 前方）",
                       "t: 横位置 [m]", title, hlines=[(boundary, "車線境界")], vlines=[(0.0, "Ego")])
    for i, line in enumerate(caption):
        body.append(_text(x0 + 620, y0 + 150 + 50 + 16 * i, line, 12, "end", "bold", color))
    return body


def _rejected_caption(rows):
    ego, tgt = rows["Ego"], rows["Target"]
    merge = next(((e, g) for e, g in zip(ego, tgt) if g["lane"] == e["lane"]), None)
    done = next(((e, g) for e, g in zip(ego, tgt) if abs(g["lat"] - e["lat"]) <= 0.2), (ego[-1], tgt[-1]))
    rel = done[1]["s"] - done[0]["s"]
    at = (f"車線境界通過 t={merge[0]['t']:.1f}s で Target は Ego の {abs(merge[1]['s'] - merge[0]['s']):.1f} m "
          f"{'前方' if merge[1]['s'] > merge[0]['s'] else '後方'}。" if merge else "Target は Ego 車線に入らない。")
    return [at, f"車線変更完了 t={done[0]['t']:.1f}s で Target は Ego の {abs(rel):.1f} m "
                f"{'前方' if rel > 0 else '後方'}＝割り込みになっていない（F1）"]


def crossing(geo, rows):
    """(Ego sample, bumper gap) when the Target enters Ego's lane ahead of Ego, or None (overtaken)."""
    e, g = next(((e, g) for e, g in zip(rows["Ego"], rows["Target"]) if g["lane"] == e["lane"] and g["s"] > e["s"]),
                (None, None))
    return None if e is None else (e, g, bumper_gap(geo, e, g))


def _valid_caption(geo, rows):
    """Lane-boundary crossing ahead of Ego, and when a non-braking (passive) Ego would touch the Target."""
    e, g, gap = crossing(geo, rows)
    closing = e["v"] - g["v"]
    contact = first_contact(geo, rows["Ego"], rows["Target"])
    first = f"車線境界通過 t={e['t']:.1f}s で Target は Ego の {gap:.1f} m 前方（割り込み成立）。"
    if contact:
        then = f"ブレーキしない Ego なら t={contact[0]['t']:.1f}s で接触（TTC {gap / closing:.1f}s）＝危険な割り込み"
    else:
        then = f"ブレーキしない Ego でも観測終了まで接触しないが TTC {gap / closing:.1f}s＝危険な割り込み"
    return [first, then]


def rejected_svg(geo, rejected, valid):
    """Top-down s/t trajectories: one rejected concrete (Target ends behind Ego) vs one valid concrete."""
    (rid, rrows), (vid, vrows) = rejected, valid
    body = (_topdown(geo, rrows, 70, 40, f"棄却（F1: 割り込み前に追い越し）: {rid}（passive Ego）",
                     _rejected_caption(rrows), COLORS["target"])
            + _topdown(geo, vrows, 70, 340, f"有効（危険な割り込み）: {vid}（passive Ego）",
                       _valid_caption(geo, vrows), "#2e7d32"))
    return _svg(740, 620, body)


CLASS_TITLE = {"preventable_r157": "衝突回避が必須", "cc_driver": "衝突回避が必須", "unpreventable": "被害軽減が必須"}


def regression_svg(geo, cid, cls, reference_collided, base_name, base_rows, cand_name, cand_rows, cut_in_start):
    """Bumper gap over time, baseline vs candidate SUT, for the worst concrete of the requested cells."""

    def gap(rows):
        return [(e["t"], bumper_gap(geo, e, g)) for e, g in zip(rows["Ego"], rows["Target"])]

    series = [(gap(base_rows), COLORS["base"], f"{base_name}（ベースライン）", False),
              (gap(cand_rows), COLORS["cand"], f"{cand_name}（候補）", True)]
    ref = "基準ドライバーも衝突" if reference_collided else "基準ドライバーは回避"
    contact = first_contact(geo, cand_rows["Ego"], cand_rows["Target"])
    if contact:
        e, g = contact
        marks = [(e["t"], bumper_gap(geo, e, g), f"{cand_name}: t={e['t']:.1f}s で接触（{ref}）", COLORS["cand"])]
    else:
        t, gmin = min(gap(cand_rows), key=lambda p: p[1])
        marks = [(t, gmin, f"{cand_name}: t={t:.1f}s で最小車間 {gmin:.1f} m（{ref}）", COLORS["cand"])]
    body = _line_panel(70, 40, 620, 300, series, "時刻 [s]", "バンパー間距離 [m]",
                       f"回帰比較: {cid}（{cls}：{CLASS_TITLE[cls]}）", hlines=[(0.0, "接触")],
                       vlines=[(cut_in_start, "割り込み開始")], marks=marks)
    return _svg(740, 400, body)


def manifest(req_id, seed, inputs, outputs, evidence_files, esmini):
    return {
        "request": req_id,
        "seed": seed,
        "esmini": esmini,
        "factory_git_sha": factory_git_sha(),
        "inputs": {p: sha256_bytes(Path(p).read_bytes()) for p in sorted(inputs)},
        "outputs": outputs,
        "evidence": {p.name: sha256_bytes(p.read_bytes()) for p in sorted(evidence_files)},
    }
