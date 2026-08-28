---
name: tb3-task-author
description: Step 2b construction macro for TB3 tasks. Pull when drafting files for a new task whose Step 2a spec has been approved by scripts/validate_loop.py (specs/<task>.md exists with Authoring Brief sections including Triviality Ledger, Per-gate Pitfall Inventory, and Initial Draft Commitments). Walks through reading the spec, drafting files per the commitments, running scripts/check-task.sh preflight, and capturing instrumentation output before claiming Step 2b PASS.
disable-model-invocation: true
---

# tb3-task-author — Step 2b construction macro

Drives Step 2b drafting only. Review is `tb3-reviewer`; packaging is
`tb3-packager`.

## 1. Pre-conditions

Stop if any fails — do not start drafting.

- `specs/<task-name>.md` exists (Step 2a produced it via
  `scripts/validate_loop.py`).
- The Authoring Brief contains `Triviality Ledger`, `Per-gate Pitfall
  Inventory`, and `Initial Draft Commitments`. If `scripts/lint_spec.py` would
  reject the spec, stop and tell the user to re-run Step 2a.
- `tasks/<task-name>/` does not exist or is empty. Do not edit an
  existing draft from this skill — pull `tb3-reviewer` if files are
  already there.
- Spec `Languages:` uses tag(s) from the **9 accepted families** in
  `task-creation.mdc` § Accepted implementation languages. If missing or
  ambiguous, stop and ask the author with the full 9-family list — do not
  default to Python.

## 2. Read first, then draft

- Read `specs/<task-name>.md` **Authoring Brief section only**. The
  Reviewer Appendix is for `tb3-reviewer`, not for drafting.
- `task-creation.mdc` should auto-attach once you touch
  `tasks/<task-name>/`. If it does not, pull it explicitly.
- Pull `@terminus-blockers.mdc` and apply `docs/TERMINUS_REVIEW_BLOCKERS.md`
  §3–§7, §9, §12–§14, §17 while drafting each file.
- Pull `@instruction-prompt-styling.mdc` when writing `instruction.md` (or milestone
  instructions): human voice, six principles, sufficiency beats paragraph quota,
  no em dashes/emojis/curly quotes, no hints, no "norms live in docs/" offloads.
- Open `commands.md` for harbor and preflight syntax. Do not invent
  commands.

## 3. Draft per Initial Draft Commitments

- Create exactly the files listed in the spec's `Initial Draft
  Commitments` section, one per commitment.
- Do not add files outside that list. If you need one that is not
  listed, the spec is incomplete — flag for amendment and return to
  Step 2a rather than going off-spec.
- Construction is spec-aware, not spec-discovering: every rule the
  later gates check (RC1-RC8, CR1/CR2/CR7-CR9, GX1-GX10,
  `review-and-submit.mdc` §1-7, `difficulty-calibration.mdc`
  Part A and Part B) is documented upstream. Apply each rule while
  writing the file, not after.
- **Milestones blocked for net-new:** do not draft `number_of_milestones > 0`
  or `steps/milestone_N/`. If the spec implies milestones, return to Step 2a
  and flatten to a standard single-step task. (Exempt in-pipeline revision
  tasks only — see `task-creation.mdc`.)
- **Task types we no longer accept:** new starts of multi-container, UI,
  or milestone tasks must not be drafted. Remap or return to Step 2a.
  All 9 categories are accepted: `machine-learning`, `games`,
  `system-administration`, `build-and-dependency-management`, `security`,
  `scientific-computing`, `data-processing`, `debugging`,
  `software-engineering`. Primary activity must match the claimed category
  (`scripts/tb3_categories.py` CATEGORY_PRIMARY_ACTIVITY).
- **`allow_internet`:** set accurately (`false` default; `true` only if
  genuinely required). For offline tasks, pre-install pinned verifier tooling
  in `environment/Dockerfile`; `tests/test.sh` must not run network installs.
  `gpus` / `gpu_types` / `docker_flags` are optional.
- **Distinct construction:** do not clone a prior task's topology, failure
  mode, oracle pattern, or verifier shape with renamed nouns.
- **Dockerfile bake checklist:** Before Harbor runs, verify:
  1. `python3 scripts/task_runtime_deps.py tasks/<task> --strict` passes
  2. All pytest + plugins pinned in Dockerfile (`pytest==8.4.1`, `pytest-json-ctrf==0.3.5`)
  3. Every `FROM` digest-pinned (`check_pinned_images`); final runtime stage uses a canonical base or justified non-canonical (`check_sanctioned_base_images`)
  4. `environment/` ≤ 100 MiB total; no file > 50 MiB (`check_build_context_size`)
  5. `environment/.dockerignore` present when context is non-trivial; no `.git`/caches/`node_modules`/`.env` pollution
  6. Apt packages pinned to explicit versions; consolidated `apt-get` with `--no-install-recommends` and list cleanup
  7. Dependency manifests installed before bulk source `COPY`; compiled artifacts via multi-stage build when needed
  8. `ENV PATH=/opt/verifier/bin:${PATH}` set when using /opt/verifier
  9. **Rebuild image** after any Dockerfile/test.sh changes (stale images hide issues)
  10. See `docs/PLATFORM_AUTO_EVAL.md` and `task-creation.mdc` § environment/Dockerfile for platform pipeline checks
- **Environment files & licensing:** no AI-specific filenames
  (`CLAUDE.md`, `skills.md`, `AGENTS.md`, `.cursor/`, …) anywhere in
  the archive; no hidden agent instructions in environment files
  (HINT:/STEP N: walkthroughs, "to solve this..." phrasing, or
  prescriptive TODOs aimed at the solver). LICENSE files: omit on
  minimal/small codebases; on large codebases use the
  project-provided repos or MIT/Apache 2.0/BSD only.
- **Verifier and contract coverage:** every tested behavior, including
  behavior enforced by shared verifier helpers, must appear **inline in
  `instruction.md`** (platform `task_instruction_sufficiency`). Env docs
  or code/docstring stubs may elaborate or repeat; they must not be the
  sole home. Every required structured-output field needs value-level
  test coverage; boolean fields cover both polarities when both states
  matter. Test docstrings should name observable invariants in plain
  language. If sufficiency fails, use
  `prompt_review_task/instruction_sufficiency.md`.
- **Clean collapse by construction:** oracle targets should be
  distributed across real fix roots, use opaque manifest-declared
  symbols, and avoid instruction/path noun collisions. Oracle writes
  should be comparable to existing environment files; for inline
  Python writes, prefer `os.chdir("/app/environment")` plus relative
  `Path("pkg/file.py").write_text(...)`. Avoid tiny semantic diffs
  hidden in whole-file rewrites; GX2/GX3 should pass honestly, not via
  padding.

## 4. Preflight

Before preflight, spot-check Terminus construction blockers (`docs/TERMINUS_REVIEW_BLOCKERS.md` §3–§7, §13): canonical digest-pinned base, offline deps in Dockerfile, exact `test.sh` footer, no agent-facing verifier vocabulary.

```bash
./scripts/check-task.sh --strict --report-dir /tmp/tb3-gates tasks/<task-name>
```

All three phases must pass:

- Phase A — `scripts/run_static_checks.py` then `scripts/collapse_check.py`.
- Phase B — `scripts/validate_submission_zip.py` against a tmp-zip preview.
- Phase C — writes `tasks/<task-name>/.step2b-checksum` and appends
  to `tasks/<task-name>/.step2b-metrics.jsonl`.

A FAIL or WARN in Phase A is a missed construction-time signal unless
a human reviewer explicitly accepts it later. The authoring default is
`scripts/collapse_check.py` with 0 FAIL and 0 WARN before oracle. Read the
specific check, use `python3 scripts/collapse_check.py tasks/<task-name> --json`
when needed, apply substantive fixes only, then rerun the script. The
checksum will catch any subsequent edit.

## 5. Step 2b PASS criteria

Preflight green, including clean collapse (0 FAIL / 0 WARN), AND both
of the following per `commands.md`:

```bash
python3 scripts/harbor_gate.py tasks/<task-name> --oracle --oracle-stress 3 --nop --nop-stress 3
```

Oracle must score 1.0; NOP must score 0.0. Do **not** run oracle 10x
here — that is `tb3-packager`'s job in Step 4. Optional platform CI mirror:
`harbor tasks check tasks/<task-name> -m openai/@openai/gpt-5.5` (see
`docs/EDITION2_SUBMISSION_GUIDE.md`).

If either fails, fix, then rerun preflight (the checksum is now
stale) before re-running oracle / NOP. See
`00-authoring-critical.mdc` §4.

## 6. Confirm instrumentation output

Before declaring PASS:

- `tasks/<task-name>/.step2b-checksum` exists (Phase C wrote it).
- `tasks/<task-name>/.step2b-metrics.jsonl` exists with records for
  this preflight: a `run_id` value, `run_static_checks` outcome
  `PASS` (FAIL count for the final invocation is 0), `collapse_check`
  outcome `PASS`, and `timestamp_ns` populated on every record.

If the metrics file is missing or empty, surface that before
claiming PASS — it blocks the metrics block in Step 4.

## 7. Hand-off

Report:

- Files drafted (one line per file).
- Preflight phase verdicts (A / B / C).
- Oracle and NOP scores, verbatim from harbor output.
- Sentinel files confirmed (checksum + metrics).

Then say verbatim:

> Step 2b complete. Ready for Step 3b paper review (pull
> `tb3-reviewer` skill).

Stop. Do not run `scripts/validate_submission_zip.py` standalone, oracle
10x, or `scripts/approve_task.py` here — those are Step 4.
