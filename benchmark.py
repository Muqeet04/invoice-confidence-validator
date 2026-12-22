import csv
from pathlib import Path

from validator import assess

ROOT = Path(__file__).resolve().parent


def load():
    data = {}
    with (ROOT / "data/results.csv").open() as f:
        for r in csv.DictReader(f):
            obj = data.setdefault(r["file"], {})
            obj[r["field"]] = {
                "value": r["extracted"],
                "score": {
                    "grounding_score": float(r["grounding"]),
                    "extraction_score": float(r["extraction"]),
                },
                "expected": r["expected"],
            }
    return data


def summarize(data, received, cutoff, days):
    rows = []
    for file, obj in data.items():
        flags, status = assess(obj, received, cutoff, days, True)
        dt = obj["date"]
        rows.append(
            {
                "File": file,
                "Expected": dt["expected"],
                "Read": dt["value"],
                "Score": dt["score"]["extraction_score"],
                "Error": dt["value"] != dt["expected"],
                "Score flag": dt["score"]["extraction_score"] < cutoff,
                "Window flag": any("window" in r for r in flags["date"]),
                "Handling score flag": obj["handling"]["score"]["extraction_score"]
                < cutoff,
                "Handling check": status.startswith("review:"),
                "Handling route": status,
            }
        )
    return rows


def by_band(data, field):
    """Observed frequencies only. Runs are correlated and bins can be sparse."""
    pairs = [
        (v["score"]["extraction_score"], v["value"] == v["expected"])
        for obj in data.values()
        for k, v in obj.items()
        if field in ("All fields", k)
    ]
    rows = []
    for lo, hi in ((0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.01)):
        group = [(x, y) for x, y in pairs if lo <= x < hi]
        if not group:
            continue
        n = len(group)
        rows.append(
            {
                "Confidence band": f"{lo:.0%} – "
                + (f"<{hi:.0%}" if hi < 1 else "100%"),
                "Fields": n,
                "Errors": sum(not y for _, y in group),
                "Mean score": sum(x for x, _ in group) / n,
                "Observed match rate": sum(y for _, y in group) / n,
            }
        )
    return rows
