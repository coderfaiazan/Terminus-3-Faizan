"""Reconciler CLI: rebuild all reports from the telemetry sources."""
from __future__ import annotations

import argparse
import os
from pathlib import Path

ROOT = Path(os.environ.get("RECON_ROOT", "/app/environment"))
OUT = Path(os.environ.get("RECON_OUT", "/app/out"))


def main() -> None:
    parser = argparse.ArgumentParser(prog="recon")
    parser.add_argument("--all", action="store_true", help="reconcile every lineage")
    args = parser.parse_args()
    if not args.all:
        parser.error("nothing to do: pass --all")
    from recon.report import build_reports

    build_reports(ROOT, OUT)
    print(f"reports written to {OUT / 'reports'}")


if __name__ == "__main__":
    main()
