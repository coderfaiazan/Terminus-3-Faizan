#!/usr/bin/env python3
import argparse
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(os.environ.get("PAD_ROOT", "/app/environment"))
OUT = Path(os.environ.get("PAD_OUT", "/app/out"))
sys.path.insert(0, str(ROOT))

from pad.assign import load_flights
from pad.emit import emit_board
from pad.engine import simulate
from pad.journal import journal_path, read_checkpoint
from pad.lots import parse_pads
from pad.weather import load_regimes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--shift", required=True)
    args = parser.parse_args()
    if args.shift != "all":
        raise SystemExit("only --shift all is supported")

    out = OUT
    stage = out / "stage"
    partial = stage / ".partial"
    if out.exists():
        shutil.rmtree(out)
    stage.mkdir(parents=True, exist_ok=True)

    pads = parse_pads((ROOT / "data" / "pads.toml").read_text(encoding="utf-8"))
    regimes = load_regimes(ROOT / "data" / "weather.ndjson")
    flights = load_flights(ROOT / "data" / "flights.sqlite")
    resume = None
    if not journal_path(ROOT).exists():
        journal_path(ROOT).write_text("", encoding="utf-8")
    else:
        journal_path(ROOT).write_text("", encoding="utf-8")

    result = simulate(flights, regimes, pads, resume=resume, root=ROOT)
    emit_board(result, out, out / "board.tar")
    if partial.exists():
        partial.unlink()
    print("shift complete", result["released_count"], result["held_count"])


if __name__ == "__main__":
    main()
