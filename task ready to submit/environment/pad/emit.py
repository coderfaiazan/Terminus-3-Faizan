import hashlib
import io
import json
import tarfile
from pathlib import Path


def emit_board(result, out_dir: Path, archive: Path):
    stage = out_dir / "stage"
    stage.mkdir(parents=True, exist_ok=True)
    dispatch = {
        "run_id": "shift-all",
        "flights": [
            {
                "flight_id": e["flight_id"],
                "bay": e["bay"],
                "start_min": e["start_min"],
                "coat_end_min": e["coat_end_min"],
                "push_min": e["push_min"],
                "taxi_min": e["taxi_min"],
                "hot_min": e["hot_min"],
                "released": e["released"],
                "held": e["held"],
                "cycles": e["cycles"],
                "lot_I": e["lot_I"],
                "lot_IV": e["lot_IV"],
                "entered_on_type_I": e["entered_on_type_I"],
                "hose_flush": e["hose_flush"],
            }
            for e in result["events"]
        ],
    }
    dispatch_bytes = (
        json.dumps(dispatch, separators=(",", ":"), sort_keys=True) + "\n"
    ).encode("utf-8")
    bay_lines = [
        json.dumps(occ, separators=(",", ":"), sort_keys=True)
        for occ in result["occupancies"]
    ]
    bays_bytes = ("\n".join(bay_lines) + "\n").encode("utf-8")
    meta = (
        f'profile = "shift-all"\n'
        f'flight_count = {result["flight_count"]}\n'
        f'released_count = {result["released_count"]}\n'
        f'held_count = {result["held_count"]}\n'
        f'cycle_count = {result["cycle_count"]}\n'
        f'flush_count = {result["flush_count"]}\n'
        f'liters_I = {result["liters_I"]}\n'
        f'liters_IV = {result["liters_IV"]}\n'
        f'shift_close_min = {result["shift_close_min"]}\n'
        f'resume_flights = {result["resume_flights"]}\n'
        f'hose_seal = "{result["hose_seal"]}"\n'
    ).encode("utf-8")
    (stage / "dispatch.json").write_bytes(dispatch_bytes)
    (stage / "bays.ndjson").write_bytes(bays_bytes)
    (stage / "meta.toml").write_bytes(meta)
    (stage / "scratch.json").write_text('{"pad":true}\n', encoding="utf-8")
    digest = hashlib.sha256(meta + b"\n" + dispatch_bytes + b"\n" + bays_bytes).hexdigest()
    (stage / "digest.txt").write_text(digest + "\n", encoding="utf-8")
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "w") as tf:
        for name in (
            "dispatch.json",
            "bays.ndjson",
            "meta.toml",
            "digest.txt",
            "scratch.json",
        ):
            data = (stage / name).read_bytes()
            info = tarfile.TarInfo(name=name)
            info.size = len(data)
            info.mtime = 0
            info.uid = 0
            info.gid = 0
            info.uname = "root"
            info.gname = "root"
            tf.addfile(info, io.BytesIO(data))
    return digest
