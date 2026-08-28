# Board archive contract

`/app/environment/tools/run_pad.sh --shift all` writes `/app/out/board.tar`.

The archive contains exactly four regular members, in any tar order: `dispatch.json`, `bays.ndjson`, `meta.toml`, `digest.txt`. Staging helpers such as `scratch.json` must not appear.

## dispatch.json

UTF-8 JSON object with `run_id` equal to `shift-all` and a `flights` array. Each flight object has:

- `flight_id` (string)
- `bay` (integer, 1-based)
- `start_min`, `coat_end_min`, `push_min`, `taxi_min`, `hot_min`, `cycles`, `hose_flush` (integers)
- `released`, `held`, `entered_on_type_I` (booleans)
- `lot_I` (string)
- `lot_IV` (string or null)

`push_min` equals `coat_end_min`. `held` is the negation of `released`. Compact JSON (no extra spaces) with sorted keys and a trailing newline.

## bays.ndjson

One JSON object per occupancy, same order as `flights`, fields `bay`, `flight_id`, `from_min`, `to_min`, `last_fluid`. Trailing newline.

## meta.toml

```
profile = "shift-all"
flight_count = ...
released_count = ...
held_count = ...
cycle_count = ...
flush_count = ...
liters_I = ...
liters_IV = ...
shift_close_min = ...
resume_flights = ...
hose_seal = "..."
journal_seal = "..."
```

Counts must agree with the dispatch rows. `shift_close_min` is the maximum bay free-at at close. `resume_flights` is 0 on a clean shift and equals the number of occupancies already in the loaded checkpoint when `/app/out/stage/.partial` is set. `hose_seal` is the lowercase hex SHA-256 of the pipe-joined bay states `bay:last_fluid:free_at` in bay number order, then each lot `name:fluid:liters` in lot-name order. Idle last_fluid is the token `none`. `journal_seal` is the seal of the last journal checkpoint (see Journal).

## digest.txt

64 lowercase hex characters plus a newline. Value is SHA-256 over `dispatch.json` bytes, then a newline, then `bays.ndjson` bytes, then a newline, then `meta.toml` bytes.

## Journal

`/app/environment/data/journal/checkpoints.ndjson` appends one JSON object after each completed occupancy. Fields include `gen`, `flights_done`, `flush_count`, `cycle_count`, `liters_I`, `liters_IV`, `deliveries_applied`, `seal`, `events`, `occupancies`, `bays`, and `lots`.

`deliveries_applied` counts how many scheduled deliveries have been added to lot stock so far. `seal` is a chained checkpoint seal: the SHA-256 hex of the previous checkpoint's seal, a pipe, and the hose seal computed from this checkpoint's bay and lot state (same formula as `hose_seal` in meta.toml). The first checkpoint chains from the literal string `pad-genesis`.

When `/app/out/stage/.partial` exists, the next run must not wipe `/app/out` first. It loads the last journal line, restores bay `last_fluid`, bay `free_at`, lot liters, `deliveries_applied`, and the seal chain position, and continues with flights not already in `events`. After a successful board write the partial marker is removed. Resumed `dispatch.json` and `bays.ndjson` must match a clean shift, the resumed `journal_seal` must equal the clean shift's, and `resume_flights` equals the occupancy count already stored in that checkpoint.
