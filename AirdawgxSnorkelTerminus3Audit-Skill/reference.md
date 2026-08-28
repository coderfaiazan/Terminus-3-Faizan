# Reference — Terminus 3 task model, thresholds, and check list

## Terminus 3 task model (what changed, and why it matters here)

Each task ships a working `environment/` (often with bugs deliberately planted in
the source) plus an `instruction.md`. The agent repairs/solves it; the hidden
`solution/solve.sh` is the expert **oracle** used only to prove solvability. The
oracle code may be embedded as a heredoc inside `solve.sh` or shipped as separate
source files copied by `solve.sh` — the extractor captures both.

Five Terminus 3 changes drive this audit:

| Change | Consequence for the audit |
|---|---|
| The verifier runs in a **separate container** (`[verifier].environment_mode = "separate"`) | `tests/Dockerfile` is a new required file and a new similarity surface. A verifier that reads a path no artifact covers silently sees nothing. |
| **`artifacts`** is a top-level array listing what the verifier receives | Nesting it under `[verifier]` does not error — the value is dropped. Artifact parent directories must exist in the verifier image. |
| Descriptive fields moved under **`[metadata]`**, including four write-up fields | The write-ups are authored prose, so mail-merged write-ups are direct cloning evidence. |
| Difficulty tiers are **frontier / advanced / core / base** | `easy`/`medium`/`hard` are retired names and a valid finding. The measured *value* is not. |
| **`rubrics.txt`** ships with the packaged task | The rubric is a new similarity surface and has strict syntax rules of its own. |

Duplication is judged against the **Novel** requirement: *each task must introduce
a new setup, definition, and data.* Reusing a scaffold or a planted-bug pattern is
fine only if the actual problem/setup/data is genuinely new. Reskinning — the same
computation behind a different cover story, different variable names, or a
different language — is explicitly not novelty.

---

## Part 1 — Similarity

### What counts as evidence (and what does not)

Flag only structural reuse, quoting it:

- **Instruction paragraphs** — opening-paragraph match after masking
  paths/code/quoted-strings/numbers (so a pure filename/noun swap is visible);
  count of paragraphs that share boilerplate; verbatim shared sentences.
- **Oracle solution** — fraction of *substantive* lines that are byte-identical
  (generic harness/language boilerplate is filtered out) and the longest
  contiguous shared run.
- **Verifier** — near-identical `test_outputs.py`.
- **`[metadata]` write-ups** — `difficulty_explanation` + `solution_explanation`
  + `verification_explanation`, masked. Only counted when both sides have ≥200
  characters of write-up.
- **Rubric** — `rubrics.txt` criteria, masked. Only counted when both sides have
  ≥3 criteria.

Never flag: Dockerfiles, build files, license headers, generic platform
boilerplate shared across many taskers, the published `tests/Dockerfile` template,
or merely *resembling approaches*.

### Tier thresholds (instruction-paragraph driven)

Computed per candidate pair from masked instruction paragraphs (`open_sim`,
`shared_par`), the verbatim shared-sentence count (`n_ss`), normalized
instruction structural similarity (`isim`), oracle overlap (`frac`, `blk_n`), and
the write-up / rubric similarities (`meta_sim`, `rub_sim`).

Instruction tier:

- `open_sim >= 0.85` → **major** (opening paragraph = filename/noun swap only).
  Within one tasker, or when the factory scan already flagged the task, the
  threshold drops to `0.70`.
- `shared_par >= 2`, or (`open_sim >= 0.65` and `shared_par >= 1`) → **medium**
  (within-tasker / factory: `0.55`).
- `n_ss >= 1` or `isim >= 0.28` or `open_sim >= 0.42` → **minor**.
- else → none.

Pair discovery (`analyze.py`, recall-biased):

- Jaccard prefilter over solve/test/instruction/metadata/rubric line sets — skip
  the pair only if all five overlaps are `< 0.20`.
- Record the pair if `score >= 25`, or any of `solve_sim` / `test_sim` /
  `instr_sim` `>= 0.45`, or `meta_sim` / `rubric_sim` `>= 0.60`.

Combined verdict (instruction tier layered on the other evidence):

- **EXACT-DUPLICATE**: `isim >= 0.93` and (`n_ss >= 2` or `frac >= 0.85`).
- **MAJOR-TEMPLATE**: instr tier `major`, OR oracle re-skin (`frac >= 0.55` and
  `blk_n >= 10`), OR factory score `>= 50`, OR (`rub_sim >= 0.85` **and**
  `meta_sim >= 0.85`), OR (verifier identical AND instr tier in major/medium).
- **MEDIUM-OVERLAP**: instr tier `medium`, OR shared oracle mold (`frac >= 0.5`
  and `blk_n >= 8`), OR factory score `>= 35`, OR verifier identical alone, OR
  `rub_sim >= 0.85` alone, OR `meta_sim >= 0.85` alone.
- **MINOR-OVERLAP**: instr tier `minor`.
- **UNIQUE**: otherwise.

`best_partner` picks the partner giving the most severe tier (exact > major >
medium > minor), so each task's verdict reflects its strongest match.

### Same task under different tasker IDs

Built separately by clustering cross-tasker pairs with `solve_sim >= 0.97` and
`test_sim >= 0.97` (identical oracle + verifier). A cluster spanning ≥2 taskers
is the same task under multiple accounts:

- **DITTO** — instruction + solution + tests identical (md5 confirms instruction).
- **SAME-SOLUTION** — identical oracle + verifier, instruction only reworded.

These are integrity issues distinct from templating; only one instance should be kept.

### Factory mold detection (Stage 2b — `boilerplate.py`)

Pairwise instruction comparison alone under-detects task-factory batches: tasks
with different oracle code but the same mold. `boilerplate.py` scores six
surfaces per pair:

| Signal | Points |
|---|---|
| Masked opening similarity ≥70% / ≥55% | 40 / 25 |
| Both openings match ≥4 factory-template regexes | 20 |
| Identical `environment/` tree signature (or ≥75% shared) | 20 / 10 |
| `[metadata]` write-ups ≥70% / ≥55% similar | 20 / 10 |
| Rubric criteria ≥70% / ≥50% shared | 20 / 10 |
| Identical `relevant_experience` write-up | 15 |
| Identical `test.sh` skeleton | 10 |
| Identical `tests/Dockerfile` skeleton (weak — the template is published) | 5 |
| Both `solve.sh` are copy-build-run | 10 |
| Same tasker | 5 |

Pairs scoring ≥35 are recorded; `recalibrate.py` tags them **FACTORY-SIBLING**
and upgrades to MEDIUM at ≥35 / MAJOR at ≥50. Unlike the Terminus 2 audit this
runs across taskers too — one factory feeding several accounts is the worst case.

Four cluster views are also produced: opening-template, identical scaffold,
identical rubric, and **cross-tasker scaffold** (one `environment/` tree under two
or more accounts). A batch where ≥3 tasks cluster on the same mold should not be
reported as independently authored.

---

## Part 2 — Compliance checks (Stage 3 — `quality.py`)

Every check maps to a line in the Terminus 3 Review Checklist and carries that
checklist's severity. Roll-up: any HIGH → **BLOCK**; ≥2 MEDIUM → **BLOCK**;
1 MEDIUM → **NOTE**; LOW only → **MINOR**; none → **PASS**.

### Structure

| Code | Sev | Checks |
|---|---|---|
| `STRUCT-01` | HIGH | One of the seven required files is missing |
| `STRUCT-02` | LOW | Stray `jobs/`, `data/`, `logs/` etc. in the task root |
| `STRUCT-03` | LOW | `rubrics.txt` / root `README.md` shipped — Snorkel adds those at packaging |

### Manifest (`task.toml`)

| Code | Sev | Checks |
|---|---|---|
| `TOML-00` | HIGH | `task.toml` does not parse |
| `TOML-01` | HIGH | A required field is missing |
| `TOML-02` | HIGH | `artifacts` absent, or nested under `[verifier]` (silently dropped) |
| `TOML-03` | HIGH | `[verifier].environment_mode` is not `"separate"` |
| `TOML-04` | HIGH | `[agent].timeout_sec` missing, below the 1800 floor, or above the 18000 ceiling |
| `TOML-05` | MEDIUM | `[verifier].timeout_sec` missing or above the ceiling |
| `TOML-06` | HIGH | Retired tier (`easy`/`medium`/`hard`) or a value outside frontier/advanced/core/base |
| `TOML-07` | MEDIUM | Category or subcategory outside the taxonomy |
| `TOML-08` | MEDIUM | Tag count outside 3–6 |
| `TOML-09` | MEDIUM | `network_mode` is neither `"public"` nor `"no-network"` |
| `TOML-10` | HIGH | `docker-compose.yaml` present but `is_multi_container` not set |
| `TOML-11` | MEDIUM | Descriptive fields at top level with no `[metadata]` section |
| `TOML-12` | HIGH | `gpus > 0` — Terminus 3 tasks must not require a GPU |
| `TOML-13` | MEDIUM | `memory_mb` or `cpus` beyond the ~8 GB / ~2-core budget |
| `TOML-14` | MEDIUM / LOW | Keys removed from the schema: `allow_internet`, `codebase_size`, `number_of_milestones`, `*_time_estimate_min` (MEDIUM — Terminus 2 skeleton tell); `workdir` (LOW — comes from the Dockerfile `WORKDIR`) |

### Instruction and environment docs

| Code | Sev | Checks |
|---|---|---|
| `CANARY-01` | HIGH | Canary string in any component |
| `INSTR-01` | HIGH | Backticked relative path in the instruction |
| `INSTR-02` | MEDIUM | Unquoted token that looks like a relative path |
| `INSTR-03` | HIGH | Step-N / Hints / "Look for:" walkthrough — gives the how, not the what |
| `INSTR-04` | MEDIUM | The task name appears in `instruction.md` |
| `INSTR-05` | MEDIUM | LLM-styling tells: persona framing, emoji, heavy bold |
| `INSTR-06` | LOW | Very long instruction (guidance only — never flag on length alone) |
| `ENVDOC-01` | HIGH | An environment spec/doc file reads as a solution guide |
| `ENVDOC-02` | HIGH | Tiny `instruction.md` beside huge environment docs — the length loophole |
| `ENVDOC-03` | MEDIUM | Agent-visible `environment/` files name verifier internals (`/tests/...` subpaths, held-out fixture dirs, `/logs/verifier`, `reward.txt`) |

### Environment image

| Code | Sev | Checks |
|---|---|---|
| `ENV-01` | HIGH | Dockerfile copies `solution/` or `tests/` into the agent image |
| `ENV-02` | HIGH | `COPY . /…` with no `.dockerignore` |
| `ENV-03` | HIGH | AI-framework scaffolding filenames (`CLAUDE.md`, `AGENTS.md`, `skills.md`, `.cursor`) |
| `ENV-04` | HIGH | Creates or chowns a Harbor-reserved path (`/tests`, `/solution`, `/oracle`, `/logs`) |
| `ENV-05` | HIGH | `--privileged`, `SYS_ADMIN`/`NET_ADMIN`/`SYS_MODULE`, or a docker-socket mount |
| `ENV-06` | HIGH | Compose build context reaches outside `environment/` |
| `ENV-07` | HIGH | Compose mounts a Harbor-reserved path |
| `ENV-08` | HIGH | Compose uses host bind mounts |
| `ENV-09` | HIGH | A `FROM` or compose `image:` is not digest-pinned |
| `ENV-10` | HIGH | Floating `:latest` tag |
| `ENV-11` | MEDIUM | `FROM --platform=` architecture pinning |
| `ENV-12` | HIGH | Non-canonical final runtime base with no justification comment |
| `ENV-13` | HIGH | Unpinned pip install |
| `ENV-14` | MEDIUM | Pinned apt version (CI blocks these) |
| `ENV-15` | MEDIUM | apt hygiene: `apt-get upgrade`, multiple `update` transactions, lists not cleaned |
| `ENV-16` | HIGH | `tmux` / `asciinema` missing — every agent run fails before the verifier |
| `ENV-17` | HIGH | Dockerfile fetches non-package content from the web |
| `ENV-18` | HIGH | `git clone` without a pinned commit |
| `ENV-19` | HIGH | Build context over 100 MiB, or a file over 50 MiB |
| `ENV-20` | MEDIUM | Non-trivial environment with no `.dockerignore` |
| `ENV-21` | LOW | Heredocs in the Dockerfile |
| `ENV-22` | MEDIUM | Bare `nproc` (reports the host CPU count, not the task's limit) |
| `ENV-23` | HIGH | `environment/` ships something that looks like the answer |

### Verifier

| Code | Sev | Checks |
|---|---|---|
| `VER-01` | HIGH | `test.sh` never writes `reward.txt`, or writes it on one branch only |
| `VER-02` | HIGH | `test.sh` uses `set -e` — pytest failure aborts before the reward is written |
| `VER-03` | HIGH | Missing `--ctrf /logs/verifier/ctrf.json` |
| `VER-04` | HIGH | `test.sh` installs or downloads at trial time |
| `VER-05` | MEDIUM | `$TEST_DIR` with no default |
| `VER-06` | HIGH | Non-binary / partial reward |
| `VER-07` | HIGH | `tests/Dockerfile` base not digest-pinned |
| `VER-08` | HIGH | Verifier dependency not pinned (suppressed when `--require-hashes` is used) |
| `VER-09` | HIGH | Neither `tests/Dockerfile` nor any requirements/lock file it installs from provides pytest |
| `VER-10` | HIGH | No landing directory for a declared artifact (`mkdir -p` missing) |
| `VER-11` | HIGH | The verifier branches on oracle-vs-agent execution |
| `VER-12` | HIGH | Timing / performance assertions |
| `VER-13` | HIGH / LOW | Unseeded randomness, or a clock read that a result depends on |
| `VER-14` | MEDIUM | Test functions with no docstring |
| `VER-15` | HIGH | No test functions at all |
| `VER-16` | MEDIUM | The verifier greps the agent's source instead of running it |
| `VER-17` | MEDIUM | Three or more exact long-string equality assertions (brittle) |
| `VER-18` | MEDIUM | `tests/` defines an end-to-end reference implementation (the "deleting solution/" rule — see below) |
| `VER-19` | LOW | Service teardown relies on `killpg` — a `setsid` grandchild escapes it, and a kill that waits for `communicate()` can be pipe-stalled |
| `VER-20` | LOW | An instruction-required output is deleted and regenerated by the verifier, so the agent's copy is never inspected |
| `VER-21` | LOW | A test glob (`*.ext`) misses the `.ext.tmp` staging names the shipped code actually writes |
| `VER-22` | HIGH | `test.sh` drives a non-pytest framework (`go test`, `jest`, `mvn test`, …) as the grader |
| `ART-01` | HIGH | The verifier reads a path no declared artifact covers and nothing provisions |
| `TRUST-01` | HIGH | Ground truth read from agent-writable artifacts, with no fixture baked into the verifier image |
| `TRUST-02` | MEDIUM | The verifier executes nothing; every artifact is a plain file |
| `SEAL-01` | HIGH / MEDIUM | Agent-derived code runs as a dropped-privilege user but `/tests` is never sealed — the answer key is readable at grade time (HIGH when directly-forgeable material — constants or a reference engine — is present; MEDIUM when only non-invertible hashes / held-out fixtures are, but seal anyway) |
| `SEAL-02` | HIGH | Agent-derived code runs with no privilege drop at all — as **root** it can overwrite `reward.txt`, the sealed digests or the test files *and* read anything, so it is always HIGH even when the expected outputs are stored only as hashes. Creating an unprivileged user (`useradd`) is **not** a drop — running the graded code as it is |
| `PKG-01` | HIGH | `tests/Dockerfile` never copies the tests into the verifier image |
| `PKG-02` | HIGH | A `COPY` source is absent from the verifier build context (`tests/`) |
| `SPEC-01` | HIGH | The verifier requires an output field stated nowhere the agent can read |
| `SPEC-02` | MEDIUM | The verifier asserts on an output path never mentioned to the agent |

### The `TRUST-*` / `PKG-*` family

These exist because they are the defects real reviewers reject Terminus 3 tasks
for, and they were added after a batch where the rest of the scan passed all three
offenders.

`TRUST-01` encodes the central consequence of the separate-verifier model:
`artifacts` are copied out of a container the agent controls completely. Using
them as *inputs to re-run the agent's program* is the intended design. Using them
to *compute the expected answer* hands the agent both sides of the comparison — it
edits the input so its wrong output becomes correct. The check fires when the
verifier reads data files under a declared artifact and its own image bakes no
fixture, which is the configuration where no sealed ground truth can exist.

`TRUST-02` is MEDIUM on purpose. A verifier that runs nothing and grades a single
JSON file *can* be sound, if every expected value is sealed in the image. It is
unsound when parts of the answer are only checked by invariants, because then many
different hand-written files pass. That distinction is not mechanizable, so the
check surfaces the shape and the contextual read decides.

`PKG-01` and `PKG-02` are build-time facts: in separate mode nothing uploads
`tests/`, so the image must `COPY . /tests/`, and the build context is the task's
`tests/` directory, so a `COPY environment/...` cannot resolve. `Writing Tests`
states both; CI checks that Dockerfile references resolve.

`SEAL-01`/`SEAL-02` close the **read channel** the way `chmod 700 /logs/verifier`
closes the write channel, and exist because two real tasks were rejected for
exactly this: the verifier rebuilt the agent's submitted sources inside its own
container and ran them as an unprivileged uid, while `COPY` had landed
`test_outputs.py` at 644 inside a 755 `/tests` — so a driver that repaired
nothing imported the test module (hardcoded expected constants in one task, a
complete Python reference engine plus the private fixtures in the other), echoed
the expected output, and scored full marks. Both authors had chmod 700'd the
reward channel in the same script — they thought about writes, never about
reads. Writing Tests names the rule: held-out ground truth should be *"sealed
into memory and unlinked from tests/ before the agent's program is built or run,
so a rebuilt program cannot read the answer key at grade time."* The fix is one
line — `chmod 700 /tests` (or delete the key material after loading it) before
anything agent-derived builds or runs — plus an actual privilege drop, because
against root (`SEAL-02`) no permission bits help. Two refinements learned from
the batch: (1) storing only a non-invertible **hash** of the expected output
(not the plaintext) neutralises the *read* attack — a `SEAL-01` there is MEDIUM —
but if the agent code runs as **root** it can still *overwrite* that hash, so
`SEAL-02` is HIGH regardless; and (2) an image that runs `useradd` to make a
`sandbox` user but never runs the graded code as it ("sandbox built but never
used") has **not** dropped privilege — it is `SEAL-02`, not `SEAL-01`. The checks
stay quiet only when the verifier executes nothing (`TRUST-02`'s territory) or
when the key is sealed **and** the exec is de-privileged.

**None of these is sufficient on its own.** They narrow attention to the right
question. Whether a task actually grades what it claims is settled by reading it —
see SKILL.md § "What the scripts cannot see".

Four of these are deliberately narrowed, because the obvious implementation of
each produces mostly false positives on real submissions:

- **`ART-01`** only counts a path if nothing supplies it. Paths under a
  verifier-owned root (`/tests`, `/logs`, `/work`, `/opt`, `/tmp`, and the OS
  trees), paths `mkdir`'d or `COPY`'d in `tests/Dockerfile`, and scratch the tests
  create at runtime via `mkdir`/`copytree`/`write_text` are all provisioned by the
  verifier and never arrive as artifacts. A verifier that copies a declared
  artifact into `/app/sandbox` and builds it into `/app/build` is behaving
  correctly even though neither path is declared.
- **`VER-13`** separates a graded clock read (an `assert` whose outcome depends on
  the time) from a bounded readiness poll (`deadline = time.time() + 10`, loop
  until the service answers). Only the former is HIGH; a poll is how you drive a
  server under test.
- **`VER-18`** flags the "Reimplementing the Solution in Tests" anti-pattern from
  Writing Tests: no callable in `tests/` may map task inputs to the complete
  expected artifact. Rule of thumb — *if deleting `solution/` would still let the
  suite compute the expected answer itself, the test is doing the solving.*
  Golden fixtures, hardcoded expected values for byte-exact tasks, spec-derived
  invariants, and running the agent's own program are all fine and are not this
  flag. A full reference engine is a leak (import it at grade time and echo its
  output — see `SEAL-01`) and a contamination liability even when sealed.
  Confirm in context: helpers that check one property are legitimate.
- **`SPEC-02`** treats a path as known to the agent if the instruction names its
  parent directory, if the file ships in `environment/`, or if the name itself
  says it should not exist (`does-not-exist`, `missing`, `bogus`).

`SPEC-01` is the `task_specification` failure mode and the single highest-volume
check. It matches morphological variants (plurals, `snake_case`, `camelCase`)
against the instruction, every environment file, the artifacts list and the
Dockerfile before flagging — but it is still a heuristic. Confirm each one.

### Oracle

| Code | Sev | Checks |
|---|---|---|
| `ORACLE-01` | HIGH | `solve.sh` is essentially empty |
| `ORACLE-02` | HIGH | Looks like a hardcoded answer echoed to a file |
| `ORACLE-03` | HIGH | Unseeded randomness |
| `ORACLE-04` | MEDIUM | Unsorted `ls` output written to a file |
| `ORACLE-05` | MEDIUM | Long fixed `sleep` — timing-sensitive across hardware |
| `ORACLE-06` | HIGH | Network fetch under `network_mode = "no-network"` |
| `ORACLE-07` | LOW | No shebang |
| `ORACLE-08` | MEDIUM | Interactive `read` prompt — tasks must run standalone |

### Rubric (skipped when `rubrics.txt` is absent)

| Code | Sev | Checks |
|---|---|---|
| `RUB-01` | HIGH | A criterion line is not `Agent …, ±N` on one line |
| `RUB-02` | HIGH | A score outside ±1/2/3/5 (4 is forbidden) |
| `RUB-03` | HIGH | A positive score without an explicit `+` |
| `RUB-04` | MEDIUM | No negative criterion |
| `RUB-05` | LOW | Maximum cumulative score outside 10–40 |
| `RUB-06` | HIGH | References the test suite or pytest |
| `RUB-07` | HIGH | References `instruction.md` / `task.toml` / README |
| `RUB-08` | MEDIUM | Mentions the oracle or NOP runs |
| `RUB-09` | MEDIUM | Negatively phrased criterion carrying a positive score |

`SCAN-ERR` (LOW) records a check that raised on a malformed task, so one broken
submission never aborts the batch.

---

## Checks deliberately NOT implemented

These require running the task or reading a trial, which a static audit cannot do.
Stage 6 should note them as out of scope rather than reporting them as clean:

- Difficulty measurement and the six **trial-analysis** criteria
  (`task_specification`, `reward_hacking`, `difficulty_crux`, `near_miss`,
  `refusals`, `low_timeout`) — these come from the platform's difficulty run.
  `SPEC-01`/`ART-01` are the static shadow of `task_specification` only.
- Whether the oracle actually passes, and whether the environment builds.
- Whether the task is *interesting*, *well specified*, or genuinely multi-step —
  judgement calls the checklist marks HIGH and a human must make.
- Novelty against Terminal-Bench 2.1 / 3.0 and prior Terminus editions, which
  the platform checks with embedding similarity over a corpus this audit does
  not have.

---

## Part 3 — Quality Check criteria (Stage 5b — `report_quality.py`)

The contributor-facing report scores 29 criteria; the 19 marked ● are blocking,
and one failure among them means NEEDS_REVISION.

**Decided mechanically, from the task's own files:**

| ● | Criterion | What decides it |
| --- | --- | --- |
| ● | `verifiable` | test functions exist, verifier tooling pinned, no runtime installs in `test.sh` |
| ● | `outcome_verified` | tests assert on artifacts and behaviour, not source text (`VER-16`, `TRUST-02`) |
| ● | `task_security` | canary strings, `curl \| sh`, credential access |
| ● | `functional_verification` | verifier makes a subprocess call to agent-built code |
| ● | `deterministic_reproducible` | digest pins, version pins, `network_mode`, `VER-07/08/12/13` |
| ● | `agentic` | environment file, doc and source counts |
| ● | `separate_verifier_configured` | `environment_mode`, `artifacts`, `PKG-01/02`, `VER-09/10`, `ART-01` |
| ● | `environment_hygiene` | agent image installing pytest or copying `tests/` / `solution/` |
| ● | `structured_data_schema` | a normative schema/contract doc exists for structured output |
| ● | `typos` | absolute paths named in `instruction.md` resolve to shipped or generated files |
| ● | `category_and_tags` | `TOML-07` taxonomy membership, tags present and specific |
| ● | `no_extraneous_files` | `environment/` files unreferenced by any Dockerfile, doc, test or solution |
| ● | `verifier_execution_isolation` | `chmod 700 /logs/verifier`, privilege drop, reward from exit code, and `/tests` sealed from the uid that runs agent code (fails on `SEAL-01/02`) |
| ● | `ctrf_reporting` | `--ctrf` in the `test.sh` pytest invocation |
| ● | `do_not_modify_enforced` | a do-not-modify constraint exists **and** the verifier detects violation |
| ● | `binary_reward` | `reward.txt` is exactly 0 or 1, driven by the pytest exit code |
|  | `instruction_concision` | `INSTR-*`, word count, headings, absolute paths |
|  | `solution_quality` | `ORACLE-*`, real artifact swap vs echoed answer, separate files vs heredocs |
|  | `difficulty_explanation_quality` | `[metadata].difficulty_explanation` present and substantive |
|  | `solution_explanation_quality` | `[metadata].solution_explanation` present and substantive |
|  | `verification_explanation_quality` | `[metadata].verification_explanation` present and substantive |

**Judgement — never auto-passed; supplied via `quality_overrides.json`:**

| ● | Criterion | The question |
| --- | --- | --- |
| ● | `anti_cheat_robustness` | is every expected value sealed in the verifier image, or derived from something the agent owns? |
| ● | `test_instruction_alignment` | does every documented behaviour and rejection case have a test? |
| ● | `solvable` | does the oracle actually pass, within the estimated time? |
|  | `difficult` | real reasoning, or rote pattern matching? |
|  | `interesting` | a genuine professional activity? |
|  | `essential_difficulty` | is the dominant work the intended problem, or incidental plumbing? |
|  | `novel` | distinct from the public corpora and from the rest of the batch? |
|  | `reviewable` | can a non-specialist trace correctness against the documented rules? |

`anti_cheat_robustness` and `test_instruction_alignment` fall back to a `fail`
carrying the finding text when `TRUST-01`, `SEAL-01/02`, or `SPEC-01/02` fired,
since those patterns are reliable enough to state without a read. Every other judgement
criterion renders as `review` until a verdict is recorded. An override also
overrides a mechanical evaluator, which is the intended way to retract a false
positive on one task without weakening the check for the batch.

## Calibration note

Similarity is recall-biased toward surfacing **surface-similar** problem
statements, oracle solutions, write-ups and rubrics, but tiered so the reviewer
can triage: MAJOR = treat as duplicate, MEDIUM = reduce boilerplate, MINOR =
light touch-up. Compliance is recall-biased the same way — a HIGH flag means
"read this before accepting", not "reject".

To make similarity stricter, raise `open_sim` / `frac` / `RUBRIC_CLONE` /
`METADATA_CLONE` in `scripts/recalibrate.py` (`instr_tier`, `classify`). To
retune a compliance check, edit its function in `scripts/quality.py` — the
severity constant travels with the `add(...)` call, so changing it changes the
roll-up. Keep the categories and the evidence quoting intact.
