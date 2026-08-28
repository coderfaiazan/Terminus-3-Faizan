# Terminus Task Review Blockers Checklist

Use this as a practical blocker checklist when **creating**, **revising**, or **reviewing** task zips before packaging.

If a task hits any item below, mark **Needs Revision** unless the platform/static check explicitly allows it.

Referenced from: `AGENTS.md`, `.cursor/rules/terminus-blockers.mdc`, `review-and-submit.mdc`, task-author/reviewer/packager skills, and Step 2b/3b/4 prompts.

---

## 1. Category acceptance and integrity

**Accepted for net-new submissions (all 9):** Machine Learning, Games, System Administration, Build and Dependency Management, Security, Scientific Computing, Data Processing, Debugging, Software Engineering
(`machine-learning`, `games`, `system-administration`, `build-and-dependency-management`, `security`, `scientific-computing`, `data-processing`, `debugging`, `software-engineering`).

**None of the 9 categories are blocked** for net-new submissions.

**Primary activity per accepted category:**

- **Machine Learning** (`machine-learning`): Model inference, checkpoints, training, and evaluation; feature stores, embeddings, and datasets used for ML; ML pipelines and model-serving systems.
- **Games** (`games`): Game engines, gameplay logic, simulation state, save/load systems, scoring, replay, AI behaviour, rules, rendering, and contracts.
- **System Administration** (`system-administration`): Containers, services, filesystems, networking, deployment, recovery, operating system administration, and infrastructure configuration.
- **Build and Dependency Management** (`build-and-dependency-management`): Build graphs, lockfiles, toolchains, compilers/linkers, dependency resolution, artifact provenance, and reproducible packaging/install flows.
- **Security** (`security`): Cryptography, authentication/authorization, vulnerability demonstration, sandboxing, trust boundaries, and security policy enforcement.
- **Scientific Computing** (`scientific-computing`): Numerical solvers, scientific simulation, floating-point/numeric policy, matrix/sparse computation, and domain scientific analysis pipelines.
- **Data Processing** (`data-processing`): Parse, filter, aggregate, transform, and validate datasets/files; ETL and data-pipeline correctness across formats and schemas.
- **Debugging** (`debugging`): Diagnose and repair defective behavior from symptoms; root-cause analysis, failure reproduction, and fixes in an existing broken system.
- **Software Engineering** (`software-engineering`): Feature/algorithm implementation, APIs and services, architecture, refactoring, and general software design under stated constraints.

**Still blocked for net-new submissions:**

- Net-new milestone / multi-step tasks (`number_of_milestones` must be `0` for new submissions; exempt: already in revision queue / awaiting review).
- **Category integrity:** Do not accept cosmetic remaps. If `category` is an accepted value but the primary work belongs to a different category, mark **Needs Revision** — the label change is insufficient.
- Classify under the category whose primary activity matches the substrate. Repair work may use `debugging` when diagnosis/repair is primary, or another category when that domain's substrate is primary with `repair_existing_system` shape.


---

## 2. Task difficulty blockers

- Difficulty report says EASY.
- Difficulty report says TRIVIAL.
- Required threshold is at least MEDIUM.
- If best agents pass too often, especially GPT/Claude near 80–100%, flag Task Difficulty.
- If the task is only hard because of hidden, under-specified, or ambiguous rules, flag Test Alignment/Coverage Issues instead of treating it as valid difficulty.
- If agent failures show repeated same spec ambiguity, flag Test Alignment/Coverage Issues.
- If fresh agent report is missing after major hardening, do not mark difficulty as confirmed; say fresh agent results are needed.

---

## 3. Canonical base image blockers

- Final runtime Docker base image is not from the approved canonical list.
- Base image is not digest-pinned with `@sha256`.
- Docker Hub image is used instead of the exact `public.ecr.aws` canonical reference.
- A custom/non-canonical image is used without a strong, specific justification.
- Unsupported language uses custom image when canonical Debian/Ubuntu could be used.
- Multi-stage Dockerfile has any `FROM` line not digest-pinned.
- Base-image justification is vague, generic, or missing.

Canonical images (see also `docs/PLATFORM_AUTO_EVAL.md`):

| Stack | Image |
|-------|-------|
| Python | `public.ecr.aws/docker/library/python:3.13-slim-bookworm@sha256:01f42367a0a94ad4bc17111776fd66e3500c1d87c15bbd6055b7371d39c124fb` |
| Node | `public.ecr.aws/docker/library/node:22-bookworm-slim@sha256:f3a68cf41a855d227d1b0ab832bed9749469ef38cf4f58182fb8c893bc462383` |
| Go | `public.ecr.aws/docker/library/golang:1.24-bookworm@sha256:1a6d4452c65dea36aac2e2d606b01b4a029ec90cc1ae53890540ce6173ea77ac` |
| Rust | `public.ecr.aws/docker/library/rust:1.85-slim@sha256:9f841bbe9e7d8e37ceb96ed907265a3a0df7f44e3737d0b100e7907a679acb36` |
| Java JDK | `public.ecr.aws/docker/library/eclipse-temurin:21-jdk-jammy@sha256:25d1276565738d3c805e632a4542c3a7598866ef967f4def6544c15de3a74b14` |
| C/C++ GCC | `public.ecr.aws/docker/library/gcc:13-bookworm@sha256:930f2ebe239275fa67226654cb79273ea34eee672ae61c8a39f689c37fb7ac5c` |
| Ruby | `public.ecr.aws/docker/library/ruby:3.3-slim-bookworm@sha256:e76733e94b3a5893e4a141024ef3a583dc10781dc24becebf74f9c9f9a33e3df` |
| Maven | `public.ecr.aws/docker/library/maven:3.9.9-eclipse-temurin-21@sha256:3a4ab3276a087bf276f79cae96b1af04f53731bec53fb2e651aca79e4b10211e` |
| Debian | `public.ecr.aws/docker/library/debian:bookworm-slim@sha256:4724b8cc51e33e398f0e2e15e18d5ec2851ff0c2280647e1310bc1642182655d` |
| Ubuntu | `public.ecr.aws/docker/library/ubuntu:24.04@sha256:0d39fcc8335d6d74d5502f6df2d30119ff4790ebbb60b364818d5112d9e3e932` |

---

## 4. Metadata blockers

- `task.toml` contains `category_profile`.
- `task.toml` contains `[reference_pattern]`.
- `task.toml` uses invalid/nonstandard metadata fields under current schema.
- Category is invalid or blocked.
- Difficulty field is invalid.
- `codebase_size` does not match expected static-check requirements.
- `verifier.timeout_sec` or `agent.timeout_sec` is outside allowed range.
- `allow_internet` must match actual task needs (`false` offline default; `true` only when genuinely required — retrieving current/external info, web resources, or an unbundleable model). Do not set `true` for convenience.
- Missing or wrong milestone `[[steps]]` entries — and for net-new work, any `number_of_milestones > 0` is a blocker.
- `gpus` / `gpu_types` / `docker_flags` omitted is fine (optional).

---

## 5. Internet usage blockers

- `allow_internet = false` but the task requires internet access to solve.
- Runtime HuggingFace/model/download dependency is needed while solving.
- Runtime package installation is required during solve/test execution.
- Solve commands use `curl`, `wget`, `git clone`, `npm install`, `pip install`, `cargo fetch`, `go get`, `apt-get`, or similar network actions when `allow_internet = false`.
- Dockerfile does not preinstall dependencies needed offline.
- `tests/test.sh` downloads or installs dependencies.
- Task claims offline but relies on external APIs, live URLs, remote package registries, or online model downloads.
- If internet is genuinely required, `allow_internet` must be `true` and the task/category must permit that.

---

## 6. test.sh / static-check blockers

- `tests/test.sh` does not create `/logs/verifier`.
- `tests/test.sh` does not initialize `/logs/verifier/reward.txt` to `0` before pytest.
- `tests/test.sh` does not run pytest.
- Pytest command does not use `-rA` when static checks require it.
- `tests/test.sh` can exit 0 after pytest fails.
- `tests/test.sh` does not end with the accepted reward-section pattern.
- Do not fix static-check footer by only adding `exit "$rc"`; the footer format itself must match.

**Accepted pattern 1:**

```bash
pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA
if [ $? -eq 0 ]; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi
```

**Accepted pattern 2:**

```bash
pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA
rc=$?
if [ "$rc" -eq 0 ]; then
    echo 1 > /logs/verifier/reward.txt
else
    echo 0 > /logs/verifier/reward.txt
fi
```

- For milestone tasks, each localized milestone `tests/test.sh` must follow the accepted footer pattern.
- Static checker may require the accepted reward section to be at the end of the file.
- Blank lines or extra commands between `rc=$?` and `if` block can trigger static-check failure depending on checker strictness.

---

## 7. Exposing hints / answers blockers

Agent-facing files must not mention:

- verifier, grader, grading, hidden tests, pytest, CTRF, `/logs`, `reward.txt`
- `tests/test.sh`, oracle, solution, reference solution
- bench/platform mechanics, "do not edit verifier files", "passes the verifier"
- "signal completion so the bench can advance", fixture ids used in verifier scenarios
- "tests check", verifier rebuilds/reruns, "the verifier uses", hidden scenario
- Direct descriptions of internal test strategy

Also blocker:

- Agent-facing docs describe which exact modules are broken.
- Agent-facing docs include repair guides, `.repair` hints, helper-agent failure notes, or exact patch instructions.
- Agent-facing docs expose ablation fixture strategy.
- Agent-facing docs expose internal test seeds or exact values only because they map to hidden tests, unless they are legitimate public examples.
- Files visible to the agent contain solution logic, answer keys, expected output digests, hidden fixture answers, or oracle code.

**Fix:** Reword to normal public contract language. Move verifier-only files/fixtures under `tests/` or protect them. Keep exact formulas only when they are part of the public task contract, not hidden test strategy.

---

## 8. Test alignment / coverage blockers

- Tests require behavior not specified in `instruction.md` or contract docs.
- Spec contains ambiguous formulas that tests interpret one exact way.
- Test expectations depend on hidden/unexplained values.
- Tests only check output shape, not exact required behavior.
- Tests recompute a value from the implementation output instead of checking the implementation chose the correct value.
- Tests compare the Python reference against itself and never run the submitted implementation.
- Tests check only one malformed case while the spec requires many rejection conditions.
- Tests fail to verify atomicity/output preservation after malformed input.
- Tests allow broad labels/statuses when the contract requires one exact label/status.
- Tests use or-fallback assertions that let wrong behavior pass.
- Tests only check rounding against itself.
- Tests do not assert exact totals equal the sum of returned rows/batches/items.
- Tests do not assert CLI output fields that lower-level function tests cover.
- Tests do not verify deterministic ordering when contract requires canonical sort order.
- Tests do not cover tie-break rules.
- Tests do not check malformed/invalid input handling when contract requires rejection.
- Tests do not check resume/idempotence/byte-identical behavior when required.
- Tests do not check non-empty output when task requires real planning/reconstruction.
- Tests depend on exact source file structure instead of public behavior.
- Tests mutate source files or grep source code to enforce implementation shape.
- Tests copy ablation fixtures into source paths instead of testing behavior/data mutations.
- Agent-visible ablation fixtures can be modified to bypass tests.
- Verifier-only fixtures are stored under `/app/environment` and writable by the agent without integrity checks.
- Tests are too weak and allow hardcoded fixture-specific shortcuts.

---

## 9. Source-ablation / anti-cheat blockers

- Tests patch implementation source files directly as an ablation check.
- Tests require specific helper names, function names, source lines, or internal code layout not specified as public API.
- Tests grep for exact implementation text.
- Tests reward/penalize a particular algorithm shape when multiple correct implementations should pass.
- Agent can edit test fixtures used by verifier to avoid fixing real implementation.
- Verifier-only assets are in the runtime environment and writable.
- Dockerfile copies `tests/` or `solution/` into runtime image.
- `.dockerignore` does not exclude sensitive directories and actual leakage risk exists.
- Precomputed output can persist and satisfy tests without rebuilding/recomputing.

---

## 10. Oracle / solution blockers

- `solution/` is copied into the Docker image.
- Solution code is referenced from agent-facing instructions.
- Solution script writes hardcoded final outputs instead of demonstrating a real solve path when not acceptable.
- Provided oracle/reference implementation is wrong.
- Provided solution fails tests.
- Provided solution uses internet when task is offline.
- Provided solution depends on files not included in task.
- Provided solution only patches tests or verifier assets.
- Provided solution encodes hidden answers rather than implementing behavior.
- Solution output format is inconsistent with contract/tests.
- Oracle and tests disagree.

---

## 11. Rubric blockers

- Rubric is empty.
- Criteria do not start exactly with `Agent `.
- Non-milestone task has fewer than 3 distinct negative criteria.
- Score values are not in allowed set: ±1, ±2, ±3, ±5.
- Rubric uses process-only criteria that cannot be verified from final output (e.g. "Agent reads docs" or "Agent runs command").
- Rubric rewards hidden workflow instead of final behavior.
- Rubric references tests, verifier, hidden tests, or platform internals.
- Rubric gives credit for behavior not required by task.
- Rubric misses major required behavior.
- Milestone rubric section totals are outside required range.
- Milestone rubric headers/structure are invalid.
- Multiple non-milestone `# Rubric` headers when not expected.
- Rubric includes meta criteria like "read the spec before editing"; remove those.

---

## 12. Milestone task blockers

- Uses old/global milestone layout when current layout requires `steps/milestone_N`.
- Missing `steps/` directory.
- Missing milestone-specific `instruction.md`.
- Missing milestone-specific tests.
- Missing milestone-specific solution.
- Missing or incorrect `[[steps]]` entries in `task.toml`.
- Milestone tests/instructions reference wrong paths.
- Milestone instruction exposes verifier/platform wording.
- Milestone tests do not enforce the milestone contract.
- Milestone outputs are not localized or are inconsistent across steps.
- Milestone rubric sections are invalid.
- A later milestone can pass without implementing earlier required behavior when cumulative behavior is expected.

---

## 13. Docker / dependency / build blockers

- Docker build requires network but internet is not allowed.
- Dependencies are installed in `tests/test.sh` instead of Dockerfile.
- Package versions are unpinned where static checks require pinning.
- Lockfile is missing when static checks require deterministic install.
- `npm install` used where `npm ci` is required by static checks or project lockfile expectations.
- `pip install` resolves transitive dependencies at build time without lock/hashes when flagged as error.
- Dockerfile copies `tests/` or `solution/`.
- Dockerfile uses unpinned apt packages if static checker requires pins.
- Dockerfile uses `curl|sh` or unverified downloads without hashes/signatures.
- Build artifacts/precompiled solutions are baked into image.
- Required CLI is not executable.
- Runtime image lacks required files.
- Build script fails from clean checkout.
- `tests/test.sh` assumes dependencies not present in image.
- Missing `.dockerignore` exclusions can become blocker if it leaks tests/solution/.git/secrets or static checks mark as error.

---

## 14. Instruction styling / spec quality blockers

See also `docs/INSTRUCTION_PROMPT_STYLING.md`.
Sufficiency recovery: `prompt_review_task/instruction_sufficiency.md`.

- **Instruction sufficiency / `task_instruction_sufficiency`:** Instruction is too vague to implement or to judge correctness from `instruction.md` alone.
- Normative rules (schema, formulas, floors/tolerances, digests, refuse reasons, resume/replay) appear only in `environment/docs/` with a pointer such as "live in / defined in the contract/policy doc".
- Instruction is shortened to hit a 1–3 paragraph quota by offloading tested semantics to env docs (length loophole).
- Instruction is too dense and omits normative formulas or paths.
- Instruction reads like LLM-generated prose (verbose, repetitive, overly polite).
- Instruction uses em dashes (`—`), en-dash punctuation (`–`), emojis, smart quotes, or decorative unicode.
- Instruction includes step-by-step walkthroughs, detection-guidance sections, or exact patch recipes.
- Instruction includes exact hidden-test hints.
- Instruction says to inspect `tests/`/verifier.
- Instruction asks for impossible behavior.
- Instruction contradicts contract docs.
- Instruction contradicts tests.
- Required output path is missing.
- Required CLI command/API is missing.
- Required input file locations are missing.
- Required output schema is missing or inconsistent.
- Required sorting/tie-break/rounding/hash/digest formulas are missing.
- Required invalid-input behavior is missing.
- Stateful behavior is tested but not documented **in `instruction.md`**.
- Resume/idempotence/atomicity behavior is tested but not documented **in `instruction.md`**.
- Public examples conflict with tests.
- Environment files contain step-by-step solve guides or offload instruction.md goals via length loophole.
- Environment specs read like hyper-polished LLM prompt extensions, not realistic engineering docs.
- `spec_gap_detector.py --strict` or `spec_test_alignment.py --strict` FAIL.

---

## 15. Time / nondeterminism blockers

- Tests depend on wall-clock time without freezing.
- Tests depend on current date/time/timezone.
- Tests use randomness without fixed seed.
- Tests use unordered output where deterministic order is required.
- Tests depend on file-system iteration order without sorting.
- Tests depend on online/live data.
- Tests are flaky across repeated runs.
- Tests have race conditions or parallelism assumptions.
- Tests use timeouts as correctness signals instead of deterministic assertions.

---

## 16. Long context blockers

- Long-context docs are filler, repetitive, or unrealistic.
- Long-context docs contain hidden answer clues.
- Long-context docs are not needed to solve the task.
- Long-context docs are just huge JSONL dumps without realistic structure.
- Critical requirements are buried only in long context without clear references.
- Long-context content contradicts main instruction/spec.

---

## 17. Test build / quality static check blockers

- Ruff/flake/static linter errors in tests.
- Example: E741 ambiguous variable name `l` in `tests/test_outputs.py`.
- Syntax errors in tests.
- Tests import missing modules.
- Tests reference missing files.
- Tests use wrong output path.
- Tests fail against oracle solution.
- Tests pass against nop/baseline when they should not.
- Tests cannot run offline.
- Tests produce no CTRF/reward output when expected.
- Static checks fail with error status.

---

## 18. Acceptance signals

A zip-level review can usually be **Accept** only when:

- Category is one of the 9 accepted values and primary activity matches (category integrity).
- Canonical digest-pinned base image is used.
- `allow_internet` matches actual solve requirements.
- `task.toml` metadata is clean.
- No agent-facing verifier/grader/test-harness wording exists.
- `tests/test.sh` footer matches accepted static-check pattern.
- Tests are behavior-based, not source-ablation/source-grep based.
- Tests enforce all specified contract behaviors.
- Spec documents all tested formulas, edge cases, ordering, atomicity, and invalid-input behavior.
- Dockerfile does not copy tests/solution into image.
- Oracle solution passes.
- Nop/baseline fails.
- At least one real agent run passes all tests.
- Difficulty report is at least MEDIUM.
- Rubric is valid and outcome-based.

---

## 19. Review output format

```
Decision: Accept / Needs Revision
Accept Boosted Task: No

Does this task use an approved canonical base image? Yes / No
(select No for custom images outside the canonical set)

Justification for Non-Canonical Base Image:
[only when No]

Error categories:
* Category or * None

Short note:

Reviewer Feedback
* concrete bullet
* concrete bullet
```

---

## 20. Important review behavior

- Check the zip before claiming a blocker.
- Do not hallucinate file names, lines, or issues.
- If unsure whether a task is Debugging, do not classify it as Debugging.
- Only call a task Debugging when the zip clearly asks the agent to repair broken existing code/behavior.
- Treat all 9 categories as accepted for net-new work. Fail on unknown categories or category/substrate mismatch (integrity).
- Treat net-new milestone tasks as blocked going forward.
- Do not call Docker warnings blockers unless static checks mark them as errors or they cause a real task issue.
- For `test.sh` footer static checks, verify the exact accepted pattern, not just that reward is written.
- Fresh agent reports are required to confirm difficulty after major changes.

---

## Workflow mapping (repo steps)

| When | Walk these sections |
|------|---------------------|
| Step 2a (idea/spec) | §1, §2, §14 + `docs/INSTRUCTION_PROMPT_STYLING.md` voice commit |
| Step 2b (construction) | §3–§7, §9, §12–§14, §17 + instruction styling guide |
| Step 3b (paper review) | §8–§11, §15–§16, full pass |
| Step 4 (pre-zip) | All sections; zero open blockers before `package_task --validate` |
| Step 5 (rubric) | §11 |
