"""Build a submit-ready task zip: LF-normalized, junk excluded, task.toml at root.

Usage:  python build_zip.py <task-dir> <output.zip>
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

TEXT_EXTS = {".py", ".sh", ".md", ".toml", ".sql", ".ndjson", ".txt", ".json", ".yaml", ".yml", ""}
SKIP_DIRS = {"__pycache__", ".git", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules"}


def normalize_lf(path: Path) -> bool:
    if path.suffix not in TEXT_EXTS and path.name != "Dockerfile":
        return False
    data = path.read_bytes()
    if b"\r\n" in data:
        path.write_bytes(data.replace(b"\r\n", b"\n"))
        return True
    return False


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit("usage: python build_zip.py <task-dir> <output.zip>")
    src = Path(sys.argv[1]).resolve()
    dst = Path(sys.argv[2]).resolve()
    if not (src / "task.toml").is_file():
        sys.exit(f"{src} has no task.toml at its root")

    fixed = 0
    for p in src.rglob("*"):
        if p.is_file() and not any(part in SKIP_DIRS for part in p.relative_to(src).parts):
            fixed += normalize_lf(p)
    if fixed:
        print(f"LF-normalized {fixed} file(s)")

    if dst.exists():
        dst.unlink()
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(src.rglob("*")):
            if p.is_dir():
                continue
            rel = p.relative_to(src)
            if any(part in SKIP_DIRS for part in rel.parts):
                continue
            zf.write(p, rel.as_posix())

    names = zipfile.ZipFile(dst).namelist()
    print(f"{dst.name}: {len(names)} members, {dst.stat().st_size} bytes")
    for required in ("task.toml", "instruction.md", "rubrics.txt",
                     "environment/Dockerfile", "solution/solve.sh",
                     "tests/Dockerfile", "tests/test.sh", "tests/test_outputs.py"):
        mark = "ok " if required in names else "MISSING"
        print(f"  [{mark}] {required}")


if __name__ == "__main__":
    main()
