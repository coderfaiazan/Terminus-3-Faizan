# Report contract

`/app/environment/tools/run_recon.sh --all` writes exactly three files under
`/app/out/reports/`. Reruns on identical inputs must be byte-identical.

## JSON formatting

Every report is serialized with sorted keys, compact separators (`","` and `":"`),
no trailing spaces, and a single trailing newline. In Python terms:
`json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n"`.

## lineages.json

One object keyed by lineage id. Each lineage value holds:

- `attempts` - run ids in chain order, root first
- `valid_steps`, `replayed_steps`, `discarded_steps` - integers per rules 3-4
- `eval_points` - count of in-scope eval events (rule 4)
- `samples_seen`, `epochs_completed` - integers per rule 9
- `final_ema` - number per rule 5, 6 decimal places
- `best_checkpoint` - object `{"ema": <recomputed>, "run": <attempt>, "step": <int>}`
  per rule 8, or `null` when the lineage has no non-void checkpoint

## conflicts.json

- `duplicate_events` - integer, dropped retransmissions (rule 2)
- `voided_checkpoints` - array of `{"lineage", "run", "step"}` (rule 6), sorted by
  `(lineage, run, step)`
- `mismatched_checkpoints` - array of `{"lineage", "run", "step", "recorded",
  "recomputed"}` (rule 7), sorted by `(lineage, run, step)`

## meta.json

- `events_total` - number of JSONL lines ingested (before dedup)
- `duplicate_events` - same integer as conflicts.json
- `checkpoints_total` - number of YAML summaries read
- `lineages` - number of lineages
- `digest` - lowercase hex SHA-256 of: the full bytes of `lineages.json`, then one
  `\n` byte, then the full bytes of `conflicts.json` (each file's bytes include its
  own trailing newline)

The reports must be produced by running the reconciler against the sources; the digest
binds the two data reports so hand-edited report files fail verification.
