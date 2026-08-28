import sqlite3
from pathlib import Path


def load_flights(db_path: Path):
    con = sqlite3.connect(str(db_path))
    cur = con.execute(
        "SELECT flight_id, ac_class, offblock_min, taxi_min, fluid_need FROM queue"
    )
    flights = [
        {
            "flight_id": r[0],
            "ac_class": r[1],
            "offblock_min": int(r[2]),
            "taxi_min": int(r[3]),
            "fluid_need": r[4],
        }
        for r in cur.fetchall()
    ]
    con.close()
    return flights


def next_pair(remaining, bays, closures):
    flight = remaining[0]
    best_id = 1
    best_free = bays[0]["free_at"]
    for b_id, bay in enumerate(bays, 1):
        if bay["free_at"] < best_free:
            best_free = bay["free_at"]
            best_id = b_id
    bay = bays[best_id - 1]
    start = max(int(flight["offblock_min"]), int(bay["free_at"]))
    return flight, best_id, bay, start
