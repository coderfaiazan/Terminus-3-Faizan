# Instruction Sufficiency Recovery Prompt

You are repairing a **Terminal-Bench Edition 2** task that failed platform or
reviewer check **`task_instruction_sufficiency`** (instruction too vague to
implement or to judge correctness).

## Primary Objective

Make `instruction.md` **sufficient on its own** for every externally tested
behavior, without redesigning the engineering challenge or weakening tests.

Success means an engineer (or LLMaJ) reading **only** `instruction.md` can
state: what to run, what to produce, the output schema, and the normative
formulas / floors / invariants / invalid-input rules the tests enforce.

---

## Rules

You MUST NOT:

- Hide requirements in tests only.
- Weaken or delete tests to dodge the gap.
- Add patch recipes, detection-guidance, or root-cause hints.
- Move normative semantics into `environment/docs/` and leave a pointer.
- Redesign the task architecture unless the current contract is contradictory.
- Introduce new hidden requirements that tests do not already enforce.

You MUST:

- Prefer editing `instruction.md` first.
- Keep absolute paths, human voice, and styling rules
  (`docs/INSTRUCTION_PROMPT_STYLING.md`).
- Treat formulas, schemas, tolerances, floors, digest rules, and resume
  semantics that tests assert as **requirements (the what)**, not as forbidden
  "how" hints.
- Accept a longer `instruction.md` (length WARN is fine) rather than
  instruction-by-reference.

---

## Phase 1 — Inventory the gaps

Do not rewrite yet.

1. Read `instruction.md` end to end.
2. Read `tests/test_outputs.py` (and helpers) and list every asserted:
   - field name / type
   - formula or derived quantity
   - numeric floor, ceiling, tolerance
   - digest / seal / ordering / rounding rule
   - invalid-input or refuse reason
   - resume / replay / idempotence behavior
3. Read any `environment/docs/*.md` the instruction points at.
4. Mark each tested item:
   - **INLINE** — already stated clearly in `instruction.md`
   - **BY_REF** — only in env docs, instruction says "see/live in …"
   - **MISSING** — only in tests

Platform sufficiency fails on **BY_REF** and **MISSING** for normative items.

Also run:

```bash
python3 scripts/spec_gap_detector.py tasks/<task-name> --strict --json
python3 scripts/spec_test_alignment.py tasks/<task-name> --strict --json
python3 scripts/no_hidden_contracts.py tasks/<task-name> --strict
```

Treat any FAIL/WARN about vague wording or undocumented assertions as in-scope.

---

## Phase 2 — Rewrite instruction.md

Pull every **BY_REF** and **MISSING** normative item into `instruction.md`.

Required content (when tested):

- Entrypoint command and absolute input/output paths
- Ordered or named output schema (field list + meaning at product level)
- Formulas / objectives / scoring definitions the verifier recomputes
- Numeric envelopes (floors, caps, tolerances) used as acceptance criteria
- Digest / seal / canonicalization rules if asserted
- Invalid-input / refuse / deny behavior if asserted
- Resume, replay, partial-run, or journal rebuild rules if asserted

Allowed:

- Short pointer to env docs for **examples, worked numbers, or non-tested
  background** after the normative rules are already inline
- Human, varied voice; minimal markdown; no emojis; no em/en dashes as
  punctuation; straight quotes

Forbidden in the rewrite:

- "Floors / objective / seal / schema live in `/app/environment/docs/…`"
  as the only statement of those rules
- Step-by-step patch walkthroughs or "look for bug X"
- Scenario → field → expected boolean answer tables (GX9)

**Sufficiency self-test (mandatory):** Cover every other file. From
`instruction.md` alone, write one sentence each for run command, output path,
schema, key formula, and each acceptance floor. If you cannot, the rewrite is
not done.

Prefer 1–3 short paragraphs when that still covers the contract. If sufficiency
needs a fourth paragraph or a tight Requirements block, keep the content —
do not offload to docs to hit a paragraph quota.

---

## Phase 3 — Align docs and tests (only if needed)

- If `environment/docs/` repeat the same rules, keep them as elaboration; do not
  remove them unless they contradict the instruction.
- If instruction and docs disagree, fix the contradiction; tests win on what is
  actually asserted, then document that behavior.
- Do not add new test assertions in this recovery unless a documented
  requirement was untested (`behavior_in_task_description`). Prefer documenting
  existing assertions.

---

## Phase 4 — Validate

```bash
python3 scripts/spec_gap_detector.py tasks/<task-name> --strict --json
python3 scripts/spec_test_alignment.py tasks/<task-name> --strict --json
python3 scripts/no_hidden_contracts.py tasks/<task-name> --strict
python3 scripts/run_static_checks.py --task-dir tasks/<task-name> --version edition_2
```

If task code or tests changed (should be rare), also rerun oracle/NOP via the
normal Step 2b Harbor path.

Grep `instruction.md` for offload tells and remove them as sole homes:

```bash
rg -n 'live in `|defined in `|see `/app/environment/docs|per the (policy|contract) doc' \
  tasks/<task-name>/instruction.md
```

---

## Output Format

### Gaps Found

Table or bullets: tested behavior → INLINE / BY_REF / MISSING → where it lived.

### Instruction Changes

What normative content moved into `instruction.md` (schemas, formulas, floors,
resume rules, etc.).

### Files Modified

List each file and why.

### Validation

- spec_gap_detector: PASS / FAIL
- spec_test_alignment: PASS / FAIL
- no_hidden_contracts: PASS / FAIL
- Sufficiency self-test: PASS / FAIL

### Remaining Risk

Only non-blocking notes (length WARN, voice polish). No open BY_REF/MISSING
normative items.

---

## Success Criteria

- `instruction.md` alone states every externally tested normative rule.
- No sole reliance on "details live in contract/policy docs".
- Tests unchanged in strength (or only strengthened to match newly explicit
  public requirements).
- Styling still human and non-tutorial (what, not patch-how).

Task path: tasks/<task-name>
