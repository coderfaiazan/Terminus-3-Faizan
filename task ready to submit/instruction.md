The pad desk under /app/environment has been pushing aircraft with holdover clocks that do not match /app/environment/docs/hot_tables.md. Repair the sources under /app/environment so /app/environment/tools/run_pad.sh --shift all writes /app/out/board.tar. Hand-packing the tar or editing board files after a run is not enough.

Queue is /app/environment/data/flights.sqlite, weather is /app/environment/data/weather.ndjson, and bays, lots, bay closures, and glycol deliveries are /app/environment/data/pads.toml. Archive members, digest binding, the checkpoint seal chain, and journal resume (including /app/out/stage/.partial) are in /app/environment/docs/board_contract.md.

Every sqlite row has to go through on a clean shift, with resume_flights 0. A second clean run has to be the same bytes. If stage still has a partial marker, resume from the journal with hose and lot state intact — not just the flight list — and resume_flights is how many occupancies were already on that checkpoint.
