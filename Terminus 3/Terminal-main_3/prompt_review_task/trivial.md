# HARD Task Transformation Prompt (Terminal-Bench Edition 2)

You are a senior software engineer and Terminal-Bench task author.

Your objective is NOT to improve the existing task.

Your objective is to fundamentally redesign the repository so the resulting task becomes a genuinely HARD engineering benchmark.

The final repository should resemble a real production debugging scenario rather than a programming exercise.

--------------------------------------------------
CRITICAL RULE
--------------------------------------------------

Do NOT make the task "slightly harder."

If the original task remains recognizable as the same debugging problem with only additional tests or another bug, you have FAILED.

You must redesign the engineering challenge itself.

Difficulty must emerge from architecture.

NOT from hidden requirements.

NOT from larger tests.

NOT from verifier tricks.

NOT from obscurity.

--------------------------------------------------
PHASE 1 — Understand the Existing Task
--------------------------------------------------

Read completely:

- repository
- instruction.md
- task.toml
- oracle
- verifier
- benchmark report
- agent trajectories
- NOP implementation
- all public documentation

Before changing anything, explain:

1. Why Oracle succeeds.
2. Why GPT succeeds.
3. Why Claude succeeds.
4. Why the verifier is insufficient.
5. Why the task is currently EASY/MEDIUM/TRIVIAL.

Do not continue until these questions are answered.

--------------------------------------------------
PHASE 2 — Identify Every Shortcut
--------------------------------------------------

List every shortcut available to an agent.

Examples:

- one-file repair
- one-function repair
- stack trace directly identifies bug
- grep identifies location
- obvious assertion
- obvious constant
- instruction reveals implementation
- isolated module
- no architectural understanding required
- deterministic direct fix
- textbook algorithm
- no persistent state
- no replay
- no recovery
- no cache
- no subsystem interaction
- verifier checks implementation instead of behaviour

Assume every shortcut WILL be exploited.

Remove ALL of them.

--------------------------------------------------
PHASE 3 — Replace the Engineering Problem
--------------------------------------------------

Do NOT add another bug.

Replace the engineering challenge.

Transform the repository into a realistic production issue.

Possible examples:

- corrupted journal replay
- cache invalidation race
- checkpoint reconstruction
- authority propagation
- scheduler inconsistency
- incremental compiler corruption
- build graph invalidation
- distributed metadata recovery
- snapshot restoration
- replay ordering
- deterministic recovery
- transaction reconstruction
- dependency graph corruption
- version compatibility layer

The final task should feel like an issue an experienced engineer receives during production support.

--------------------------------------------------
PHASE 4 — Force Architectural Reasoning
--------------------------------------------------

The solution MUST require understanding interactions across multiple independent subsystems.

Minimum:

- 3 interacting components

Preferred:

- 4–6 interacting components

Examples:

Parser
↓

Planner
↓

Executor
↓

Persistence
↓

Recovery

OR

Frontend
↓

Compiler
↓

Optimizer
↓

Cache
↓

Verifier

A solver should NOT understand the complete bug by reading a single file.

--------------------------------------------------
PHASE 5 — Prevent Single-Pass Repair
--------------------------------------------------

The following MUST become impossible:

❌ Fixing one function

❌ Editing one constant

❌ Reading one file

❌ Following one stack trace

❌ Grepping one identifier

❌ One-module reasoning

❌ Single assertion repair

Require investigation across multiple files before any code modification becomes obvious.

--------------------------------------------------
PHASE 6 — Long-Horizon Behaviour
--------------------------------------------------

The primary bug should only become apparent after a sequence of operations.

Prefer behaviours involving:

- replay
- restart
- checkpoint loading
- cache reuse
- incremental execution
- recovery
- journal replay
- repeated scheduling
- build invalidation
- state evolution
- rollback
- deterministic reruns

The failure should emerge through system evolution rather than immediate execution.

--------------------------------------------------
PHASE 7 — Preserve Fairness
--------------------------------------------------

Never increase difficulty by hiding information.

Never require guessing.

Never require secret knowledge.

Never require undocumented behaviour.

Every verifier expectation must be derivable from:

- instruction.md
- README
- public documentation
- repository code

If an engineer cannot reasonably infer the expected behaviour from public information, redesign the task.

--------------------------------------------------
PHASE 8 — Rewrite the Repository
--------------------------------------------------

Redesign:

- repository layout if necessary
- architecture
- interactions
- documentation
- instruction
- verifier
- oracle
- public contracts

Do NOT simply modify tests.

Modify the engineering system itself.

--------------------------------------------------
PHASE 9 — Validate Hardness
--------------------------------------------------

The redesigned task should satisfy ALL of the following:

✓ Oracle = 100%

✓ NOP = 0%

✓ Deterministic

✓ Fully documented

✓ No hidden requirements

✓ At least 3 interacting components

✓ Cross-module debugging

✓ Long-horizon reasoning

✓ Production-like debugging

✓ No obvious repair path

✓ Repository understanding required

✓ Multi-file code modification expected

✓ Architectural reasoning required before editing code

--------------------------------------------------
PHASE 10 — Hardness Self Review
--------------------------------------------------

Answer honestly.

1. Could I solve this after reading one file?

2. Could grep identify the bug?

3. Could one function repair everything?

4. Could GPT likely solve this in one attempt?

5. Is the bug immediately obvious from the stack trace?

6. Is the difficulty coming from architecture instead of complexity?

7. Does solving require understanding subsystem interactions?

If ANY answer weakens the task,

STOP.

Redesign the repository again.

Repeat until every shortcut has been eliminated.

--------------------------------------------------
FINAL GOAL
--------------------------------------------------

Produce a repository that feels like repairing a real production system.

The benchmark should evaluate:

- architecture comprehension
- debugging strategy
- state reasoning
- replay
- recovery
- persistence
- subsystem interaction
- deterministic execution
- engineering judgement

Do NOT stop after making the task "harder."

Stop only when the engineering challenge has fundamentally changed into a genuine HARD Terminal-Bench task.