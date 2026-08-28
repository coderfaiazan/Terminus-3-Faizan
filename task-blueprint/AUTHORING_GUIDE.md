# Terminus 3 Task Authoring Guide

Everything in this guide was learned the hard way on `deice-holdover-pad`: each rule below maps to a
real platform rejection, quality-gate failure, or audit finding that had to be fixed. Follow it from
the start and a new task passes review in one round.

Use with the `template/` skeleton in this folder and the `tools/` scripts for verification.

---

## 1. The lifecycle that works

1. **Design the domain first.** Pick a genuine professional activity (something someone is paid to
   do), invent realistic-but-synthetic data, and write the *correct* rules down in normative docs
   under `environment/docs/` before writing any code.
2. **Write the correct engine, then plant the bugs.** Author working code, verify it by hand-tracing
   the full dataset, then break it with plausible-looking bugs. Keep a list: every planted bug must
   be (a) fixable from the docs alone, (b) visible in at least one test outcome.
3. **Write the oracle as anchored patches.** `solution/solve.sh` calls `solution/patch.py`, which
   does exact-string `patch(path, old, new)` replacements that fail loudly if an anchor is missing.
   Then solve.sh reruns the task's real CLI. Never hand-pack outputs.
4. **Compute goldens from the patched engine**, never by hand alone — but hand-trace at least two
   nontrivial cases to prove the engine (and therefore the goldens) is genuinely correct.
5. **Write tests keyed 1:1 to documented behaviors** (see §5).
6. **Run oracle + NOP locally in Docker** (`tools/run_oracle_nop.py`) until oracle reward = 1 and
   NOP reward = 0. Do this after *every* change to environment/, tests/, or solution/.
7. **Build the zip with `tools/build_zip.py`** (it LF-normalizes and excludes junk).

---

## 1b. Authoritative platform facts (from the Terminus 3 team-lead report)

These come from the official program documentation and win over guesswork:

- **Categories are a fixed Title Case taxonomy, exactly one of each:**
  `Science` (Biology, Chemistry, Physics, Earth, Robotics, Math, Linguistics),
  `Software` (Algorithms, Systems, Databases, Data engineering, Frontend, Languages),
  `ML` (Training, Inference, Evaluation, Kernels), `Operations` (Finance, Logistics,
  Supply chain, Claims, Compliance, Marketing), `Security` (Cryptography, Reverse
  engineering, Forensics, AppSec), `Hardware` (CAD, RTL), `Media` (Music, Design).
  The string is `"ML"`, not `"Machine Learning"`. Pick by the domain knowledge the
  agent cannot succeed without; do NOT default to Software just because code is involved.
- **Difficulty tiers are empirical**, measured as average pass@1 over 5 trials each on
  GPT-5.6 (Codex) and Claude Opus 5 (Claude Code): `frontier` < 20%, `advanced`
  20-<50%, `core` 50-<80%, `base` 80-<100%. **100% pass is rejected outright.**
  Set `difficulty` to the tier you honestly expect; the platform re-measures.
- **Timeouts:** `[agent] timeout_sec` minimum 1800, ceiling 18000, typical 3600-5400.
  `[verifier] timeout_sec` example 1800. Don't pad short tasks or starve long ones.
- **`artifacts` must be top-level** in task.toml - nesting it under `[verifier]`
  silently mounts nothing.
- **`environment/` <= 100 MiB total, no single file > 50 MiB** (hard CI gate).
- **`tmux` and `asciinema` must be installed** in the agent runtime image (the agent
  harness needs them; missing them fails silently).
- **Base images must be digest-pinned canonical ECR images** (or carry a credible
  Dockerfile comment justifying an exemption). The Python one used by this template
  is canonical.
- **`tags` must have 3-6 entries.** `author_name`/`author_email` may be "anonymous".
- **instruction.md is screened for AI-generated text** - write it yourself in a human
  voice, roughly 2 short paragraphs, absolute paths, no canary strings, no emojis,
  minimal markdown. Avoid AI-tell typography everywhere agent-visible (em dashes,
  curly quotes, decorative unicode) including environment docs.
- **`rubrics.txt` and `schema_version = "2.0"` go in the zip.** The team-lead report
  claims Snorkel adds `rubrics.txt` at packaging and never mentions `schema_version`,
  but actual platform review feedback on submitted tasks flagged BOTH as critical
  missing items - trust the live review pipeline over the report. Ship both, and
  paste the same rubric into the platform submission UI. Do not ship `README.md`
  (generated from your task.toml explanation fields - another reason those must be
  good). In the UI, uncheck the "regenerate rubric" checkbox before "Send to
  Reviewer" or your rubric gets overwritten.
- **Submission flow:** CI runs immediately; peer review takes 1-7 business days
  (often 7-14 total). Statuses: EVALUATION_PENDING, NEEDS_REVISION (updatable),
  REVIEW_PENDING, ACCEPTED, OFFERED, REJECTED, SKIPPED.

## 2. Packaging and task.toml (rejections we hit)

- **`schema_version = "2.0"` must be the first top-level key.** Missing it is a critical ingestion
  failure.
- **`rubrics.txt` ships in the task root** (see §7 for its exact format).
- Top level: `schema_version`, `artifacts`, `name`. Everything descriptive lives under `[metadata]`.
- `artifacts` must list exactly what the verifier reads — for a rerun-from-source verifier that is
  `["/app/out", "/app/environment"]`.
- `author_email` must be email-shaped (`anonymous@example.com`, not `anonymous`).
- `[verifier] environment_mode = "separate"` with a sane `timeout_sec`; `[agent] timeout_sec`
  generous (7200); `[environment]` pins `network_mode`, cpus, memory, storage.
- **The three explanation fields have style rules:**
  - `difficulty_explanation`: describe the *intrinsic* difficulty — never open with "The agent has
    to…" (agent-centric framing is an explicit fail). Must include one sentence on whether the data
    is synthetic/realistic and one sentence on who would do this work in the real world.
  - `solution_explanation`: must match what `solve.sh` actually does, fix by fix.
  - `verification_explanation`: must match what the tests actually check, including held-out inputs.
- Difficulty tiers are `easy?`→ no: use current names (`beginner`/`intermediate`/`advanced`…);
  retired names are a finding. Estimate hours honestly; difficulty is re-measured by the platform.

## 3. instruction.md

- Short (1–3 paragraphs), self-contained, absolute paths, no headings, no step-by-step procedure,
  no golden values, no bug list. State the end-state contract ("X must write Y; a second run must
  be byte-identical; resume must restore state") and point to the normative docs for details.
- Everything the tests assert must be derivable from instruction.md + `environment/docs/` alone.
  Read them with fresh eyes and ask: are the exact field names, orderings, tie-breaks, formulas,
  and rounding rules all stated? A documented behavior with no test — or a tested behavior with no
  doc — is a gate failure.

## 4. Environment image

- **Pin the base image by sha256 digest** in *both* Dockerfiles (same digest).
- `environment/.dockerignore` excludes caches; keep `solution/` and `tests/` entries defensively.
- Never COPY tests/ or solution/ into the agent image; never name held-out fixtures, verifier
  paths, or grading internals in agent-visible docs or comments.
- Generate derived data (databases) in the Dockerfile from checked-in sources so a rebuild is
  deterministic.
- **Every text file ships with LF endings.** CRLF in a shell script breaks the Linux container and
  cost us a full oracle-failure round. `tools/build_zip.py` normalizes, but normalize the working
  folder too before local Docker runs.

## 5. Tests (the verifier)

Structure that passed review (see `template/tests/`):

- `tests/Dockerfile`: pinned digest, installs `util-linux` (for `setpriv`), pins `pytest` and
  `pytest-json-ctrf`, `COPY . /tests/`, sets a `WORKDIR`.
- `tests/test.sh`: 
  - `chmod 700 /logs/verifier` **before** tests (write-channel seal),
  - `chmod 700 /tests` **before** tests (read-channel seal — SEAL-01; reviewers reject for this),
  - run pytest with `--ctrf /logs/verifier/ctrf.json`,
  - write `reward.txt` as literal 0/1 from the pytest exit code only,
  - relax perms afterwards so the harness can read reward/ctrf.
- `tests/test_outputs.py`:
  - **Privilege drop:** run all agent-derived code via `setpriv --reuid=65534 --regid=65534
    --clear-groups` (the `_agent_cmd` helper). Root pytest + root agent code is an automatic fail.
  - **Seal before run:** `_seal_tests_dir()` chmods `/tests` 700 before any agent code executes, so
    the dropped-privilege process cannot read goldens or held-out fixtures.
  - `_chown_tree` makes `/app/out` and `/app/environment` writable by the agent uid.
  - Rerun the agent's *program from its sources* and assert on its outputs. Never derive expected
    values from agent-writable artifacts (TRUST-01) and never grade a hand-writable document
    (TRUST-02).

Test-content rules that survived review:

- **Golden constants live in the verifier image** (module-level `GOLDEN_*`), byte-exact.
- **Held-out inputs are mandatory.** Ship at least one input file only inside `tests/` (e.g.
  `tests/heldout/`), swap it in at grade time, and assert values that *differ* from the bundled
  run. This is what defeats hardcoded outputs.
- Add at least one **synthetic edge scenario** written by the test itself (e.g. a single-regime
  weather file at an exact band edge) to pin boundary semantics.
- Test **determinism**: two clean runs must be byte-identical.
- Test **resume/recovery at two depths** if the task has checkpointing — one before and one after a
  mid-run state change — and require byte-equal outputs plus equal chained seals.
- Cross-check internal consistency (e.g. occupancy timeline vs dispatch rows) so a self-consistent
  fake fails.
- One test per documented rule with a docstring naming the rule. No tautologies, no assertions on
  types/lengths where values are checkable.

## 6. Solution (the oracle)

- `solve.sh`: `set -euo pipefail`, locate `patch.py` robustly (script dir, `/oracle`, `/solution` —
  harnesses mount it in different places), apply patches, rerun the real CLI.
- **No giant heredocs** — a ~230-line inline heredoc was an explicit review fail. Implementation
  content goes in sibling files under `solution/`.
- Each `patch()` call must abort (`SystemExit`) when its anchor is missing — silent no-op patches
  hide breakage.
- The oracle must produce outputs by running the task's entry point, not by writing files directly.

## 7. rubrics.txt (exact format — two separate rejections here)

- **No headers, no blank sections — criterion lines only.** Even `# Rubric 1` is a shape fail.
- Every line: `Agent <observable behavior>, <score>` — starts with `Agent`, ends with a comma, a
  space, and the score.
- Scores: only `+1 +2 +3 +5` and `-1 -2 -3 -5`. **±4 is forbidden.** Positive scores need the
  explicit `+`. Hierarchy: critical behaviors ±5, major ±3, minor ±1-±2.
- Positive totals must land in 10–40; include at least **three** negative criteria (the official
  minimum is one, internal review guides want three - meet the stricter bar). Negatives target
  reward-hacking behaviors: hand-packing outputs, hardcoding values, fake resume, shortcut checks.
- Reward the *process* observable in a trajectory, not restatements of test assertions; phrase
  negatives as the bad behavior with a negative score (never "Agent does not X, +N").
- Never reference tests, pytest, instruction.md, task.toml, README, oracle, or NOP.

## 8. Difficulty (the perfect-accuracy gate)

Difficulty is measured empirically: average pass@1 over 5 trials each on GPT-5.6 and Claude
Opus 5. A task where every trial passes (100%) is rejected; >80% is accepted only as `base`.
Target `advanced` (20-<50%) or `frontier` (<20%). What actually moved the needle for us:

- **Many interacting rules > a few isolated bugs.** Isolated doc-vs-code diffs get fixed in
  minutes. Difficulty comes from how much must be true *simultaneously* — cascade the state so one
  wrong rule shifts every downstream golden.
- **Implement-from-spec beats spot-the-diff.** Leave at least one documented mechanism entirely
  absent from the code (our chained checkpoint seal) so the agent must build it from the contract.
- **Make data exercise the rules.** Tie-breaks that actually tie, closures that actually push a
  start, deliveries that actually change a pick, boundary values that actually land on an edge.
  A rule the bundled data never exercises is only caught by held-out tests — fine — but a rule
  nothing exercises is dead weight.
- **State recovery as a second axis.** Resume must restore *all* state (not just the completed
  list); plausible-but-wrong recovery must fail visibly.
- Keep every added rule fully documented — hardness must come from reasoning, never from
  underspecification.

## 9. Verification loop (never skip)

```
python tools/normalize_lf.py <task-dir>
python tools/run_oracle_nop.py <task-dir>     # want: oracle 1, NOP 0
python tools/build_zip.py <task-dir> <name>.zip
```

- Oracle must pass **all** tests; NOP (untouched environment) must fail everything except benign
  invariants like "two buggy runs are identical".
- If you have the audit skill (`AirdawgxSnorkelTerminus3Audit-Skill`), run its single-task pass on
  the extracted zip and complete the Stage 6 read before submitting.

## 10. Pre-submit checklist

- [ ] `schema_version = "2.0"` first line of task.toml; email well-formed
- [ ] difficulty_explanation: task-centric opening + synthetic/realistic sentence + real-world persona sentence
- [ ] solution/verification explanations match reality file-by-file
- [ ] rubrics.txt: no header, `Agent …, +N` lines, no ±4, ≥1 negative, total 10–40
- [ ] both Dockerfiles pin the same sha256 digest; verifier installs `util-linux`
- [ ] test.sh seals `/logs/verifier` **and** `/tests` (700) before pytest; reward is binary from exit code
- [ ] agent code runs via `setpriv` as uid 65534, never root
- [ ] held-out input test + synthetic edge test + determinism test + resume test(s) present
- [ ] no heredoc oracle; patch anchors fail loudly; oracle reruns the real CLI
- [ ] all files LF; no `__pycache__`/`.pytest_cache` in the zip; zip has task.toml at root
- [ ] oracle 1 / NOP 0 in the Docker sim on the exact zip contents
