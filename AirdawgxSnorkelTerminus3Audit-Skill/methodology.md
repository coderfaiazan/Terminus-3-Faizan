# Methodology — reading results and reporting

## Reading the similarity evidence column

Each flagged task carries an evidence string, e.g.
`trigger: opening para mailmerge, open-para 92%, instr 40%, 2 shared paras, oracle 71% (5 lines), verifier identical, metadata 100%, rubric 100%`:

- **trigger** — the single strongest reason for the verdict, so a reviewer knows
  what to look at first.
- **open-para %** — similarity of the masked opening paragraph. ≥85% means only
  filenames/domain nouns were swapped (mail-merge) → drives MAJOR.
- **instr %** — overall normalized instruction structural similarity.
- **shared paras** — how many paragraphs share boilerplate (masked-sim ≥0.6).
- **oracle % (N lines)** — fraction of substantive oracle code byte-shared, and
  the longest contiguous run.
- **verifier identical** — the `test_outputs.py` is the same check.
- **shared sentences** — count of non-generic instruction sentences reused verbatim.
- **metadata %** — similarity of the three `[metadata]` explanation write-ups.
  Only shown when both tasks have ≥200 characters of write-up.
- **rubric %** — similarity of `rubrics.txt`. Only shown when both tasks have ≥3
  criteria.

The per-task note quotes a **verbatim shared instruction sentence**, a **shared
write-up sentence**, a **shared rubric criterion** and a **shared oracle block**,
so a match can be confirmed without opening the tasks.

## Reading the compliance column

Each task carries a verdict (`BLOCK` / `NOTE` / `MINOR` / `PASS`), HIGH/MED/LOW
counts, and every finding as `[SEVERITY CODE] message. hint`. The roll-up follows
the Review Checklist's own rule, so `BLOCK` means the checklist says the task
cannot be accepted as submitted — not that the script decided so.

The xlsx **Compliance findings** sheet has one row per finding. Sort by `check`
to see whether a code is a batch-wide pattern (usually a shared skeleton or a
shared misunderstanding) or a one-off.

## Stage 6 — Agent deep-read (required)

Stage 6 is **not optional**. Run it after Stages 1–5 (all five scripts, including
`quality.py`) and before telling the user the audit is complete.

Stage 6 has four jobs: **(A) confirm script flags are real** (precision),
**(B) catch surface-similar tasks the scripts may have missed** (recall),
**(C) verify the compliance HIGHs**, which are static heuristics that a human
must confirm against the actual files, and **(D) review each task contextually
for the defects no script can detect**. Stages 1–5 already exhaustively
pair-compare every task; Stage 6 does not re-run that search — it validates and
backstops it with reading.

**A scan result is never a verdict.** Job (D) is the one people skip and it is
the one that matters most: the scripts pattern-match, and the defects that get
Terminus 3 tasks rejected are semantic. A task that passes every check can still
grade its expected answers from files the agent owns, ship a verifier image that
cannot build, or leave a documented behaviour completely untested. Clearing a task
means you read it, not that nothing matched.

### Checklist

1. **All cross-tasker EXACT pairs** — read **every** cross-tasker pair flagged
   EXACT-DUPLICATE side-by-side (`instruction.md` + `solve.sh`). The count is
   usually small; none may be skipped.

2. **§3 integrity clusters (all)** — confirm **every** **DITTO** and
   **SAME-SOLUTION** cluster from the global report by reading the named task
   folders (instruction + oracle + verifier where applicable). Check
   `relevant_experience` while you are there: the same write-up under two
   accounts is the strongest evidence that one person submitted both.

3. **Cross-tasker MAJOR families (one anchor per family)** — from §4 / §5 of
   the global report, identify each distinct cross-tasker **blueprint family**
   (same opening template, same oracle mold, same scaffold, same rubric, or the
   same task name across taskers). For **each** family, read **one anchor pair**
   side-by-side. Do not cap this at an arbitrary number like 2–3: if the report
   names 12 families, confirm 12 anchors. Goal: every cross-tasker MAJOR
   *pattern* gets a human read, not every individual pair (those already have
   script evidence in the xlsx).

4. **Recall backstop (UNIQUE in heavy template taskers)** — pick the 2–3 taskers
   with the highest MAJOR/MEDIUM counts. Spot-read **1–2 tasks marked UNIQUE**
   in each and ask: does this look surface-similar to a flagged neighbor the
   scripts might have missed? If yes, note it for threshold tuning or manual flag.

5. **Precision control** — pick one tasker that came back **all UNIQUE** (or
   nearly all) and spot-read 1–2 tasks. Confirms the detector is not
   blanket-flagging.

6. **Compliance HIGHs (required)** — for every task you open above, verify its
   HIGH findings against the actual files. Then, for each **distinct HIGH check
   code** in §6 that you have not yet seen in context, open one instance and
   confirm it. Two codes need extra care because they are the most heuristic:
   - `SPEC-01` — search the instruction *and* every environment file for the
     field name before agreeing it is unspecified. For repair tasks the schema
     often lives in provided source.
   - `ENV-12` — a non-canonical base with a real justification comment passes;
     read the comment rather than trusting the flag.
   Also confirm the false-positive-prone `TOML-01` / `TOML-11` against what the
   platform's static check actually reported, since a task only reaches review
   once CI is passing.

7. **Contextual task review (required — the part no script does)** — for every
   task you intend to clear, open `task.toml`, `instruction.md`, everything under
   `environment/`, `solution/solve.sh` and everything under `tests/`, and answer
   these in order. Record the answer; do not assume.

   a. **Ground-truth provenance.** Take each expected value the suite asserts and
      trace it to its source. Three origins are sound: a constant sealed in the
      test file, a fixture `COPY`'d into the verifier image, or a value recomputed
      from a sealed fixture. One is not: anything derived from a path listed in
      `artifacts`, because the agent owns those files and can edit them so a wrong
      implementation matches. `TRUST-01` catches the blatant form; the subtle form
      (a constant in `tests/` that was itself generated from agent-side data) only
      shows up on reading.

   b. **What must the agent actually run?** If the suite can go green without
      executing anything the agent built, the task grades a document. Check for
      `subprocess`/`Popen` calls against artifact paths. `TRUST-02` flags the clear
      case; confirm the ambiguous ones — grading a pure data artifact is fine *if*
      the expected content is sealed, and not otherwise.

   c. **Held-out inputs.** Does the verifier ever run the agent's program on an
      input the agent never saw? Compare the fixture set in `tests/` against what
      ships in `environment/`. Without a held-out case, a solution fitted to the
      visible inputs is indistinguishable from a general one.

   d. **Test/instruction alignment.** Enumerate every behaviour, rule, error
      condition and rejection case required by `instruction.md` and every doc it
      references under `environment/`. Build the coverage table and find the test
      for each. **Any documented behaviour with no test is a finding** — this is
      the `test_instruction_alignment` gate and it fails tasks at Pre-Difficulty.
      Watch for the dead-branch tell: `if data["status"] == "rejected":` inside a
      test when no fixture ever produces that status.

   e. **Vacuous assertions.** Tautologies (`assert x or True`), branches that fall
      through to pass, `try/except` that swallows failure, assertions on type or
      length where the value is what matters, and any test that would still pass
      against the unmodified broken environment.

   f. **Solvability from the instruction alone.** Read `instruction.md` and
      `environment/` *only*. Could you determine the exact output field names,
      paths, formats, ordering, tie-breaks, rounding and digest definitions the
      tests demand? Anything you could not derive is the `task_specification`
      failure mode.

   g. **Leakage into agent-visible docs.** Grep `environment/` for held-out fixture
      names, probe filenames, `/opt/verifier*`, `/tests`, and verifier command
      lines. Naming the hidden probes in a doc that ships to the agent defeats the
      held-out design even when every other check passes. (`ENVDOC-03` catches the
      literal strings; comments and prose need the read.)

   h. **Grade-time reachability — take the attacker's seat.** List every process
      the verifier starts that runs agent-derived code (rebuilt sources, the
      agent's binary, its service), note the uid it runs as, then ask what that
      uid can *read* at that moment. `COPY` lands files with their source modes —
      644 inside a 755 `/tests` is world-readable — and `chown root:root` changes
      nothing about readability. If `test_outputs.py`, expected constants, a
      reference engine, or private fixtures are readable, a no-repair submission
      can echo the answers; two real tasks were rejected for exactly this while
      their authors chmod 700'd the reward channel in the same script. `SEAL-01/02`
      catch the static shape; confirm by asking what one `open()` from the graded
      process would return. The fix is `chmod 700 /tests` before agent code runs,
      plus an actual privilege drop — against root no permission bits help.

   i. **Adversarial fixture recompute.** For the trickiest held-out fixtures,
      derive the expected verdict *independently from the rules as stated* in
      `instruction.md` and the normative environment docs — never from the test
      oracle or `solution/`. The oracle and the solution agreeing proves nothing:
      when both encode the same misreading, a rules-correct implementation fails
      the suite (a real task shipped a ring-detection oracle and solution that
      both excluded a case the stated rule explicitly included, and the hidden
      fixture asserted the wrong verdict). Also list rule edge cases the spec
      leaves contradictory or undefined and check whether any fixture reaches
      them.

   j. **Doc-claim accuracy.** Check that every symptom the instruction or docs
      describe is actually producible by the shipped code, that
      `solution_explanation` matches what `solve.sh` really does (says "copies
      fixed/" while the script applies a diff — mismatch), that
      `verification_explanation` matches the tests (claims a group-kill that a
      `setsid` grandchild survives — mismatch, see `VER-19`), and that test file
      patterns match what the code writes (`VER-21`'s glob-vs-`.tmp` case).
      Stated-but-unfixtured rules (defaults, draws, simultaneous structures,
      tie-breaks) belong in the 7d coverage table — a rule no fixture exercises
      is unenforced.

8. **Factory mold summary (required)** — read §5b. If `boilerplate.py` was
   skipped, say so and re-run. Report factory-pair counts, opening/scaffold/rubric
   clusters, and especially any **cross-tasker scaffold cluster**. Do not call a
   batch "all UNIQUE" when FACTORY-SIBLING tags or clusters exist.

9. **Record the judgement verdicts (required)** — everything you established in
   step 7 goes into `AUDIT_OUT/quality_overrides.json`, keyed by task id, then
   re-run `report_quality.py`. Until you do, the eight judgement criteria render
   as `review` and the reports say PENDING REVIEW. Two rules for the text:

   - **Cite, do not summarise.** Name the file and the line, and quote the
     deciding fragment. `test_holdout_bad_color_rejected asserts reject_reason ==
     "bad_color"` is actionable; "anti-cheat looks fine" is not.
   - **Say what to change.** A `fail` that does not tell the contributor how to
     fix it costs a review round trip. End each one with the concrete remedy —
     bake the fixtures into the verifier image, add a held-out case, delete the
     leaking paragraph.

   Where a task already carries an official reviewer report, import that wording
   rather than rewriting it, and mark any verdict you correct as corrected with
   the evidence from the submitted ZIP that changed it.

10. **User report** — lead with cross-tasker similarity totals (quote §2/§4),
   then §3 integrity clusters, then factory mold §5b, then compliance §6 with
   the blocking task list, then keep/drop guidance. Separate findings that came
   from reading from findings the scripts produced, and name any script finding
   you discarded and why. If you did not read every task, say which ones you read.

If MAJOR looks over-inclusive after Stage 6 (e.g. generic platform framing, or a
rubric everyone copied from the platform's synthetic draft), raise the thresholds
in `scripts/recalibrate.py` and re-run `recalibrate.py` + `regen_outputs.py` only
(no need to re-extract/re-analyze). Re-do the relevant Stage 6 checks afterwards.

## Reporting to the user

- Lead with the **cross-tasker** numbers — they are the most serious (same
  blueprint across submitter accounts). Quote EXACT/MAJOR/MEDIUM/MINOR cross
  totals from §2 and §4 of the global report.
- Call out the **same-task-under-different-IDs** clusters (§3) by name: tasker +
  task name + tier (DITTO vs SAME-SOLUTION).
- Name the heaviest template-source taskers and the dominant blueprint (the
  recurring opening paragraph, scaffold or rubric), with a quoted example.
- Include **compliance** in the same summary: how many tasks BLOCK, which check
  codes dominate the batch, and the named blocking tasks. Distinguish a
  batch-wide pattern (one bad skeleton copied everywhere) from scattered
  one-offs — the fix is completely different.
- Say plainly what the audit **did not** check: difficulty measurement, the six
  trial-analysis criteria, whether the oracle passes, whether the environment
  builds, and novelty against the Terminal-Bench 2.1 / 3.0 corpora. Those come
  from the platform, not from here.
- Give the **keep/drop** recommendation: keep tasks that are both UNIQUE and
  compliance-clean, drop EXACT, keep one representative per MAJOR family
  (cross-tasker first), reduce boilerplate on MEDIUM, light touch-up on MINOR;
  separately list the compliance blockers, which need revision regardless of how
  novel they are.

## Re-running after edits

- Changed extraction (new file types, masking): re-run all five script stages +
  Stage 6.
- Changed only thresholds/notes/report layout: re-run `recalibrate.py` then
  `regen_outputs.py`, then Stage 6. `extract.py` / `analyze.py` / `boilerplate.py`
  / `quality.py` outputs are reusable.
- Changed a compliance check: re-run `quality.py` then `regen_outputs.py` and
  `report_quality.py`.
- Recorded new judgement verdicts: re-run `report_quality.py` alone.
- Never skip `quality.py` or `boilerplate.py` on a full audit run.

## Known failure modes to avoid

- **Label-matching** — never judge by task name/tags; read instruction + oracle.
- **Skipping Stage 6** — script output alone is not a finished audit.
- **Reporting a static flag as a verdict** — the compliance checks read files,
  they do not run tasks. A HIGH is a candidate for revision, confirmed by reading.
- **Treating a clean scan as a clean task** — the most expensive mistake available
  here. `PASS` means no pattern matched. It says nothing about ground-truth
  provenance, held-out coverage, whether a documented behaviour is tested, or
  whether a hand-written artifact would satisfy the suite. On the batch this
  calibration came from, a scripts-only pass cleared three tasks that a read
  blocked. If you did not open the files, report it as *scanned*, not as *clean*.
- **Trusting a subagent's verdict without checking the load-bearing claim** — when
  review is delegated, re-verify the specific evidence behind each BLOCK against
  source before it reaches the user. Delegated reads report confidently and are
  sometimes wrong about which file they were even looking at.
- **Filling `quality_overrides.json` with `pass` to clear the PENDING REVIEW
  banner** — that converts the one safeguard against a scan-only sign-off into
  decoration. An override is a record that you read the task; if you have not,
  leave the `review` marker standing and tell the user which tasks it covers.
- **Flagging the non-triggers** — a difficulty tier mismatch, an instruction that
  runs long, omitted `gpus`/`docker_flags`, and `network_mode = "public"` are all
  explicitly *not* revision reasons. See SKILL.md § What NOT to flag.
- **Counting the published skeleton as templating** — the canonical `test.sh` and
  `tests/Dockerfile` shapes are supposed to be identical across tasks. They score
  10 and 5 in the factory model precisely so they cannot carry a verdict alone.
- **Treating an absent `rubrics.txt` as a rubric failure** — Snorkel adds the file
  at packaging, so raw submission ZIPs will not have one. The checks skip and
  Stage 1 reports the count.
- **Masking artifacts in quotes** — the report quotes the *raw* shared sentence,
  not the masked one; keep it that way so evidence reads as real text.
- **Counting platform boilerplate as templating** — sentences shared across many
  taskers are excluded from the templating signal by design.
