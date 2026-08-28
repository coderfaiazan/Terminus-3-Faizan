import hashlib
import json
from copy import deepcopy
from pathlib import Path


def journal_path(root: Path) -> Path:
    return root / "data" / "journal" / "checkpoints.ndjson"


def write_checkpoint(root: Path, payload: dict) -> None:
    path = journal_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(payload, separators=(",", ":"), sort_keys=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def read_checkpoint(root: Path):
    path = journal_path(root)
    if not path.exists():
        return None
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not lines:
        return None
    data = json.loads(lines[-1])
    bays = []
    for bay in data.get("bays", []):
        bays.append({"free_at": int(bay.get("free_at", 0)), "last_fluid": None})
    pads_text = (root / "data" / "pads.toml").read_text(encoding="utf-8")
    from pad.lots import parse_pads

    fresh = parse_pads(pads_text)
    return {
        "gen": int(data.get("gen", 0)),
        "events": data.get("events", []),
        "occupancies": data.get("occupancies", []),
        "flush_count": int(data.get("flush_count", 0)),
        "cycle_count": int(data.get("cycle_count", 0)),
        "liters_I": int(data.get("liters_I", 0)),
        "liters_IV": int(data.get("liters_IV", 0)),
        "bays": bays or [{"free_at": 0, "last_fluid": None} for _ in range(fresh["bays"])],
        "lots": deepcopy(fresh["lots"]),
    }


def hose_seal(bays, lots) -> str:
    parts = [
        f"{i + 1}:{bay['last_fluid'] or 'none'}:{bay['free_at']}"
        for i, bay in enumerate(bays)
    ]
    lot_parts = [
        f"{name}:{lots[name]['fluid']}:{lots[name]['liters']}"
        for name in sorted(lots)
    ]
    body = "|".join(parts + lot_parts)
    return hashlib.sha256(body.encode("utf-8")).hexdigest()
