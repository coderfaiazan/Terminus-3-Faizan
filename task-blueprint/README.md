# Task Blueprint

Reusable kit for building Terminus 3 tasks to the quality bar `deice-holdover-pad` reached
(all quality gates, difficulty gate, audit-skill PASS, reviewer APPROVE).

```
AUTHORING_GUIDE.md    the full playbook — every rule maps to a real rejection we fixed
template/             copy this to start a new task
  task.toml           schema 2.0 manifest with the required explanation-field style
  instruction.md      end-state contract wording pattern
  rubrics.txt         exact rubric line format (Agent ..., +N; no ±4; no headers)
  environment/        pinned-digest agent image + .dockerignore
  solution/           solve.sh + anchored-patch oracle pattern (no heredocs)
  tests/              hardened verifier: setpriv drop, /tests + /logs sealing,
                      CTRF, binary reward, held-out input slot
tools/
  run_oracle_nop.py   Docker sim: oracle must score 1, NOP must score 0
  build_zip.py        LF-normalizes, excludes junk, verifies required members
  normalize_lf.py     CRLF -> LF (CRLF shell scripts break the container)
```

## Quick start

```bash
# 1. copy the template
cp -r template/ ../my-new-task/

# 2. build: docs first, correct engine, plant bugs, oracle patches, goldens, tests
#    (follow AUTHORING_GUIDE.md sections 1-8)

# 3. verify — repeat after every change
python tools/normalize_lf.py ../my-new-task
python tools/run_oracle_nop.py ../my-new-task     # want: oracle 1, NOP 0

# 4. package
python tools/build_zip.py ../my-new-task my-new-task.zip
```

Then run the audit skill (`AirdawgxSnorkelTerminus3Audit-Skill`) on the extracted zip and
complete its Stage 6 read before submitting.
