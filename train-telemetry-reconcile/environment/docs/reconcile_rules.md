# Telemetry reconciliation rules

These rules are normative. The reconciler under `/app/environment/recon` must implement
them exactly. Two telemetry sources exist for every CPU training campaign:

- `data/events.jsonl` - the trainer event stream, one JSON object per line. Kinds:
  `train_step` (fields `run`, `step`, `seq`, `ts`, `loss`), `eval` (fields `run`, `step`,
  `seq`, `ts`, `eval_loss`), and `resume` (fields `run`, `seq`, `ts`, `from_run`,
  `from_step`). Lines arrive out of order and may be retransmitted.
- `data/checkpoints/*.yaml` - one checkpoint summary per file, written by the checkpoint
  hook. Each holds `checkpoint.run`, `checkpoint.global_step`, `checkpoint.ema_loss`,
  `checkpoint.samples_seen`, and `checkpoint.wall_secs`.

`data/config.yaml` declares `dataset.size` (samples per epoch), the per-lineage
`batch_size` under `lineages`, and `run_lineage`, which maps each **root attempt** (an
attempt that never resumed) to its lineage id.

## 1. Ordering

Events are ordered per attempt by `(run, step, seq)`, where a missing `step` (resume
events) sorts as `-1`. `seq` is assigned by the trainer and is authoritative;
`ts` is collector wall-clock time and carries jitter, so it must never decide order.

## 2. Deduplication

The collector retransmits. Two events are the same event when they agree on
`(run, kind, step, seq)`; only the first in order is kept. Retransmitted copies may
carry a different `ts`. The number of dropped copies is reported as
`duplicate_events`.

## 3. Attempts, lineages, and resume chains

Each `run` value is one trainer attempt. A `resume` event in attempt B naming
`from_run: A` makes B the continuation of A. Chains may be longer than one hop
(A resumed by B, B resumed by C); the lineage of any attempt is found by walking
`from_run` links all the way back to the root attempt, then reading
`run_lineage[root]` from the config. The attempts of a lineage are reported in chain
order, root first.

## 4. Rollback: valid, orphaned, and replayed steps

When attempt B resumes from `(A, S)`:

- Attempt A's **cut** is `S`. A's train steps with `step > S` ran after the state that
  survived and are **orphaned**: they never reached a checkpoint that anything resumed
  from. Step `S` itself is **valid**. Orphaned steps are excluded from every aggregate
  and counted per lineage as `discarded_steps`.
- Attempt B's **replay boundary** is `S`. B's train steps with `step <= S` are warm-up
  **replays** of work already credited to A: excluded from every aggregate, counted per
  lineage as `replayed_steps`, and never counted as discarded.
- B's valid steps therefore start at `S + 1` and end at B's own cut (or run to the end
  of the stream when nothing resumed from B).

A root attempt has replay boundary `0`. An `eval` event is in scope for
`eval_points` exactly when its `step` lies in the valid range of its attempt.

## 5. Smoothed loss (EMA)

The reconciled loss curve is an exponential moving average over the lineage's valid
train steps taken in chain order:

- `ema_1 = round6(loss_1)` - the EMA is seeded with the **first valid loss**, not zero.
- `ema_t = round6(0.9 * ema_{t-1} + 0.1 * loss_t)` for every later valid step.

`round6` rounds to 6 decimal places, half away from zero, and is applied at **every**
step, not only at the end. `final_ema` is the EMA after the lineage's last valid step.

## 6. Checkpoint authority and voiding

The YAML summaries are authoritative for the existence and placement of checkpoints,
except when a checkpoint sits in an orphaned region: a checkpoint of attempt A with
`global_step` strictly greater than A's cut is **void** (its state was thrown away by
the rollback). A checkpoint exactly at the cut is not void. Void checkpoints are
excluded from best-checkpoint selection and listed in the conflicts report.

## 7. Cross-checking recorded EMA values

For every non-void checkpoint, the reconciler recomputes the EMA at that checkpoint's
`global_step` from the event stream (rule 5). When the recorded `checkpoint.ema_loss`
differs from the recomputed value by more than `0.0000005`, the checkpoint is reported
under `mismatched_checkpoints` with both values. The recomputed value is authoritative
everywhere else in the reports.

## 8. Best checkpoint

The best checkpoint of a lineage is the non-void checkpoint with the lowest
**recomputed** EMA; ties break to the **earliest** `global_step`. The reported `ema` is
the recomputed value.

## 9. Samples and epochs

`samples_seen = valid_steps * batch_size` for the lineage. `epochs_completed` is
`samples_seen` divided by `dataset.size`, floored - a lineage whose samples land
exactly on a multiple of the dataset size has completed that many epochs (e.g.
4800 samples over a 4800-sample dataset is 1 completed epoch).

## 10. Source normalization

JSONL events are normalized through a jq projection (the `jq` PyPI package); YAML
summaries and the config are normalized through the `yq` CLI (the `yq` PyPI package,
which applies jq filters to YAML). Pinned versions are declared in
`/app/environment/requirements.txt` and preinstalled in the image.
