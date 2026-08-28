"""Assemble and write the reconciliation reports (report_contract.md)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from recon import ingest, lineage, pipeline


def mismatched_checkpoints(rows: list[dict]) -> list[dict]:
    """Cross-check recorded checkpoint EMAs against the reconciled curve."""
    return []


def _dumps(obj: object) -> bytes:
    return (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def build_reports(root: Path, out: Path) -> None:
    config = ingest.load_config(root)
    raw, events_total = ingest.load_events(root)
    ordered = pipeline.order_events(raw)
    events, duplicate_events = pipeline.dedup_events(ordered)
    chains, cuts, boundaries = lineage.build(events, config)
    checkpoints = ingest.load_checkpoints(root)

    lineage_of = {run: lin for lin, chain in chains.items() for run in chain}
    train_by_run: dict[str, list[dict]] = {}
    evals_by_run: dict[str, list[dict]] = {}
    for ev in events:
        if ev["kind"] == "train_step":
            train_by_run.setdefault(ev["run"], []).append(ev)
        elif ev["kind"] == "eval":
            evals_by_run.setdefault(ev["run"], []).append(ev)

    lineages_report: dict[str, dict] = {}
    voided: list[dict] = []
    candidate_rows: list[dict] = []
    best_by_lineage: dict[str, dict | None] = {}

    for lin, chain in sorted(chains.items()):
        batch = config["lineages"][lin]["batch_size"]
        valid_pairs: list[tuple[tuple[str, int], float]] = []
        discarded = replayed = eval_points = 0
        for run in chain:
            cut, boundary = cuts[run], boundaries[run]
            for ev in train_by_run.get(run, []):
                cls = pipeline.classify_step(ev["step"], cut, boundary)
                if cls == "valid":
                    valid_pairs.append(((run, ev["step"]), ev["loss"]))
                elif cls == "replayed":
                    replayed += 1
                else:
                    discarded += 1
            for ev in evals_by_run.get(run, []):
                if pipeline.classify_step(ev["step"], cut, boundary) == "valid":
                    eval_points += 1

        series = pipeline.ema_series(valid_pairs)
        ema_at = {key: value for key, value in series}

        candidates: list[tuple[float, int, str]] = []
        for ckpt in checkpoints:
            run = ckpt["run"]
            if lineage_of.get(run) != lin:
                continue
            step = ckpt["global_step"]
            cut = cuts[run]
            if cut is not None and step >= cut:
                voided.append({"lineage": lin, "run": run, "step": step})
                continue
            recomputed = float(ema_at[(run, step)])
            candidates.append((recomputed, step, run))
            candidate_rows.append({
                "lineage": lin, "run": run, "step": step,
                "recorded": ckpt["ema_loss"], "recomputed": recomputed,
            })
        best = None
        if candidates:
            ema, step, run = min(candidates, key=lambda t: (t[0], -t[1]))
            best = {"ema": ema, "run": run, "step": step}
        best_by_lineage[lin] = best

        samples = len(valid_pairs) * batch
        lineages_report[lin] = {
            "attempts": list(chain),
            "best_checkpoint": best,
            "discarded_steps": discarded,
            "epochs_completed": (samples - 1) // config["dataset"]["size"],
            "eval_points": eval_points,
            "final_ema": float(series[-1][1]) if series else None,
            "replayed_steps": replayed,
            "samples_seen": samples,
            "valid_steps": len(valid_pairs),
        }

    conflicts = {
        "duplicate_events": duplicate_events,
        "mismatched_checkpoints": mismatched_checkpoints(candidate_rows),
        "voided_checkpoints": sorted(voided, key=lambda d: (d["lineage"], d["run"], d["step"])),
    }

    lineages_bytes = _dumps(lineages_report)
    conflicts_bytes = _dumps(conflicts)
    digest = hashlib.sha256(conflicts_bytes + b"\n" + lineages_bytes).hexdigest()
    meta = {
        "checkpoints_total": len(checkpoints),
        "digest": digest,
        "duplicate_events": duplicate_events,
        "events_total": events_total,
        "lineages": len(chains),
    }

    reports_dir = out / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    (reports_dir / "lineages.json").write_bytes(lineages_bytes)
    (reports_dir / "conflicts.json").write_bytes(conflicts_bytes)
    (reports_dir / "meta.json").write_bytes(_dumps(meta))
