import os
from pathlib import Path


def patch(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"anchor missing in {path}:\n{old[:180]}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


root = Path(os.environ.get("PAD_ROOT", "/app/environment"))

patch(
    root / "pad" / "hot.py",
    "def oat_band(oat: float) -> str:\n"
    "    if oat >= -3.0:\n"
    "        return \"warm\"\n"
    "    if oat >= -10.0:\n"
    "        return \"mid\"\n"
    "    return \"cold\"\n",
    "def oat_band(oat: float) -> str:\n"
    "    if oat > -3.0:\n"
    "        return \"warm\"\n"
    "    if oat > -10.0:\n"
    "        return \"mid\"\n"
    "    return \"cold\"\n",
)

patch(
    root / "pad" / "hot.py",
    "    value = table[precip][band]\n"
    "    return int(value)\n",
    "    value = table[precip][band]\n"
    "    if fluid == \"I\" and mix_pct < 50:\n"
    "        value = value // 2\n"
    "    return int(value)\n",
)

patch(
    root / "pad" / "survive.py",
    "def coat_survives(coat_end: int, taxi: int, fluid: str, mix_pct: int, regimes):\n"
    "    w = weather_at(regimes, coat_end)\n"
    "    hot0 = hot_minutes(fluid, mix_pct, w[\"oat_c\"], w[\"precip\"])\n"
    "    ok = hot0 > 0 and hot0 >= taxi\n"
    "    return ok, hot0\n",
    "def coat_survives(coat_end: int, taxi: int, fluid: str, mix_pct: int, regimes):\n"
    "    t_push = coat_end + taxi\n"
    "    t = coat_end\n"
    "    w0 = weather_at(regimes, coat_end)\n"
    "    hot0 = hot_minutes(fluid, mix_pct, w0[\"oat_c\"], w0[\"precip\"])\n"
    "    while t < t_push:\n"
    "        w = weather_at(regimes, t)\n"
    "        H = hot_minutes(fluid, mix_pct, w[\"oat_c\"], w[\"precip\"])\n"
    "        elapsed = t - coat_end\n"
    "        remaining = H - elapsed\n"
    "        end_seg = min(int(w[\"to_min\"]), t_push)\n"
    "        need = end_seg - t\n"
    "        if H == 0 or remaining < need:\n"
    "            return False, hot0\n"
    "        t = end_seg\n"
    "    return True, hot0\n",
)

patch(
    root / "pad" / "lots.py",
    "    deliveries.sort(key=lambda d: (d[\"at_min\"], d[\"lot\"]))\n"
    "    for row in deliveries:\n"
    "        lots[row[\"lot\"]][\"liters\"] += row[\"liters\"]\n"
    "    closures = []\n",
    "    deliveries.sort(key=lambda d: (d[\"at_min\"], d[\"lot\"]))\n"
    "    closures = []\n",
)

patch(
    root / "pad" / "lots.py",
    "def pick_lot(lots: dict, fluid: str, need: int):\n"
    "    candidates = [lot for lot in lots.values() if lot[\"fluid\"] == fluid]\n"
    "    if not candidates:\n"
    "        return None\n"
    "    return sorted(candidates, key=lambda lot: lot[\"name\"])[0]\n",
    "def pick_lot(lots: dict, fluid: str, need: int):\n"
    "    candidates = [\n"
    "        lot\n"
    "        for lot in lots.values()\n"
    "        if lot[\"fluid\"] == fluid and lot[\"liters\"] >= need\n"
    "    ]\n"
    "    if not candidates:\n"
    "        return None\n"
    "    return sorted(candidates, key=lambda lot: lot[\"name\"])[0]\n",
)

patch(
    root / "pad" / "assign.py",
    "def next_pair(remaining, bays, closures):\n"
    "    flight = remaining[0]\n"
    "    best_id = 1\n"
    "    best_free = bays[0][\"free_at\"]\n"
    "    for b_id, bay in enumerate(bays, 1):\n"
    "        if bay[\"free_at\"] < best_free:\n"
    "            best_free = bay[\"free_at\"]\n"
    "            best_id = b_id\n"
    "    bay = bays[best_id - 1]\n"
    "    start = max(int(flight[\"offblock_min\"]), int(bay[\"free_at\"]))\n"
    "    return flight, best_id, bay, start\n",
    "def windowed_start(offblock, bay, bay_id, closures):\n"
    "    start = max(int(offblock), int(bay[\"free_at\"]))\n"
    "    moved = True\n"
    "    while moved:\n"
    "        moved = False\n"
    "        for row in closures:\n"
    "            if row[\"bay\"] == bay_id and row[\"from_min\"] <= start < row[\"to_min\"]:\n"
    "                start = int(row[\"to_min\"])\n"
    "                moved = True\n"
    "    return start\n"
    "\n"
    "\n"
    "def next_pair(remaining, bays, closures):\n"
    "    best = None\n"
    "    for flight in remaining:\n"
    "        for b_id, bay in enumerate(bays, 1):\n"
    "            start = windowed_start(flight[\"offblock_min\"], bay, b_id, closures)\n"
    "            cand = (start, int(flight[\"offblock_min\"]), flight[\"flight_id\"], b_id)\n"
    "            if best is None or cand < best[0]:\n"
    "                best = (cand, flight, b_id, bay, start)\n"
    "    _cand, flight, bay_id, bay, start = best\n"
    "    return flight, bay_id, bay, start\n",
)

patch(
    root / "pad" / "engine.py",
    "from copy import deepcopy\n"
    "from pathlib import Path\n",
    "import hashlib\n"
    "from copy import deepcopy\n"
    "from pathlib import Path\n",
)

patch(
    root / "pad" / "engine.py",
    "    else:\n"
    "        do_wash()\n"
    "        lot = pick_lot(lots, \"IV\", pads[\"flush_liters\"] + LITERS_IV[ac])\n",
    "    else:\n"
    "        if bay[\"last_fluid\"] == \"I\":\n"
    "            lot = pick_lot(lots, \"IV\", pads[\"flush_liters\"] + LITERS_IV[ac])\n"
    "            if lot is None:\n"
    "                lot = pick_lot(lots, \"IV\", pads[\"flush_liters\"])\n"
    "            if lot is None:\n"
    "                raise RuntimeError(\"flush lot missing\")\n"
    "            do_flush(lot)\n"
    "        do_wash()\n"
    "        lot = pick_lot(lots, \"IV\", pads[\"flush_liters\"] + LITERS_IV[ac])\n",
)

patch(
    root / "pad" / "engine.py",
    "    done_ids = set()\n"
    "    gen = 0\n"
    "    resume_flights = 0\n"
    "\n"
    "    if resume:\n",
    "    done_ids = set()\n"
    "    gen = 0\n"
    "    resume_flights = 0\n"
    "    deliveries = pads[\"deliveries\"]\n"
    "    applied = 0\n"
    "    prev_seal = \"pad-genesis\"\n"
    "\n"
    "    if resume:\n",
)

patch(
    root / "pad" / "engine.py",
    "        done_ids = {e[\"flight_id\"] for e in events}\n"
    "        gen = resume[\"gen\"]\n"
    "        resume_flights = len(events)\n",
    "        done_ids = {e[\"flight_id\"] for e in events}\n"
    "        gen = resume[\"gen\"]\n"
    "        resume_flights = len(events)\n"
    "        applied = resume[\"deliveries_applied\"]\n"
    "        prev_seal = resume[\"seal\"]\n",
)

patch(
    root / "pad" / "engine.py",
    "    while remaining:\n"
    "        flight, bay_id, bay, start = next_pair(remaining, bays, pads[\"closures\"])\n"
    "        rec, occ, stats = process_flight(flight, bay, lots, regimes, pads, start)\n",
    "    while remaining:\n"
    "        flight, bay_id, bay, start = next_pair(remaining, bays, pads[\"closures\"])\n"
    "        while applied < len(deliveries) and deliveries[applied][\"at_min\"] <= start:\n"
    "            lots[deliveries[applied][\"lot\"]][\"liters\"] += deliveries[applied][\"liters\"]\n"
    "            applied += 1\n"
    "        rec, occ, stats = process_flight(flight, bay, lots, regimes, pads, start)\n",
)

patch(
    root / "pad" / "engine.py",
    "        gen += 1\n"
    "        if root is not None:\n"
    "            write_checkpoint(\n"
    "                root,\n"
    "                {\n"
    "                    \"gen\": gen,\n"
    "                    \"flights_done\": len(events),\n"
    "                    \"flush_count\": flush_count,\n"
    "                    \"cycle_count\": cycle_count,\n"
    "                    \"liters_I\": liters_I,\n"
    "                    \"liters_IV\": liters_IV,\n"
    "                    \"events\": events,\n"
    "                    \"occupancies\": occupancies,\n"
    "                    \"bays\": bays,\n"
    "                    \"lots\": lots,\n"
    "                },\n"
    "            )\n",
    "        gen += 1\n"
    "        prev_seal = hashlib.sha256(\n"
    "            f\"{prev_seal}|{hose_seal(bays, lots)}\".encode(\"utf-8\")\n"
    "        ).hexdigest()\n"
    "        if root is not None:\n"
    "            write_checkpoint(\n"
    "                root,\n"
    "                {\n"
    "                    \"gen\": gen,\n"
    "                    \"flights_done\": len(events),\n"
    "                    \"flush_count\": flush_count,\n"
    "                    \"cycle_count\": cycle_count,\n"
    "                    \"liters_I\": liters_I,\n"
    "                    \"liters_IV\": liters_IV,\n"
    "                    \"deliveries_applied\": applied,\n"
    "                    \"seal\": prev_seal,\n"
    "                    \"events\": events,\n"
    "                    \"occupancies\": occupancies,\n"
    "                    \"bays\": bays,\n"
    "                    \"lots\": lots,\n"
    "                },\n"
    "            )\n",
)

patch(
    root / "pad" / "engine.py",
    "        \"hose_seal\": hose_seal(bays, lots),\n"
    "        \"bays\": bays,\n",
    "        \"hose_seal\": hose_seal(bays, lots),\n"
    "        \"journal_seal\": prev_seal,\n"
    "        \"bays\": bays,\n",
)

patch(
    root / "pad" / "journal.py",
    "    data = json.loads(lines[-1])\n"
    "    bays = []\n"
    "    for bay in data.get(\"bays\", []):\n"
    "        bays.append({\"free_at\": int(bay.get(\"free_at\", 0)), \"last_fluid\": None})\n"
    "    pads_text = (root / \"data\" / \"pads.toml\").read_text(encoding=\"utf-8\")\n"
    "    from pad.lots import parse_pads\n"
    "\n"
    "    fresh = parse_pads(pads_text)\n"
    "    return {\n"
    "        \"gen\": int(data.get(\"gen\", 0)),\n"
    "        \"events\": data.get(\"events\", []),\n"
    "        \"occupancies\": data.get(\"occupancies\", []),\n"
    "        \"flush_count\": int(data.get(\"flush_count\", 0)),\n"
    "        \"cycle_count\": int(data.get(\"cycle_count\", 0)),\n"
    "        \"liters_I\": int(data.get(\"liters_I\", 0)),\n"
    "        \"liters_IV\": int(data.get(\"liters_IV\", 0)),\n"
    "        \"bays\": bays or [{\"free_at\": 0, \"last_fluid\": None} for _ in range(fresh[\"bays\"])],\n"
    "        \"lots\": deepcopy(fresh[\"lots\"]),\n"
    "    }\n",
    "    data = json.loads(lines[-1])\n"
    "    bays = []\n"
    "    for bay in data.get(\"bays\", []):\n"
    "        bays.append(\n"
    "            {\n"
    "                \"free_at\": int(bay.get(\"free_at\", 0)),\n"
    "                \"last_fluid\": bay.get(\"last_fluid\"),\n"
    "            }\n"
    "        )\n"
    "    lots = {}\n"
    "    for name, lot in data.get(\"lots\", {}).items():\n"
    "        lots[name] = {\n"
    "            \"name\": lot[\"name\"],\n"
    "            \"fluid\": lot[\"fluid\"],\n"
    "            \"mix_pct\": int(lot[\"mix_pct\"]),\n"
    "            \"liters\": int(lot[\"liters\"]),\n"
    "        }\n"
    "    return {\n"
    "        \"gen\": int(data.get(\"gen\", 0)),\n"
    "        \"events\": data.get(\"events\", []),\n"
    "        \"occupancies\": data.get(\"occupancies\", []),\n"
    "        \"flush_count\": int(data.get(\"flush_count\", 0)),\n"
    "        \"cycle_count\": int(data.get(\"cycle_count\", 0)),\n"
    "        \"liters_I\": int(data.get(\"liters_I\", 0)),\n"
    "        \"liters_IV\": int(data.get(\"liters_IV\", 0)),\n"
    "        \"deliveries_applied\": int(data.get(\"deliveries_applied\", 0)),\n"
    "        \"seal\": data.get(\"seal\", \"pad-genesis\"),\n"
    "        \"bays\": bays,\n"
    "        \"lots\": lots,\n"
    "    }\n",
)

patch(
    root / "pad" / "emit.py",
    "        f'hose_seal = \"{result[\"hose_seal\"]}\"\\n'\n"
    "    ).encode(\"utf-8\")\n",
    "        f'hose_seal = \"{result[\"hose_seal\"]}\"\\n'\n"
    "        f'journal_seal = \"{result[\"journal_seal\"]}\"\\n'\n"
    "    ).encode(\"utf-8\")\n",
)

patch(
    root / "pad" / "emit.py",
    "    (stage / \"scratch.json\").write_text('{\"pad\":true}\\n', encoding=\"utf-8\")\n"
    "    digest = hashlib.sha256(meta + b\"\\n\" + dispatch_bytes + b\"\\n\" + bays_bytes).hexdigest()\n"
    "    (stage / \"digest.txt\").write_text(digest + \"\\n\", encoding=\"utf-8\")\n"
    "    archive.parent.mkdir(parents=True, exist_ok=True)\n"
    "    with tarfile.open(archive, \"w\") as tf:\n"
    "        for name in (\n"
    "            \"dispatch.json\",\n"
    "            \"bays.ndjson\",\n"
    "            \"meta.toml\",\n"
    "            \"digest.txt\",\n"
    "            \"scratch.json\",\n"
    "        ):\n",
    "    digest = hashlib.sha256(dispatch_bytes + b\"\\n\" + bays_bytes + b\"\\n\" + meta).hexdigest()\n"
    "    (stage / \"digest.txt\").write_text(digest + \"\\n\", encoding=\"utf-8\")\n"
    "    archive.parent.mkdir(parents=True, exist_ok=True)\n"
    "    with tarfile.open(archive, \"w\") as tf:\n"
    "        for name in (\n"
    "            \"dispatch.json\",\n"
    "            \"bays.ndjson\",\n"
    "            \"meta.toml\",\n"
    "            \"digest.txt\",\n"
    "        ):\n",
)

patch(
    root / "tools" / "cli.py",
    "    out = OUT\n"
    "    stage = out / \"stage\"\n"
    "    partial = stage / \".partial\"\n"
    "    if out.exists():\n"
    "        shutil.rmtree(out)\n"
    "    stage.mkdir(parents=True, exist_ok=True)\n"
    "\n"
    "    pads = parse_pads((ROOT / \"data\" / \"pads.toml\").read_text(encoding=\"utf-8\"))\n"
    "    regimes = load_regimes(ROOT / \"data\" / \"weather.ndjson\")\n"
    "    flights = load_flights(ROOT / \"data\" / \"flights.sqlite\")\n"
    "    resume = None\n"
    "    if not journal_path(ROOT).exists():\n"
    "        journal_path(ROOT).write_text(\"\", encoding=\"utf-8\")\n"
    "    else:\n"
    "        journal_path(ROOT).write_text(\"\", encoding=\"utf-8\")\n",
    "    out = OUT\n"
    "    stage = out / \"stage\"\n"
    "    partial = stage / \".partial\"\n"
    "    resume = None\n"
    "    if partial.exists():\n"
    "        journal_path(ROOT).parent.mkdir(parents=True, exist_ok=True)\n"
    "        resume = read_checkpoint(ROOT)\n"
    "        stage.mkdir(parents=True, exist_ok=True)\n"
    "    else:\n"
    "        if out.exists():\n"
    "            shutil.rmtree(out)\n"
    "        stage.mkdir(parents=True, exist_ok=True)\n"
    "        journal_path(ROOT).parent.mkdir(parents=True, exist_ok=True)\n"
    "        journal_path(ROOT).write_text(\"\", encoding=\"utf-8\")\n"
    "\n"
    "    pads = parse_pads((ROOT / \"data\" / \"pads.toml\").read_text(encoding=\"utf-8\"))\n"
    "    regimes = load_regimes(ROOT / \"data\" / \"weather.ndjson\")\n"
    "    flights = load_flights(ROOT / \"data\" / \"flights.sqlite\")\n",
)

print("patched pad desk sources")
