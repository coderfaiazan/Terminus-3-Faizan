"""Oracle patches: exact-string anchored replacements over the buggy sources.

Rules that passed review:
- No giant heredocs in solve.sh — implementation lives here.
- Every patch aborts loudly (SystemExit) when its anchor is missing, so a drifted
  source file can never silently produce a wrong oracle.
- The oracle only repairs sources; solve.sh then reruns the task's real CLI so the
  graded output is regenerated, never hand-packed.
"""
import os
from pathlib import Path


def patch(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"anchor missing in {path}:\n{old[:180]}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


# PAD_ROOT/TASK_ROOT override lets you apply patches to a local copy when
# computing goldens on the host.
root = Path(os.environ.get("TASK_ROOT", "/app/environment"))

# Example — one patch() call per planted bug:
# patch(
#     root / "pkg" / "module.py",
#     "    if value >= threshold:\n",
#     "    if value > threshold:\n",
# )

raise SystemExit("template patch.py: add your anchored patches, then remove this line")
