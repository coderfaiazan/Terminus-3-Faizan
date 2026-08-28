#!/usr/bin/env python3
import os
import sqlite3
from pathlib import Path

root = Path(os.environ.get("PAD_ROOT", "/app/environment"))
sql_path = root / "data" / "seed_queue.sql"
db_path = root / "data" / "flights.sqlite"
if db_path.exists():
    db_path.unlink()
con = sqlite3.connect(str(db_path))
con.executescript(sql_path.read_text(encoding="utf-8"))
con.commit()
con.close()
