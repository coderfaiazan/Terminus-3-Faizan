"""Oracle patches: anchored buggy->correct replacements over the reconciler.

Each patch aborts when its anchor is missing or ambiguous, so a drifted source
tree can never silently produce a wrong oracle. solve.sh reruns the CLI after
patching so the reports are regenerated from the telemetry sources.
"""
import os
from pathlib import Path


def patch(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise SystemExit(f"anchor missing or ambiguous in {path}:\n{old[:160]!r}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


root = Path(os.environ.get("RECON_ROOT", "/app/environment"))

PATCHES = [
    # round6 import
    ('recon/pipeline.py',
     'from decimal import Decimal, ROUND_HALF_EVEN\n',
     'from decimal import Decimal, ROUND_HALF_UP\n'),
    # round6 mode
    ('recon/pipeline.py',
     '    return value.quantize(_Q6, rounding=ROUND_HALF_EVEN)\n',
     '    return value.quantize(_Q6, rounding=ROUND_HALF_UP)\n'),
    # order by ts
    ('recon/pipeline.py',
     '        key=lambda e: (e["run"], e["ts"], e["seq"]),\n',
     '        key=lambda e: (e["run"], e["step"] if e["step"] is not None else -1, e["seq"]),\n'),
    # dedup by ts
    ('recon/pipeline.py',
     '        key = (ev["run"], ev["kind"], ev["step"], ev["ts"])\n',
     '        key = (ev["run"], ev["kind"], ev["step"], ev["seq"])\n'),
    # replay boundary off-by-one
    ('recon/pipeline.py',
     '    if step < boundary:\n        return "replayed"\n',
     '    if step <= boundary:\n        return "replayed"\n'),
    # orphan cut off-by-one
    ('recon/pipeline.py',
     '    if cut is not None and step >= cut:\n        return "orphaned"\n',
     '    if cut is not None and step > cut:\n        return "orphaned"\n'),
    # ema zero seed
    ('recon/pipeline.py',
     '    ema = Decimal("0")\n    out = []\n    for key, loss in pairs:\n        d = Decimal(repr(loss))\n        ema = round6(DECAY * ema + (Decimal("1") - DECAY) * d)\n',
     '    ema = None\n    out = []\n    for key, loss in pairs:\n        d = Decimal(repr(loss))\n        if ema is None:\n            ema = round6(d)\n        else:\n            ema = round6(DECAY * ema + (Decimal("1") - DECAY) * d)\n'),
    # single-hop chain
    ('recon/lineage.py',
     '            chain = [run]\n            if chain[-1] in children:\n',
     '            chain = [run]\n            while chain[-1] in children:\n'),
    # mismatch cross-check missing
    ('recon/report.py',
     'def mismatched_checkpoints(rows: list[dict]) -> list[dict]:\n    """Cross-check recorded checkpoint EMAs against the reconciled curve."""\n    return []\n',
     'def mismatched_checkpoints(rows: list[dict]) -> list[dict]:\n    """Cross-check recorded checkpoint EMAs against the reconciled curve."""\n    out = []\n    for row in rows:\n        if abs(row["recorded"] - row["recomputed"]) > 0.0000005:\n            out.append({\n                "lineage": row["lineage"], "run": row["run"], "step": row["step"],\n                "recorded": row["recorded"], "recomputed": row["recomputed"],\n            })\n    return sorted(out, key=lambda d: (d["lineage"], d["run"], d["step"]))\n'),
    # void cut off-by-one
    ('recon/report.py',
     '            if cut is not None and step >= cut:\n                voided.append(',
     '            if cut is not None and step > cut:\n                voided.append('),
    # best tie-break inverted
    ('recon/report.py',
     '            ema, step, run = min(candidates, key=lambda t: (t[0], -t[1]))\n',
     '            ema, step, run = min(candidates, key=lambda t: (t[0], t[1]))\n'),
    # epoch boundary off-by-one
    ('recon/report.py',
     '            "epochs_completed": (samples - 1) // config["dataset"]["size"],\n',
     '            "epochs_completed": samples // config["dataset"]["size"],\n'),
    # digest member order
    ('recon/report.py',
     '    digest = hashlib.sha256(conflicts_bytes + b"\\n" + lineages_bytes).hexdigest()\n',
     '    digest = hashlib.sha256(lineages_bytes + b"\\n" + conflicts_bytes).hexdigest()\n'),
]

for rel, old, new in PATCHES:
    patch(root / rel, old, new)
print(f"applied {len(PATCHES)} patches")
