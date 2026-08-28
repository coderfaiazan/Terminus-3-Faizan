# Step 1 Task Idea Proposals

Three proposals for platform paste. Paste each block separately. Internal footers are not for the platform form.

---

# Task Idea Proposal 1

## Task Idea Summary
I started on a turn based tactics engine. Simultaneous resolve kept leaving worng fog seals after undo. Units that stepped into contested tiles still carried visibility from the pre resolve generation. Replay of teh same turn sequence did not match live play becuase conflict priority and fog commit order disagreed. The fog seal, conflict resolver and undo journal all need to agree on every contested simultaneous move.

## Idea Category
Games

## Associated Skills
- turn based simulation state
- fog of war visibility sealing
- simultaneous move conflict resolution
- deterministic replay journals
- undo redo stack consistency
- multi unit priority rules
- engine invariant tracing
- Rust systems programming

## Task Tags
- rust
- games
- fog-of-war
- simultaneous-resolve
- replay
- undo-journal

<!-- internal footer (not for platform paste)
- seed_id: fogbank-simultaneous-resolve
- task.toml category: games
- Topology: fog seal simultaneous resolve
- construction_approach: Create a multi crate Rust tactics engine with planted coupling bugs across fog seal writer, simultaneous conflict resolver and undo journal; solve by diagnosing seal generation skew and restoring one commit order that makes live play and replay match under contested ties.
- language_family: Rust
- task_shape: repair_existing_system
- advanced_hardness: Replay semantics; Game engine rule coupling under move budgets; Multi-component interaction
- difficulty_mechanism_plan:
  1. stateful_multi_step_dependencies — fog seal generation depends on prior turn commit before conflict resolve
  2. deceptive_but_valid_local_evidence — single unit moves look correct in isolation
  3. false_green_intermediate_states — undo then redo appears clean until a contested tile appears
  4. rollback_recovery_requirements — undo journal must restore pre conflict visibility not post resolve seals
  5. cross_file_cross_format_invariants — live board JSON and replay journal must agree on seal digests
- predicted failure modes:
  1. Recompute fog from post resolve positions instead of pre resolve generation
  2. Break simultaneous ties by insertion order instead of documented priority
  3. Truncate undo journal without restoring seal epoch counters
  4. Fix live play only and leave replay digest mismatched
-->

---

# Task Idea Proposal 2

## Task Idea Summary
I built a feature store that joins delayed labels onto point in time feature rows. Training batches looked fine until eval used a later feature version against an earlier label window. The serving path kept recomputing joins with the wrong as of clock when a feature group rolled. Checkpoint resumes also skipped the delayed label watermark. Fix the join clock, version pin and watermark so train and eval see the same rows.

## Idea Category
Machine Learning

## Associated Skills
- feature store point in time joins
- delayed label watermarking
- train eval parity checks
- feature group version pins
- checkpoint resume for ML pipelines
- serving path join clocks
- TypeScript data pipelines
- offline online skew diagnosis

## Task Tags
- typescript
- machine-learning
- feature-store
- point-in-time
- delayed-labels
- train-eval

<!-- internal footer (not for platform paste)
- seed_id: delayed-label-asof-join
- task.toml category: machine-learning
- Topology: delayed label asof join
- construction_approach: Create a TypeScript feature store plus train and eval runners with planted as of clock skew between delayed labels, feature group rolls and checkpoint watermarks; solve by aligning join clocks, version pins and watermark advance so train batches and eval rows match under disclosed shift cases.
- language_family: TypeScript
- task_shape: repair_existing_system
- advanced_hardness: ML training/eval coupling under shift or policy constraints; Cache invalidation; State recovery
- difficulty_mechanism_plan:
  1. stateful_multi_step_dependencies — label watermark must advance only after feature as of is sealed
  2. buried_local_constraints — feature group roll rules live in a small policy table agents often skip
  3. deceptive_but_valid_local_evidence — training metrics look healthy on unshifted slices
  4. false_green_intermediate_states — checkpoint resume reports success while skipping delayed labels
  5. cross_file_cross_format_invariants — parquet feature rows and JSON label events must join under one clock
- predicted failure modes:
  1. Join labels with wall clock instead of event as of time
  2. Pin feature version for train but let eval float to latest group roll
  3. Resume checkpoints without replaying the delayed label watermark
  4. Drop late labels instead of holding them behind the disclosed watermark rule
-->

---

# Task Idea Proposal 3

## Task Idea Summary
Our Go module graph has replace and exclude edges fighting a diamond of transitive dependancies. Build tags flip which leaf wins. The packaged artifact hash drifts from the lock digest when the build enviroment expands tags in a different order than the resolver. I need the resolver, tag expander and provenance digester to emit one stable artifact for each documented tag set.

## Idea Category
Build and Dependency Management

## Associated Skills
- Go module graph resolution
- replace and exclude edge handling
- build tag expansion order
- lock digest vs artifact hash
- reproducible packaging flows
- transitive diamond conflict diagnosis
- provenance reporting CLIs
- offline hermetic builds

## Task Tags
- go
- modules
- build-tags
- lockfile
- provenance
- reproducible-builds

<!-- internal footer (not for platform paste)
- seed_id: replace-diamond-tag-provenance
- task.toml category: build-and-dependency-management
- Topology: replace diamond tag provenance
- construction_approach: Create a Go workspace with a diamond module graph, planted replace/exclude conflicts and tag expansion order bugs that desync lock digests from packaged artifact hashes; solve by making resolver, tag expander and provenance digester agree per documented tag set without internet.
- language_family: Go
- task_shape: repair_existing_system
- advanced_hardness: Multi-component interaction; Formal correctness under constraints; Cache invalidation
- difficulty_mechanism_plan:
  1. buried_local_constraints — exclude edges only apply under specific build tag sets
  2. environment_specific_cli_semantics — go list vs custom pack CLI expand tags differently
  3. deceptive_but_valid_local_evidence — unit builds succeed while full artifact hash drifts
  4. false_green_intermediate_states — lock digest matches until a second tag set is requested
  5. cross_file_cross_format_invariants — go.mod replace graph and provenance JSON must name the same leaf
- predicted failure modes:
  1. Apply replace edges before exclude filtering under tagged builds
  2. Expand build tags in filesystem walk order instead of documented priority
  3. Hash package contents without including the resolved leaf identity
  4. Fix one tag set and leave the alternate tag set provenance wrong
-->
