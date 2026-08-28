# Step 1: Task Idea Proposal (3 ideas only)

Produce **exactly three** Task Idea Proposals in one downloadable `.md` file.
Do not build a 150 seed bank. Do not emit more than three ideas.

Each idea must be ready to paste into the platform **Task Idea Proposal** form.
Prefer one idea per **different** accepted category when possible (any of the
9) unless the user asks for a narrower set. Not forced to only ML/Games/SysAdmin.

---

## Accepted categories (all 9 — none blocked)

Every idea **must** pick exactly one of these platform Idea Category values.
Map them to `task.toml` category as shown. All 9 are accepted for net-new
submissions. None are blocked.

| Platform Idea Category (paste this label) | `task.toml` category | Primary activity |
|-------------------------------------------|----------------------|------------------|
| Machine Learning | `machine-learning` | Model inference, checkpoints, training, and evaluation; feature stores, embeddings, and datasets used for ML; ML pipelines and model-serving systems. |
| Games | `games` | Game engines, gameplay logic, simulation state, save/load systems, scoring, replay, AI behaviour, rules, rendering, and contracts. |
| System Administration | `system-administration` | Containers, services, filesystems, networking, deployment, recovery, operating system administration, and infrastructure configuration. |
| Build and Dependency Management | `build-and-dependency-management` | Build graphs, lockfiles, toolchains, compilers/linkers, dependency resolution, artifact provenance, and reproducible packaging/install flows. |
| Security | `security` | Cryptography, authentication/authorization, vulnerability demonstration, sandboxing, trust boundaries, and security policy enforcement. |
| Scientific Computing | `scientific-computing` | Numerical solvers, scientific simulation, floating-point/numeric policy, matrix/sparse computation, and domain scientific analysis pipelines. |
| Data Processing | `data-processing` | Parse, filter, aggregate, transform, and validate datasets/files; ETL and data-pipeline correctness across formats and schemas. |
| Debugging | `debugging` | Diagnose and repair defective behavior from symptoms; root-cause analysis, failure reproduction, and fixes in an existing broken system. |
| Software Engineering | `software-engineering` | Feature/algorithm implementation, APIs and services, architecture, refactoring, and general software design under stated constraints. |

Also forbidden:

- Net-new milestone ideas (`milestone_count` / `number_of_milestones` > 0)
- Ideas that only **relabel** work under a different category without changing the primary activity
- Ideas whose category label does not match the primary engineering substrate
- Ideas that reuse a prior construction approach / topology with renamed nouns

### Category integrity litmus (every idea)

If I cross out the category line, would a reviewer still say the primary activity
belongs to a **different** category? If yes → reject and redesign so the label
matches the real substrate. Cosmetic remaps are rejected.

### Primary activity required

| Category | Primary activity MUST be |
|----------|--------------------------|
| `machine-learning` | Model inference, checkpoints, training, and evaluation; feature stores, embeddings, and datasets used for ML; ML pipelines and model-serving systems. |
| `games` | Game engines, gameplay logic, simulation state, save/load systems, scoring, replay, AI behaviour, rules, rendering, and contracts. |
| `system-administration` | Containers, services, filesystems, networking, deployment, recovery, operating system administration, and infrastructure configuration. |
| `build-and-dependency-management` | Build graphs, lockfiles, toolchains, compilers/linkers, dependency resolution, artifact provenance, and reproducible packaging/install flows. |
| `security` | Cryptography, authentication/authorization, vulnerability demonstration, sandboxing, trust boundaries, and security policy enforcement. |
| `scientific-computing` | Numerical solvers, scientific simulation, floating-point/numeric policy, matrix/sparse computation, and domain scientific analysis pipelines. |
| `data-processing` | Parse, filter, aggregate, transform, and validate datasets/files; ETL and data-pipeline correctness across formats and schemas. |
| `debugging` | Diagnose and repair defective behavior from symptoms; root-cause analysis, failure reproduction, and fixes in an existing broken system. |
| `software-engineering` | Feature/algorithm implementation, APIs and services, architecture, refactoring, and general software design under stated constraints. |

---

## Output: one `.md` file with three proposals

Return **one** downloadable markdown file. Inside it, emit **three separate**
Task Idea Proposal blocks. Do not merge summaries into one blob.

### Required layout per idea (copy this skeleton three times)

```text
# Task Idea Proposal <N>

## Task Idea Summary
<2 to 5 plain sentences. Fully describes the idea. See Voice rules below.>

## Idea Category
<exactly one accepted platform label from the table above>

## Associated Skills
- <skill 1>
- <skill 2>
- ...
(list 5 to 10 skills)

## Task Tags
- <tag 1>
- <tag 2>
- ...
(list 3 to 6 tags, same style as task.toml tags)
```

Also include a short internal footer per idea (not for platform paste) with:

- `seed_id` (new kebab-case slug)
- `task.toml` category
- `Topology` (3 to 6 words, unique)
- `construction_approach` (one line: how this task is **created** and **solved**)
- `language_family` (one of the 9 accepted families)
- `predicted` failure modes (at least 3 named engineering mistakes)

---

## Distinct from prior work (BLOCKING)

Every new idea must be **unique** vs previously submitted specs/tasks in this repo
and must propose a **different core logic** for both:

1. **Creating** the task (environment architecture, failure-mode family, verifier shape)
2. **Solving** the task (solution topology, discovery path, coordinated components)

Do not clone a prior recipe with renamed nouns. Core solve logic and core create
logic must differ every time.

Before pursuing an idea in Cursor Step 2a:

1. Assign a unique `seed_id` (kebab-case slug you have not used before).
2. Assign a distinct **Topology** token (3 to 6 words; must not match any prior seed).
3. Name the **construction approach** in one line and confirm it does not match a prior task.
4. Check uniqueness:

```bash
python3 scripts/seed_uniqueness_check.py check \
  --seed-id <your-seed-id> \
  --topology "<distinct topology phrase>" \
  --category <one-of-9-accepted-categories> \
  --task-name <planned-task-slug>
```

5. After Step 2a GO, register the seed:

```bash
python3 scripts/seed_uniqueness_check.py register \
  --seed-id <your-seed-id> \
  --topology "<distinct topology phrase>" \
  --category <accepted-category> \
  --task-name <task-slug> \
  --task-shape <task_shape>
```

Audit existing collisions:

```bash
python3 scripts/seed_uniqueness_check.py audit
```

**Reject** ideas that collide on topology, slug, core failure-mode pattern or
construction approach with an existing spec/task.

---

## Voice rules for every pasted field (required)

Write like you are typing notes for a coworker at the end of a long day. Plain
words only. If a sentence sounds like it came from a brochure or a model, rewrite it.

Apply these rules to **Task Idea Summary**, and keep Skills/Tags plain too.

**Sound human:**

- Short sentences. Some can be blunt one liners.
- First person is fine ("I started in...", "I fixed...").
- Uneven rhythm is good. Not every sentence needs the same shape.
- Use ordinary verbs: fix, check, load, run, trace, miss, skip.
- Prefer plain role words ("ingestion", "scoring layer", "report CLI") over repo names.

**Do not sound like an LLM:**

- No polished transitions ("Moreover", "Furthermore", "In essence", "It is worth
  noting", "This ensures", "holistic", "robust", "leverage", "actionable",
  "coherent", "coupled", "nuanced", "comprehensive").
- No stacked adjectives ("complex multi-layered", "sophisticated deterministic").
- No perfect parallel lists ("First… Second… Third…").
- No tidy summary closer ("Overall, this task tests...").
- No fabricated agent pass rates or platform run statistics.

**Punctuation and lists:**

- No em dashes, en dashes or hyphens used as punctuation. Use a period instead.
- Rephrase hyphenated compounds when you can ("case sensitive" not "case-sensitive";
  "hand written" not "hand-written").
- Avoid long comma chains. Break into separate sentences.
- Strictly No Oxford comma before **and**, **or**, **so**, **but** or **yet** in a list.
- No file paths, source filenames, class names, API symbols, fixture ids or report field keys in platform paste.

**Human voice and light typos (required for platform paste):**

- Sprinkle **2 to 5 obvious but harmless typos total** across all three summaries.
- Spread them unevenly. One summary might have two, another none.
- Use common fast-typist slips: `teh`, `recieve`, `seperate`, `enviroment`,
  `implmentation`, `calender`, `occured`, `wirte`, `thier`, `becuase`, `alot`,
  `intergration`, `dependancies`, `worng`, `moduel`.
- Keep numeric rules and behavioral facts accurate. Only glue words and ordinary verbs get typos.
- Do not misspell tolerances or rules that change meaning.
- Do not turn every paragraph into a typo farm.

Deliver **three separate** proposal blocks in the `.md` file (and in chat if asked).
Do not combine all three summaries into a single fenced block when pasting to UI.

Optional local copy: `sample_task/submission-notes/<idea-batch>.txt` with the same
three-block layout and the same lightly typoed text.

---

## Accepted implementation languages (9 families)

When assigning a language, pick from this list only. Vary families across the
three ideas. **Do not default every idea to Python.**

| # | Family | `task.toml` tags |
|---|--------|------------------|
| 1 | Python | `python` |
| 2 | JavaScript | `javascript` |
| 3 | TypeScript | `typescript` |
| 4 | Go | `go` |
| 5 | Rust | `rust` |
| 6 | Java | `java` |
| 7 | C / C++ | `c`, `cpp` |
| 8 | Ruby | `ruby` |
| 9 | Bash / Shell | `bash`, `shell` |

Full rules: `task-creation.mdc` § Accepted implementation languages.

---

## Hard-quality bar for ideas (BLOCKING)

Produce **hard** ideas only. Prefer ideas where:

* At least **3 discovery items** remain after the public contract is fully stated
* At least **3 distinct solution topologies**, each needing ≥3 coordinated components
* ≥4 distinct `difficulty_mechanism_plan` layers (no timing/latency thresholds)
* ≥3 realistic frontier-model failure modes (named engineering mistakes, not "wrong output")
* Fix frontier would spread across ≥3 roots with concentration_cap ≤ 0.5
* Language/category/topology are not defaulting to the last successful template
* Create logic and solve logic both differ from prior submissions

Reject anything that would empirically land Easy/Medium (worst-model pass >20%).

---

## Idea Rejection Criteria

Reject ideas that:

* Use a category label that does not match the primary activity (integrity fail)
* Plan milestones (`number_of_milestones > 0`)
* Depend on hidden requirements
* Depend on undocumented constants or formulas
* Depend on test reverse-engineering
* Are simple CRUD applications or API implementations
* Are simple scripts or straightforward single-file bug fixes
* Can be solved by editing a single obvious function
* Are thin ETL / parse-filter-aggregate scripts (too easy — not a category ban)
* Predict worst-model pass rate **> 20%** (Python: mandatory via `hard_difficulty_predictor.py`)
* Collapse after honest instruction disclosure
* Reuse topology/failure-mode patterns or construction approaches from existing specs

Every tested behavior must be discoverable from `instruction.md`, documented
schemas and public APIs. Not from pytest alone.

---

## Advanced Hardness Requirement

At least one of the following must be **central** to the task:

* State recovery
* Replay semantics
* Cache invalidation
* Distributed consistency
* Multi-component interaction
* Long-context reasoning
* Journal reconstruction
* Adversarial generalization / variant ladders
* Formal correctness under constraints
* ML training/eval coupling under shift or policy constraints
* Game engine rule coupling / interactive search under budget
* Sysadmin restore / service lineage / enviroment recovery under coupling

Tasks lacking advanced engineering complexity should be rejected. Difficulty must
not come from hiding requirements, magic numbers or undocumented recovery rules.

Each idea's `difficulty_mechanism_plan` must list **≥4 distinct allowed mechanisms**
(see `@idea-validation.mdc`). Timing/latency thresholds are forbidden.

---

## Model Failure Prediction

Before approving a task idea, predict at least **3 realistic model failure modes**.

Examples:

* Replay state recomputation errors
* Incorrect cache invalidation timing
* Recovery ordering mistakes
* Journal reconstruction bugs
* Variant-ladder arm failures after local fix
* Train/eval split leakage under delayed labels
* Engine rule interactions missed under move budgets
* Service restore order wrong across units and mounts

If fewer than 3 realistic failure modes exist, **reject the idea**.

Each failure mode should name a concrete engineering mistake a frontier model
would make. Not generic "wrong output" or grep-level constant fixes.

---

## Python Difficulty Validation

Applies only when **Python is the agent implementation language** (family 1).

Estimate before Step 2:

* `predicted_gpt5_pass_rate`
* `predicted_claude_pass_rate`
* `predicted_worst_model_pass_rate`

If `predicted_worst_model_pass_rate` **> 20%**, **reject the idea** before
proceeding to Step 2.

Python tasks must target **HARD** empirical difficulty. Medium Python tasks are
frequently rejected on the platform and blocked locally by
`hard_difficulty_predictor.py` (`python_medium_blocker`).
