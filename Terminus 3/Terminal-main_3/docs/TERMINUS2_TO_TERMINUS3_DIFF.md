# Terminus Edition 2 → Terminus 3 — What You Must Change

Practical migration guide: take an **Edition 2 (Terminus Addition 2)** task from this repo and make it **submission-ready for Terminus 3**.

Sources:
- Terminus 3 portal dump: `~/Downloads/Terminus 3 doc.md`
- Edition 2 in-repo guide: `docs/EDITION2_SUBMISSION_GUIDE.md`
- Example E2 task: `tasks/replace-diamond-tag-provenance/`

Submit under the **`Terminus-3-Prod`** project (not the Edition 2 project).

---

## 1. At a glance

| Topic | Edition 2 (old) | Terminus 3 (new) | Action |
|------|-----------------|------------------|--------|
| Difficulty labels | `easy` / `medium` / `hard` | `frontier` / `advanced` / `core` / `base` | Remap after measuring |
| Difficulty metric | ≤20% on **best or worst** model | **Average** pass@1 across **both** models, 5 trials each | Re-run agents; set `difficulty` to measured tier |
| Pass rate >80% | **Rejected** | **Accepted** as **Base** (100% still useless) | Do not auto-reject easy-looking tasks |
| Categories | 9 flat kebab categories | **7 Title-Case categories + 1 subcategory each** | Remap taxonomy |
| Verifier | Same container as agent | **Separate container** (`tests/Dockerfile`) | Biggest structural change |
| Milestones | Layout exists; net-new blocked | **Removed entirely** | Standard layout only |
| Agent timeout | 1800s was **max** | 1800s is **min** (ceiling 18000); most tasks 60–90 min | Raise timeouts |
| Rubrics | Platform UI | Platform UI (unchanged); Snorkel packages `rubrics.txt` | Still edit in UI |
| Extra files | — | Required: `tests/Dockerfile`; README built from `task.toml` explanations | Add verifier image + explanation fields |
| Models | GPT-5.5, Claude Opus 4.8 | **GPT-5.6**, **Claude Opus 5** | Update local runs |
| Network field | `allow_internet` | `network_mode` (`public` / `no-network`) | Rename + invert semantics carefully |
| Novelty | Against TB / E1 / peers | Also against **prior Terminus editions** (embedding similarity) | Do not reskin your own E2 upload |

---

## 2. Directory layout changes

### Edition 2 (what you have)

```
task-name/
├── instruction.md
├── task.toml
├── environment/
│   ├── Dockerfile          # agent env + often verifier deps
│   └── …
├── solution/solve.sh
└── tests/
    ├── test.sh
    └── test_outputs.py
```

### Terminus 3 (required)

```
task-name/
├── task.toml
├── instruction.md
├── environment/
│   ├── Dockerfile          # agent-facing ONLY
│   └── …
├── solution/
│   └── solve.sh
└── tests/
    ├── Dockerfile          # NEW — verifier image
    ├── test.sh
    └── test_outputs.py
```

`rubrics.txt` and `README.md` are **added by Snorkel at packaging** — do **not** ship them in the ZIP.

**Remove from submission ZIP** (repo authoring junk, not platform files):
- `construction_manifest.json`, `output_contract.toml`, `.step2b-*`, `specs/`, validation logs, etc.

---

## 3. `task.toml` field migration

### Remove (Edition 2 only)

| Field | Why |
|-------|-----|
| `version = "2.0"` | T3 example uses flat top-level keys (follow current skeleton when published) |
| `codebase_size` | Removed |
| `number_of_milestones` | Removed (milestones gone) |
| `subcategories = []` | Old list (`long_context`, `ui_building`, …) removed |
| `allow_internet` | Replaced by `network_mode` |
| `junior_time_estimate_min` | Removed |
| `expert_time_estimate_min` | Replaced by **hours** |
| `[reference_pattern]` / repo-only tables | Not part of platform zip |

### Add / change

| Field | Rule |
|-------|------|
| `name` | Top-level task name (kebab-case) |
| `category` | Title Case from new taxonomy (e.g. `"Software"`) |
| `subcategory` | Exactly one, Title Case (e.g. `"Systems"`) |
| `difficulty` | `"frontier"` \| `"advanced"` \| `"core"` \| `"base"` — **match measured accuracy** |
| `expert_time_estimate_hours` | Hours (e.g. `1.5`), not minutes |
| `artifacts` | **Top-level** array of paths the verifier may read |
| `difficulty_explanation` | What makes it hard (crux) |
| `solution_explanation` | How the oracle solves it |
| `verification_explanation` | How the verifier decides success |
| `relevant_experience` | Why you are qualified to author it |
| `[verifier].environment_mode` | Always `"separate"` |
| `[environment].network_mode` | `"public"` (default) or `"no-network"` |
| `[agent].timeout_sec` | **≥ 1800**; typical **3600–5400** |
| `[environment].memory_mb` | Portal example uses **8192** (~8 GB) |

### Example Terminus 3 `task.toml` shape

```toml
name = "replace-diamond-tag-provenance"
category = "Software"
subcategory = "Systems"
tags = ["cpp", "cmake", "build-tags", "lockfile", "provenance", "reproducible-builds"]
languages = ["cpp", "bash"]
difficulty = "advanced"   # set AFTER local 5×2 agent runs
expert_time_estimate_hours = 1.5
author_name = "anonymous"
author_email = "anonymous"
difficulty_explanation = "…"
solution_explanation = "…"
verification_explanation = "…"
relevant_experience = "…"
artifacts = ["/app/out", "/app/environment", "/app/bin"]

[verifier]
timeout_sec = 1800
environment_mode = "separate"

[agent]
timeout_sec = 7200

[environment]
network_mode = "no-network"
build_timeout_sec = 1200
cpus = 2
memory_mb = 8192
storage_mb = 10240
```

> **Critical:** `artifacts` must be **top-level**. Putting it under `[verifier]` is silently ignored and the verifier gets nothing.

### Category remap (Edition 2 → Terminus 3)

| Old (`category`) | Typical T3 pair | Notes |
|------------------|-----------------|-------|
| `build-and-dependency-management` | `Software` / `Systems` | Build pipelines, bundling, release engineering live under Systems |
| `software-engineering` | `Software` / `Systems` or `Algorithms` / `Languages` | Pick by primary subject |
| `debugging` | Often `Software` / `Systems` (or domain of the bug) | “Debugging” is not a T3 category |
| `system-administration` | `Software` / `Systems` or `Operations` / … | Prefer domain that must be understood |
| `data-processing` | `Software` / `Data engineering` | |
| `machine-learning` | `ML` / `Training` \| `Inference` \| `Evaluation` \| `Kernels` | |
| `security` | `Security` / `Cryptography` \| `Reverse engineering` \| `Forensics` \| `AppSec` | |
| `scientific-computing` | `Science` / matching subcategory | |
| `games` | Usually redesign into `Software` / … or `Media` | No dedicated Games category |

**Do not** default to Software only because the agent writes code. Ask: *what domain must the agent understand?*

For `replace-diamond-tag-provenance` (C++ packager / replace-exclude diamond / provenance):  
→ **`Software` + `Systems`**.

---

## 4. Separate verifier (the blocker most E2 tasks hit)

### What changed

| Edition 2 | Terminus 3 |
|-----------|------------|
| `test.sh` runs **inside** the agent image | Verifier runs in its **own** image from `tests/Dockerfile` |
| Pytest often installed in `environment/Dockerfile` | Pytest / verifier deps baked into **`tests/Dockerfile`** |
| Tests can walk the whole agent filesystem | Verifier sees **only** paths listed in `artifacts` |
| Agent could sometimes peek at `/tests` if copied | CI confirms `tests/` and `solution/` are **absent** from agent image |

### What you must do

1. **Create `tests/Dockerfile`**
   - Digest-pin `FROM`
   - Install pinned `pytest`, `pytest-json-ctrf`, and anything tests need
   - `RUN mkdir -p` for **parent dirs of every artifact path** (e.g. `mkdir -p /app /app/out`)
   - Do **not** rely on the agent image having verifier tools

2. **Strip verifier tooling from `environment/Dockerfile`** (optional but clean)
   - Keep `tmux` + `asciinema` (still required for agent runtime)
   - Keep task toolchain (compiler, cmake, …)
   - Remove the `/opt/verifier` venv pattern if tests no longer share that image

3. **Declare `artifacts` for every path tests read or execute**
   - Outputs only: e.g. `["/app/out"]`
   - If tests rebuild/reseal from sources (E2 style), you must also declare those trees, e.g. `"/app/environment"`, `"/app/bin"` — **or redesign tests to grade final state only**

4. **Keep `test.sh` writing `/logs/verifier/reward.txt`**
   - Prefer `rc=$?` then reward write
   - No network installs in `test.sh`

### Concrete issue for `replace-diamond-tag-provenance`

Current `tests/test_outputs.py` does:

- read `/app/environment/data/*.toml`
- run `bash /app/environment/scripts/mk_packctl.sh`
- run `/app/bin/packctl seal …`
- assert under `/app/out/pkg/...`

Under T3 that means either:

**Option A (minimal port):**  
`artifacts = ["/app/out", "/app/environment", "/app/bin"]`  
and `tests/Dockerfile` creates `/app`, `/app/out`, `/app/environment`, `/app/bin`, plus cmake/g++ if the verifier rebuilds.

**Option B (cleaner T3 style):**  
Agent leaves sealed outputs; verifier **only** checks `/app/out` (+ maybe a small golden fixture baked into the verifier image). Prefer this if you can still prove “repaired sources, not handwritten outputs.”

Also move pytest out of `environment/Dockerfile` into `tests/Dockerfile`.

---

## 5. Difficulty system rewrite

### Edition 2

- Labels: Easy / Medium / Hard  
- Hard target: ≤20% on best **or** worst model  
- Worst model >80% → reject  
- Python often hard-only locally

### Terminus 3

| Tier | Accuracy (avg pass@1, both models, 5 trials each) | Suite share (target) |
|------|---------------------------------------------------|----------------------|
| **Frontier** | < 20% | 20–30% |
| **Advanced** | 20% – < 50% | 25–35% |
| **Core** | 50% – < 80% | 30–40% |
| **Base** | 80% – < 100% | 5–15% |

```bash
stb harbor run -m @openai/gpt-5.6 -p <task-folder> -k 5
stb harbor run -m @anthropic/claude-opus-5 -p <task-folder> -k 5
```

Then set `difficulty` in `task.toml` to the measured tier.

**Failures that count:** real task hardness.  
**Failures that do not count:** unclear instructions, env bugs, flaky tests — fix and re-measure.

---

## 6. Task quality bar (design, not just files)

Edition 2 focused on hard terminal/software work. Terminus 3 wants **domain inference + interacting constraints + semantic artifacts**.

Strengthen the task if it is only “fix the broken functions and match the formula in the prompt”:

1. Spec partly **inferred** from domain materials (not a full checklist)  
2. Output is a **native semantic artifact** (not something that merely looks right)  
3. **Multiple interacting** correctness axes  
4. Hidden / metamorphic checks that punish shallow patches  

If you upload a near-copy of an Edition 2 gallery/accepted task, **novelty embedding checks** can reject it as a reskin — even if packaging is perfect. Prefer a new setup/data/definition, or a deep redesign, not a rename.

---

## 7. Instruction / prompt notes

Still required (same spirit as E2):

- Human-written, not LLM-polished paste  
- Absolute paths (`/app/...`)  
- Concise (≈2 short paragraphs or ≤20 bullets when possible)  
- No canary strings **in any component**  
- No solution walkthrough  

T3 adds stronger screening for AI-generated instruction text. Rewrite in your own voice if the prompt was model-drafted.

For offline hermetic tasks: use `network_mode = "no-network"` and drop Edition 2 phrasing like “`allow_internet` is false” from `instruction.md` (agents do not need that metadata jargon).

---

## 8. Timeouts and resources

| Knob | Edition 2 habit | Terminus 3 |
|------|-----------------|------------|
| `[agent].timeout_sec` | Often 900–1800 (cap 1800) | **Min 1800**, often **3600–5400**, max **18000** |
| `[verifier].timeout_sec` | Often ≤900 | Set high enough for rebuild+pytest; example uses 1800 |
| Memory | Often 4096 | Portal example **8192** |
| GPU | Avoided | Still **no GPU** |

If the task truly finishes in <30 minutes wall time for a competent agent, T3 treats that as a smell that the task may be too shallow — deepen the work, do not only pad the timeout.

---

## 9. Rubrics (small deltas)

Still authored in the platform UI (not in the ZIP).

| Edition 2 | Terminus 3 checklist |
|-----------|----------------------|
| ≥3 distinct negative criteria (repo policy) | Checklist says **at least one** negative |
| 10–40 cumulative positive points | Same 10–40 |
| Scores ±1,2,3,5 only | Same |
| Lines: `Agent …, +N` / `Agent …, -N` | Same |
| `# Rubric 1` (+ more for milestones) | Milestones gone → single rubric section |

Workflow unchanged: generate → CI → edit → uncheck generate → send to reviewer.

---

## 10. Submission / CLI deltas

| Step | Edition 2 | Terminus 3 |
|------|-----------|------------|
| Project | Edition 2 / older project | **`Terminus-3-Prod`** |
| Init | Older skeleton | `stb init my-task -p "Terminus-3-Prod" -t default` (when T3 skeleton is live) |
| Oracle | `harbor` / `stb harbor run -a oracle` | Same idea: `stb harbor run -a oracle -p <task>` |
| Agents | gpt-5.5 / claude-opus-4-8 | **gpt-5.6** / **claude-opus-5** |
| Checks | `harbor tasks check` | `stb harbor check …` |
| Slack | Edition 2 channels | `#terminus-3-submissions`, `#terminus-3-announcements` |

ZIP rule unchanged: zip **contents** of the task folder (files), not a nested outer folder.

---

## 11. Checklist — convert an old task before submit

### Structure

- [ ] No `steps/milestone_*` layout  
- [ ] Added `tests/Dockerfile` (digest-pinned, pytest baked in)  
- [ ] Agent `environment/Dockerfile` does not COPY `tests/` or `solution/`  
- [ ] Parent dirs for all `artifacts` exist in verifier image  
- [ ] `test.sh` writes `/logs/verifier/reward.txt`  
- [ ] Repo-only files excluded from ZIP  

### `task.toml`

- [ ] New taxonomy: one `category` + one `subcategory` (Title Case)  
- [ ] Removed `codebase_size`, `number_of_milestones`, old `subcategories`, `allow_internet`, minute-based junior/expert fields  
- [ ] Added `artifacts` (top-level), explanation fields, `expert_time_estimate_hours`  
- [ ] `[verifier].environment_mode = "separate"`  
- [ ] `network_mode` set (`no-network` if hermetic)  
- [ ] `[agent].timeout_sec >= 1800`  
- [ ] `difficulty` matches measured Frontier/Advanced/Core/Base  

### Design / quality

- [ ] Instruction human-written; absolute paths; no canaries  
- [ ] Novelty: not a reskin of this or another E2 task  
- [ ] Tests check semantics; cover prompt requirements  
- [ ] Oracle deterministic and passing  
- [ ] NOP does not pass  

### Local validation

- [ ] `stb harbor run -a oracle -p <task>` PASS  
- [ ] Agent runs: GPT-5.6 ×5 and Claude Opus 5 ×5  
- [ ] Tier written into `task.toml`  
- [ ] Rubric generated/edited in UI  
- [ ] Submit to **Terminus-3-Prod**

---

## 12. Worked example — `replace-diamond-tag-provenance`

| Item | Current E2 | Change for T3 |
|------|------------|---------------|
| Category | `build-and-dependency-management` | `Software` / `Systems` |
| Difficulty | `hard` | Measure with gpt-5.6 + opus-5; set `frontier`/`advanced`/… |
| Time estimates | `expert_time_estimate_min = 90` | `expert_time_estimate_hours = 1.5` |
| Network | `allow_internet = false` | `network_mode = "no-network"` |
| Agent timeout | `1800` | Keep ≥1800; consider `3600–7200` if agents need longer |
| Memory | `4096` | Prefer `8192` |
| Verifier deps | In `environment/Dockerfile` (`/opt/verifier`) | Move to `tests/Dockerfile` |
| `artifacts` | Missing | Add paths tests need (`/app/out`, and likely `/app/environment`, `/app/bin` if rebuild tests stay) |
| `environment_mode` | Missing | `"separate"` |
| Explanation fields | Missing | Write all four for packaged README |
| Instruction line about `allow_internet` | Present | Drop platform jargon; keep hermetic intent in plain language |
| Novelty | E2-authored | **Do not submit as a thin rename** of an already-submitted E2 task — redesign data/topology if it was already uploaded |

### Suggested `tests/Dockerfile` skeleton (adapt digests)

```dockerfile
FROM public.ecr.aws/docker/library/python:3.12-bookworm@sha256:<digest>

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        gcc g++ cmake \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir pytest==8.4.1 pytest-json-ctrf==0.3.5

# Parents for every declared artifact path
RUN mkdir -p /app/out /app/environment /app/bin /logs/verifier

WORKDIR /app
```

(If tests only read `/app/out`, drop compiler packages and only `mkdir -p /app/out`.)

### Suggested `test.sh` tweak

```bash
#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier

if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    echo 0 > /logs/verifier/reward.txt
    exit 0
fi

python -m pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA
rc=$?

if [ "$rc" -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
```

---

## 13. What you can keep from Edition 2

These still apply:

- Digest-pinned `FROM` images; prefer canonical TB bases for final agent runtime  
- Pin apt/pip/npm versions; no runtime network installs in tests  
- `tmux` + `asciinema` in the **agent** image  
- Deterministic oracle in `solution/solve.sh`  
- Python pytest as the verifier driver  
- Absolute paths in instructions  
- Offline hermetic data baked at image build time  
- Rubric editing in the platform UI  
- Anti-cheating: no copying tests/solution into the agent image  

---

## 14. One-page “do this in order”

1. Copy the E2 task into a clean folder; delete milestones and repo-only sidecars.  
2. Remap category/subcategory; rewrite `task.toml` to the T3 field set.  
3. Add `tests/Dockerfile`; declare `artifacts`; set `environment_mode = "separate"`.  
4. Make tests work against **only** declared artifacts (fix path assumptions).  
5. Raise agent timeout (≥1800); set `network_mode`; write four explanation fields.  
6. Human-pass the instruction; remove canaries / E2 jargon.  
7. Oracle pass → NOP fail → 5× GPT-5.6 + 5× Claude Opus 5 → set `difficulty`.  
8. ZIP files → upload **Terminus-3-Prod** → generate/edit rubric → CI clean → send to reviewer.

When the official Terminus 3 skeleton ZIP is published on the portal, diff your migrated folder against that skeleton once more before final submit.
