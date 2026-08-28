"""Attempt chains, rollback cuts, and replay boundaries (rules 3-4)."""
from __future__ import annotations


def build(events: list[dict], config: dict) -> tuple[dict, dict, dict]:
    """Return (chains by lineage id, cut per run, replay boundary per run)."""
    resumes: dict[str, tuple[str, int]] = {}
    for ev in events:
        if ev["kind"] == "resume":
            resumes[ev["run"]] = (ev["from_run"], ev["from_step"])
    runs = sorted({ev["run"] for ev in events})
    children = {parent: child for child, (parent, _step) in resumes.items()}

    chains: dict[str, list[str]] = {}
    for run in runs:
        if run not in resumes:  # root attempt
            chain = [run]
            if chain[-1] in children:
                chain.append(children[chain[-1]])
            chains[config["run_lineage"][run]] = chain

    cuts: dict[str, int | None] = {}
    boundaries: dict[str, int] = {}
    for chain in chains.values():
        for i, run in enumerate(chain):
            boundaries[run] = resumes[run][1] if run in resumes else 0
            cuts[run] = resumes[chain[i + 1]][1] if i + 1 < len(chain) else None
    return chains, cuts, boundaries
