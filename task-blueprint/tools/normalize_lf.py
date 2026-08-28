"""Convert CRLF to LF across a task folder (CRLF shell scripts break Linux containers).

Usage:  python normalize_lf.py <task-dir>
"""
from __future__ import annotations

import sys
from pathlib import Path

TEXT_EXTS = {".py", ".sh", ".md", ".toml", ".sql", ".ndjson", ".txt", ".json", ".yaml", ".yml", ""}
SKIP_DIRS = {"__pycache__", ".git", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules"}


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit("usage: python normalize_lf.py <task-dir>")
    root = Path(sys.argv[1]).resolve()
    changed = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if p.suffix not in TEXT_EXTS and p.name != "Dockerfile":
            continue
        data = p.read_bytes()
        if b"\r\n" in data:
            p.write_bytes(data.replace(b"\r\n", b"\n"))
            changed.append(str(rel))
    print(f"normalized {len(changed)} file(s)")
    for rel in changed:
        print(" ", rel)


if __name__ == "__main__":
    main()
