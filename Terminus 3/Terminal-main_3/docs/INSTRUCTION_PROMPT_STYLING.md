# Instruction Prompt Styling (Terminus Edition 2)

`instruction.md` is the primary interface between the task and the agent. Instructions should read like **real prompts** people type into Cursor, Claude Code, or a terminal agent: some terse, some casual, some structured, but never benchmark boilerplate.

**Guidelines are intentionally loose on voice** so the dataset is not repetitive. Vary tone and structure task to task. Lean on your own voice; do not copy a template from a prior task.

**Do not LLM-generate instructions.** Avoid GPT-style writing: verbose, repetitive, overly polite, exhaustively formatted.

Referenced from: `task-creation.mdc`, `review-and-submit.mdc`, `docs/TERMINUS_REVIEW_BLOCKERS.md` §14, `@terminus-blockers.mdc`.

---

## Core philosophy

Some engineers write structured prompts; others throw a couple sentences with vague details. Capture that variance across tasks.

Give the agent the **what** (requirements), not the **how** (solution path, hints, patch recipe).

The hard part is realistic style **plus** adherence to the six principles below.

---

## Six principles (every `instruction.md`)

### 1. Concise

- Prefer one sentence to three paragraphs when that still covers the public contract.
- **Sufficiency beats paragraph quota.** If tested schemas, formulas, floors, digests, or resume rules need a fourth paragraph or a short Requirements block, keep them in `instruction.md`. Do not shorten by shoving normative rules into `environment/docs/`.
- Not a long-running checklist of many unrelated requirements.
- Genuinely challenging coding problems, not instruction-following endurance tests.
- Read like a human prompting a coding agent: minimal markdown, no emojis, no essay-length prompts.
- A static-check length WARN is acceptable. A platform `task_instruction_sufficiency` FAIL is not.

### 2. Well specified

- Goal is clear to a human reader.
- Reject tasks that are hard mainly because of a huge pile of edge cases the spec dumps without real substance.
- **Every externally tested formula, path, schema field, tolerance/floor, digest rule, and invalid-input behavior must appear in `instruction.md` itself.** Env docs may elaborate with examples; they must not be the only home for those rules (`task-creation.mdc` Instruction honesty).

### 3. Interesting

- Not so obscure that no developer cohort would care.
- Useful or engaging in some real domain.

### 4. No answers or hints

- One-shot user-to-agent task, not a tutorial.
- Requirements yes; stepwise solve instructions, detection guides, or patch recipes no.
- No "look for X bug in Y module" sections.
- **Do not confuse sufficiency with hints.** Naming the output schema, objective formula, acceptance floors, seal/digest definition, or refuse semantics is stating the **what**. Naming which file to patch or how to find the bug is the forbidden **how**.

### 5. Unique

- Noticeably distinct from TB2, TB3, and Snorkel Terminus Edition 1.
- Similarity review: non-trivial difference in initial state/instructions **or** expected output.

### 6. Absolute paths

- Container paths like `/app/output/report.json`, never `./report.json`.
- No task-name leaks, no legacy canary strings.

---

## Human-centric vs synthetic

| Dimension | Synthetic (avoid) | Human-centric (target) |
|-----------|-------------------|-------------------------|
| Tone | "You are an expert programmer. Your goal is to..." | "We need to migrate the existing SQLite schema to..." |
| Length | 500+ words of redundant context | ~150-200 words of actionable info (vary shorter/longer by task) |
| Guidance | "First, use ls to see files, then..." | "The source data is in `/data`. Output the result to `/app/out/`." |

Vary structure: terse paragraph, short Requirements block, pasted error snippet, casual two-liner. Do not converge on one house style.

---

## Typography and LLM-tell symbols (mandatory)

These patterns trigger synthetic/LLM flags in review and make the dataset look generated.

**Never use:**

- **Em dashes** (`—`) or **en dashes** (`–`) as sentence punctuation. Use a comma, period, colon, semicolon, or parentheses instead.
- **Decorative unicode**: emojis, ornamental bullets (`•`, `▸`, `✓`, `→` as prose decoration), dingbats, box-drawing characters.
- **Smart/curly quotes** (`"` `"` `'` `'`) in agent-facing prose. Use straight ASCII `"` and `'`.
- **Roleplay headers** and benchmark section stacks (`##### Step 3:`, `Deliverables`, `Acceptance Criteria`, `Detection Guidance`) unless the task domain genuinely uses that doc shape in environment files, not `instruction.md`.
- **Heavy bold** on solution-adjacent values (`**Policy limit**: $500`).

**Prefer plain ASCII prose** in `instruction.md` and milestone instructions. Code paths, JSON field names, and CLI flags may use normal technical characters; avoid punctuation tricks that read like LLM polish.

---

## Common errors (with why they fail)

### 1. Step-by-step walkthrough with solution values

Telling the agent exact socket buffers, TCP flags, chunk sizes, and file edits is a walkthrough, not a task.

### 2. Hints / detection guidance sections

Sections like "Look for: currency anomalies, transposed dates, tax ratio drift..." give away the diagnosis map.

### 3. Excessive markdown / API-doc bullets

Long `##### endpoint` blocks with nested field lists read like generated OpenAPI paste, not a human prompt.

### 4. Overly prescriptive scaffolding

Exact function signatures, exact module layout, exact build commands when the agent should discover structure from the codebase.

### 5. Bold markers on solution details

Scattered `**Note:**`, `**Compliance Rate Definition**:` blocks telegraph answers.

---

## Spec files and the instruction-length loophole

Conciseness applies to the **whole public contract**, not just `instruction.md` character count.

**Environment files** (`README.md`, `architecture.md`, contract docs under `environment/`):

- May **elaborate** schemas, protocols, and worked examples (realistic RFC/API/DB spec tone).
- Must **not** be the sole normative home for anything the verifier asserts.
- Must **not** contain step-by-step solve guides, execution blueprints, or procedural hints.
- Must **not** offload goals that belong in `instruction.md` just to stay under length limits.
- Must look like engineering team docs, not hyper-polished LLM prompt extensions.

**Hard FAIL offload patterns in `instruction.md`:**

- "Floors / objective / seal / schema / replay rules live in `/app/environment/docs/…`"
- "Exact formulas are defined in the policy/contract doc" with no inline formula
- "Trace row fields / refuse reasons are as defined in the policy doc" with no inline list

A pointer to env docs is fine **only after** the same normative rules are already stated in `instruction.md`.

**Sufficiency self-test:** Cover `environment/` and `tests/`. From `instruction.md` alone, can you state the run command, output path, schema, key formulas, and acceptance floors? If not, the instruction is insufficient (platform `task_instruction_sufficiency`).

**Rule:** If a fresh agent had only `instruction.md` (even without opening env docs), could they know what to run, what to produce, and how correctness is judged at the product level? If not, move the operational contract back into `instruction.md` (`task-creation.mdc` Instruction honesty rule 4).

Recovery playbook: `prompt_review_task/instruction_sufficiency.md`.

---

## Review checklist (quick)

Before Step 2b PASS or zip:

- [ ] Sufficiency self-test PASS (schemas, formulas, floors, digests, invalid-input, resume rules inline when tested)
- [ ] No sole "details live in contract/policy docs" offloads
- [ ] Prefer 1-3 paragraphs, but keep normative content even if longer; human voice; varied from last task
- [ ] What not how; no detection guides or patch recipes
- [ ] Absolute paths; no canary; no verifier/platform vocabulary (see Terminus §7)
- [ ] No em dashes, en dashes as punctuation, emojis, curly quotes, or decorative unicode
- [ ] Minimal markdown; no GPT politeness or roleplay intro
- [ ] Environment specs elaborate only; not split instruction loopholes
- [ ] `spec_gap_detector.py --strict` and `spec_test_alignment.py --strict` PASS

---

## Workflow mapping

| Step | Action |
|------|--------|
| Step 2a spec | Authoring Brief should commit to voice (terse / casual / structured) and reject hint-heavy seeds |
| Step 2b draft | Write `instruction.md` last or rewrite after files exist; grep for `—`, `–`, emojis, `You are an expert`, `live in`, `defined in`; run sufficiency self-test and `spec_gap_detector.py --strict` |
| Step 3b review | Hard FAIL on synthetic smells, doc offloads, spec-file loopholes, em-dash/unicode tells, insufficient inline norms |
| Step 4 | Re-check before zip; zero §14 sufficiency blockers |
