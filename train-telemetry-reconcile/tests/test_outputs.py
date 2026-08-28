"""Verifier for train-telemetry-reconcile.

Reruns the (possibly repaired) reconciler from the uploaded sources with dropped
privileges, checks the bundled corpus against sealed goldens, replays a held-out
corpus and a synthetic boundary scenario, and requires byte-identical reruns.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("RECON_ROOT", "/app/environment"))
OUT = Path(os.environ.get("RECON_OUT", "/app/out"))

HELDOUT_DIR = Path("/tests/heldout")
if not HELDOUT_DIR.exists():
    HELDOUT_DIR = Path(__file__).resolve().parent / "heldout"

REPORT_FILES = ("lineages.json", "conflicts.json", "meta.json")

# ---- goldens for the bundled corpus (sealed in the verifier image) ----
GOLDEN_LINEAGES = {
    "L1": {"attempts": ["r03-a1", "r03-a2"],
           "best_checkpoint": {"ema": 1.531703, "run": "r03-a2", "step": 80},
           "discarded_steps": 12, "epochs_completed": 0, "eval_points": 4,
           "final_ema": 1.380893, "replayed_steps": 2, "samples_seen": 2880,
           "valid_steps": 90},
    "L2": {"attempts": ["r11-a1", "r11-a2", "r11-a3"],
           "best_checkpoint": {"ema": 1.885421, "run": "r11-a3", "step": 70},
           "discarded_steps": 15, "epochs_completed": 0, "eval_points": 3,
           "final_ema": 1.885421, "replayed_steps": 1, "samples_seen": 1120,
           "valid_steps": 70},
    "L3": {"attempts": ["r19-a1"],
           "best_checkpoint": {"ema": 0.8123, "run": "r19-a1", "step": 30},
           "discarded_steps": 0, "epochs_completed": 1, "eval_points": 2,
           "final_ema": 0.8123, "replayed_steps": 0, "samples_seen": 4800,
           "valid_steps": 100},
}
GOLDEN_CONFLICTS = {
    "duplicate_events": 6,
    "mismatched_checkpoints": [
        {"lineage": "L1", "recomputed": 2.133392, "recorded": 2.133892,
         "run": "r03-a1", "step": 40},
    ],
    "voided_checkpoints": [
        {"lineage": "L2", "run": "r11-a2", "step": 50},
    ],
}
GOLDEN_META = {
    "checkpoints_total": 8,
    "digest": "a3b06878e2ea57737885de200e48d631035d69e743c95c284ec2eb0472a587fd",
    "duplicate_events": 6,
    "events_total": 310,
    "lineages": 3,
}

# ---- goldens for the held-out corpus (never shipped in environment/) ----
HELDOUT_LINEAGES = {
    "M1": {"attempts": ["rq7-a1", "rq7-a2", "rq7-a3"],
           "best_checkpoint": {"ema": 0.798463, "run": "rq7-a3", "step": 200},
           "discarded_steps": 28, "epochs_completed": 1, "eval_points": 4,
           "final_ema": 0.798463, "replayed_steps": 2, "samples_seen": 4800,
           "valid_steps": 200},
    "M2": {"attempts": ["rk2-a1"],
           "best_checkpoint": {"ema": 1.05, "run": "rk2-a1", "step": 20},
           "discarded_steps": 0, "epochs_completed": 0, "eval_points": 2,
           "final_ema": 1.05, "replayed_steps": 0, "samples_seen": 2200,
           "valid_steps": 55},
    "M3": {"attempts": ["rx9-a1", "rx9-a2"],
           "best_checkpoint": {"ema": 1.931052, "run": "rx9-a2", "step": 58},
           "discarded_steps": 5, "epochs_completed": 0, "eval_points": 2,
           "final_ema": 1.868633, "replayed_steps": 0, "samples_seen": 960,
           "valid_steps": 60},
}
HELDOUT_CONFLICTS = {
    "duplicate_events": 4,
    "mismatched_checkpoints": [
        {"lineage": "M1", "recomputed": 2.296445, "recorded": 2.296945,
         "run": "rq7-a1", "step": 64},
    ],
    "voided_checkpoints": [
        {"lineage": "M3", "run": "rx9-a1", "step": 34},
    ],
}
HELDOUT_DIGEST = "1f6cc8730752fc40d330b2375a8d0002169dde35c4baa602d83385e8be0146c8"

_AGENT_UID = 65534
_AGENT_GID = 65534


def _chown_tree(path: Path) -> None:
    """Make an artifact tree writable by the dropped-privilege agent uid."""
    if os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() != 0:
        return
    path.mkdir(parents=True, exist_ok=True)
    for dirpath, _dirnames, filenames in os.walk(path, followlinks=False):
        try:
            os.chown(dirpath, _AGENT_UID, _AGENT_GID)
            os.chmod(dirpath, 0o775)
        except OSError:
            pass
        for name in filenames:
            fp = os.path.join(dirpath, name)
            try:
                os.chown(fp, _AGENT_UID, _AGENT_GID)
                os.chmod(fp, 0o664)
            except OSError:
                pass


def _agent_cmd(inner: list[str]) -> list[str]:
    """Wrap agent-derived code in a privilege drop."""
    if os.name == "nt":
        return inner
    setpriv = shutil.which("setpriv")
    if not setpriv:
        raise RuntimeError("setpriv is required to drop privileges before agent code")
    return [setpriv, f"--reuid={_AGENT_UID}", f"--regid={_AGENT_GID}",
            "--clear-groups", "--", *inner]


def _seal_tests_dir() -> None:
    """Deny the dropped-privilege agent process read access to grader answer keys."""
    if os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() != 0:
        return
    tests_dir = Path("/tests")
    if tests_dir.is_dir():
        try:
            os.chmod(tests_dir, 0o700)
        except OSError:
            pass


def _run_cli(root: Path, out: Path) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["RECON_ROOT"] = str(root)
    env["RECON_OUT"] = str(out)
    env["PYTHONPATH"] = str(root)
    env["HOME"] = "/tmp"
    env["TMPDIR"] = "/tmp"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if os.name != "nt" and hasattr(os, "geteuid") and os.geteuid() == 0:
        try:
            os.chmod("/app", 0o777)
        except OSError:
            pass
    _seal_tests_dir()
    _chown_tree(out)
    _chown_tree(root)
    script = root / "tools" / "run_recon.sh"
    if script.exists() and os.name != "nt":
        inner = ["bash", str(script), "--all"]
    else:
        inner = [sys.executable, str(root / "tools" / "cli.py"), "--all"]
    return subprocess.run(
        _agent_cmd(inner), cwd=str(root), env=env,
        text=True, capture_output=True, timeout=120,
    )


def _read_reports(out: Path) -> dict:
    reports = {}
    for name in REPORT_FILES:
        raw = (out / "reports" / name).read_bytes()
        reports[name] = {"bytes": raw, "data": json.loads(raw)}
    return reports


_CACHE: dict[str, dict] = {}


def clean_run() -> dict:
    """Run the reconciler once on the bundled corpus; cache the reports."""
    if "bundled" not in _CACHE:
        if OUT.exists():
            shutil.rmtree(OUT)
        proc = _run_cli(ROOT, OUT)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        for name in REPORT_FILES:
            assert (OUT / "reports" / name).exists(), f"missing {name}"
        _CACHE["bundled"] = _read_reports(OUT)
    return _CACHE["bundled"]


def _fresh_tree(tag: str, data_dir: Path) -> tuple[Path, Path]:
    """Copy the uploaded sources, swap in a different data/ directory."""
    base = Path("/tmp") / f"recon_{tag}"
    root, out = base / "environment", base / "out"
    if base.exists():
        shutil.rmtree(base)
    shutil.copytree(ROOT, root,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.rmtree(root / "data")
    (root / "data").mkdir()
    shutil.copy(data_dir / "events.jsonl", root / "data" / "events.jsonl")
    shutil.copy(data_dir / "config.yaml", root / "data" / "config.yaml")
    shutil.copytree(data_dir / "checkpoints", root / "data" / "checkpoints")
    return root, out


def _canonical(data: object) -> bytes:
    return (json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n").encode()


# ---------------------------------------------------------------------------


def test_clean_run_writes_exactly_the_contract_files():
    """The CLI run succeeds and /app/out/reports holds exactly the three reports."""
    clean_run()
    names = sorted(p.name for p in (OUT / "reports").iterdir())
    assert names == sorted(REPORT_FILES)


def test_report_serialization_contract():
    """Reports are sorted-key, compact-separator JSON with one trailing newline."""
    reports = clean_run()
    for name in REPORT_FILES:
        assert reports[name]["bytes"] == _canonical(reports[name]["data"]), name


def test_digest_binds_lineages_and_conflicts():
    """meta.digest is SHA-256 of lineages.json, a newline, then conflicts.json."""
    reports = clean_run()
    recomputed = hashlib.sha256(
        reports["lineages.json"]["bytes"] + b"\n" + reports["conflicts.json"]["bytes"]
    ).hexdigest()
    assert reports["meta.json"]["data"]["digest"] == recomputed
    assert recomputed == GOLDEN_META["digest"]


def test_lineage_l1_rollback_and_replay():
    """L1: orphaned tail discarded, warm-up replays excluded, EMA over valid steps."""
    reports = clean_run()
    assert reports["lineages.json"]["data"]["L1"] == GOLDEN_LINEAGES["L1"]


def test_lineage_l2_multihop_chain():
    """L2: three-attempt resume chain reconciled root-first with both cuts applied."""
    reports = clean_run()
    assert reports["lineages.json"]["data"]["L2"] == GOLDEN_LINEAGES["L2"]


def test_lineage_l3_epoch_boundary_and_best_tie():
    """L3: exact epoch boundary counts, best-checkpoint tie breaks to earliest step."""
    reports = clean_run()
    assert reports["lineages.json"]["data"]["L3"] == GOLDEN_LINEAGES["L3"]


def test_conflicts_report():
    """Dedup count, voided checkpoint, and recorded-vs-recomputed mismatch."""
    reports = clean_run()
    assert reports["conflicts.json"]["data"] == GOLDEN_CONFLICTS


def test_meta_report():
    """Meta counts and digest match the bundled goldens exactly."""
    reports = clean_run()
    assert reports["meta.json"]["data"] == GOLDEN_META


def test_clean_reruns_are_byte_identical():
    """Two runs over identical inputs emit identical bytes."""
    reports = clean_run()
    root, out = _fresh_tree("rerun", ROOT / "data")
    proc = _run_cli(root, out)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    rerun = _read_reports(out)
    for name in REPORT_FILES:
        assert rerun[name]["bytes"] == reports[name]["bytes"], name


def test_heldout_corpus_reconciles():
    """A corpus the environment never shipped must reconcile to different values."""
    root, out = _fresh_tree("heldout", HELDOUT_DIR)
    proc = _run_cli(root, out)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    reports = _read_reports(out)
    assert reports["lineages.json"]["data"] == HELDOUT_LINEAGES
    assert reports["conflicts.json"]["data"] == HELDOUT_CONFLICTS
    assert reports["meta.json"]["data"]["digest"] == HELDOUT_DIGEST
    assert reports["meta.json"]["data"]["events_total"] == 367
    assert reports["meta.json"]["data"]["checkpoints_total"] == 9


def test_boundary_semantics_synthetic():
    """Synthetic scenario pinning rule-4 boundaries, voiding, epochs, and mismatch."""
    data = Path("/tmp/recon_edge_data")
    if data.exists():
        shutil.rmtree(data)
    (data / "checkpoints").mkdir(parents=True)
    events = [
        {"kind": "train_step", "run": "e5-a1", "step": 3, "seq": 4,
         "ts": "2026-02-01T10:00:30.000Z", "loss": 2.2},
        {"kind": "train_step", "run": "e5-a2", "step": 5, "seq": 4,
         "ts": "2026-02-01T11:00:20.000Z", "loss": 2.0},
        {"kind": "train_step", "run": "e5-a1", "step": 1, "seq": 1,
         "ts": "2026-02-01T10:00:50.000Z", "loss": 2.0},
        {"kind": "eval", "run": "e5-a1", "step": 5, "seq": 7,
         "ts": "2026-02-01T10:00:11.000Z", "eval_loss": 9.0},
        {"kind": "train_step", "run": "e5-a1", "step": 2, "seq": 2,
         "ts": "2026-02-01T10:00:40.000Z", "loss": 2.4},
        {"kind": "resume", "run": "e5-a2", "seq": 1,
         "ts": "2026-02-01T11:00:00.000Z", "from_run": "e5-a1", "from_step": 3},
        {"kind": "train_step", "run": "e5-a1", "step": 4, "seq": 5,
         "ts": "2026-02-01T10:00:20.000Z", "loss": 9.9},
        {"kind": "train_step", "run": "e5-a2", "step": 3, "seq": 2,
         "ts": "2026-02-01T11:00:10.000Z", "loss": 2.203},
        # retransmission of (e5-a1, train_step, 2, seq 2) with jittered ts
        {"kind": "train_step", "run": "e5-a1", "step": 2, "seq": 2,
         "ts": "2026-02-01T10:00:41.000Z", "loss": 2.4},
        {"kind": "eval", "run": "e5-a1", "step": 2, "seq": 3,
         "ts": "2026-02-01T10:00:39.000Z", "eval_loss": 2.3},
        {"kind": "train_step", "run": "e5-a2", "step": 4, "seq": 3,
         "ts": "2026-02-01T11:00:15.000Z", "loss": 2.0},
        {"kind": "train_step", "run": "e5-a1", "step": 5, "seq": 6,
         "ts": "2026-02-01T10:00:10.000Z", "loss": 9.9},
        {"kind": "train_step", "run": "e5-a2", "step": 6, "seq": 5,
         "ts": "2026-02-01T11:00:25.000Z", "loss": 2.0},
    ]
    with (data / "events.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for ev in events:
            fh.write(json.dumps(ev, sort_keys=True) + "\n")
    (data / "config.yaml").write_text(
        "dataset:\n  size: 60\nlineages:\n  E1:\n    batch_size: 10\n"
        "run_lineage:\n  e5-a1: E1\n", encoding="utf-8", newline="\n")
    (data / "checkpoints" / "e5-a1-step0003.yaml").write_text(
        "checkpoint:\n  run: e5-a1\n  global_step: 3\n  ema_loss: 2.056\n"
        "  samples_seen: 30\n  wall_secs: 11.1\n", encoding="utf-8", newline="\n")
    (data / "checkpoints" / "e5-a2-step0006.yaml").write_text(
        "checkpoint:\n  run: e5-a2\n  global_step: 6\n  ema_loss: 2.1\n"
        "  samples_seen: 60\n  wall_secs: 22.2\n", encoding="utf-8", newline="\n")

    root, out = _fresh_tree("edge", data)
    proc = _run_cli(root, out)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    reports = _read_reports(out)
    assert reports["lineages.json"]["data"] == {
        "E1": {"attempts": ["e5-a1", "e5-a2"],
               "best_checkpoint": {"ema": 2.040824, "run": "e5-a2", "step": 6},
               "discarded_steps": 2, "epochs_completed": 1, "eval_points": 1,
               "final_ema": 2.040824, "replayed_steps": 1, "samples_seen": 60,
               "valid_steps": 6},
    }
    assert reports["conflicts.json"]["data"] == {
        "duplicate_events": 1,
        "mismatched_checkpoints": [
            {"lineage": "E1", "recomputed": 2.040824, "recorded": 2.1,
             "run": "e5-a2", "step": 6},
        ],
        "voided_checkpoints": [],
    }
    meta = reports["meta.json"]["data"]
    assert meta["events_total"] == 13
    assert meta["duplicate_events"] == 1
    assert meta["checkpoints_total"] == 2
    assert meta["lineages"] == 1
