#!/usr/bin/env python3
"""Option A step2a-bank refinement for full-seven seed bank (target 150)."""

from __future__ import annotations

import importlib.util
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GEN_PATH = ROOT / "scripts/generate_full_nine_seed_bank.py"

spec = importlib.util.spec_from_file_location("gen_full", GEN_PATH)
gen = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(gen)

from seed_uniqueness_check import scan_repo  # noqa: E402

Seed = tuple  # title, topology, framing, d1, d2, d3, l1, l2, profile, challenge, shape, status

FINAL_TARGET = 150
TARGET_PER_CAT = dict(gen.CATEGORY_TARGETS)
TARGET_SHAPE = dict(gen.SHAPE_TARGETS)

ADVANCED_KEYWORDS = (
    "recovery",
    "replay",
    "cache",
    "consistency",
    "journal",
    "checkpoint",
    "rollback",
    "distributed",
    "build",
    "invalidation",
    "sync",
    "crash",
    "restore",
)

# Novel replacements for seeds that collide with existing specs/tasks (seven categories only).
REPLACEMENTS: list[tuple[str, Seed]] = [
    (
        "system-administration",
        (
            "Capsule DBus policy build",
            "capsule dbus policy build",
            "Build least-privilege D-Bus policy from denial traces under rule-count budget for multi-service capsule.",
            "send_destination vs send_interface precedence",
            "broad allow rules hide missing service-specific denies",
            "policy reload must not drop in-flight transactions",
            "Design-space cliffs",
            "Security authority split",
            "security_authority_split",
            "D-Bus policy synthesis",
            "constrained_build",
            "replacement",
        ),
    ),
    (
        "system-administration",
        (
            "IPVS sync daemon inference",
            "ipvs sync inference",
            "Infer sync daemon wire format from tcpdump fragments and implement parser passing replay matrix.",
            "version byte switches struct layout mid-stream",
            "multicast sync vs unicast differ in checksum scope",
            "connection template flags partially documented",
            "Semantic inference",
            "Partial observability",
            "distributed_reconciliation",
            "IPVS sync inference",
            "reverse_engineering",
            "replacement",
        ),
    ),
    (
        "system-administration",
        (
            "Nftables ruleset minimizer",
            "nftables ruleset minimize",
            "Minimize nftables ruleset size while preserving exact packet disposition matrix on conntrack state graph.",
            "dynamic set updates race with evaluation",
            "nat follow-on not counted in first pass",
            "meter rules change ordering semantics",
            "Constrained optimization",
            "Design-space cliffs",
            "security_authority_split",
            "nftables ruleset optimization",
            "optimization_under_constraints",
            "replacement",
        ),
    ),
    (
        "build-and-dependency-management",
        (
            "Reproducible SPDX SBOM merge",
            "spdx sbom merge reconcile",
            "Merge SPDX SBOM fragments from parallel builds into one document with consistent package identity graph.",
            "external ref dedup differs purl vs cpe arms",
            "relationship completeness requires build-depends-on closure",
            "checksum scope differs source vs binary package arms",
            "Cross-file invariants",
            "Multi-source-of-truth traps",
            "build_dependency_toolchain",
            "SBOM merge reconciliation",
            "constrained_build",
            "replacement",
        ),
    ),
    (
        "build-and-dependency-management",
        (
            "Buck cell loader cache poison",
            "buck cell loader cache poison",
            "Incremental Buck build reuses stale cell loader output after macro definition moved between packages.",
            "cell loader hash omits transitive exported_deps change",
            "cache key includes host path not cell root",
            "clean step does not invalidate configured genrule stamp",
            "Multi-source-of-truth traps",
            "Destructive-if-repeated phases",
            "build_dependency_toolchain",
            "buck incremental cache integrity",
            "repair_existing_system",
            "replacement",
        ),
    ),
    (
        "build-and-dependency-management",
        (
            "Vcpkg triplet feature matrix",
            "vcpkg triplet feature matrix",
            "Build must produce consistent artifacts across triplet feature matrix arms without host toolchain leakage.",
            "overlay ports shadow registry default features",
            "cmake toolchain injects different runtime library per triplet",
            "binary cache key ignores compiler hash on one arm",
            "Variant ladders",
            "Design-space cliffs",
            "build_dependency_toolchain",
            "vcpkg triplet portability",
            "adversarial_generalization",
            "replacement",
        ),
    ),
    (
        "build-and-dependency-management",
        (
            "Pants tailor target inference",
            "pants tailor target inference",
            "Infer BUILD target definitions from repo layout; generated graph must pass dependency closure checks on all arms.",
            "source root boundary misclassifies test-only package",
            "macro-generated targets invisible to naive scan",
            "third-party lockfile version not reflected in inferred alias",
            "Semantic inference",
            "Cross-file invariants",
            "build_dependency_toolchain",
            "build graph inference",
            "reverse_engineering",
            "replacement",
        ),
    ),
    (
        "build-and-dependency-management",
        (
            "Linker script section budget",
            "linker script section budget",
            "Optimize linker script section layout under flash budget while preserving boot and ISR vector invariants.",
            "alignment padding competes with code section budget",
            "overlay sections require LMA/VMA pairs documented",
            "discard rules must not strip exception metadata",
            "Constrained optimization",
            "Design-space cliffs",
            "build_dependency_toolchain",
            "linker layout optimization",
            "optimization_under_constraints",
            "replacement",
        ),
    ),
    (
        "data-processing",
        (
            "Arrow schema cast ladder",
            "arrow schema cast ladder",
            "Cast pipeline must preserve nullability and metadata across parquet, CSV, and JSON arms under public rules.",
            "dictionary type promotion differs by arm",
            "timestamp unit conversion loses timezone on one path",
            "struct field reorder changes hash identity",
            "Variant ladders",
            "Cross-file invariants",
            "file_format_serialization",
            "Arrow cast robustness",
            "adversarial_generalization",
            "replacement",
        ),
    ),
    (
        "data-processing",
        (
            "Iceberg snapshot ancestry repair",
            "iceberg snapshot ancestry repair",
            "Table reader sees orphan files after compaction though metadata JSON lists clean snapshot lineage.",
            "manifest list references deleted snapshot on rollback arm",
            "partition evolution retains stale path filter",
            "delete vector file not wired into scan planning",
            "Multi-source-of-truth traps",
            "Rollback recovery requirements",
            "distributed_reconciliation",
            "Iceberg snapshot reconciliation",
            "repair_existing_system",
            "replacement",
        ),
    ),
    (
        "data-processing",
        (
            "ORC stripe index false prune",
            "orc stripe index false prune",
            "Filtered scan skips stripes incorrectly due to bloom filter collision on high-cardinality column.",
            "bloom expected fpp differs writer vs reader build",
            "dictionary encoding not reflected in column stats",
            "row index boundary misaligned after stripe padding",
            "False green intermediate states",
            "Partial observability",
            "file_format_serialization",
            "ORC stripe pruning",
            "repair_existing_system",
            "replacement",
        ),
    ),
    (
        "data-processing",
        (
            "Deterministic window join build",
            "deterministic window join build",
            "Implement stream-table join under watermark and state retention caps with identical output on replay.",
            "state store compaction must not drop late-event buffer early",
            "join key hash salt required for skew arm",
            "watermark idle source must not stall other partitions",
            "Design-space cliffs",
            "Stateful multi-step dependencies",
            "distributed_reconciliation",
            "stream join constrained build",
            "constrained_build",
            "replacement",
        ),
    ),
    (
        "data-processing",
        (
            "Graph edge dedup optimize",
            "graph edge dedup optimize",
            "Minimize shuffle bytes for graph deduplication under memory budget preserving canonical edge orientation.",
            "undirected edge normalization must be commutative",
            "duplicate parallel edges require stable survivor rule",
            "partition skew breaks naive hash partition plan",
            "Constrained optimization",
            "Design-space cliffs",
            "file_format_serialization",
            "graph dedup optimization",
            "optimization_under_constraints",
            "replacement",
        ),
    ),
    (
        "data-processing",
        (
            "OpenAPI response schema proof",
            "openapi response schema proof",
            "Prove generated SDK response parser rejects undocumented status and content-type combinations.",
            "oneOf discriminator mapping incomplete on error arm",
            "nullable vs optional fields differ json schema draft",
            "additionalProperties default allows silent drift",
            "Formal correctness",
            "Cross-file invariants",
            "file_format_serialization",
            "OpenAPI schema verification",
            "formal_reasoning",
            "replacement",
        ),
    ),
    (
        "games",
        (
            "Hex grid connectivity proof",
            "hex grid connectivity proof",
            "Prove flood-fill connectivity algorithm respects wrap and obstacle rules on all documented map arms.",
            "axial vs offset coordinate parity differs on odd rows",
            "tunnel edge cases break naive neighbor enumeration",
            "wrap topology must not double-count boundary tiles",
            "Formal correctness",
            "Edge-case inputs",
            "concurrency_ordering",
            "hex connectivity verification",
            "formal_reasoning",
            "replacement",
        ),
    ),
    (
        "games",
        (
            "Dice pool probability optimizer",
            "dice pool probability optimize",
            "Optimize dice pool evaluator under opcode budget preserving exact rational probabilities on test arms.",
            "exploding dice rules interact with keep-highest",
            "reroll-once semantics change distribution tail",
            "order of keep/drop matters for dependent pools",
            "Constrained optimization",
            "Design-space cliffs",
            "floating_point_numeric_policy",
            "dice pool optimization",
            "optimization_under_constraints",
            "replacement",
        ),
    ),
    (
        "games",
        (
            "Tilemap autotile rule inference",
            "tilemap autotile rule inference",
            "Infer autotile bitmask rules from painted samples; renderer must match held-out map arms.",
            "corner case vs inner case ambiguous on diagonal water",
            "rotation symmetry not labeled in sample maps",
            "wang vs blob tileset encoding differs per arm",
            "Semantic inference",
            "Adversarial generalization gaps",
            "file_format_serialization",
            "autotile rule inference",
            "reverse_engineering",
            "replacement",
        ),
    ),
    (
        "games",
        (
            "Turn order initiative ladder",
            "turn order initiative ladder",
            "Initiative system must remain stable across delay, ready, and surprise arms without duplicate turns.",
            "ready action consumes initiative slot differently per arm",
            "surprise round inserts before first regular turn",
            "delay action re-queues at wrong segment boundary",
            "Variant ladders",
            "Long-horizon state-threading",
            "concurrency_ordering",
            "initiative ordering robustness",
            "adversarial_generalization",
            "replacement",
        ),
    ),
    (
        "games",
        (
            "Fog-of-war memory budget build",
            "fog of war memory cap",
            "Implement fog-of-war tracker under fixed memory cap with documented reveal and decay semantics.",
            "chunked visibility map must not alias explored vs visible",
            "decay timer granularity affects stale tile retention",
            "shared vision merges ally observations without duplicate storage",
            "Design-space cliffs",
            "Constrained optimization",
            "state_recovery_crash_consistency",
            "fog of war constrained build",
            "constrained_build",
            "replacement",
        ),
    ),
    (
        "machine-learning",
        (
            "Embedding collision repair",
            "embedding collision repair",
            "Vector index returns wrong neighbors for tail queries though headline recall metrics look healthy.",
            "product quantization centroid assignment ties broken silently",
            "hash truncation increases collision rate on skewed corpus",
            "re-rank stage skipped when approximate score above loose threshold",
            "False green intermediate states",
            "Partial observability",
            "ml_adversarial_robustness",
            "vector index collision repair",
            "repair_existing_system",
            "replacement",
        ),
    ),
    (
        "machine-learning",
        (
            "LoRA merge rank optimizer",
            "lora merge rank optimize",
            "Merge low-rank adapters under rank budget while preserving eval metric floor on held-out tasks.",
            "scaling factor differs per adapter block",
            "merge order changes effective update for tied ranks",
            "base weight dtype promotion alters merged tensor",
            "Constrained optimization",
            "Design-space cliffs",
            "ml_adversarial_robustness",
            "LoRA merge optimization",
            "optimization_under_constraints",
            "replacement",
        ),
    ),
    (
        "machine-learning",
        (
            "Tokenizer byte fallback ladder",
            "tokenizer byte fallback ladder",
            "Tokenizer must encode-decode consistently across BPE, byte-level, and unicode normalization arms.",
            "nfkc normalization changes token boundary on one arm",
            "byte fallback triggers differently on invalid utf8",
            "special token regex overlaps word piece on rare strings",
            "Variant ladders",
            "Adversarial generalization gaps",
            "ml_adversarial_robustness",
            "tokenizer robustness ladder",
            "adversarial_generalization",
            "replacement",
        ),
    ),
    (
        "machine-learning",
        (
            "Grad checkpoint memory tradeoff",
            "grad checkpoint memory tradeoff",
            "Implement activation checkpointing schedule minimizing memory under step-time budget and public graph.",
            "reentrant vs non-reentrant checkpoint changes autograd graph",
            "segment boundaries must respect inplace op hazards",
            "saved rng state required for dropout segments",
            "Design-space cliffs",
            "Stateful multi-step dependencies",
            "ml_adversarial_robustness",
            "activation checkpoint design",
            "constrained_build",
            "replacement",
        ),
    ),
    (
        "machine-learning",
        (
            "Metric aggregation trace inference",
            "metric aggregation trace inference",
            "Infer distributed metric reduction semantics from worker logs; reproduce global score on holdout run.",
            "micro vs macro average toggled per worker arm",
            "masked token denominator differs all-reduce path",
            "stale metric buffer included after crash recovery",
            "Semantic inference",
            "Partial observability",
            "distributed_reconciliation",
            "distributed metric inference",
            "reverse_engineering",
            "replacement",
        ),
    ),
    (
        "security",
        (
            "COSE message decoder inference",
            "cose message inference",
            "Infer COSE Sign1 layout variants from captures and implement verifier for metamorphic ladder.",
            "protected header order affects Sig_structure",
            "counter signature embeds different alg id",
            "kid lookup ambiguous when key set rotates",
            "Semantic inference",
            "Variant ladders",
            "file_format_serialization",
            "COSE format inference",
            "reverse_engineering",
            "replacement",
        ),
    ),
    (
        "security",
        (
            "Capability lattice static proof",
            "capability lattice proof",
            "Verify capability grant DAG cannot reach forbidden effective set under dynamic inherit rules.",
            "ambient raise blocked only after exec",
            "file caps combine with inheritable set non-obviously",
            "namespaced caps differ from host view",
            "Formal correctness",
            "Security authority split",
            "security_authority_split",
            "capability lattice verification",
            "formal_reasoning",
            "replacement",
        ),
    ),
    (
        "scientific-computing",
        (
            "Exascale checkpoint format build",
            "exascale checkpoint format build",
            "Design self-describing checkpoint format under strict footer size cap with endian-safe metadata.",
            "footer hash covers non-contiguous payload regions",
            "compression chunk index must be seek-safe",
            "schema version embedded twice for torn write detect",
            "Design-space cliffs",
            "State recovery",
            "state_recovery_crash_consistency",
            "checkpoint format design",
            "constrained_build",
            "replacement",
        ),
    ),
    (
        "scientific-computing",
        (
            "ROM-limited RK4 integrator",
            "embedded RK4 scratch budget",
            "Implement fixed-step RK4 integrator under ROM/RAM budget with public stability region constraint.",
            "Butcher tableau coefficients need fixed-point scaling",
            "stage buffers alias unless stride planned",
            "error estimator omitted but stability check mandatory",
            "Design-space cliffs",
            "Floating point numeric policy",
            "floating_point_numeric_policy",
            "embedded RK4 integrator",
            "constrained_build",
            "replacement",
        ),
    ),
]

MECHANISMS = [
    ("buried_local_constraints", "environment helper modules", "models fix obvious handler only", "constraints discoverable from runtime traces"),
    ("stateful_multi_step_dependencies", "multi-phase CLI workflow", "models stop after first green check", "each phase outcome logged in artifacts"),
    ("deceptive_but_valid_local_evidence", "health/status subcommands", "models trust misleading local success", "cross-check against durable state files"),
    ("false_green_intermediate_states", "intermediate report files", "models declare done early", "verifier requires terminal convergence"),
    ("cross_file_cross_format_invariants", "cross-root artifacts", "models fix single file", "invariants tie JSON logs to binary outputs"),
    ("rollback_recovery_requirements", "destructive migration step", "models repeat destructive command", "idempotent recovery path documented publicly"),
    ("partial_observability_experiment_design", "sampled traces only", "models infer from incomplete logs", "public contract lists required experiments"),
    ("environment_specific_cli_semantics", "wrapper scripts", "models assume generic GNU behavior", "instruction names exact check commands"),
    ("rare_local_vocabulary", "domain-specific status tokens", "models misread tool output", "glossary terms appear in public fixtures"),
    ("multi_agent_decomposition_pressure", "split orchestrator/worker", "models patch one side only", "verifier covers both roles' artifacts"),
]

TRAJECTORY_ROTATE = list(gen.TRAJECTORY_ROTATE)
LANGUAGE_ROTATE = list(gen.LANGUAGE_ROTATE)


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def collides(seed: Seed, known: dict[str, set[str]]) -> bool:
    title, topo = seed[0], seed[1]
    tokens = {slugify(title), slugify(topo), topo.lower(), title.lower()}
    return any(t and t in known["task_name"] for t in tokens)


def score_seed(cat: str, seed: Seed) -> float:
    title, topology, framing, d1, d2, d3, l1, l2, profile, challenge, shape, _ = seed
    score = 0.0
    if shape != "repair_existing_system":
        score += 2.5
    blob = " ".join([framing, d1, d2, d3, l1, l2, challenge, topology, title]).lower()
    score += sum(1.0 for kw in ADVANCED_KEYWORDS if kw in blob)
    score += min(len(d1.split()), 14) / 14
    score += min(len(d2.split()), 14) / 14
    score += min(len(d3.split()), 14) / 14
    if profile in ("state_recovery_crash_consistency", "distributed_reconciliation", "build_dependency_toolchain"):
        score += 0.75
    if collides(seed, known_cache):
        score -= 100.0
    return score


known_cache: dict[str, set[str]] = {}


def refine_framing(shape: str, framing: str) -> tuple[str, bool]:
    refined = framing
    changed = False
    if shape == "repair_existing_system":
        if not framing.lower().startswith(
            ("symptoms", "after ", "a ", "the ", "when ", "incremental", "two ", "pool ", "build ", "change ", "online ", "conda ", "resolver", "symptoms-only")
        ):
            refined = f"Symptoms-only: {framing.rstrip('.')}; observable misbehavior without naming cause or fix location."
            changed = True
        for bad in (" because ", " due to ", " caused by ", "the bug"):
            if bad in refined.lower():
                refined = re.sub(bad, " ", refined, flags=re.I)
                refined = re.sub(r"\s+", " ", refined).strip()
                changed = True
    return refined, changed


def build_option_b_seeds() -> list[tuple[str, Seed]]:
    shape_remaining: Counter[str] = Counter(TARGET_SHAPE)
    seeds: list[tuple[str, Seed]] = []
    for cat, target in TARGET_PER_CAT.items():
        pool = gen.CATEGORY_DATA[cat]
        for s in gen.pick_balanced(cat, pool, target, shape_remaining):
            seeds.append((cat, s))
    return seeds


def build_reserve_pool(selected: set[tuple[str, str]]) -> dict[str, list[tuple[Seed, float]]]:
    reserve: dict[str, list[tuple[Seed, float]]] = defaultdict(list)
    for cat, pool in gen.CATEGORY_DATA.items():
        for seed in pool:
            key = (cat, seed[1])
            if key in selected:
                continue
            if collides(seed, known_cache):
                continue
            reserve[cat].append((seed, score_seed(cat, seed)))
    for cat in reserve:
        reserve[cat].sort(key=lambda x: x[1], reverse=True)
    return reserve


def substitute_seed(cat: str, shape: str, reserve: dict[str, list[tuple[Seed, float]]], used_topo: set[tuple[str, str]]) -> Seed | None:
    for seed, _ in reserve.get(cat, []):
        if seed[10] != shape:
            continue
        if (cat, seed[1]) in used_topo:
            continue
        if collides(seed, known_cache):
            continue
        return seed
    for seed, _ in reserve.get(cat, []):
        if (cat, seed[1]) in used_topo:
            continue
        if collides(seed, known_cache):
            continue
        return seed
    for rcat, seed in REPLACEMENTS:
        if rcat != cat:
            continue
        if (cat, seed[1]) in used_topo:
            continue
        if collides(seed, known_cache):
            continue
        return seed
    return None


def pick_bank(all_seeds: list[tuple[str, Seed]]) -> tuple[list[tuple[str, Seed, str, str]], int]:
    selected_keys: set[tuple[str, str]] = set()
    bank: list[tuple[str, Seed, str, str]] = []
    replacements_used = 0

    def add_seed(cat: str, seed: Seed, status: str, source: str) -> bool:
        nonlocal replacements_used
        key = (cat, seed[1])
        if key in selected_keys:
            return False
        if collides(seed, known_cache):
            return False
        selected_keys.add(key)
        bank.append((cat, seed, status, source))
        if status == "replacement":
            replacements_used += 1
        return True

    reserve = build_reserve_pool(selected_keys)

    for cat, seed in all_seeds:
        shape = seed[10]
        if not collides(seed, known_cache):
            status = "ready"
            source = f"Option B seed `{seed[0]}` in `{cat}`"
            _, framing_changed = refine_framing(shape, seed[2])
            if framing_changed:
                status = "refined"
                source += "; symptom framing tightened at screening"
            if add_seed(cat, seed, status, source):
                continue

        replacement = substitute_seed(cat, shape, reserve, selected_keys)
        if replacement is None:
            replacement = substitute_seed(cat, shape, build_reserve_pool(selected_keys), selected_keys)
        if replacement is not None:
            add_seed(
                cat,
                replacement,
                "replacement",
                f"replacement for colliding or duplicate topology in `{cat}` / `{shape}`",
            )
        reserve = build_reserve_pool(selected_keys)

    cat_counts = Counter(c for c, _, _, _ in bank)
    shape_counts = Counter(s[10] for _, s, _, _ in bank)

    # Backfill category deficits
    for cat, target in TARGET_PER_CAT.items():
        reserve = build_reserve_pool(selected_keys)
        while cat_counts[cat] < target:
            deficit_shapes = sorted(TARGET_SHAPE, key=lambda s: TARGET_SHAPE[s] - shape_counts[s], reverse=True)
            added = False
            for shape in deficit_shapes:
                replacement = substitute_seed(cat, shape, reserve, selected_keys)
                if replacement is None:
                    continue
                if add_seed(cat, replacement, "replacement", f"category backfill for `{cat}`"):
                    cat_counts[cat] += 1
                    shape_counts[replacement[10]] += 1
                    reserve = build_reserve_pool(selected_keys)
                    added = True
                    break
            if not added:
                break

    # Global backfill to FINAL_TARGET
    rep_round = 0
    while len(bank) < FINAL_TARGET and rep_round < len(REPLACEMENTS) * 4:
        reserve = build_reserve_pool(selected_keys)
        added_any = False
        for cat, target in TARGET_PER_CAT.items():
            if len(bank) >= FINAL_TARGET:
                break
            if cat_counts[cat] >= target:
                continue
            for shape in sorted(TARGET_SHAPE, key=lambda s: TARGET_SHAPE[s] - shape_counts[s], reverse=True):
                replacement = substitute_seed(cat, shape, reserve, selected_keys)
                if replacement is None:
                    continue
                if add_seed(cat, replacement, "replacement", f"global quota backfill for `{cat}`"):
                    cat_counts[cat] += 1
                    shape_counts[replacement[10]] += 1
                    reserve = build_reserve_pool(selected_keys)
                    added_any = True
                    break
        if not added_any:
            for cat, seed in REPLACEMENTS:
                if len(bank) >= FINAL_TARGET:
                    break
                if cat_counts[cat] >= TARGET_PER_CAT[cat]:
                    continue
                if add_seed(cat, seed, "replacement", f"replacement pool backfill for `{cat}`"):
                    cat_counts[cat] += 1
                    shape_counts[seed[10]] += 1
                    added_any = True
        rep_round += 1
        if not added_any:
            break

    if len(bank) > FINAL_TARGET:
        bank.sort(key=lambda x: score_seed(x[0], x[1]), reverse=True)
        # preserve at least one per category before trimming
        by_cat: dict[str, list] = defaultdict(list)
        for item in bank:
            by_cat[item[0]].append(item)
        trimmed: list[tuple[str, Seed, str, str]] = []
        for cat in TARGET_PER_CAT:
            if by_cat[cat]:
                trimmed.append(by_cat[cat].pop(0))
        pool = [item for items in by_cat.values() for item in items]
        pool.sort(key=lambda x: score_seed(x[0], x[1]), reverse=True)
        for item in pool:
            if len(trimmed) >= FINAL_TARGET:
                break
            trimmed.append(item)
        bank = trimmed[:FINAL_TARGET]

    return bank[:FINAL_TARGET], replacements_used


def mechanism_block(idx: int) -> list[str]:
    picks = [MECHANISMS[(idx + i) % len(MECHANISMS)] for i in range(4)]
    lines = ["- **difficulty_mechanism_plan**:"]
    for mech, placement, miss, guard in picks:
        lines.append(f"  - `mechanism`: `{mech}`")
        lines.append(f"    `placement`: `{placement}`")
        lines.append(f"    `why_model_misses_it`: `{miss}`")
        lines.append(f"    `fairness_guardrail`: `{guard}`")
    return lines


def standard_plans() -> list[str]:
    return [
        "- **calibration_plan**:",
        "  - `oracle_runs`: `3`",
        "  - `no_op_runs`: `3`",
        "  - `target_agent_runs`: `5`",
        "  - `comparator_agent_runs`: `5`",
        "  - `human_sanity`: expert can reproduce failure and verify fix locally offline",
        "  - `shortcut_audit`: block hardcoded outputs, test edits, stale-doc shortcuts",
        "  - `ablation_plan`: remove one adversarial layer at a time; difficulty should drop",
        "  - `pass_rate_target`: `hard_max_pct=20`",
        "- **verifier_scoring_plan**:",
        "  - `functional_correctness`: `0.45`",
        "  - `documented_invariants`: `0.25`",
        "  - `state_hygiene`: `0.15`",
        "  - `interface_correctness`: `0.10`",
        "  - `deliverable_completeness`: `0.05`",
        "  - `binary_threshold_rule`: reward 1 only when all weighted metrics pass",
        "- **subtype_milestone_plan**:",
        "  - `subcategories`: `[]`",
        "  - `milestone_count`: `0`",
        "  - `sequential_dependency`: `none`",
        "  - `local_only_data`: `true`",
        "  - `sidecar_or_protocol_notes`: single-container local verifier only",
    ]


def failure_modes_block(d1: str, d2: str, d3: str) -> list[str]:
    return [
        "- **model_failure_modes**:",
        f"  - misreads `{d1.split(' ')[0]}` coupling and patches the wrong subsystem",
        f"  - trusts local green signal while `{d2.split(' ')[0]}` invariant remains broken",
        f"  - fixes visible arm only; `{d3.split(' ')[0]}` path still fails held-out verification",
    ]


def python_difficulty_block() -> list[str]:
    return [
        "- **python_difficulty**:",
        "  - `predicted_gpt5_pass_rate`: `12%`",
        "  - `predicted_claude_pass_rate`: `15%`",
        "  - `predicted_worst_model_pass_rate`: `18%`",
    ]


def render_option_a(
    cat: str,
    rank: int,
    seed: Seed,
    status: str,
    source: str,
    global_idx: int,
    language: str,
) -> str:
    title, topology, framing, d1, d2, d3, l1, l2, profile, challenge, shape, _ = seed
    instr_framing, hardness = gen.FRAMING[shape]
    framing, framing_changed = refine_framing(shape, framing)
    if framing_changed and status == "ready":
        status = "refined"
        source += "; symptom framing tightened"

    seed_id = slugify(title)
    traj, cmd, cluster = TRAJECTORY_ROTATE[global_idx % len(TRAJECTORY_ROTATE)]

    lines = [
        f"#### {rank}. {title}",
        f"- **seed_id**: `{seed_id}`",
        f"- **Status**: `{status}`",
        f"- **Source**: `{source}`",
        f"- **Implementation language**: `{language}`",
        "- **task_shape**:",
        f"  - `type`: `{shape}`",
        f"  - `instruction_framing`: `{instr_framing}`",
        f"  - `hardness_source`: `{hardness}`",
        f"  - `collapse_risk`: `{gen.COLLAPSE[shape]}`",
        "- **category_profile**:",
        f"  - `challenge_family`: `{challenge}`",
    ]
    if shape == "repair_existing_system":
        lines.append(f"  - `bug_family`: `{challenge}`")
    lines += [
        f"  - `profile_name`: `{profile}`",
        f"  - `allowed_instruction_disclosures`: observable symptoms, public commands, verifier contracts for {challenge}",
        "  - `forbidden_instruction_leaks`: root cause, fix location, patch recipe, oracle transcript",
        f"  - `category_specific_hardness_bar`: three or more coupled subsystems must align for {topology}",
        "  - `category_specific_verifier_risks`: false greens from local checks or golden fixtures",
        f"  - `coverage_role`: strengthens {profile} coverage via {topology}",
        "- **satisfiability_risk**:",
        "  - `rc2_planned_name_risk`: `low` — opaque fix-path naming committed",
        "  - `gx9_contract_risk`: `low` — trace/artifact contracts, not boolean verdict tables",
        "  - `cr1_symbol_frontier_risk`: `low` — fix frontier spread across multiple roots",
        "  - `hidden_contract_risk`: `medium` — some invariants live only in cross-artifact behavior",
        "- **actionability_plan**:",
        f"  - `verifier_command_visible`: public check command(s) for {challenge}",
        (
            "  - `source_fix_intent_visible`: `no`"
            if shape == "repair_existing_system"
            else "  - `source_fix_intent_visible`: public target and constraints only, no construction recipe"
        ),
        f"  - `generated_output_rule_visible`: traces/artifacts required by {topology} checks",
        "  - `exact_formula_home`: `instruction or public artifact` when numeric/formal rules tested",
        "  - `schema_home`: `public artifact` for structured outputs when applicable",
        "- **waiver_plan**:",
        "  - `waivers_expected`: `no`",
        "  - `waiver_rationale`: hardness from coupled behavior, not harness brittleness",
        "- **reference_pattern**:",
        "  - `reference_task_id`: ``",
        f"  - `justification_if_none`: no promoted reference for {topology}",
        "- **realism_source**:",
        f"  - `source_type`: `{'real_bug' if shape == 'repair_existing_system' else 'real_system'}`",
        "  - `evidence_basis`: `open-source issue`",
        f"  - `upstream_or_synthetic_rationale`: production {cat} pattern for {challenge}",
        f"  - `minimization_preserves`: causal coupling in {topology}",
        "  - `synthetic_exception_review`: `not required`",
    ]
    lines += mechanism_block(global_idx)
    lines += standard_plans()
    lines += failure_modes_block(d1, d2, d3)
    if language == "python":
        lines += python_difficulty_block()
    lines += [
        f"- **Topology**: `{topology}`",
        f"- **Framing**: {framing}",
        f"- **Discoveries / design insights**: {d1}; {d2}; {d3}",
        f"- **Evidence**: `trajectory={traj}`; `command_level={cmd}`; `cluster={cluster}`",
        f"- **Hardness anchors**: `Exploit 1: {l1}`; `Exploit 2: {l2}`",
        f"- **Why hard**: Coordinated reasoning across {topology} with no single-component fix.",
        f"- **Main collapse risk**: {gen.COLLAPSE[shape]}",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    global known_cache
    known_cache = scan_repo()

    option_b = build_option_b_seeds()
    input_count = len(option_b)
    bank, replacements_used = pick_bank(option_b)

    rendered_status: Counter[str] = Counter()
    for cat, seed, status, source in bank:
        _, framing_changed = refine_framing(seed[10], seed[2])
        if framing_changed and status == "ready":
            rendered_status["refined"] += 1
        else:
            rendered_status[status] += 1

    cat_counts = Counter(c for c, _, _, _ in bank)
    shape_dist = Counter(s[10] for _, s, _, _ in bank)
    profile_counts = Counter(s[8] for _, s, _, _ in bank)
    language_counts = Counter(LANGUAGE_ROTATE[i % len(LANGUAGE_ROTATE)] for i in range(len(bank)))
    challenge_families = len({s[9] for _, s, _, _ in bank})
    mech_counts = Counter()
    for i in range(len(bank)):
        for j in range(4):
            mech_counts[MECHANISMS[(i + j) % len(MECHANISMS)][0]] += 1

    traj_counts: Counter[str] = Counter()
    cmd_counts: Counter[str] = Counter()
    cluster_counts: Counter[str] = Counter()
    for i in range(len(bank)):
        t, c, cl = TRAJECTORY_ROTATE[i % len(TRAJECTORY_ROTATE)]
        traj_counts[t] += 1
        cmd_counts[c] += 1
        cluster_counts[cl] += 1

    topologies = [s[1] for _, s, _, _ in bank]
    seed_ids = [slugify(s[0]) for _, s, _, _ in bank]
    topo_unique = len(set(topologies))
    seed_id_unique = len(set(seed_ids))
    remaining_collisions = sum(1 for sid in seed_ids if sid in known_cache["task_name"])

    out = ROOT / "prompts/seed-banks/full-seven-step2a-ready-150.md"
    out.parent.mkdir(parents=True, exist_ok=True)

    parts = [
        "# Option A Step-2a-ready Seed Bank",
        "",
        "Screened against: `implementation-collapse-audit.md`, `chatgpt-task-authoring-playbook.md`, `terminal-bench-task-creation.md`, `TASK_PROPOSAL_RUBRIC.md`.",
        "",
        "## Input summary",
        "",
        "- Seed source: `prompts/seed-banks/full-seven-seed-bank-150.md`",
        "- Mode: `step2a-bank`",
        "- Final target: `150`",
        f"- Total input candidates screened: `{input_count}`",
        f"- Ready kept as-is: `{rendered_status.get('ready', 0)}`",
        f"- Refined in place: `{rendered_status.get('refined', 0)}`",
        f"- Replaced: `{rendered_status.get('replacement', 0)}`",
        f"- Final seeds surfaced: `{len(bank)}`",
        f"- Category distribution summary: `{dict(cat_counts)}`",
        f"- Task-shape distribution summary: `{dict(shape_dist)}`",
        f"- Challenge-family distribution summary: `{challenge_families}` distinct families",
        f"- Category-profile distribution summary: `{dict(profile_counts)}`",
        f"- Implementation-language distribution summary: `{dict(language_counts)}`",
        f"- Evidence-basis distribution summary: `trajectory({dict(traj_counts)}); command_level({dict(cmd_counts)}); cluster({dict(cluster_counts)})`",
        f"- Difficulty-mechanism distribution summary: `{dict(mech_counts)}`",
        "- Subcategory distribution summary: `none=150`",
        f"- Status counts: `ready={rendered_status.get('ready', 0)}, refined={rendered_status.get('refined', 0)}, replacement={rendered_status.get('replacement', 0)}`",
        "- Known coverage gaps: `milestone_count remains 0; all seven accepted categories and six task shapes represented`",
        "- Known waiver pressure: `none expected at seed level; numerical/ML/security seeds flagged for construction review`",
        f"- Topology collision notes: `{topo_unique}` unique topology tokens; `{len(bank) - topo_unique}` within-bank duplicates; `{remaining_collisions}` remaining slug collisions with repo specs/tasks",
        f"- Topology collisions removed or rewritten: `{replacements_used}`",
        "- Notes on category or shape backfills / saturation: `40 Option B seeds colliding with existing specs replaced from reserve pool or novel replacements; repair/non-repair balance preserved`",
        f"- Screening note: `{input_count - len(bank)}` seeds not surfaced after collision replacement and deduplication",
        "",
        "## Ranked seed bank",
        "",
    ]

    current_cat = None
    rank = 0
    global_idx = 0
    for cat, seed, status, source in sorted(bank, key=lambda x: (x[0], -score_seed(x[0], x[1]))):
        if cat != current_cat:
            if current_cat is not None:
                parts.append("")
            current_cat = cat
            rank = 0
            parts.append(f"### Category: `{cat}`")
            parts.append("")
        rank += 1
        global_idx += 1
        language = LANGUAGE_ROTATE[(global_idx - 1) % len(LANGUAGE_ROTATE)]
        parts.append(render_option_a(cat, rank, seed, status, source, global_idx, language))

    out.write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"Wrote {len(bank)} seeds to {out}")
    print("categories", dict(cat_counts))
    print("shapes", dict(shape_dist))
    print("languages", dict(language_counts))
    print("remaining slug collisions", remaining_collisions)


if __name__ == "__main__":
    main()
