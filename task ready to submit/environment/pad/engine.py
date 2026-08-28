from copy import deepcopy
from pathlib import Path

from pad.assign import next_pair
from pad.journal import hose_seal, write_checkpoint
from pad.lots import COAT_MIN, LITERS_I, LITERS_IV, WASH_MIN, pick_lot
from pad.survive import coat_survives


def process_flight(flight, bay, lots, regimes, pads, start):
    ac = flight["ac_class"]
    need = flight["fluid_need"]
    entered_on_type_I = bay["last_fluid"] == "I"
    t = start
    flush_count = 0
    cycle_count = 0
    liters_I = 0
    liters_IV = 0
    lot_I = None
    lot_IV = None

    def do_flush(lot):
        nonlocal t, flush_count, liters_IV
        t += pads["flush_min"]
        lot["liters"] -= pads["flush_liters"]
        liters_IV += pads["flush_liters"]
        flush_count += 1
        bay["last_fluid"] = "IV"

    def do_wash():
        nonlocal t, cycle_count, liters_I, lot_I
        need_l = LITERS_I[ac]
        lot = pick_lot(lots, "I", need_l)
        if lot is None:
            raise RuntimeError(f"no Type I lot for {flight['flight_id']}")
        lot_I = lot["name"]
        lot["liters"] -= need_l
        liters_I += need_l
        t += WASH_MIN[ac]
        cycle_count += 1
        bay["last_fluid"] = "I"

    def do_coat():
        nonlocal t, cycle_count, liters_IV, lot_IV
        need_l = LITERS_IV[ac]
        lot = pick_lot(lots, "IV", need_l)
        if lot is None:
            raise RuntimeError(f"no Type IV lot for {flight['flight_id']}")
        lot_IV = lot["name"]
        lot["liters"] -= need_l
        liters_IV += need_l
        t += COAT_MIN[ac]
        cycle_count += 1
        bay["last_fluid"] = "IV"

    if need == "I":
        do_wash()
        fluid = "I"
        mix = lots[lot_I]["mix_pct"]
    else:
        do_wash()
        lot = pick_lot(lots, "IV", pads["flush_liters"] + LITERS_IV[ac])
        if lot is None:
            lot = pick_lot(lots, "IV", pads["flush_liters"])
        if lot is None:
            raise RuntimeError("flush lot missing after wash")
        do_flush(lot)
        do_coat()
        fluid = "IV"
        mix = lots[lot_IV]["mix_pct"]

    coat_end = t
    ok, hot_min = coat_survives(coat_end, flight["taxi_min"], fluid, mix, regimes)
    bay["free_at"] = coat_end
    rec = {
        "flight_id": flight["flight_id"],
        "bay": None,
        "start_min": start,
        "coat_end_min": coat_end,
        "push_min": coat_end,
        "taxi_min": int(flight["taxi_min"]),
        "hot_min": int(hot_min),
        "released": bool(ok),
        "held": (not ok),
        "cycles": cycle_count,
        "lot_I": lot_I,
        "lot_IV": lot_IV,
        "entered_on_type_I": bool(entered_on_type_I),
        "hose_flush": flush_count,
        "liters_I": liters_I,
        "liters_IV": liters_IV,
    }
    occ = {
        "flight_id": flight["flight_id"],
        "from_min": start,
        "to_min": coat_end,
        "last_fluid": bay["last_fluid"],
    }
    stats = {
        "flush_count": flush_count,
        "cycle_count": cycle_count,
        "liters_I": liters_I,
        "liters_IV": liters_IV,
    }
    return rec, occ, stats


def simulate(flights, regimes, pads, resume=None, root: Path | None = None):
    lots = deepcopy(pads["lots"])
    bays = [{"free_at": 0, "last_fluid": None} for _ in range(pads["bays"])]
    events = []
    occupancies = []
    flush_count = 0
    cycle_count = 0
    liters_I = 0
    liters_IV = 0
    done_ids = set()
    gen = 0
    resume_flights = 0

    if resume:
        lots = resume["lots"]
        bays = resume["bays"]
        events = list(resume["events"])
        occupancies = list(resume["occupancies"])
        flush_count = resume["flush_count"]
        cycle_count = resume["cycle_count"]
        liters_I = resume["liters_I"]
        liters_IV = resume["liters_IV"]
        done_ids = {e["flight_id"] for e in events}
        gen = resume["gen"]
        resume_flights = len(events)

    remaining = [f for f in flights if f["flight_id"] not in done_ids]

    while remaining:
        flight, bay_id, bay, start = next_pair(remaining, bays, pads["closures"])
        rec, occ, stats = process_flight(flight, bay, lots, regimes, pads, start)
        rec["bay"] = bay_id
        occ["bay"] = bay_id
        events.append(rec)
        occupancies.append(occ)
        flush_count += stats["flush_count"]
        cycle_count += stats["cycle_count"]
        liters_I += stats["liters_I"]
        liters_IV += stats["liters_IV"]
        remaining = [f for f in remaining if f["flight_id"] != flight["flight_id"]]
        gen += 1
        if root is not None:
            write_checkpoint(
                root,
                {
                    "gen": gen,
                    "flights_done": len(events),
                    "flush_count": flush_count,
                    "cycle_count": cycle_count,
                    "liters_I": liters_I,
                    "liters_IV": liters_IV,
                    "events": events,
                    "occupancies": occupancies,
                    "bays": bays,
                    "lots": lots,
                },
            )

    shift_close = max(bay["free_at"] for bay in bays)
    return {
        "events": events,
        "occupancies": occupancies,
        "flush_count": flush_count,
        "cycle_count": cycle_count,
        "liters_I": liters_I,
        "liters_IV": liters_IV,
        "released_count": sum(1 for e in events if e["released"]),
        "held_count": sum(1 for e in events if e["held"]),
        "flight_count": len(events),
        "shift_close_min": shift_close,
        "hose_seal": hose_seal(bays, lots),
        "bays": bays,
        "lots": lots,
        "gen": gen,
        "resume_flights": resume_flights,
    }
