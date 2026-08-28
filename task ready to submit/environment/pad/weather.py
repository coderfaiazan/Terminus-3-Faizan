import json
from pathlib import Path


def load_regimes(path: Path):
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        rows.append(json.loads(line))
    return rows


def weather_at(regimes, minute: int):
    for row in regimes:
        if row["from_min"] <= minute < row["to_min"]:
            return row
    return regimes[-1]
