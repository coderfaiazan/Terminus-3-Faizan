"""Shared Terminal-Bench category policy for validators and seed tooling.

Policy snapshot (Jul 2026+):
- ACCEPTED for net-new submissions (all 9): machine-learning, games,
  system-administration, build-and-dependency-management, security,
  scientific-computing, data-processing, debugging, software-engineering
- No category is blocked for net-new submissions
- BLOCKED for net-new submissions: milestone tasks (number_of_milestones > 0)
- Exempt: tasks already in revision queue / awaiting review continue normally

Category integrity (critical):
  Changing the category *label* is not enough. The primary engineering activity
  must genuinely belong to the claimed category. Cosmetic remaps between
  domains are REJECTED — pick the category that matches the substrate.
"""

from __future__ import annotations

# Full platform category set (display order). Slugs are task.toml values.
ALL_CATEGORIES_ORDERED: tuple[str, ...] = (
    "machine-learning",
    "games",
    "system-administration",
    "build-and-dependency-management",
    "security",
    "scientific-computing",
    "data-processing",
    "debugging",
    "software-engineering",
)

CATEGORY_DISPLAY_NAMES: dict[str, str] = {
    "machine-learning": "Machine Learning",
    "games": "Games",
    "system-administration": "System Administration",
    "build-and-dependency-management": "Build and Dependency Management",
    "security": "Security",
    "scientific-computing": "Scientific Computing",
    "data-processing": "Data Processing",
    "debugging": "Debugging",
    "software-engineering": "Software Engineering",
}

# ACCEPTED categories for NEW task submissions (all 9)
ALLOWED_CATEGORIES: frozenset[str] = frozenset(ALL_CATEGORIES_ORDERED)

# No categories are blocked for net-new submissions
BLOCKED_CATEGORIES: frozenset[str] = frozenset()

# Legacy remap table kept empty — all categories are accepted.
CATEGORY_REMAP: dict[str, str] = {}

# What the PRIMARY activity of each category must be.
# Use these for authoring + proximity rejection ("label OK, substrate wrong").
CATEGORY_PRIMARY_ACTIVITY: dict[str, str] = {
    "machine-learning": (
        "Model inference, checkpoints, training, and evaluation; feature stores, "
        "embeddings, and datasets used for ML; ML pipelines and model-serving systems."
    ),
    "games": (
        "Game engines, gameplay logic, simulation state, save/load systems, scoring, "
        "replay, AI behaviour, rules, rendering, and contracts."
    ),
    "system-administration": (
        "Containers, services, filesystems, networking, deployment, recovery, "
        "operating system administration, and infrastructure configuration."
    ),
    "build-and-dependency-management": (
        "Build graphs, lockfiles, toolchains, compilers/linkers, dependency resolution, "
        "artifact provenance, and reproducible packaging/install flows."
    ),
    "security": (
        "Cryptography, authentication/authorization, vulnerability demonstration, "
        "sandboxing, trust boundaries, and security policy enforcement."
    ),
    "scientific-computing": (
        "Numerical solvers, scientific simulation, floating-point/numeric policy, "
        "matrix/sparse computation, and domain scientific analysis pipelines."
    ),
    "data-processing": (
        "Parse, filter, aggregate, transform, and validate datasets/files; ETL and "
        "data-pipeline correctness across formats and schemas."
    ),
    "debugging": (
        "Diagnose and repair defective behavior from symptoms; root-cause analysis, "
        "failure reproduction, and fixes in an existing broken system."
    ),
    "software-engineering": (
        "Feature/algorithm implementation, APIs and services, architecture, "
        "refactoring, and general software design under stated constraints."
    ),
}

# Trivial / too-easy tells (difficulty), not category bans.
BLOCKED_SUBSTRATE_ANTIPATTERNS: tuple[str, ...] = (
    "find which one function is broken in a toy CRUD service",
    "course-project crud with no real constraints",
    "greenfield hello-world API with a fully spelled recipe",
    "parse one CSV and print a total with no adversarial cases",
)

# Phrases that usually mean the idea is too easy / recipe-shaped (not category bans).
BLOCKED_CATEGORY_PROXIMITY_PHRASES: tuple[str, ...] = (
    "generic debugging task",
    "debug this script",
    "simple bug fix",
    "straightforward bug fix",
    "course-project crud",
    "fastapi crud",
    "just change the category",
    "relabel as system-administration",
    "relabel as scientific-computing",
    "relabel as machine-learning",
)

# Cross-family mismatch signals: when claiming category A, dominant signals of
# another family without A's anchors suggest a wrong label (use the matching category).
CATEGORY_MISMATCH_SIGNAL_GROUPS: dict[str, tuple[str, ...]] = {
    "debugging": (
        "find the bug",
        "fix the bug",
        "bugs in the codebase",
        "failing test suite",
        "diagnose the crash",
        "root cause the failure",
        "heisenbug",
        "memory leak",
    ),
    "software-engineering": (
        "implement a feature",
        "implement the algorithm",
        "add unit tests",
        "refactor the module",
        "caching algorithm",
        "optimize database queries",
        "greenfield service",
        "crud api",
    ),
    "data-processing": (
        "parse csv",
        "transform csv",
        "filter json",
        "aggregate logs",
        "etl pipeline",
        "normalize the dataset",
        "derive the report from files",
        "sort and join datasets",
    ),
}

# Backward-compatible alias used by older call sites.
BLOCKED_SUBSTRATE_SIGNAL_GROUPS = CATEGORY_MISMATCH_SIGNAL_GROUPS

# Minimum domain anchors expected when claiming each category.
CATEGORY_DOMAIN_ANCHORS: dict[str, tuple[str, ...]] = {
    "system-administration": (
        "systemd",
        "service",
        "permission",
        "user",
        "group",
        "mount",
        "cgroup",
        "namespace",
        "network",
        "iptables",
        "nftables",
        "udev",
        "device",
        "package",
        "apt",
        "yum",
        "nginx",
        "sshd",
        "firewall",
        "initramfs",
        "boot",
        "process",
        "signal",
        "cron",
        "journald",
        "container",
        "docker",
        "filesystem",
        "deploy",
        "recovery",
        "infrastructure",
        "orchestrat",
        "kubernetes",
        "podman",
    ),
    "build-and-dependency-management": (
        "lockfile",
        "dockerfile",
        "cmake",
        "bazel",
        "meson",
        "ninja",
        "maven",
        "gradle",
        "cargo",
        "go.mod",
        "npm",
        "pnpm",
        "yarn",
        "pip",
        "poetry",
        "uv.lock",
        "toolchain",
        "abi",
        "rebuild",
        "artifact",
        "sbom",
        "provenance",
        "cache",
        "compiler",
        "linker",
        "cross-compil",
    ),
    "games": (
        "puzzle",
        "roguelike",
        "vim",
        "adventure",
        "game",
        "gameplay",
        "level",
        "move budget",
        "score",
        "scoring",
        "engine",
        "board",
        "sprite",
        "dungeon",
        "simulator",
        "simulation state",
        "playthrough",
        "replay",
        "save/load",
        "save state",
        "game save",
        "render",
        "rendering",
        "ai behaviour",
        "ai behavior",
        "game rule",
    ),
    "machine-learning": (
        "train",
        "training",
        "inference",
        "model",
        "loss",
        "gradient",
        "dataset",
        "dataset split",
        "fine-tun",
        "checkpoint",
        "embedding",
        "feature store",
        "tokenizer",
        "accuracy",
        "auc",
        "batch",
        "epoch",
        "pytorch",
        "tensorflow",
        "sklearn",
        "torch",
        "model-serv",
        "model serv",
        "model serving",
        "ml pipeline",
        "evaluation",
    ),
    "security": (
        "crypto",
        "tls",
        "certificate",
        "auth",
        "permission",
        "acl",
        "exploit",
        "vuln",
        "injection",
        "sandbox",
        "privilege",
        "signature",
        "hmac",
        "aes",
        "rsa",
        "keystore",
        "token",
        "oidc",
        "rbac",
        "seccomp",
        "selinux",
        "apparmor",
    ),
    "scientific-computing": (
        "numeric",
        "solver",
        "integrat",
        "simulation",
        "floating",
        "matrix",
        "sparse",
        "differential",
        "monte carlo",
        "finite",
        "physics",
        "chemistry",
        "biology",
        "numpy",
        "scipy",
        "blas",
        "lapack",
        "stencil",
        "energy drift",
        "tolerance",
        "precision",
    ),
    "data-processing": (
        "etl",
        "csv",
        "json",
        "parquet",
        "schema",
        "transform",
        "aggregate",
        "pipeline",
        "dataframe",
        "filter",
        "join",
        "normalize",
        "ingest",
        "batch job",
        "avro",
        "protobuf",
    ),
    "debugging": (
        "bug",
        "debug",
        "root cause",
        "diagnose",
        "repro",
        "crash",
        "regression",
        "stack trace",
        "heisenbug",
        "memory leak",
        "failing test",
        "bisect",
        "fix",
        "symptom",
    ),
    "software-engineering": (
        "api",
        "service",
        "refactor",
        "architecture",
        "implement",
        "algorithm",
        "library",
        "module",
        "interface",
        "design pattern",
        "microservice",
        "concurrency",
        "cache",
        "protocol",
        "sdk",
    ),
}

# Net-new milestone tasks are blocked (Harbor multi-step / [[steps]]).
MILESTONES_BLOCKED_FOR_NEW_SUBMISSIONS: bool = True


def category_integrity_issues(
    category: str | None,
    *,
    text: str,
    tags: list[str] | None = None,
    strict_anchors: bool = True,
) -> list[str]:
    """Return human-readable integrity failures for category/substrate fit.

    A task fails integrity when:
    - category is unknown (not in the accepted set of 9)
    - mismatch signals of another family dominate without claimed-domain anchors
    - claimed category lacks domain anchors (strict_anchors=True)
    """
    issues: list[str] = []
    if not category:
        issues.append("missing category")
        return issues
    if category in BLOCKED_CATEGORIES:
        issues.append(
            f"category {category!r} is blocked for net-new submissions. "
            f"{CATEGORY_REMAP.get(category, '')}"
        )
        return issues
    if category not in ALLOWED_CATEGORIES:
        issues.append(f"category {category!r} is not in the accepted set {sorted(ALLOWED_CATEGORIES)}")
        return issues

    blob = f"{text} {' '.join(tags or [])}".lower()

    anchors = CATEGORY_DOMAIN_ANCHORS.get(category, ())
    has_anchor = any(a.lower() in blob for a in anchors)

    for other_family, signals in CATEGORY_MISMATCH_SIGNAL_GROUPS.items():
        if other_family == category:
            continue
        hits = [s for s in signals if s in blob]
        if len(hits) >= 2 and not has_anchor:
            issues.append(
                f"category is labeled {category!r} but the work looks like "
                f"{other_family!r} (signals: {hits[:4]}). "
                f"Either set category to {other_family!r} or ensure the primary "
                f"activity is: {CATEGORY_PRIMARY_ACTIVITY[category]} "
                "Do not only rename the category — match the substrate."
            )
            return issues

    if not has_anchor and strict_anchors:
        issues.append(
            f"category is labeled {category!r} but no {category!r} domain anchors "
            f"were found (expected cues like: {', '.join(anchors[:8])}…). "
            f"Primary activity must be: {CATEGORY_PRIMARY_ACTIVITY[category]} "
            "Pick the category that matches the real substrate — do not only change the label."
        )

    return issues
