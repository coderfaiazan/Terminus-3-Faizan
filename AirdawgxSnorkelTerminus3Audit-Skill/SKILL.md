---
name: terminus3-task-batch-audit
description: >-
  Audit a batch of Terminus 3 / Terminal-Bench 3.0 coding tasks for cloning,
  templating, and Review-Checklist compliance. Detects duplicates and re-skins
  both WITHIN a tasker and ACROSS taskers, tiers them by instruction-paragraph
  match (MAJOR/MEDIUM/MINOR), finds the same task submitted under different
  tasker IDs, and separately runs every High/Medium/Low criterion from the
  Terminus 3 Review Checklist — separate-verifier wiring, artifacts, [metadata],
  digest pinning, rubric syntax, answer leakage, grade-time answer-key exposure
  (readable /tests while agent code runs), oracle determinism. Writes a
  contributor-facing 29-criterion Quality Check report per task, plus an xlsx and
  per-tasker and cross-tasker reports with quoted evidence. Works on a whole
  batch, one tasker, or a single task directory. Use when asked to check Terminus
  3 tasks for similarity, templating, duplication, boilerplate reuse, "same
  problem different clothing", false test cases, reviewer-checklist compliance,
  or to produce a Quality Check report to send back to a contributor.
---

# Terminus 3 Task Batch Audit

Runs a **6-stage** audit: five deterministic scripts, then a **required agent
deep-read** (Stage 6). Stages 1–5 produce evidence-backed similarity reports
*and* a Terminus 3 compliance verdict per task. Stage 6 confirms the flags and
summarizes for the user. Prefer running the scripts as-is over re-deriving the
logic; they encode the agreed calibration and the published checklist severities.

## The governing rule: scripts triage, reading decides

**Never report a verdict on a task you have not read.** The scripts narrow a batch
down to what deserves attention and supply quoted evidence. They do not decide
anything. A task is only cleared, blocked, or reported once its files have been
read in context.

This is not a style preference — it is what the failure data shows, in both
directions:

- **A script PASS means "no pattern matched", not "the task is sound."** The two
  defects reviewers reject Terminus 3 tasks for most often are *grading against
  data the agent can rewrite* and *documented behaviour that no test exercises*.
  Neither is fully mechanizable. A batch audited by scripts alone passed three
  tasks that a contextual read blocked outright — one graded its expected values
  from files the agent owns, one shipped a verifier image that cannot build, one
  graded a hand-writable JSON that the verifier never checked by running anything.
- **A script flag means "look here", not "this is broken."** In that same batch
  the first scripted pass produced 13 BLOCKs of which nearly all were wrong:
  verifier-owned scratch paths read as undeclared artifacts, a pip flag value read
  as an unpinned package, `pytest` "missing" because it sat in a lock file. Every
  one dissolved on reading the file.

So: run every stage, then read. Flags are leads to confirm against source, and a
clean scan is the beginning of the review rather than the end of it. §"What the
scripts cannot see" lists what you are personally responsible for checking.

This skill targets **Terminus 3 / Terminal-Bench 3.0**. The Terminus 2nd Edition
version of this audit does not apply: the verifier now runs in its own container,
`artifacts` gates what it can see, descriptive fields moved under `[metadata]`,
difficulty tiers were renamed, and rubrics ship with the task.

## Input shape

`AUDIT_BATCH_ROOT` accepts three shapes, auto-detected:

| Given | Detected as | You get |
| --- | --- | --- |
| `<root>/<tasker>/<task>/` | **batch** | Everything below |
| `<root>/<task>/` | **one tasker** | Quality Check per task + within-tasker similarity |
| `<root>/` containing `task.toml` | **single task** | Quality Check report only |

Similarity needs at least two tasks to compare, so a single task skips Stages
2/2b/4/5 and runs `extract.py → quality.py → report_quality.py` only. With more
than one task, run every stage: each task gets its own Quality Check report *and*
its own similarity verdict, and the batch gets the cross-task and cross-tasker
reports on top.

The batch shape:

```
<BATCH_ROOT>/<tasker>/<task>/
    task.toml                 artifacts (top-level) + [metadata] + [verifier] + [agent] + [environment]
    instruction.md
    environment/Dockerfile    agent-facing image (or docker-compose.yaml)
    solution/solve.sh         oracle; code may be heredoc'd here or in sibling files
    tests/Dockerfile          separate verifier image
    tests/test.sh             verifier entrypoint
    tests/test_outputs.py     pytest assertions
    rubrics.txt               added by Snorkel at packaging — absent in raw ZIPs
    README.md                 added by Snorkel at packaging
```

Tasker and task folder names are auto-discovered. Names may be descriptive
(`wal-recovery-ordering`), hashes (`0872a0cb`), or `<uuid>_submission_<timestamp>`
(submission history — treated as normal tasks; identical resubmissions surface
as EXACT-DUPLICATE).

`rubrics.txt` and `README.md` are packaged by Snorkel, so a batch of raw
submission ZIPs will not have them. The rubric checks skip cleanly when the file
is absent, and Stage 1 reports how many tasks shipped one.

## How to run

Set three variables, then run the scripts in order from the skill's `scripts/`
directory. **Do not skip any stage** — including `quality.py` (Stage 3) and
`boilerplate.py` (Stage 2b). Pick a short `AUDIT_NAME` for the output filenames.

```bash
export AUDIT_BATCH_ROOT="/abs/path/to/BatchFolder"
export AUDIT_OUT="/abs/path/to/BatchFolder/../audit_<name>"   # working + reports dir
export AUDIT_NAME="MyBatch"                                    # report filename prefix

# Stages 1–5b (scripts)
python3 extract.py        # Stage 1  -> fingerprints.json
python3 analyze.py        # Stage 2  -> pairs.json        (within + cross tasker; O(n^2), can take minutes)
python3 boilerplate.py    # Stage 2b -> boilerplate.json  (factory mold / shared scaffold — REQUIRED)
python3 quality.py        # Stage 3  -> quality.json      (Review Checklist compliance — required, not optional)
python3 recalibrate.py    # Stage 4  -> recalibrated.json (verdicts + notes + evidence)
python3 regen_outputs.py  # Stage 5  -> reports/          (xlsx + per-tasker md + global md)
python3 report_quality.py # Stage 5b -> reports/quality_checks/  (per-task Quality Check, contributor-facing)

# Single task: Stages 2/2b/4/5 have nothing to compare against
python3 extract.py && python3 quality.py && python3 report_quality.py

# Stage 6 (agent — required before closing the audit)
# See methodology.md § "Stage 6 — Agent deep-read"
```

Stage 5b is **two-pass by design**: run it once before Stage 6 to see which
criteria the scripts cannot decide, then again after the read to fold in your
verdicts. See §"Quality Check reports" below.

`analyze.py` and `boilerplate.py` are the slow steps (both pairwise). For ~1k
tasks expect a few minutes each; size any wait accordingly and let them finish
before recalibrating. Only `openpyxl` is required beyond the standard library.

## Similarity verdict tiers (instruction-paragraph driven)

Read [reference.md](reference.md) for exact thresholds and the rationale.

- **EXACT-DUPLICATE** — same task again: instruction + solution + tests ~identical.
- **MAJOR-TEMPLATE** — the opening paragraph matches with only filenames/domain
  nouns swapped (mail-merge), OR the oracle solution/verifier is near-identical,
  OR the rubric **and** the `[metadata]` write-ups are both reused, OR
  **FACTORY-SIBLING**: the same task-factory mold (shared opening scaffold,
  identical `environment/` tree, copy-build-run `solve.sh`, mail-merged
  write-ups). Same problem, different clothing.
- **MEDIUM-OVERLAP** — 2-3 paragraphs share boilerplate but the sentences differ
  contextually (extra/changed words, not just a filename swap), OR a shared
  oracle mold on a genuinely different problem, OR a cloned rubric or cloned
  write-up alone.
- **MINOR-OVERLAP** — only scattered words match; cannot be concluded as boilerplate.
- **UNIQUE** — independently authored.

Both within-tasker and cross-tasker matches are evaluated. **Cross-tasker is the
most serious** (same blueprint across submitter accounts) and is recorded on
every flagged task and summarised in every report.

Terminus 3 checks novelty against Terminal-Bench 2.1, Terminal-Bench 3.0 and
Snorkel's prior Terminus editions with embedding similarity, and returns a task
for duplication *even when it is individually well built*. This audit only sees
the batch in front of it, so treat its output as the within-batch half of that
question.

## Compliance verdicts (Stage 3)

`quality.py` runs the Terminus 3 Review Checklist statically and rolls each task
up using the checklist's own severity rule:

- **BLOCK** — at least one HIGH criterion failed, or two or more MEDIUMs did.
  Not acceptable as submitted.
- **NOTE** — exactly one MEDIUM failure. Acceptable; record it in the acceptance
  comments.
- **MINOR** — LOW-severity items only. Accept and mention them in revision notes.
- **PASS** — clean.

Compliance is independent of similarity: a perfectly novel task can BLOCK, and a
clean task can still be a re-skin. Report both.

### Grading integrity (`TRUST-*`, `PKG-*`, `SEAL-*`)

These carry the most weight, because they are where real rejections come from.

- **`TRUST-01` (HIGH)** — the verifier reads data from a declared artifact and
  bakes no fixture of its own. Artifacts arrive from the agent's container, which
  the agent fully controls, so any expected value derived from them can be
  rewritten to match a wrong implementation. Re-running the agent's *program* on
  artifact inputs is fine; deriving the *expected answer* from them is not.
- **`TRUST-02` (MEDIUM)** — the verifier executes nothing and every artifact is a
  plain file, so the graded deliverable is a document that could have been hand
  written. MEDIUM rather than HIGH because it is legitimate when the expected
  content is fully sealed in the verifier image — which only a read can establish.
- **`PKG-01` (HIGH)** — `tests/Dockerfile` never copies the tests into the image.
  Nothing uploads `tests/` in separate mode, so the image must own them.
- **`PKG-02` (HIGH)** — a `COPY` source is absent from the verifier build context
  (which is the task's `tests/` directory). The image cannot build; CI checks this.
- **`SEAL-01` / `SEAL-02` (HIGH)** — the verifier executes agent-derived code
  (rebuilt sources, the agent's binary or service) that can *read* `/tests` at
  grade time: either a privilege drop exists but `/tests` was never chmod'd away
  from that uid (`SEAL-01` — the fix is one `chmod 700 /tests` line), or there is
  no drop at all and the code runs as root, which no permission bits can contain
  (`SEAL-02`). Readable `test_outputs.py` means readable expected constants,
  reference oracle and private fixtures — a no-repair driver imports them and
  echoes the answers. Protecting `/logs/verifier` closes the write channel only;
  this is its read-side twin, and it is what real reviews reject for.

## What the scripts cannot see

No script reports these. Establish each one by reading, on every task you clear:

1. **Where the verifier's ground truth comes from.** Trace every expected value
   back to its origin. Sealed in the verifier image is good; recomputed from a
   declared artifact is the `TRUST-01` defect even when no pattern fires.
2. **Whether a hand-written artifact would pass.** Ask what the agent must
   actually *run* for the suite to go green. If the answer is "nothing", the task
   grades a document.
3. **Whether held-out inputs exist.** A verifier that only ever grades the inputs
   the agent already has cannot distinguish a general solution from one fitted to
   the visible case.
4. **Test/instruction alignment.** Enumerate every behaviour, error condition and
   rejection case the instruction and its referenced docs require, then find the
   test for each. A documented behaviour with no test is a Pre-Difficulty Gate
   failure, and it is invisible to pattern matching.
5. **Vacuous assertions.** Tautologies, branches that fall through to pass,
   swallowed exceptions, dead `if` branches no fixture reaches, assertions on
   types and lengths rather than values.
6. **Solvability from the instruction alone.** Read `instruction.md` plus
   `environment/` only — no `tests/`, no `solution/` — and ask whether the exact
   field names, formats, tie-breaks, ordering and rounding the tests demand are
   actually derivable.
7. **Grading internals leaking into agent-visible docs.** Files under
   `environment/` that name held-out fixtures, probe filenames or verifier paths
   undercut the whole held-out design (`ENVDOC-03` catches literal strings;
   prose and comments need the read).
8. **Grade-time reachability.** For every process the verifier starts that runs
   agent-derived code, note its uid and ask what that uid can *read* at that
   moment. `SEAL-01/02` catch the static shape; the read confirms whether one
   `open("/tests/test_outputs.py")` from the graded process hands over the
   expected constants, the reference oracle, or the private fixtures. A reward
   channel at 700 next to a readable `/tests` means the author closed the write
   channel and never asked about the read channel.
9. **Adversarial fixture recompute.** Re-derive the expected verdicts of the
   trickiest held-out fixtures from the *stated* rules alone — never from the
   oracle or `solution/`. Their agreement proves nothing; when both encode the
   same rule misreading, a rules-correct implementation fails the suite.
10. **Doc-claim accuracy.** Symptoms the docs describe must be producible by the
    shipped code; `solution_explanation` must match what `solve.sh` does;
    `verification_explanation` must match the tests; test globs must match the
    filenames (including `.tmp` staging names) the code actually writes.

## What NOT to flag

**Similarity.** Dockerfiles, build scaffolding, license headers, and other
metadata alone are not similarity signals. Resembling *approaches* alone are not
flagged — only structural instruction/solution/verifier/rubric reuse **or a
factory mold detected by `boilerplate.py`**.

**Compliance.** These come up constantly and are *not* valid revision reasons —
the Review Guidelines call them out by name:

- **A difficulty tier mismatch.** Final difficulty is re-measured automatically
  after acceptance. Only a *retired* tier name (`easy`/`medium`/`hard`) is a
  finding — which is exactly what `TOML-06` reports.
- **`task.toml` "is incorrect."** CI runs the structure check on every
  submission, so a task only reaches review once it passes. Confirm the actual
  static-check result before reporting `TOML-01` or `TOML-11`; the common false
  positive is calling correctly-placed `[metadata]` fields "top-level".
- **Instruction length.** The 2-paragraph / 20-bullet figure is guidance, not a
  cap. `INSTR-06` is LOW for that reason — flag length only when it comes from
  listing steps or restating requirements.
- **Omitted `gpus` / `gpu_types` / `docker_flags`.** Optional Harbor fields.
  Both the full and the minimal `[environment]` block are valid.
- **`network_mode = "public"`.** It is the default. Only a mismatch with what
  the task actually needs is a finding.

See [reference.md](reference.md) for the full check list with severities.

## What MUST be flagged (factory mold)

Flag **FACTORY-SIBLING** / **MAJOR-TEMPLATE** when `boilerplate.py` reports a
factory score ≥50 for a pair, or when a cluster of ≥3 tasks shares any of:

- the same masked opening prefix,
- an identical `environment/` scaffold signature,
- the same rubric criteria set.

A **cross-tasker scaffold cluster** — one `environment/` tree appearing under two
or more submitter accounts — is the loudest signal in the whole audit and is
reported separately in §5b.

Do not report a batch as "all UNIQUE" when factory pairs exist — Stage 6 must confirm.

## Quality Check reports (Stage 5b)

`report_quality.py` writes one report per task in the layout Snorkel's reviewers
use, so it can be pasted straight back to the contributor:

```
## Quality Check Results
<mark> pass|fail|not_applicable|review - <criterion>: <evidence>      x29
## Blocking Quality Gates
<mark> PASS|NEEDS_REVISION|REVIEW - <criterion>[: reason]             x19
```

29 criteria, 19 of them blocking. Each report also carries the raw compliance
findings, the task's similarity verdict, and an outcome line (PASS /
ACCEPT WITH NOTES / NEEDS_REVISION / PENDING REVIEW). With more than one task an
`INDEX.md` roll-up is written alongside them.

**The criteria split in two, and this is the point of the design:**

- **Mechanical** — `verifiable`, `deterministic_reproducible`, `ctrf_reporting`,
  `binary_reward`, `separate_verifier_configured`, `environment_hygiene`,
  `task_security`, `category_and_tags`, the three `*_explanation_quality`
  criteria and the rest. Decided here from the task's own files, with the
  deciding value quoted so the contributor can act without a follow-up.
- **Judgement** — `anti_cheat_robustness`, `test_instruction_alignment`,
  `solvable`, `difficult`, `interesting`, `essential_difficulty`, `novel`,
  `reviewable`. **Never auto-passed.** With no recorded verdict they render as
  `review` with the question to answer, so an unreviewed report is visibly
  unfinished instead of silently green.

After Stage 6, record your verdicts in `AUDIT_OUT/quality_overrides.json` and
re-run:

```json
{ "<task_id>": { "anti_cheat_robustness": { "verdict": "fail", "text": "…evidence…" } } }
```

`verdict` is `pass`, `fail` or `not_applicable`; `text` is the evidence the
contributor reads, so cite files and line numbers. Overrides win over the
mechanical evaluators too — use that to correct a false positive rather than
weakening the check.

If a task already carries an official reviewer report, reuse that wording rather
than paraphrasing it: contributors have seen it, and the diff between old and new
is what tells them what changed. When your read contradicts it, say so in the
text and explain what in the submitted ZIP differs.

## Deliverables (in `AUDIT_OUT/reports/`)

- `quality_checks/<tasker>__<task>__QUALITY_CHECK.md` — the contributor-facing
  29-criterion report above, one per task, plus `quality_checks/INDEX.md`.
- `<NAME>_Task_Similarity_Findings.xlsx` — sheet **Findings**: every task with
  the full **instructions.md** text (so the sheet is self-contained), category,
  difficulty, similarity verdict, scope (within/cross), matched task + tasker,
  evidence, standalone notes, **compliance verdict with HIGH/MED/LOW counts and
  every finding**. Sheet **Compliance findings**: one row per finding, so the
  batch can be filtered by check code or severity.
- `<tasker>__report.md` — per-tasker: tier counts, compliance counts, a
  **cross-tasker matches table with evidence**, per-task verdicts, standalone
  notes with quoted shared instruction text / write-up / rubric criterion /
  oracle line, and the **full compliance review with severities**.
- `<NAME>Findings_CROSS_TASKER_REPORT.md` — global: executive summary, per-tasker
  counts, **cross-tasker templating numbers**, §3 same-task-under-different-IDs,
  §4 all cross-tasker matches with evidence, §4b quoted evidence, §5 within-tasker
  families, §5b factory mold and scaffold clusters, **§6 compliance (required
  summary, with the blocking task list)**, §7 recommended keep/drop set.

## Stage 6 — Contextual read (required, and gating)

Stages 1–5 produce **candidates**. Stage 6 produces the **verdicts**. Nothing the
scripts wrote is reportable until it has been confirmed against source, and no
task is clearable on a scan alone. Follow the checklist in
[methodology.md](methodology.md) § Stage 6:

**Confirm what the scripts flagged**

1. Read **every** cross-tasker **EXACT** pair side-by-side.
2. Confirm **every** §3 **DITTO / SAME-SOLUTION** cluster.
3. Read **one anchor pair per cross-tasker MAJOR family** from §4/§5 (all
   families — not capped at 2–3).
4. Verify **every HIGH compliance finding** on the tasks you open, and at least
   one instance of each distinct HIGH check code in the batch. Drop any that does
   not survive the read, and say so.

**Find what the scripts missed**

5. For **every task you intend to clear**, work the seven items in §"What the
   scripts cannot see". Ground-truth provenance and test/instruction alignment are
   not optional: they are the two most common real rejection reasons and neither
   is detectable by pattern.
6. **Recall backstop:** spot-read UNIQUE tasks in the 2–3 most template-heavy taskers.
7. **Precision control:** one all-UNIQUE tasker.

**Report**

8. Summarize **factory mold** from §5b (clusters and FACTORY-SIBLING counts).
9. Report similarity and compliance together; quote cross-tasker totals from §2/§4.
10. State plainly which findings came from reading and which script findings you
    discarded, so the reader can tell scan output from judgement.
11. Record every judgement verdict in `quality_overrides.json` and re-run Stage
    5b. The audit is not finished while any Quality Check report still says
    `PENDING REVIEW`.

On a large batch where reading every task is impractical, say which tasks you read
and mark the rest as scanned-not-reviewed. **Never present a scan-only PASS as a
clean task.**

Do not close an audit without completing Stage 6.
