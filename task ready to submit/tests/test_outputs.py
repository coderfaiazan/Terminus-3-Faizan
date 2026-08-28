"""Verifier for the deice pad shift board."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(os.environ.get("PAD_ROOT", "/app/environment"))
OUT = Path(os.environ.get("PAD_OUT", "/app/out"))
ARCHIVE = OUT / "board.tar"
JOURNAL = ROOT / "data" / "journal" / "checkpoints.ndjson"
WEATHER = ROOT / "data" / "weather.ndjson"
HELD_WEATHER = Path("/tests/heldout/weather.ndjson")
if not HELD_WEATHER.exists():
    HELD_WEATHER = Path(__file__).resolve().parent / "heldout" / "weather.ndjson"
BUNDLE_WEATHER = WEATHER.read_bytes() if WEATHER.exists() else b""

EXPECTED_MEMBERS = {"dispatch.json", "bays.ndjson", "meta.toml", "digest.txt"}
GOLDEN_DIGEST = "f403cd87b1935245983483f5710c6955a2e45a674b491737898347300b0ef2d7"
GOLDEN_HOSE = "2af942ebb24bfb73255e833958fd56342cb9318e2578aaf398512faf2865c2dd"
GOLDEN_JOURNAL_SEAL = "623fd22dc19fed0927ac1be6f9d99a66a532f2d15d1695ce437600af4cb61359"
GOLDEN_ORDER = [
    "EZY19",
    "DL441",
    "LH902",
    "BA14",
    "AF77",
    "KL9",
    "SK3",
    "UA5",
    "QF2",
    "IB60",
    "RY8",
    "TP7",
]
GOLDEN_RELEASED = {"EZY19", "LH902", "BA14", "KL9", "QF2", "IB60", "RY8", "TP7"}
GOLDEN_HELD = {"DL441", "AF77", "SK3", "UA5"}
GOLDEN_OCC = [
    {"bay": 1, "flight_id": "EZY19", "from_min": 0, "last_fluid": "IV", "to_min": 27},
    {"bay": 2, "flight_id": "DL441", "from_min": 4, "last_fluid": "I", "to_min": 22},
    {"bay": 2, "flight_id": "LH902", "from_min": 22, "last_fluid": "IV", "to_min": 55},
    {"bay": 1, "flight_id": "BA14", "from_min": 41, "last_fluid": "IV", "to_min": 61},
    {"bay": 2, "flight_id": "AF77", "from_min": 55, "last_fluid": "I", "to_min": 67},
    {"bay": 1, "flight_id": "KL9", "from_min": 61, "last_fluid": "IV", "to_min": 99},
    {"bay": 2, "flight_id": "SK3", "from_min": 67, "last_fluid": "I", "to_min": 75},
    {"bay": 2, "flight_id": "UA5", "from_min": 75, "last_fluid": "I", "to_min": 87},
    {"bay": 2, "flight_id": "QF2", "from_min": 87, "last_fluid": "IV", "to_min": 131},
    {"bay": 1, "flight_id": "IB60", "from_min": 99, "last_fluid": "IV", "to_min": 126},
    {"bay": 1, "flight_id": "RY8", "from_min": 126, "last_fluid": "I", "to_min": 134},
    {"bay": 2, "flight_id": "TP7", "from_min": 131, "last_fluid": "IV", "to_min": 151},
]
GOLDEN_CLOSED_LOTS = {"A": 10, "B": 5, "C": 90, "E": 490}

_AGENT_UID = 65534
_AGENT_GID = 65534


def _chown_tree(path: Path) -> None:
    if os.name == "nt" or not hasattr(os, "geteuid") or os.geteuid() != 0:
        return
    path.mkdir(parents=True, exist_ok=True)
    for dirpath, dirnames, filenames in os.walk(path, followlinks=False):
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
    if os.name == "nt":
        return inner
    setpriv = shutil.which("setpriv")
    if not setpriv:
        raise RuntimeError("setpriv is required to drop privileges before agent code")
    # Keep setpriv --reuid on one argv construction line so the drop is explicit.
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
    env = os.environ.copy()
    env["PAD_ROOT"] = str(ROOT)
    env["PAD_OUT"] = str(OUT)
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
    script = ROOT / "tools" / "run_pad.sh"
    if script.exists() and os.name != "nt":
        inner = ["bash", str(script), "--shift", "all"]
    else:
        inner = [sys.executable, str(ROOT / "tools" / "cli.py"), "--shift", "all"]
    return subprocess.run(
        _agent_cmd(inner),
        cwd=str(ROOT),
        env=env,
        text=True,
        capture_output=True,
        timeout=120,
    )


def restore_weather() -> None:
    if BUNDLE_WEATHER:
        WEATHER.write_bytes(BUNDLE_WEATHER)


def run_clean_shift():
    restore_weather()
    JOURNAL.parent.mkdir(parents=True, exist_ok=True)
    JOURNAL.write_text("", encoding="utf-8")
    if OUT.exists():
        shutil.rmtree(OUT)
    proc = _run_cli()
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert ARCHIVE.exists(), proc.stdout + proc.stderr
    return load_archive(ARCHIVE)


def load_archive(path: Path) -> dict:
    listing = []
    files = {}
    with tarfile.open(path, "r") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            listing.append(member.name)
            files[member.name] = tf.extractfile(member).read()
    return {"names": listing, "files": files}


def records(bundle: dict):
    dispatch = json.loads(bundle["files"]["dispatch.json"])
    bays = [
        json.loads(line)
        for line in bundle["files"]["bays.ndjson"].decode("utf-8").splitlines()
        if line.strip()
    ]
    return dispatch, bays


def parse_meta(blob: bytes) -> dict:
    meta = {}
    for line in blob.decode("utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"')
        if value.isdigit():
            meta[key] = int(value)
        else:
            meta[key] = value
    return meta


def by_id(dispatch):
    return {row["flight_id"]: row for row in dispatch["flights"]}


def hose_body(bays, lots) -> str:
    parts = [
        f"{i + 1}:{bay['last_fluid'] or 'none'}:{bay['free_at']}"
        for i, bay in enumerate(bays)
    ]
    lot_parts = [
        f"{name}:{lots[name]['fluid']}:{lots[name]['liters']}"
        for name in sorted(lots)
    ]
    return "|".join(parts + lot_parts)


def journal_lines():
    return [
        json.loads(ln)
        for ln in JOURNAL.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]


def test_archive_members_and_digest_binding():
    """Board tar has exactly the four contract members and the bound digest."""
    bundle = run_clean_shift()
    assert set(bundle["names"]) == EXPECTED_MEMBERS
    assert len(bundle["names"]) == 4
    assert "scratch.json" not in bundle["names"]
    dispatch = json.loads(bundle["files"]["dispatch.json"])
    assert dispatch["run_id"] == "shift-all"
    digest = bundle["files"]["digest.txt"].decode("utf-8").strip()
    assert digest == GOLDEN_DIGEST
    payload = (
        bundle["files"]["dispatch.json"]
        + b"\n"
        + bundle["files"]["bays.ndjson"]
        + b"\n"
        + bundle["files"]["meta.toml"]
    )
    assert hashlib.sha256(payload).hexdigest() == digest
    assert digest == digest.lower()
    assert len(digest) == 64


def test_dispatch_order_and_release_set():
    """Earliest-start assignment yields the bundled flight order and release set."""
    dispatch, _ = records(run_clean_shift())
    ids = [row["flight_id"] for row in dispatch["flights"]]
    assert ids == GOLDEN_ORDER
    released = {row["flight_id"] for row in dispatch["flights"] if row["released"]}
    held = {row["flight_id"] for row in dispatch["flights"] if row["held"]}
    assert released == GOLDEN_RELEASED
    assert held == GOLDEN_HELD
    for row in dispatch["flights"]:
        assert row["held"] is (not row["released"])
        assert row["push_min"] == row["coat_end_min"]


def test_ezy19_two_step_type_iv():
    """First occupancy is a Type IV two-step on bay 1 with a post-wash flush."""
    row = by_id(records(run_clean_shift())[0])["EZY19"]
    assert row["bay"] == 1
    assert row["start_min"] == 0
    assert row["coat_end_min"] == 27
    assert row["released"] is True
    assert row["lot_I"] == "A"
    assert row["lot_IV"] == "B"
    assert row["entered_on_type_I"] is False
    assert row["hose_flush"] == 1
    assert row["hot_min"] == 80
    assert row["cycles"] == 2


def test_dl441_mid_taxi_weather_step_holds():
    """Coat-end Type I holdover covers the taxi on paper; the snow_light step still holds DL441."""
    row = by_id(records(run_clean_shift())[0])["DL441"]
    assert row["bay"] == 2
    assert row["start_min"] == 4
    assert row["coat_end_min"] == 22
    assert row["taxi_min"] == 10
    assert row["hot_min"] == 11
    assert row["hot_min"] >= row["taxi_min"]
    assert row["released"] is False
    assert row["held"] is True
    assert row["lot_I"] == "A"
    assert row["lot_IV"] is None


def test_lh902_preflush_after_type_i_bay():
    """A Type IV following Type I on the same bay burns two flushes; flush planning covers flush plus coat."""
    row = by_id(records(run_clean_shift())[0])["LH902"]
    assert row["entered_on_type_I"] is True
    assert row["hose_flush"] == 2
    assert row["bay"] == 2
    assert row["start_min"] == 22
    assert row["coat_end_min"] == 55
    assert row["hot_min"] == 35
    assert row["released"] is True
    assert row["lot_I"] == "A"
    assert row["lot_IV"] == "B"


def test_ba14_closure_pushes_start():
    """Bay 1 closure [23,41) pushes BA14 to start 41, before the lot A delivery matures."""
    rows = by_id(records(run_clean_shift())[0])
    row = rows["BA14"]
    assert row["bay"] == 1
    assert row["start_min"] == 41
    assert row["coat_end_min"] == 61
    assert row["lot_I"] == "C"
    assert row["lot_IV"] == "B"
    assert row["hot_min"] == 35
    assert row["released"] is True
    assert rows["EZY19"]["coat_end_min"] == 27
    for occ_start in (rows["BA14"]["start_min"], rows["KL9"]["start_min"]):
        assert not (23 <= occ_start < 41) or occ_start >= 41


def test_af77_delivery_matures_at_start():
    """The lot A delivery lands before AF77's draw, so AF77 washes from A and dies mid-taxi."""
    row = by_id(records(run_clean_shift())[0])["AF77"]
    assert row["bay"] == 2
    assert row["start_min"] == 55
    assert row["coat_end_min"] == 67
    assert row["lot_I"] == "A"
    assert row["taxi_min"] == 4
    assert row["hot_min"] == 6
    assert row["hot_min"] >= row["taxi_min"]
    assert row["released"] is False


def test_kl9_delivery_b_and_release():
    """The lot B delivery matures at KL9's start, so its coat stays on B and cold frost still releases it."""
    row = by_id(records(run_clean_shift())[0])["KL9"]
    assert row["bay"] == 1
    assert row["start_min"] == 61
    assert row["coat_end_min"] == 99
    assert row["lot_I"] == "C"
    assert row["lot_IV"] == "B"
    assert row["hot_min"] == 20
    assert row["released"] is True


def test_tie_break_sk3_before_ua5():
    """SK3 and UA5 share off-block 30; the flight-id tie-break runs SK3 first on bay 2."""
    dispatch, _ = records(run_clean_shift())
    ids = [row["flight_id"] for row in dispatch["flights"]]
    rows = by_id(dispatch)
    assert ids.index("SK3") < ids.index("UA5")
    assert rows["SK3"]["bay"] == 2
    assert rows["UA5"]["bay"] == 2
    assert rows["SK3"]["start_min"] == 67
    assert rows["UA5"]["start_min"] == 75
    assert rows["SK3"]["released"] is False
    assert rows["UA5"]["released"] is False
    assert rows["UA5"]["lot_I"] == "C"


def test_meta_counts_and_seals():
    """Metadata counts, close clock, hose seal, and chained journal seal match the closed shift."""
    bundle = run_clean_shift()
    dispatch, bays = records(bundle)
    meta = parse_meta(bundle["files"]["meta.toml"])
    assert meta["flight_count"] == 12
    assert meta["released_count"] == 8
    assert meta["held_count"] == 4
    assert meta["cycle_count"] == 19
    assert meta["flush_count"] == 9
    assert meta["liters_I"] == 770
    assert meta["liters_IV"] == 705
    assert meta["shift_close_min"] == 151
    assert meta["resume_flights"] == 0
    assert meta["hose_seal"] == GOLDEN_HOSE
    assert meta["journal_seal"] == GOLDEN_JOURNAL_SEAL
    assert meta["profile"] == "shift-all"
    assert len(dispatch["flights"]) == 12
    assert len(bays) == 12
    assert [row["flight_id"] for row in bays] == GOLDEN_ORDER


def test_occupancy_timeline_matches_dispatch():
    """Bay occupancy windows, hose fluid, and order match the closed shift, not a self-consistent fake."""
    dispatch, bays = records(run_clean_shift())
    assert bays == GOLDEN_OCC
    for flight, occ in zip(dispatch["flights"], bays):
        assert occ["flight_id"] == flight["flight_id"]
        assert occ["bay"] == flight["bay"]
        assert occ["from_min"] == flight["start_min"]
        assert occ["to_min"] == flight["coat_end_min"]


def test_clean_rerun_is_byte_identical():
    """Two clean shifts emit identical archive member bytes."""
    first = run_clean_shift()
    second = run_clean_shift()
    for name in EXPECTED_MEMBERS:
        assert first["files"][name] == second["files"][name]


def test_journal_chain_and_deliveries():
    """Checkpoints chain their seals from pad-genesis and track delivery maturation."""
    bundle = run_clean_shift()
    lines = journal_lines()
    assert len(lines) == 12
    prev = "pad-genesis"
    for obj in lines:
        assert "bays" in obj and "lots" in obj
        assert "last_fluid" in obj["bays"][0]
        body = hose_body(obj["bays"], obj["lots"])
        hose = hashlib.sha256(body.encode("utf-8")).hexdigest()
        prev = hashlib.sha256(f"{prev}|{hose}".encode("utf-8")).hexdigest()
        assert obj["seal"] == prev
    meta = parse_meta(bundle["files"]["meta.toml"])
    assert meta["journal_seal"] == prev
    last = lines[-1]
    assert {k: v["liters"] for k, v in last["lots"].items()} == GOLDEN_CLOSED_LOTS
    assert last["deliveries_applied"] == 2
    assert lines[1]["deliveries_applied"] == 0
    assert lines[5]["deliveries_applied"] == 2
    assert last["bays"][0]["last_fluid"] == "I"
    assert last["bays"][1]["last_fluid"] == "IV"


def test_partial_resume_depth_two():
    """Resuming from the second checkpoint with .partial restores hose, lots, and the seal chain."""
    clean = run_clean_shift()
    lines = [ln for ln in JOURNAL.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 12
    JOURNAL.write_text(lines[1] + "\n", encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    stage = OUT / "stage"
    stage.mkdir(parents=True, exist_ok=True)
    (stage / ".partial").write_text("1", encoding="utf-8")
    proc = _run_cli()
    assert proc.returncode == 0, proc.stdout + proc.stderr
    recovered = load_archive(ARCHIVE)
    rec_meta = parse_meta(recovered["files"]["meta.toml"])
    clean_meta = parse_meta(clean["files"]["meta.toml"])
    assert rec_meta["resume_flights"] == 2
    assert clean_meta["resume_flights"] == 0
    assert recovered["files"]["dispatch.json"] == clean["files"]["dispatch.json"]
    assert recovered["files"]["bays.ndjson"] == clean["files"]["bays.ndjson"]
    assert rec_meta["hose_seal"] == clean_meta["hose_seal"]
    assert rec_meta["journal_seal"] == clean_meta["journal_seal"]
    assert rec_meta["liters_I"] == clean_meta["liters_I"]
    assert rec_meta["liters_IV"] == clean_meta["liters_IV"]
    assert rec_meta["flush_count"] == clean_meta["flush_count"]
    assert rec_meta["shift_close_min"] == clean_meta["shift_close_min"]
    assert not (OUT / "stage" / ".partial").exists()
    dispatch = json.loads(recovered["files"]["dispatch.json"])
    assert by_id(dispatch)["LH902"]["hose_flush"] == 2


def test_partial_resume_depth_six_keeps_deliveries():
    """Resuming after KL9 must not re-apply matured deliveries and must keep the chain."""
    clean = run_clean_shift()
    lines = [ln for ln in JOURNAL.read_text(encoding="utf-8").splitlines() if ln.strip()]
    JOURNAL.write_text(lines[5] + "\n", encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    stage = OUT / "stage"
    stage.mkdir(parents=True, exist_ok=True)
    (stage / ".partial").write_text("1", encoding="utf-8")
    proc = _run_cli()
    assert proc.returncode == 0, proc.stdout + proc.stderr
    recovered = load_archive(ARCHIVE)
    rec_meta = parse_meta(recovered["files"]["meta.toml"])
    clean_meta = parse_meta(clean["files"]["meta.toml"])
    assert rec_meta["resume_flights"] == 6
    assert recovered["files"]["dispatch.json"] == clean["files"]["dispatch.json"]
    assert recovered["files"]["bays.ndjson"] == clean["files"]["bays.ndjson"]
    assert rec_meta["journal_seal"] == clean_meta["journal_seal"]
    assert rec_meta["hose_seal"] == clean_meta["hose_seal"]
    assert rec_meta["liters_I"] == clean_meta["liters_I"]
    assert rec_meta["liters_IV"] == clean_meta["liters_IV"]
    tail = journal_lines()
    assert len(tail) == 7
    assert tail[-1]["deliveries_applied"] == 2


def test_heldout_weather_changes_releases():
    """A held-out forecast must be honored by the repaired program, not a hardcoded board."""
    bundled = run_clean_shift()
    bundled_digest = bundled["files"]["digest.txt"]
    assert HELD_WEATHER.exists()
    try:
        WEATHER.write_bytes(HELD_WEATHER.read_bytes())
        JOURNAL.write_text("", encoding="utf-8")
        if OUT.exists():
            shutil.rmtree(OUT)
        proc = _run_cli()
        assert proc.returncode == 0, proc.stdout + proc.stderr
        held = load_archive(ARCHIVE)
        assert held["files"]["digest.txt"] != bundled_digest
        dispatch = json.loads(held["files"]["dispatch.json"])
        rows = by_id(dispatch)
        assert rows["DL441"]["released"] is False
        assert rows["DL441"]["hot_min"] == 11
        assert rows["SK3"]["released"] is True
        assert rows["SK3"]["hot_min"] == 6
        assert rows["UA5"]["released"] is True
        assert rows["UA5"]["hot_min"] == 4
        assert rows["AF77"]["released"] is True
        assert rows["AF77"]["hot_min"] == 6
        assert rows["KL9"]["hot_min"] == 45
        assert rows["RY8"]["hot_min"] == 8
        held_set = {r["flight_id"] for r in dispatch["flights"] if r["held"]}
        assert held_set == {"DL441"}
    finally:
        restore_weather()


def test_freezing_drizzle_band_edge_and_mix():
    """Freezing drizzle at the -3 C edge uses the mid row, and the thin tote halves it."""
    try:
        WEATHER.write_text(
            '{"from_min": 0, "to_min": 300, "oat_c": -3.0, "precip": "freezing_drizzle"}\n',
            encoding="utf-8",
        )
        JOURNAL.write_text("", encoding="utf-8")
        if OUT.exists():
            shutil.rmtree(OUT)
        proc = _run_cli()
        assert proc.returncode == 0, proc.stdout + proc.stderr
        dispatch = json.loads(load_archive(ARCHIVE)["files"]["dispatch.json"])
        rows = by_id(dispatch)
        assert rows["EZY19"]["hot_min"] == 10
        assert rows["EZY19"]["released"] is True
        assert rows["DL441"]["hot_min"] == 2
        assert rows["DL441"]["released"] is False
        assert rows["UA5"]["hot_min"] == 1
        assert rows["UA5"]["released"] is False
        assert rows["RY8"]["hot_min"] == 2
        assert rows["RY8"]["released"] is False
        assert rows["KL9"]["hot_min"] == 10
        assert rows["KL9"]["released"] is True
        released = {r["flight_id"] for r in dispatch["flights"] if r["released"]}
        assert released == {"BA14", "EZY19", "IB60", "KL9", "LH902", "TP7"}
    finally:
        restore_weather()
