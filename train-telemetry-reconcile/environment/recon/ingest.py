"""Source normalization.

JSONL trainer events go through a jq projection program (the jq PyPI bindings);
YAML checkpoint summaries and the training config go through the yq CLI, which
applies jq filters to YAML documents.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import jq

_EVENT_PROG = jq.compile(
    'select(.kind == "train_step" or .kind == "eval" or .kind == "resume")'
    ' | {kind, run, ts, seq,'
    '    step: (.step // null), loss: (.loss // null),'
    '    eval_loss: (.eval_loss // null),'
    '    from_run: (.from_run // null), from_step: (.from_step // null)}'
)


def load_events(root: Path) -> tuple[list[dict], int]:
    """Return (normalized events, raw line count)."""
    events: list[dict] = []
    total = 0
    with (root / "data" / "events.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            total += 1
            for row in _EVENT_PROG.input_value(json.loads(line)):
                events.append(row)
    return events, total


def _yq_json(filter_expr: str, path: Path) -> object:
    proc = subprocess.run(
        ["yq", "-c", filter_expr, str(path)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(proc.stdout)


def load_config(root: Path) -> dict:
    return _yq_json(".", root / "data" / "config.yaml")


def load_checkpoints(root: Path) -> list[dict]:
    rows = []
    for path in sorted((root / "data" / "checkpoints").glob("*.yaml")):
        row = _yq_json(".checkpoint", path)
        row["source"] = path.name
        rows.append(row)
    return rows
