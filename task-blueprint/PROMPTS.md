# Reusable prompts

Copy-paste these into a new session. Replace the {PLACEHOLDERS}.

---

## Prompt 1 — Build a task from an idea

```
Build a complete, submit-ready Terminus 3 task from this ideation:

{PASTE TASK IDEA HERE — domain, professional role, data sources, deliverable}

Use the blueprint at "task-blueprint/" in this workspace: follow AUTHORING_GUIDE.md,
start from template/, and verify with tools/run_oracle_nop.py and tools/build_zip.py.

The task must be VERY HARD by construction. Target: a frontier coding agent given
hours should usually fail; only a complete, principled repair of every rule passes.
Difficulty must come from interacting reasoning over fully documented rules — never
from underspecification, hidden behavior, or flaky infrastructure.

Non-negotiable requirements:

1. Order of work: write the normative docs under environment/docs/ first, then a
   CORRECT engine, validate it against independently computed expectations, and only
   then plant the bugs. Goldens always come from the verified-correct engine running
   in Docker, never from hand math alone.

2. Difficulty by design (all of these, not a subset):
   - 10+ planted bugs that INTERACT: couple the rules so their outputs feed each
     other and one wrong rule shifts every downstream golden — a partial fix must
     never pass, and near-miss repairs must produce plausible-looking output that
     differs in specific asserted fields.
   - At least one documented mechanism ENTIRELY ABSENT from the code (not just
     wrong), so the agent must implement it from the spec instead of pattern-matching
     a diff. Prefer two for advanced tasks.
   - Accumulated state or recovery as a second correctness axis (resume, rollback,
     inventory, chained seals — whatever fits the domain) where restoring only the
     obvious surface state fails and full state must be reconstructed.
   - Boundary semantics that off-by-one intuition gets wrong: inclusive/exclusive
     cuts, exact-multiple thresholds, multi-level tie-breaks — with bundled data that
     actually lands on every edge.
   - Kill the shortcut solutions: identify the naive repair an agent would try first
     (single comparison instead of a stepwise walk, one hop instead of a chain,
     end-state check instead of recomputation) and include data where that shortcut
     yields wrong output. Add a rubric negative for each shortcut.
   - Every bug must be fixable from the docs alone. Prove with a leave-one-out run
     that every bug individually changes the output; remove or redesign any invisible
     bug. The full-buggy program must run without crashing.

3. Data: synthetic but realistic, large enough that hand-tracing everything is
   impractical, and it must exercise every rule — tie-breaks that actually tie,
   boundaries that actually land on edges, windows that actually shift a result.
   A rule the data never exercises adds no difficulty. Neutral docstrings in buggy
   code (rules live in docs/, never in comments next to the bug).

4. Oracle: solution/solve.sh calls solution/patch.py with exact-string anchored
   replacements that abort when an anchor is missing, then reruns the task's real
   CLI. No heredocs, no hand-written outputs. Verify patched-buggy == correct
   byte-for-byte.

5. Verifier: keep the template harness untouched (setpriv privilege drop to uid
   65534, chmod 700 /tests and /logs/verifier before agent code, binary reward from
   the pytest exit code). Tests must include: one test per documented rule with
   golden values, a held-out input shipped only in tests/ that must produce different
   asserted values, a synthetic edge scenario written by the test itself,
   byte-identical rerun determinism, and any state-recovery axis the task has.
   Never derive expected values from agent-writable artifacts.

6. Paperwork: task.toml with schema_version = "2.0" first; category/subcategory from
   the official Title Case taxonomy in AUTHORING_GUIDE.md section 1b (exact strings,
   e.g. "ML" not "Machine Learning"; never default to Software); tags 3-6 entries;
   difficulty_explanation task-centric (never "the agent must..."), with one sentence
   on the data being synthetic/realistic and one naming the real-world role;
   rubrics.txt with only "Agent <behavior>, +N" lines, scores from
   {+1,+2,+3,+5,-1,-2,-3,-5}, positive total 10-40, and at least three negative
   reward-hacking criteria; instruction.md states the end-state contract only - no
   steps, no golden values, no bug list - written in a human voice (it is screened
   for AI-generated text) with no em dashes, curly quotes, or decorative unicode
   anywhere agent-visible, including environment docs.

7. Difficulty self-audit before packaging: list each planted bug with the naive fix
   an agent would try and why it fails; confirm no single file diff against the docs
   reveals more than a fraction of the bugs; confirm the held-out corpus exercises
   every rule with different asserted values. Set difficulty = "advanced" and an
   honest expert_time_estimate_hours (8+).

8. Done means: LF line endings everywhere, oracle reward 1 and NOP reward 0 in the
   Docker simulation on the exact shipped contents, and a zip built with
   tools/build_zip.py that contains all required members. Report the oracle/NOP
   result, the planted-bug visibility table, and the difficulty self-audit when
   finished.
```

---

## Prompt 2 — Increase difficulty (general, works for any task)

```
This task failed the difficulty gate (real-agent pass rate too high). Harden it
without changing the domain, the packaging, or the verifier's isolation model.
Apply whichever of these levers fit the task, then re-derive goldens, re-verify
oracle 1 / NOP 0 in Docker, and rebuild the zip:

1. Couple the rules. Isolated doc-vs-code diffs are found in minutes; difficulty
   comes from how much must be true simultaneously. Add rules whose outputs feed
   each other so a partial fix shifts every downstream golden instead of failing one
   isolated field, and make recovery/accumulated state a second correctness axis
   where a plausible-but-shallow repair still fails.

2. Add an implement-from-spec mechanism. Document at least one mechanism in the
   normative docs that is entirely missing from the code (not just wrong), so the
   agent must build it from the contract rather than pattern-match a diff.

3. Sharpen the edges. Add boundary semantics that off-by-one intuition gets wrong
   (inclusive cuts, exact-multiple thresholds, tie-breaks with 2-3 levels), and make
   the bundled data actually land on those edges so the wrong sign changes goldens.

4. Grow the data until it exercises everything. Every tie-break must tie, every
   window must shift a result, every conditional must fire at least once in the
   bundled corpus — a rule the data never exercises adds no difficulty.

5. Kill the shortcut solutions. Identify the naive repair an agent would try first
   (single comparison instead of a walk, one-hop instead of a chain, end-state check
   instead of stepwise recomputation) and add data where that shortcut produces
   plausible-looking but wrong output. Add a rubric negative for each shortcut.

6. Verify the hardening bites: run a leave-one-out check proving each new rule
   independently changes the output, confirm the NOP still fails everything
   substantive without crashing, and confirm the held-out corpus exercises the new
   rules with different asserted values.

Keep every new rule fully documented in environment/docs/ — hardness must come from
interacting reasoning, never from underspecification or hidden behavior. Update
task.toml explanations, expert_time_estimate_hours, instruction.md, and rubrics.txt
to match, and state exactly what got harder in the final summary.
```
