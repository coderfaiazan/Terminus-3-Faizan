"""Verifier template — proven isolation harness plus test patterns.

Replace TASK_ROOT/OUT paths, GOLDEN_* values, and the stub tests with your task's
contract. Keep the harness (_agent_cmd, _seal_tests_dir, _chown_tree) exactly as-is:
it is what passes verifier_execution_isolation and anti_cheat_robustness review.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("TASK_ROOT", "/app/environment"))
OUT = Path(os.environ.get("TASK_OUT", "/app/out"))
ARCHIVE = OUT / "output.tar"  # your graded artifact

# Held-out input shipped ONLY in the verifier image; swapped in at grade time.
HELD_INPUT = Path("/tests/heldout/input.ndjson")
if not HELD_INPUT.exists():
    HELD_INPUT = Path(__file__).resolve().parent / "heldout" / "input.ndjson"

# Golden values sealed in the verifier image — computed from YOUR verified-correct
# engine, never derived from agent-writable artifacts at grade time.
GOLDEN_DIGEST = "<64-hex sha256 of the correct output>"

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
    """Wrap agent-derived code in a privilege drop. Root execution is a review fail."""
    if os.name == "nt":
        return inner
    setpriv = shutil.which("setpriv")
    if not setpriv:
        raise RuntimeError("setpriv is required to drop privileges before agent code")
    return [setpriv, f"--reuid={_AGENT_UID}", f"--regid={_AGENT_GID}", "--clear-groups", "--", *inner]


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


def _run_cli() -> subprocess.CompletedProcess:
    """Rerun the agent's program from its (possibly repaired) sources."""
    env = os.environ.copy()
    env["TASK_ROOT"] = str(ROOT)
    env["TASK_OUT"] = str(OUT)
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    env["HOME"] = "/tmp"
    env["TMPDIR"] = "/tmp"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if os.name != "nt" and hasattr(os, "geteuid") and os.geteuid() == 0:
        try:
            os.chmod("/app", 0o777)
        except OSError:
            pass
    _seal_tests_dir()
    _chown_tree(OUT)
    _chown_tree(ROOT)
    script = ROOT / "tools" / "run_task.sh"
    if script.exists() and os.name != "nt":
        inner = ["bash", str(script), "--run", "all"]
    else:
        inner = [sys.executable, str(ROOT / "tools" / "cli.py"), "--run", "all"]
    return subprocess.run(
        _agent_cmd(inner),
        cwd=str(ROOT),
        env=env,
        text=True,
        capture_output=True,
        timeout=120,
    )


def run_clean() -> dict:
    """Fresh run: reset journal/state, wipe output, execute, load the artifact."""
    if OUT.exists():
        shutil.rmtree(OUT)
    proc = _run_cli()
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert ARCHIVE.exists(), proc.stdout + proc.stderr
    return {}  # load and return your artifact contents here


# ---------------------------------------------------------------------------
# Test patterns to keep (one test per documented rule, docstring names the rule):
#
# def test_archive_members_and_digest_binding():
#     """Output has exactly the contract members and the documented digest binding."""
#
# def test_<each_domain_rule>():
#     """<Rule as stated in the docs>, asserted with exact golden values."""
#
# def test_clean_rerun_is_byte_identical():
#     """Two clean runs emit identical bytes (determinism)."""
#
# def test_partial_resume_depth_N():
#     """Resume restores EVERY state dimension; resumed output byte-equals clean."""
#
# def test_heldout_input_changes_result():
#     """Swap in /tests/heldout input; result must differ from bundled goldens in
#     specific asserted ways — defeats hardcoded outputs."""
#
# def test_synthetic_edge_case():
#     """Test writes its own minimal input pinning an exact boundary/edge rule."""
# ---------------------------------------------------------------------------


def test_placeholder():
    """Replace with the real suite before shipping."""
    raise AssertionError("template test suite not yet implemented")
