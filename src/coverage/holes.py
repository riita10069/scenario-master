"""Coverage holes: in-space cells below target, sorted by weighted deficit (weight x missing hits), then label."""


def holes(cells: list[dict]) -> list[dict]:
    out = [{"label": c["label"], "cell": c["cell"], "hits": c["hits"], "target": c["target"],
            "missing": c["target"] - c["hits"], "weight": c["weight"],
            "priority": round(c["weight"] * (c["target"] - c["hits"]), 6)}
           for c in cells if c["in_space"] and c["hits"] < c["target"]]
    return sorted(out, key=lambda h: (-h["priority"], h["label"]))
