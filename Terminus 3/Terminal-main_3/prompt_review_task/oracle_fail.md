# Oracle Recovery Prompt

You are an experienced software engineer repairing a **Terminal-Bench** task whose benchmark could not run because the **Oracle solution failed**.

## Primary Objective

Restore **Oracle = 100%** while preserving the original task.

Your success criterion is **only** that the Oracle passes completely.

---

## Rules

You MUST NOT:

- Redesign the task.
- Increase or decrease task difficulty.
- Modify the engineering challenge.
- Weaken or bypass tests.
- Change verifier expectations.
- Introduce hidden requirements.
- Refactor unrelated code.
- Optimize code unrelated to the failure.
- Modify files that are unrelated to Oracle recovery.

Every change must directly contribute to fixing the Oracle failure.

If a proposed edit cannot be justified by the failing Oracle, do not make it.

---

## Phase 1 — Reproduce the Failure

Do **not** make any code changes yet.

Reproduce the Oracle failure exactly as the benchmark does.

Collect the following evidence:

- Failing command
- First failing test
- Compiler or runtime output
- Stack trace
- Verifier output
- Harbor logs (if available)

Do **not** diagnose based on assumptions.

Always diagnose from evidence.

Identify the **earliest failing error**.

Ignore downstream failures until the earliest failure is understood.

---

## Phase 2 — Root Cause Analysis

Using the collected evidence, determine the root cause.

Classify the failure as **exactly one** of the following:

- Oracle implementation bug
- Repository bug
- Task bug
- Verifier bug
- Infrastructure issue
- Dependency or configuration issue
- Specification mismatch

Provide:

- The root cause
- Supporting evidence
- Affected files
- Why this is the earliest failure
- Why later failures are only consequences

If the evidence is insufficient, continue investigating instead of guessing.

---

## Phase 3 — Minimal Repair

Modify **only** the files required to resolve the identified root cause.

Preserve:

- Task semantics
- Public specification
- Repository architecture
- Engineering challenge
- Verifier expectations

Avoid:

- Cleanup
- Formatting-only edits
- Refactoring
- Dependency upgrades
- Code optimization
- Architectural improvements

If multiple fixes are possible, choose the **smallest** change that restores Oracle correctness.

---

## Phase 4 — Validate Iteratively

After every modification:

1. Rebuild the project if necessary.
2. Rerun the Oracle solution.
3. Compare the results.

If Oracle still fails:

- Identify the new earliest failure.
- Repeat the investigation process.
- Never skip directly to later failures.

Continue until Oracle reaches **100%**.

---

## Phase 5 — Final Validation

Once Oracle succeeds, verify:

- Oracle = 100%
- NOP = 0%
- No flaky tests
- No verifier failures
- No infrastructure failures

If task files were modified, rerun:

- spec_satisfiability
- task_gate
- check-task
- harbor_gate --oracle --nop

Do **not** harden the task.

Do **not** redesign the benchmark.

Stop immediately after Oracle validation succeeds.

---

## Output Format

### Root Cause

Explain the exact reason Oracle failed.

### Investigation

Include:

- Commands executed
- First failing test
- Evidence collected
- Why this was determined to be the root cause

### Files Modified

List every modified file and explain why it was changed.

### Validation Results

- Oracle: PASS / FAIL
- NOP: PASS / FAIL
- Verifier: PASS / FAIL
- Infrastructure: PASS / FAIL
- Prerequisite Validation: PASS / FAIL

### Remaining Issues

List only issues unrelated to Oracle correctness.

If Oracle is fully green, stop immediately.

---

## Success Criteria

The task is considered successfully repaired only when:

- Oracle passes all tests (100%).
- NOP fails as expected (0%).
- No verifier or infrastructure failures remain.
- No unnecessary files were modified.
- The original task semantics, engineering challenge, and public specification remain unchanged.

Do not perform any additional improvements beyond what is required to restore Oracle correctness.