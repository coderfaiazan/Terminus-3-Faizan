#!/usr/bin/env python3
"""Stage 3 — Terminus 3 quality & compliance scan.

Reads fingerprints.json from AUDIT_OUT (run extract.py first) and writes
quality.json. Every check maps to a line in the Terminus 3 Review Checklist and
carries that checklist's severity, so the per-task verdict can follow the
published acceptance rule:

    any HIGH failure                  -> BLOCK   (never accept)
    two or more MEDIUM failures       -> BLOCK   (not accepted)
    exactly one MEDIUM failure        -> NOTE    (accept, record the failure)
    only LOW failures                 -> MINOR   (accept, mention in revision notes)
    nothing                           -> PASS

These are static checks on the submitted files. They are a triage layer, not a
verdict: a HIGH flag means "read this before accepting", and Stage 6 confirms.
"""
import os, re, sys, json
from collections import Counter

OUT = os.environ.get("AUDIT_OUT") or (sys.argv[1] if len(sys.argv) > 1 else None)
if not OUT:
    sys.exit("usage: AUDIT_OUT=<outdir> python3 quality.py")
FP = os.path.join(OUT, "fingerprints.json")
if not os.path.isfile(FP):
    sys.exit(f"fingerprints.json not found in {OUT} — run extract.py first")
tasks = json.load(open(FP))

HIGH, MEDIUM, LOW = "HIGH", "MEDIUM", "LOW"

VALID_DIFFICULTY = {"frontier", "advanced", "core", "base"}
RETIRED_DIFFICULTY = {"easy", "medium", "hard"}

TAXONOMY = {
    "science": {"biology", "chemistry", "physics", "earth", "robotics", "math", "linguistics"},
    "software": {"algorithms", "systems", "databases", "data engineering", "frontend", "languages"},
    "ml": {"training", "inference", "evaluation", "kernels"},
    "operations": {"finance", "logistics", "supply chain", "claims", "compliance", "marketing"},
    "security": {"cryptography", "reverse engineering", "forensics", "appsec"},
    "hardware": {"cad", "rtl"},
    "media": {"music", "design"},
}

# Canonical base-image families (public.ecr.aws/docker/library/<family>).
CANONICAL_FAMILIES = {"python", "node", "golang", "rust", "eclipse-temurin",
                      "gcc", "ruby", "maven", "debian", "ubuntu"}

REQUIRED_TOML = ["name", "artifacts", "category", "subcategory", "tags", "languages",
                 "difficulty", "expert_time_estimate_hours", "author_name", "author_email",
                 "difficulty_explanation", "solution_explanation", "verification_explanation",
                 "relevant_experience"]

AI_SCAFFOLD = re.compile(r'(^|/)(CLAUDE\.md|AGENTS?\.md|skills?\.md|\.cursor|\.clinerules|'
                         r'copilot-instructions\.md|GEMINI\.md|\.aider[\w.]*)$', re.I)

CANARY = re.compile(r'canary|BENCHMARK DATA SHOULD NEVER APPEAR IN TRAINING', re.I)

RESERVED_PATHS = re.compile(r'(?<![\w/])/(tests|solution|oracle|logs)(/|\b)')

EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF]")

LLM_TELLS = [
    (re.compile(r'\byou are an? (?:expert|senior|world-class|professional)\b', re.I),
     'opens with "You are an expert…" persona framing'),
    (re.compile(r'\byour (?:goal|task|mission) is to\b', re.I), 'uses "Your goal is to…" framing'),
    (re.compile(r'^\s*#{4,}\s', re.M), 'heading level 4+ (documentation styling, not a prompt)'),
    (re.compile(r'\b(?:Note|Important|Remember|Key Principle|Tip)\s*:\s*\*\*|\*\*(?:Note|Important|'
                r'Remember|Key Principle|Tip)\*\*\s*:', re.I), 'bolded "Note:/Important:" callouts'),
    (re.compile(r'\bfeel free to\b|\bplease note that\b|\bit is worth noting\b', re.I),
     'filler politeness phrasing'),
]

HINT_TELLS = [
    (re.compile(r'^\s*#{1,6}\s*(?:step\s*\d|hints?\b|detection guidance|approach|how to solve|'
                r'implementation (?:steps|guide|plan)|solution outline)', re.I | re.M),
     'a Step-N / Hints / Guidance heading'),
    (re.compile(r'^\s*(?:first|then|next|finally)[,;]\s+(?:you|use|run|open|edit|create)\b', re.I | re.M),
     'a "First… then… finally…" walkthrough'),
    (re.compile(r'\bstart by (?:running|opening|reading|editing|creating)\b', re.I),
     'a "start by running…" opener'),
    (re.compile(r'\blook for\s*:\s*$', re.I | re.M), 'a "Look for:" list that names the defects'),
    (re.compile(r'\byou (?:should|will need to) (?:first|then)\b', re.I), 'prescriptive ordering'),
]

NET_FETCH = re.compile(r'\b(?:curl|wget)\b[^\n|]*https?://|\bgit\s+clone\b|'
                       r'\burllib\.request\.urlopen\b|\brequests\.get\(\s*["\']https?://', re.I)
PKG_HOSTS = re.compile(r'pypi\.org|files\.pythonhosted|registry\.npmjs|deb\.debian|'
                       r'archive\.ubuntu|security\.ubuntu|crates\.io|proxy\.golang|'
                       r'repo\.maven|repo1\.maven|astral\.sh|nodesource', re.I)

TRIAL_TIME_INSTALL = re.compile(r'\b(?:pip3?\s+install|uv\s+pip\s+install|uvx|npm\s+(?:install|ci)|'
                                r'apt-get\s+install|apk\s+add|cargo\s+install|go\s+install|'
                                r'gem\s+install|mvn\s+dependency:get)\b', re.I)

LATENCY = re.compile(r'\b(?:elapsed|duration|latency|runtime|p50|p95|p99|time\.perf_counter|'
                     r'time\.monotonic|timeit)\b[^\n]{0,80}?[<>]=?\s*[\d.]', re.I)

ORACLE_COND = re.compile(r'\b(?:IS_ORACLE|EVAL_IS_ORACLE|ORACLE_MODE|is_oracle)\b|'
                         r'\[\s*-d\s+["\']?/oracle|os\.path\.exists\(\s*["\']/oracle', re.I)

# Filesystem roots the verifier container owns outright: its own code, its reward
# channel, its scratch space and the usual OS trees. Nothing here ever arrives as
# an artifact from the agent container.
VERIFIER_ROOTS = {"/tests", "/logs", "/work", "/opt", "/tmp", "/proc", "/sys", "/dev",
                  "/usr", "/etc", "/bin", "/sbin", "/lib", "/lib64", "/var", "/run",
                  "/venv", "/root", "/nonexistent"}

# pip flags that consume the next token, so the token is not a package name.
PIP_VALUE_FLAGS = {"--only-binary", "--no-binary", "--index-url", "--extra-index-url",
                   "--find-links", "-f", "--constraint", "-c", "--requirement", "-r",
                   "--target", "-t", "--platform", "--python-version", "--implementation",
                   "--abi", "--prefix", "--root", "--upgrade-strategy", "--progress-bar",
                   "--cache-dir", "--trusted-host", "--proxy", "--retries", "--timeout",
                   "--report", "--log", "--src", "--editable", "-e"}

PKG_NAME = re.compile(r'^[A-Za-z][\w.\[\]-]*$')

# A clock read inside one of these is a readiness poll, not a graded measurement.
POLL_CTX = re.compile(r'\b(?:deadline|until|poll|wait_for|wait_until|retry|retries|'
                      r'backoff|timeout)\b', re.I)


def verifier_reqs(t):
    """Text of any requirements/lock file the verifier image installs from."""
    tests_dir = os.path.join(t["path"], "tests")
    if not os.path.isdir(tests_dir):
        return ""
    out = []
    for f in sorted(os.listdir(tests_dir)):
        if re.search(r'(?:requirements|constraints)[\w.-]*\.(?:txt|lock|in)$|\.lock$', f, re.I):
            try:
                with open(os.path.join(tests_dir, f), encoding="utf-8", errors="replace") as fh:
                    out.append(fh.read())
            except Exception:
                pass
    return "\n".join(out)


def sev_rank(s):
    return {HIGH: 0, MEDIUM: 1, LOW: 2}[s]


def add(flags, code, sev, msg, hint=""):
    flags.append({"code": code, "sev": sev, "msg": msg, "hint": hint})


def strip_comments(text, marker="#"):
    return "\n".join(l for l in text.splitlines() if not l.strip().startswith(marker))


def from_lines(dockerfile):
    return [l.strip() for l in dockerfile.splitlines() if re.match(r'(?i)^\s*from\s', l)]


def sample(items, n=6):
    items = list(items)
    return ", ".join(str(x) for x in items[:n]) + (f" (+{len(items) - n} more)" if len(items) > n else "")


# ------------------------------------------------------------------ checks --
def check_structure(t, flags):
    missing = t.get("missing_required_files") or []
    if missing:
        add(flags, "STRUCT-01", HIGH, f"missing required file(s): {sample(missing)}",
            "Required: task.toml, instruction.md, environment/Dockerfile, solution/solve.sh, "
            "tests/Dockerfile, tests/test.sh, tests/test_outputs.py.")
    stray = []
    for name in ("jobs", "data", "logs", "runs", ".pytest_cache", "__pycache__"):
        if os.path.isdir(os.path.join(t["path"], name)):
            stray.append(name + "/")
    if stray:
        add(flags, "STRUCT-02", LOW, f"stray directories in the task root: {sample(stray)}",
            "All environment data belongs under environment/; job logs should not be shipped.")
    packaged = [n for n in ("rubrics.txt", "README.md")
                if os.path.isfile(os.path.join(t["path"], n))]
    if packaged:
        add(flags, "STRUCT-03", LOW, f"bundle ships packaging-time file(s): {sample(packaged)}",
            "Snorkel adds rubrics.txt and the root README.md at packaging — their presence in a "
            "submission means a previously packaged task was re-zipped; check nothing else went "
            "stale. (A README inside environment/ is fine.)")


def check_manifest(t, flags):
    raw = t.get("toml_raw", "")
    if not raw:
        return
    if not t.get("toml_parsed"):
        add(flags, "TOML-00", HIGH, "task.toml does not parse as valid TOML")
        return

    missing = []
    for key in REQUIRED_TOML:
        if key == "artifacts":
            continue
        val = t.get({"author_name": "author", "expert_time_estimate_hours": "expert_hours",
                     "name": "name_field"}.get(key, key))
        if key in ("difficulty_explanation", "solution_explanation", "verification_explanation"):
            if key not in raw:
                missing.append(key)
            continue
        if key == "relevant_experience":
            if not t.get("relevant_experience"):
                missing.append(key)
            continue
        if not val:
            missing.append(key)
    if missing:
        add(flags, "TOML-01", HIGH, f"task.toml missing required field(s): {sample(missing)}",
            "Confirm against the static structure check before flagging — CI runs it on every "
            "submission, so a genuine miss is rare.")

    if t.get("artifacts_nested") and not t.get("artifacts"):
        add(flags, "TOML-02", HIGH,
            "artifacts is nested under [verifier] — the value is silently dropped and the "
            "verifier receives nothing", "Move artifacts to the top level of task.toml.")
    elif not t.get("artifacts"):
        add(flags, "TOML-02", HIGH, "no top-level artifacts array — the separate verifier sees nothing",
            'artifacts = ["/app/output.json"] must be a top-level key.')

    mode = (t.get("env_mode") or "").lower()
    if mode != "separate":
        add(flags, "TOML-03", HIGH,
            f'[verifier].environment_mode is "{mode or "unset"}" — Terminus 3 requires "separate"')

    at = t.get("agent_timeout")
    if isinstance(at, (int, float)):
        if at < 1800:
            add(flags, "TOML-04", HIGH, f"[agent].timeout_sec is {int(at)} — the Terminus 3 floor is 1800")
        elif at > 18000:
            add(flags, "TOML-04", HIGH, f"[agent].timeout_sec is {int(at)} — the ceiling is 18000")
    else:
        add(flags, "TOML-04", HIGH, "[agent].timeout_sec is missing")
    vt = t.get("verifier_timeout")
    if isinstance(vt, (int, float)) and vt > 18000:
        add(flags, "TOML-05", MEDIUM, f"[verifier].timeout_sec is {int(vt)} — the ceiling is 18000")
    elif vt is None:
        add(flags, "TOML-05", MEDIUM, "[verifier].timeout_sec is missing")

    diff = (t.get("difficulty") or "").strip().lower()
    if diff in RETIRED_DIFFICULTY:
        add(flags, "TOML-06", HIGH,
            f'difficulty = "{diff}" is a retired Terminus 2nd Edition tier',
            "Valid tiers: frontier, advanced, core, base. The measured value itself is "
            "re-measured after acceptance and is not a revision trigger — only the retired name is.")
    elif diff and diff not in VALID_DIFFICULTY:
        add(flags, "TOML-06", HIGH, f'difficulty = "{diff}" is not a Terminus 3 tier')

    cat = (t.get("category") or "").strip().lower()
    sub = (t.get("subcategory") or "").strip().lower()
    if cat and cat not in TAXONOMY:
        add(flags, "TOML-07", MEDIUM, f'category "{t.get("category")}" is not in the taxonomy')
    elif cat and sub and sub not in TAXONOMY[cat]:
        add(flags, "TOML-07", MEDIUM,
            f'subcategory "{t.get("subcategory")}" is not valid for category "{t.get("category")}"',
            f"Valid: {sample(sorted(TAXONOMY[cat]), 8)}.")

    tags = t.get("tags") or []
    if len(tags) < 3 or len(tags) > 6:
        add(flags, "TOML-08", MEDIUM, f"{len(tags)} tag(s) — Terminus 3 requires 3–6")

    nm = (t.get("network_mode") or "").strip().lower()
    if nm and nm not in ("public", "no-network"):
        add(flags, "TOML-09", MEDIUM, f'network_mode = "{nm}" is not a valid value')

    if t.get("compose_raw") and not t.get("is_multi_container"):
        add(flags, "TOML-10", HIGH,
            "environment/docker-compose.yaml is present but [metadata].is_multi_container is not true")

    if t.get("toplevel_descriptive") and not (t.get("metadata_section_raw") or "").strip():
        add(flags, "TOML-11", MEDIUM,
            f"descriptive fields sit at the top level with no [metadata] section: "
            f"{sample(t['toplevel_descriptive'])}",
            "The structure check no longer counts top-level copies. Confirm against the actual "
            "static-check result before flagging.")

    gp = t.get("gpus")
    if isinstance(gp, (int, float)) and gp > 0:
        add(flags, "TOML-12", HIGH, f"[environment].gpus = {gp} — Terminus 3 tasks must not require a GPU")
    mem, cpus = t.get("memory_mb"), t.get("cpus")
    if isinstance(mem, (int, float)) and mem > 8192:
        add(flags, "TOML-13", MEDIUM, f"memory_mb = {int(mem)} exceeds the ~8 GB budget")
    if isinstance(cpus, (int, float)) and cpus > 2:
        add(flags, "TOML-13", MEDIUM, f"cpus = {cpus} exceeds the ~2-core budget")

    body = strip_comments(raw)
    retired_keys = [k for k in ("allow_internet", "codebase_size", "number_of_milestones",
                                "junior_time_estimate_min", "expert_time_estimate_min")
                    if re.search(rf'^\s*{k}\s*=', body, re.M)]
    if retired_keys:
        add(flags, "TOML-14", MEDIUM,
            f"task.toml sets key(s) removed from the Terminus 3 schema: {sample(retired_keys)}",
            "allow_internet was superseded by [environment].network_mode; the *_min time "
            "fields by expert_time_estimate_hours. Their presence means a Terminus 2 skeleton "
            "was reused — delete them and re-check the whole manifest against the current schema.")
    if re.search(r'^\s*workdir\s*=', body, re.M):
        add(flags, "TOML-14", LOW,
            'task.toml sets workdir — the harness takes the working directory from the '
            'Dockerfile WORKDIR, and the key is not in the schema',
            "Set WORKDIR in environment/Dockerfile and drop the key.")


def check_canary(t, flags):
    hits = []
    for label, body in (("instruction.md", t.get("instr_full", "")),
                        ("task.toml", t.get("toml_raw", "")),
                        ("solution/", t.get("solve_raw", "")),
                        ("tests/", t.get("test_raw", "") + t.get("testsh_raw", "")),
                        ("environment/", t.get("dockerfile_raw", "") + t.get("env_docs", ""))):
        if CANARY.search(body or ""):
            hits.append(label)
    if hits:
        add(flags, "CANARY-01", HIGH, f"canary string found in {sample(hits)}",
            "Terminus 3 is a training dataset — no canary strings in any component. Their presence "
            "usually means an older task skeleton was reused.")


def check_instruction(t, flags):
    instr = t.get("instr_full", "")
    if not instr.strip():
        return

    backticked_rel = []
    for m in re.finditer(r'`([^`\n]{2,80})`', instr):
        tok = m.group(1).strip()
        if tok.startswith("/") or tok.startswith("http") or " " in tok:
            continue
        if re.match(r'^\.{0,2}/', tok) or (re.search(r'/', tok) and re.search(r'\.\w{1,6}$', tok)):
            backticked_rel.append(tok)
    if backticked_rel:
        add(flags, "INSTR-01", HIGH,
            f"instruction references relative path(s): {sample(sorted(set(backticked_rel)))}",
            "Every referenced path must be absolute (/app/output.json).")

    bare_rel = set()
    for m in re.finditer(r'(?<![`/\w.])((?:\.{1,2}/)?[\w-]+(?:/[\w-]+)+\.\w{1,6})', instr):
        tok = m.group(1)
        if "://" in tok or tok.startswith("/"):
            continue
        bare_rel.add(tok)
    bare_rel -= set(backticked_rel)
    if bare_rel:
        add(flags, "INSTR-02", MEDIUM,
            f"possible unquoted relative path(s): {sample(sorted(bare_rel))}",
            "Read these in context — some are package or module names rather than paths.")

    hint_hits = [why for pat, why in HINT_TELLS if pat.search(instr)]
    if hint_hits:
        add(flags, "INSTR-03", HIGH, "instruction reads as a walkthrough — " + "; ".join(hint_hits),
            "Give the agent the what (requirements), not the how. Stepwise instructions and hint "
            "sections are not representative of a one-shot user prompt.")

    tid = t["task_id"]
    slug = re.sub(r'_submission_\d+.*$', '', tid)
    if slug and len(slug) > 6 and slug.lower() in instr.lower():
        add(flags, "INSTR-04", MEDIUM, f'the task name "{slug}" appears in instruction.md',
            "Usually a leftover header comment from a task skeleton.")

    style_hits = [why for pat, why in LLM_TELLS if pat.search(instr)]
    if EMOJI.search(instr):
        style_hits.append("contains emoji")
    n_bold = len(re.findall(r'\*\*[^*\n]+\*\*', instr))
    if n_bold >= 8:
        style_hits.append(f"{n_bold} bold spans (scattered bold highlights solution details)")
    if style_hits:
        add(flags, "INSTR-05", MEDIUM, "instruction styling reads LLM-generated — " + "; ".join(style_hits),
            "Prompts are screened for AI-generated text and must read like a human prompting a "
            "coding agent: no emoji, little markdown styling.")

    n_bullets = len(re.findall(r'^\s*[-*+]\s+\S', instr, re.M))
    n_paras = len([p for p in re.split(r'\n\s*\n', instr) if len(p.strip()) > 40])
    if len(instr) > 6000 or n_bullets > 40 or n_paras > 12:
        add(flags, "INSTR-06", LOW,
            f"instruction is long ({len(instr)} chars, {n_paras} paragraphs, {n_bullets} bullets)",
            "Length is guidance, not a cap — flag only if the length comes from listing steps or "
            "restating requirements rather than from the problem.")

    docs = t.get("env_docs", "")
    doc_hits = [why for pat, why in HINT_TELLS if pat.search(docs)]
    if doc_hits:
        add(flags, "ENVDOC-01", HIGH,
            "an environment spec/doc file reads as a solution guide — " + "; ".join(doc_hits),
            "Spec files must define what the requirements are, never how to satisfy them, and must "
            "not be used to move instructions out of instruction.md.")
    if len(docs) > 12000 and len(instr) < 1500:
        add(flags, "ENVDOC-02", HIGH,
            f"instruction.md is {len(instr)} chars but environment docs total {len(docs)} chars",
            "Looks like the instruction-length loophole: logical instructions split out of "
            "instruction.md into environment files.")

    # ENVDOC-03 — agent-visible files naming verifier internals defeat the held-out design.
    internals = re.compile(r'/tests/[\w./-]+|/logs/verifier|/opt/verifier[\w-]*|'
                           r'\breward\.txt\b|\bctrf\.json\b|private[_-]fixtures?|'
                           r'hidden[_-](?:fixtures?|sets?|cases?)|public[_-]sets?', re.I)
    leaks = []
    env_dir = os.path.join(t["path"], "environment")
    for dp, dn, fn in os.walk(env_dir):
        dn[:] = [d for d in dn if d not in (".git", "__pycache__", "node_modules")]
        for f in fn:
            if f == "Dockerfile" or f.endswith((".png", ".jpg", ".bin", ".gz", ".zip", ".lock")):
                continue
            try:
                with open(os.path.join(dp, f), encoding="utf-8", errors="replace") as fh:
                    hits = sorted(set(internals.findall(fh.read())))
            except Exception:
                continue
            if hits:
                leaks.append(f"{os.path.relpath(os.path.join(dp, f), t['path'])} "
                             f"({sample(hits, 3)})")
    if leaks:
        add(flags, "ENVDOC-03", MEDIUM,
            f"agent-visible environment file(s) name verifier internals: {sample(leaks, 4)}",
            "Naming /tests subpaths, held-out fixture directories or the reward channel in "
            "files that ship to the agent hands it the verifier's layout and defeats the "
            "held-out design. Strip the references (ops notes and comments included).")


def check_environment(t, flags):
    dock = t.get("dockerfile_raw", "")
    compose = t.get("compose_raw", "")
    if not dock and not compose:
        return
    body = strip_comments(dock)

    copy_leak = [l.strip() for l in body.splitlines()
                 if re.match(r'(?i)^\s*copy\b', l) and re.search(r'(^|[\s/])(solution|tests)(/|\s|$)', l)]
    if copy_leak:
        add(flags, "ENV-01", HIGH, f"Dockerfile copies solution/ or tests/ into the agent image: "
                                   f"`{copy_leak[0]}`",
            "Harbor mounts these at runtime; copying them leaks the answer or shadows the mount.")
    if re.search(r'(?i)^\s*copy\s+\.\s+/', body, re.M) and not (t.get("dockerignore") or "").strip():
        add(flags, "ENV-02", HIGH, "`COPY . /…` with no .dockerignore — solution/ and tests/ may be baked in",
            "Narrow the COPY or add environment/.dockerignore excluding solution/ and tests/.")

    scaffold = [p for p in t.get("env_tree", []) if AI_SCAFFOLD.search(p.rstrip("/"))]
    if scaffold:
        add(flags, "ENV-03", HIGH, f"AI-framework scaffolding filenames in the environment: {sample(scaffold)}",
            "CLAUDE.md / AGENTS.md / skills.md / .cursor indicate incomplete cleanup.")

    reserved = [l.strip() for l in body.splitlines()
                if re.match(r'(?i)^\s*(run|volume)\b', l)
                and re.search(r'\b(mkdir|chown|chmod|rm)\b', l, re.I)
                and RESERVED_PATHS.search(l)]
    if reserved:
        add(flags, "ENV-04", HIGH, f"Dockerfile creates or modifies a Harbor-reserved path: `{reserved[0]}`",
            "/tests, /solution, /oracle and /logs are reserved — use a different directory name.")

    danger = []
    for pat, what in ((r'--privileged', "--privileged"), (r'\bSYS_ADMIN\b', "SYS_ADMIN"),
                      (r'\bNET_ADMIN\b', "NET_ADMIN"), (r'\bSYS_MODULE\b', "SYS_MODULE"),
                      (r'/var/run/docker\.sock', "docker.sock mount"),
                      (r'privileged\s*:\s*true', "privileged: true")):
        if re.search(pat, dock + compose, re.I):
            danger.append(what)
    if danger:
        add(flags, "ENV-05", HIGH, f"dangerous container capability requested: {sample(danger)}")

    if compose:
        if re.search(r'context\s*:\s*\.\./', compose):
            add(flags, "ENV-06", HIGH, "docker-compose build context reaches outside environment/")
        mounts = re.findall(r'^\s*-\s*([^\s:]+):', compose, re.M)
        bad = [m for m in mounts if RESERVED_PATHS.search("/" + m.lstrip("/"))]
        if bad:
            add(flags, "ENV-07", HIGH, f"compose mounts a Harbor-reserved path: {sample(bad)}")
        host_binds = [m for m in mounts if m.startswith((".", "/")) and not RESERVED_PATHS.search(m)]
        if host_binds:
            add(flags, "ENV-08", HIGH, f"compose uses host bind mounts: {sample(host_binds)}",
                "Multi-container environments must not bind-mount the host.")

    froms = from_lines(dock) + [f"FROM {m}" for m in re.findall(r'^\s*image\s*:\s*(\S+)', compose, re.M)]
    unpinned = [f for f in froms if "@sha256:" not in f]
    if unpinned:
        add(flags, "ENV-09", HIGH, f"base image not digest-pinned: `{unpinned[0]}`",
            "Every FROM and every compose image: needs @sha256:<digest>.")
    if re.search(r'(?i)^\s*from\s+\S+:latest', dock, re.M):
        add(flags, "ENV-10", HIGH, "Dockerfile uses a floating `:latest` tag")
    if re.search(r'(?i)^\s*from\s+--platform=', dock, re.M):
        add(flags, "ENV-11", MEDIUM, "Dockerfile pins a CPU architecture with FROM --platform=")

    final = froms[-1] if froms else ""
    m = re.search(r'from\s+(\S+)', final, re.I)
    if m:
        ref = m.group(1)
        fam = re.sub(r'[:@].*$', '', ref).rsplit("/", 1)[-1].lower()
        canonical = ref.startswith("public.ecr.aws/docker/library/") and fam in CANONICAL_FAMILIES
        if not canonical:
            idx = dock.splitlines().index(final) if final in dock.splitlines() else -1
            near = dock.splitlines()[max(0, idx - 3):idx] if idx >= 0 else []
            justified = any(l.strip().startswith("#") and len(l.split()) >= 6 for l in near)
            if not justified:
                add(flags, "ENV-12", HIGH,
                    f"final runtime base `{ref}` is not canonical and carries no justification comment",
                    "Non-canonical bases pass only with a brief, credible justification as a "
                    "Dockerfile comment immediately above the FROM.")

    pips = re.findall(r'(?i)\b(?:pip3?|uv pip)\s+install\b([^\n\\]*)', body)
    for arg in pips:
        pkgs = [w for w in arg.split() if not w.startswith("-") and w not in ("install",)]
        loose = [p for p in pkgs if not re.search(r'==|@|\.whl$|\.txt$|^/', p) and p not in (".", "-")]
        if loose:
            add(flags, "ENV-13", HIGH, f"unpinned pip install: {sample(loose)}",
                "Python packages must pin exact versions with ==.")
            break
    if re.search(r'(?i)apt-get\s+install[^\n]*\b[\w.+-]+=[\w.+~:-]+', body):
        add(flags, "ENV-14", MEDIUM, "apt package pinned to a version — CI blocks pinned apt installs")
    if re.search(r'(?i)apt-get\s+upgrade', body):
        add(flags, "ENV-15", MEDIUM, "Dockerfile runs apt-get upgrade")
    n_apt = len(re.findall(r'(?i)apt-get\s+update', body))
    if n_apt > 1:
        add(flags, "ENV-15", MEDIUM, f"{n_apt} separate apt-get update transactions — consolidate into one")
    if re.search(r'(?i)apt-get\s+install', body) and "rm -rf /var/lib/apt/lists" not in body:
        add(flags, "ENV-15", MEDIUM, "apt lists not cleaned (`rm -rf /var/lib/apt/lists/*` missing)")

    if dock:
        have = dock.lower()
        missing_rt = [x for x in ("tmux", "asciinema") if x not in have]
        if missing_rt and not compose:
            add(flags, "ENV-16", HIGH, f"agent runtime dependency not installed: {sample(missing_rt)}",
                "Missing tmux/asciinema fails every agent run with "
                "'Failed to start tmux session' before the verifier produces output.")

    for pat_line in NET_FETCH.finditer(strip_comments(dock)):
        seg = dock[max(0, pat_line.start() - 60):pat_line.end() + 120]
        if not PKG_HOSTS.search(seg):
            add(flags, "ENV-17", HIGH,
                f"Dockerfile fetches content from the web: `{pat_line.group(0)[:90]}`",
                "Only package downloads are acceptable at build time; task content must ship in "
                "environment/.")
            break
    if re.search(r'\bgit\s+clone\b', body) and not re.search(r'git\s+checkout\s+[0-9a-f]{7,}', body):
        add(flags, "ENV-18", HIGH, "git clone without a pinned commit — the answer may appear in later commits")

    bc = t.get("build_context") or {}
    if bc.get("total_bytes", 0) > 100 * 1024 * 1024:
        add(flags, "ENV-19", HIGH, f"environment/ build context is {bc['total_bytes'] / 1048576:.0f} MiB "
                                   f"(limit 100 MiB)")
    if bc.get("largest_bytes", 0) > 50 * 1024 * 1024:
        add(flags, "ENV-19", HIGH, f"`{bc['largest_file']}` is {bc['largest_bytes'] / 1048576:.0f} MiB "
                                   f"(per-file limit 50 MiB)")

    if len(t.get("env_tree", [])) > 3 and not (t.get("dockerignore") or "").strip():
        add(flags, "ENV-20", MEDIUM, "non-trivial environment with no .dockerignore")
    if re.search(r'<<\s*[\'"]?\w*EOF', dock):
        add(flags, "ENV-21", LOW, "Dockerfile uses heredocs — prefer real files copied normally")
    if re.search(r'\bnproc\b', dock + t.get("testsh_raw", "") + t.get("solve_sh_raw", "")):
        add(flags, "ENV-22", MEDIUM, "bare nproc reports the host CPU count, not the task's limit")

    ground = [p for p in t.get("env_tree", [])
              if re.search(r'(^|/)(solution|solve|answer|expected|ground[_-]?truth|oracle)[\w.-]*$',
                           p.rstrip("/"), re.I)]
    if ground:
        add(flags, "ENV-23", HIGH, f"environment/ appears to ship the answer: {sample(ground)}",
            "Oracle material belongs in solution/, verifier material in tests/.")


def check_verifier(t, flags):
    sh = t.get("testsh_raw", "")
    td = t.get("testdock_raw", "")
    tests = t.get("test_raw", "")

    if sh:
        body = strip_comments(sh)
        writes = re.findall(r'>\s*["\']?/logs/verifier/reward\.txt', body)
        if not writes:
            add(flags, "VER-01", HIGH, "test.sh never writes /logs/verifier/reward.txt — RewardNotFoundError")
        elif len(writes) < 2 and not re.search(r'reward\.txt.*\$\{?\w', body):
            add(flags, "VER-01", HIGH, "test.sh writes reward.txt on only one branch",
                "Write 1 on success and 0 on failure; Harbor grades from reward.txt, not the exit code.")
        if re.search(r'^\s*set\s+-[a-z]*e', body, re.M):
            add(flags, "VER-02", HIGH, "test.sh uses `set -e` — a failing pytest aborts before the "
                                       "reward file is written",
                "Use `set -uo pipefail` and capture the exit code.")
        if "--ctrf" not in body:
            add(flags, "VER-03", HIGH, "pytest is not run with --ctrf /logs/verifier/ctrf.json "
                                       "(enforced by the ctrf_reporting check)")
        installs = TRIAL_TIME_INSTALL.findall(body) or NET_FETCH.findall(body)
        if installs or NET_FETCH.search(body):
            add(flags, "VER-04", HIGH, "test.sh installs or downloads at trial time",
                "Everything the verifier needs must be baked into tests/Dockerfile.")
        if re.search(r'\$TEST_DIR|\$\{TEST_DIR\}', body) and "TEST_DIR:-" not in body:
            add(flags, "VER-05", MEDIUM, "test.sh uses $TEST_DIR with no default",
                'Use TEST_DIR="${TEST_DIR:-/tests}".')
        if re.search(r'reward\.txt', body) and re.search(r'echo\s+["\']?0?\.\d', body):
            add(flags, "VER-06", HIGH, "test.sh appears to write a fractional reward — rewards are binary 0/1")
        if re.search(r'passed\s*/\s*total|len\(passed\)|\bpass_rate\b', body):
            add(flags, "VER-06", HIGH, "test.sh derives a partial reward from the number of passing tests")
        if not re.search(r'\bpytest\b', body) and \
           re.search(r'\bgo\s+test\b|\bjest\b|\bmvn\s+test\b|\bcargo\s+test\b|\bnpm\s+test\b|'
                     r'\bctest\b|\bjunit\b', body):
            add(flags, "VER-22", HIGH, "test.sh drives a non-pytest test framework as the grader",
                "Python pytest must drive verification, even for non-Python systems — wrap the "
                "native runner in pytest via subprocess.")

    if td:
        unpinned = [f for f in from_lines(td) if "@sha256:" not in f]
        if unpinned:
            add(flags, "VER-07", HIGH, f"tests/Dockerfile base image not digest-pinned: `{unpinned[0]}`")
        pips = re.findall(r'(?i)\bpip3?\s+install\b([^\n\\]*)', td)
        loose = []
        for arg in pips:
            toks = arg.split()
            for i, w in enumerate(toks):
                prev = toks[i - 1] if i else ""
                if prev in PIP_VALUE_FLAGS or w.startswith("-"):
                    continue
                if not PKG_NAME.match(w) or "==" in w:
                    continue
                loose.append(w)
        # --require-hashes pins far harder than == ever could.
        if loose and "--require-hashes" not in td:
            add(flags, "VER-08", HIGH, f"verifier dependency not pinned: {sample(loose)}")
        if not re.search(r'(?i)\bpytest\b', td + verifier_reqs(t)):
            add(flags, "VER-09", HIGH, "tests/Dockerfile does not install pytest — "
                                       "separate-mode verifiers must bake in their tooling")
        arts = t.get("artifacts") or []
        parents = sorted({(a.rstrip("/") if a.endswith("/") else os.path.dirname(a)) or "/" for a in arts})
        mk = " ".join(re.findall(r'(?i)mkdir\s+-p\s+([^\n&]*)', td))
        missing_dirs = [p for p in parents if p not in ("/", "") and p not in mk]
        if missing_dirs:
            add(flags, "VER-10", HIGH,
                f"tests/Dockerfile has no landing directory for declared artifact(s): {sample(missing_dirs)}",
                "Harbor's artifact upload fails when the parent directory is missing — the symptom "
                "looks like a broken test. Add RUN mkdir -p …")

    if ORACLE_COND.search(sh + tests):
        add(flags, "VER-11", HIGH, "verifier branches on oracle-vs-agent execution",
            "The oracle and the agent must be graded by identical logic.")

    if tests:
        if LATENCY.search(tests):
            add(flags, "VER-12", HIGH, "verifier asserts on timing or performance",
                "Latency thresholds are hardware-dependent and make the oracle non-reproducible.")
        if re.search(r'\brandom\.(?:random|choice|randint|shuffle|sample)\(', tests) and \
           not re.search(r'\b(?:random\.seed|np\.random\.seed|default_rng)\(', tests):
            add(flags, "VER-13", HIGH, "verifier uses unseeded randomness")
        # Reading the clock is only a defect when a result depends on it. Bounded
        # readiness polls ("wait for the server, give up after 10s") are the normal
        # way to drive a service under test and must not be flagged.
        clock = re.compile(r'\b(?:datetime\.now|time\.time|date\.today|perf_counter|monotonic)\(')
        graded = [ln for ln in tests.splitlines()
                  if clock.search(ln) and re.match(r'\s*assert\b', ln)]
        if graded:
            add(flags, "VER-13", HIGH, "verifier grades against wall-clock time",
                f"e.g. `{graded[0].strip()[:110]}`")
        elif clock.search(tests) and not POLL_CTX.search(tests):
            add(flags, "VER-13", LOW, "verifier reads the clock outside a bounded readiness poll",
                "Confirm no assertion depends on how long anything took.")

        # Signatures may carry return annotations and span lines, so match up to the
        # colon that ends the header rather than assuming ")" is the last token.
        fns = re.findall(r'^(?:async\s+)?def\s+(test_\w+)\s*\((?:[^()]|\([^()]*\))*\)'
                         r'(?:\s*->[^:\n]+)?:[ \t]*(?:#[^\n]*)?\n\s*(?:[rRbBuUfF]{0,2})'
                         r'("""|\'\'\')?', tests, re.M)
        n_tests = len(re.findall(r'^(?:async\s+)?def\s+test_\w+', tests, re.M))
        n_doc = sum(1 for f in fns if f[1])
        if n_tests and n_doc < n_tests:
            add(flags, "VER-14", MEDIUM, f"{n_tests - n_doc} of {n_tests} test function(s) have no docstring",
                "informative_test_docstrings is a CI check.")
        if n_tests == 0:
            add(flags, "VER-15", HIGH, "tests/test_outputs.py defines no test functions")

        srcread = re.findall(r'open\(\s*["\'](/app/[^"\']+\.(?:py|js|ts|go|rs|c|cpp|java))["\']', tests)
        if srcread and re.search(r'assert\s+["\'][^"\']+["\']\s+in\s+(?:source|src|code|content)', tests):
            add(flags, "VER-16", MEDIUM, f"verifier greps the agent's source instead of running it: "
                                         f"{sample(set(srcread))}",
                "Test behaviour, not implementation.")
        exact = re.findall(r'assert\s+\w[\w.\[\]()]*\s*==\s*["\'][^"\']{25,}["\']', tests)
        if len(exact) >= 3:
            add(flags, "VER-17", MEDIUM, f"{len(exact)} exact long-string equality assertion(s) — brittle")
        solver = re.findall(r'^def\s+(compute_expected|expect(?:ed)?_\w+|solve\w*|reference_\w+|'
                            r'simulate_\w+|build_expected\w*)\s*\(', tests, re.M)
        if solver:
            add(flags, "VER-18", MEDIUM,
                f"tests/ defines what looks like an end-to-end reference implementation: "
                f"{sample(solver)}",
                "Writing Tests forbids a callable in tests/ that maps task inputs to the "
                "complete expected artifact — rule of thumb: if deleting solution/ would still "
                "let the suite compute the expected answer, the test is doing the solving. "
                "Golden fixtures, spec-derived invariants and running the agent's own program "
                "are fine; a full solver is a leak (it escalates to SEAL-01 when readable at "
                "grade time) and a contamination liability. Confirm before acting: partial "
                "helpers that check one property are not the defect.")

        # VER-19 — process-group teardown a daemonized grandchild can escape.
        if re.search(r'start_new_session\s*=\s*True|\bsetsid\b', tests) and \
           re.search(r'\bos\.killpg\(|killpg\(', tests):
            after_comm = bool(re.search(r'\.communicate\(', tests))
            add(flags, "VER-19", LOW,
                "service teardown relies on killpg of the leader's process group" +
                (" and runs only after communicate() returns" if after_comm else ""),
                "A child that calls setsid() leaves the group and survives the kill; an heir "
                "holding the inherited stdout/stderr pipe can stall communicate() until its "
                "timeout first. Prefer killing by uid (pkill -U), a PID namespace, or closing "
                "pipes with a hard communicate(timeout=) plus a follow-up sweep.")

        # VER-20 — instruction-required output deleted and regenerated by the verifier.
        instr = t.get("instr_full", "")
        for m in re.finditer(r'(?:\.unlink\(\)|os\.(?:remove|unlink)\()[^\n]*', tests):
            seg = tests[max(0, m.start() - 200):m.start()]
            pm = re.search(r'["\'](/[\w./-]+\.\w{1,6})["\'][^"\']*$', seg) or \
                 re.search(r'["\'](/[\w./-]+\.\w{1,6})["\']', m.group(0))
            if not pm:
                continue
            base = os.path.basename(pm.group(1))
            if base and base in instr and re.search(r'subprocess|run_driver|_run|Popen', tests):
                add(flags, "VER-20", LOW,
                    f"instruction requires the agent to write {base}, but the verifier deletes "
                    f"it and regenerates it by running the rebuilt program itself",
                    "The agent's own copy is never inspected, so that requirement is "
                    "unenforced. Either assert on the delivered artifact before deleting, or "
                    "drop the requirement from the instruction. (Deleting before a fresh run "
                    "is good anti-cheat — the gap is only the unchecked instruction claim.)")
                break

        # VER-21 — test globs that miss the temp/staging names the code actually writes.
        globbed = set(re.findall(r'glob\(\s*["\']\*?\.?(\w{1,8})["\']|glob\(\s*["\']\*\.(\w{1,8})["\']',
                                 tests))
        exts = {e for pair in globbed for e in pair if e}
        if exts:
            env_blob = ""
            for sub in ("environment", "solution"):
                d = os.path.join(t["path"], sub)
                for dp, dn, fn in os.walk(d):
                    dn[:] = [x for x in dn if x not in (".git", "__pycache__", "node_modules")]
                    for f in fn:
                        if f.endswith((".cpp", ".cc", ".c", ".h", ".hpp", ".py", ".go", ".rs",
                                       ".js", ".ts", ".sh", ".java")):
                            try:
                                with open(os.path.join(dp, f), encoding="utf-8",
                                          errors="replace") as fh:
                                    env_blob += fh.read()
                            except Exception:
                                pass
            for ext in sorted(exts):
                tmp = "." + ext + ".tmp"
                if tmp in env_blob:
                    also = tmp in tests
                    add(flags, "VER-21", LOW,
                        f'tests glob "*.{ext}" but the shipped code stages in-progress records '
                        f'as "{tmp}", which that glob never matches' +
                        (" (the suite touches the .tmp names elsewhere — check whether their "
                         "*content* is ever inspected, or only their existence)" if also else ""),
                        "Half-written/crash-artifact content checks silently skip the very "
                        "files those records land in. Extend the glob or add a content pass "
                        "over the .tmp staging names; a 404/existence check alone does not "
                        "read them.")
                    break


def check_artifact_coverage(t, flags):
    """Terminus 3 verifiers only see declared artifacts — everything else is empty.

    Only paths the verifier *reads from the agent container* matter. Verifier-owned
    roots, scratch directories the verifier creates itself (mkdir in tests/Dockerfile
    or mkdir/copytree at runtime) and fixtures baked into the verifier image are all
    supplied by the verifier and are never expected to arrive as artifacts.
    """
    tests = t.get("test_raw", "")
    arts = [a for a in (t.get("artifacts") or [])]
    if not tests or not arts:
        return
    td = t.get("testdock_raw", "")

    # Paths the verifier provisions for itself.
    provisioned = set()
    for m in re.finditer(r'(?i)mkdir\s+(?:-p\s+)?([^\n&|]+)', td + "\n" + tests):
        for tok in m.group(1).split():
            if tok.startswith("/"):
                provisioned.add(tok.rstrip("/"))
    for m in re.finditer(r'(?i)(?:COPY|ADD)\s+(?:--[\w=:,-]+\s+)*\S+\s+(/[\w./-]+)', td):
        provisioned.add(m.group(1).rstrip("/"))
    # Runtime scratch: anything the tests create, copy into, or delete.
    for m in re.finditer(r'(?:mkdir|makedirs|copytree|rmtree|write_text|write_bytes|'
                         r'mkdtemp)\s*\(\s*["\']?(/[\w./-]+)', tests):
        provisioned.add(m.group(1).rstrip("/"))
    for var, val in re.findall(r'^(\w+)\s*=\s*Path\(\s*["\'](/[\w./-]+)["\']', tests, re.M):
        if re.search(rf'\b{var}\b[^\n]*\.(?:mkdir|write_text|write_bytes)\(', tests) or \
           re.search(rf'(?:rmtree|copytree)\(\s*{var}\b', tests):
            provisioned.add(val.rstrip("/"))

    def covered(p):
        if any(p == a.rstrip("/") or p.startswith(a.rstrip("/") + "/") for a in arts):
            return True
        if any(p == q or p.startswith(q + "/") for q in provisioned):
            return True
        # A declared artifact deeper than p means p is a parent the platform creates.
        return any(a.rstrip("/").startswith(p + "/") for a in arts)

    read_paths = set()
    for m in re.finditer(r'["\'](/[\w./-]+)["\']', tests):
        p = m.group(1).rstrip("/")
        if p.split("/")[1:2] and "/" + p.split("/")[1] in VERIFIER_ROOTS:
            continue
        read_paths.add(p)
    uncovered = sorted(p for p in read_paths if not covered(p) and p.count("/") > 1)
    if uncovered:
        add(flags, "ART-01", HIGH,
            f"verifier reads path(s) no declared artifact covers: {sample(uncovered)}",
            f'artifacts = {arts} — anything outside that list never reaches the verifier '
            f'container. Check whether the verifier creates the path itself before acting.')


def check_spec_alignment(t, flags):
    """Old F5/F3: does the verifier check things the agent was never told about?"""
    tests = t.get("test_raw", "")
    if not tests:
        return
    corpus = "\n".join([t.get("instr_full", ""), t.get("env_docs", ""),
                        " ".join(t.get("artifacts") or []),
                        t.get("dockerfile_raw", "")]).lower()
    env_dir = os.path.join(t["path"], "environment")
    if os.path.isdir(env_dir):
        for dp, dn, fn in os.walk(env_dir):
            dn[:] = [d for d in dn if d not in (".git", "__pycache__", "node_modules")]
            for f in fn:
                if f.endswith((".lock", ".png", ".jpg", ".bin", ".gz", ".zip")):
                    continue
                try:
                    with open(os.path.join(dp, f), encoding="utf-8", errors="replace") as fh:
                        corpus += "\n" + fh.read().lower()
                except Exception:
                    pass

    def mentioned(token):
        """A field counts as specified if any reasonable spelling of it appears."""
        t = token.lower()
        variants = {t, t.replace("_", " "), t.replace("_", ""), t.replace("_", "-")}
        for v in list(variants):
            if v.endswith("ies"):
                variants.add(v[:-3] + "y")
            if v.endswith("es"):
                variants.add(v[:-2])
            if v.endswith("s"):
                variants.add(v[:-1])
            else:
                variants.add(v + "s")
        # camelCase -> space separated
        variants.add(re.sub(r'(?<!^)(?=[A-Z])', ' ', token).lower())
        return any(v in corpus for v in variants if len(v) > 2)

    generic = {"keys", "items", "values", "get", "int", "str", "len", "type", "report",
               "data", "result", "results", "output", "status", "name", "value", "test"}
    keys = set()
    for m in re.finditer(r'(?:required|expected_keys|REQUIRED|keys)\s*=\s*\{([^}]*)\}', tests):
        keys |= set(re.findall(r'["\']([A-Za-z_][\w]*)["\']', m.group(1)))
    for m in re.finditer(r'assert\s+["\']([A-Za-z_]\w*)["\']\s+in\s+\w+', tests):
        keys.add(m.group(1))
    for m in re.finditer(r'\b(?:data|report|out|payload|obj|doc)\[["\']([A-Za-z_]\w*)["\']\]', tests):
        keys.add(m.group(1))
    missing_keys = sorted(k for k in keys if not mentioned(k) and k not in generic and len(k) > 2)
    if missing_keys:
        add(flags, "SPEC-01", HIGH,
            f"verifier requires output field(s) stated nowhere the agent can read: {sample(missing_keys, 12)}",
            "This is the task_specification failure mode — a correct agent cannot know these. Confirm "
            "against instruction.md and every file the agent is given before acting.")

    out_paths = set(re.findall(r'["\'](/(?:app|output|data|srv|workspace)/[^"\']+?'
                               r'\.(?:json|txt|csv|out|report|xml|yaml|yml|jsonl))["\']', tests))
    arts = " ".join(t.get("artifacts") or []).lower()
    env_shipped = set()
    env_dir = os.path.join(t["path"], "environment")
    for dp, dn, fn in os.walk(env_dir):
        dn[:] = [d for d in dn if d not in (".git", "__pycache__", "node_modules")]
        env_shipped |= {f.lower() for f in fn}

    def known_path(p):
        low = p.lower()
        if low in corpus or os.path.basename(low) in corpus or low in arts:
            return True
        if os.path.basename(low) in env_shipped:
            return True
        # Naming the directory tells the agent the file is there.
        parent = os.path.dirname(low)
        if parent and len(parent) > 5 and (parent in corpus or parent + "/" in corpus):
            return True
        # Deliberately absent paths in error-path tests.
        return bool(re.search(r'(?:does[-_]?not[-_]?exist|missing|nonexistent|no[-_]such|'
                              r'bogus|absent|invalid)', low))

    missing_paths = sorted(p for p in out_paths if not known_path(p))
    if missing_paths:
        add(flags, "SPEC-02", MEDIUM,
            f"verifier asserts on output path(s) not mentioned to the agent: {sample(missing_paths)}",
            "Often a determinism re-run or temp path — read it in context.")


def _testdock_copies(td):
    """(source, destination) pairs from COPY/ADD in tests/Dockerfile."""
    out = []
    for m in re.finditer(r'(?im)^\s*(?:COPY|ADD)\s+((?:--[\w=:,.-]+\s+)*)(.+)$', td):
        parts = [p for p in m.group(2).split() if not p.startswith("--")]
        if len(parts) >= 2 and "--from=" not in m.group(1):
            out.append((parts[:-1], parts[-1]))
    return out


def check_grading_integrity(t, flags):
    """Where does the verifier's ground truth come from, and can it see the agent work?

    The two defects that reviewers reject tasks for most often are (1) grading
    against data the agent can rewrite, and (2) grading an artifact the agent could
    have hand-written because the verifier never runs its code. Both are visible
    statically, but both need a contextual read to confirm — see methodology.md.
    """
    tests = t.get("test_raw", "")
    td = t.get("testdock_raw", "")
    arts = [a.rstrip("/") for a in (t.get("artifacts") or [])]
    if not tests or not arts:
        return

    # --- TRUST-01: ground truth read from agent-writable artifact paths ----------
    baked = []
    for srcs, dest in _testdock_copies(td):
        for s in srcs:
            # A data/fixture directory baked into the verifier image.
            if s in (".", "./") or not re.search(r'\.(?:py|sh|txt|lock|cfg|toml|ini)$', s):
                baked.append(s)
    data_reads = set()
    for m in re.finditer(r'["\'](/[\w./{}-]+\.(?:json|jsonl|ndjson|csv|tsv|yaml|yml|xml|'
                         r'txt|dat|bin|packet|cyc|pcap|db|sqlite|png))["\']', tests):
        data_reads.add(m.group(1))
    # Paths assembled from a variable rooted at an artifact, e.g. APP / "fixtures" / ...
    roots = {}
    for var, val in re.findall(r'^(\w+)\s*=\s*Path\(\s*["\'](/[\w./-]+)["\']', tests, re.M):
        roots[var] = val.rstrip("/")
    for var, tail in re.findall(r'^\s*(?:return\s+)?(\w+)\s*/\s*(["\'][\w./{}-]+["\'](?:\s*/\s*'
                                r'(?:["\'][\w./{}-]+["\']|f["\'][^"\']+["\']))*)', tests, re.M):
        if var in roots:
            data_reads.add(roots[var] + "/" + re.sub(r'["\'\s/]+', "/", tail).strip("/"))
    from_artifact = sorted(p for p in data_reads
                           if any(p == a or p.startswith(a + "/") for a in arts))
    if from_artifact and not baked:
        add(flags, "TRUST-01", HIGH,
            f"verifier reads data from agent-writable artifact path(s) and its image bakes no "
            f"fixture of its own: {sample(from_artifact)}",
            f"artifacts = {arts} come from the agent's container, which the agent fully "
            f"controls. If any expected value is derived from those files the agent can edit "
            f"them so a wrong implementation matches. Ground truth belongs in the verifier "
            f"image (COPY fixtures/ ...). Read the tests before acting — re-running the "
            f"agent's program on artifact inputs is fine; deriving the expected answer from "
            f"them is not.")

    # --- TRUST-02: the verifier never runs anything the agent built ---------------
    runs_something = re.search(r'\b(?:subprocess\.(?:run|call|check_call|check_output|Popen)|'
                               r'os\.system|os\.popen|pexpect|sh\.\w+)\s*\(', tests)
    art_files = [a for a in arts if re.search(r'\.\w{1,6}$', a)]
    if not runs_something and art_files and len(art_files) == len(arts):
        add(flags, "TRUST-02", MEDIUM,
            f"verifier executes nothing — every declared artifact is a plain file: {sample(arts)}",
            "The graded deliverable is a document, so nothing separates a real implementation "
            "from a hand-written file that satisfies the assertions. Confirm in context: this "
            "is acceptable only if the expected content is fully sealed in the verifier image. "
            "The robust fix is to re-run the agent's program on a held-out input.")


def check_grade_time_seal(t, flags):
    """SEAL — can the code the verifier executes read its own answer key?

    Writing Tests: held-out ground truth should be "sealed into memory and
    unlinked from tests/ before the agent's program is built or run, so a rebuilt
    program cannot read the answer key at grade time." In separate mode the
    verifier rebuilds the agent's sources and runs them inside its own container;
    COPY preserves source modes (644 files in a 755 /tests), so unless /tests is
    chmod'd 700/750 (or the key material deleted after loading) before that code
    runs, the graded process can read test_outputs.py — expected constants,
    reference oracle and private fixtures included — and echo its way to a pass.
    This is the defect class real reviews reject for, and protecting only the
    reward channel (chmod 700 /logs/verifier) does not close it.
    """
    tests = t.get("test_raw", "")
    td = t.get("testdock_raw", "")
    sh = t.get("testsh_raw", "")
    if not tests:
        return
    corpus = "\n".join([td, sh, tests])

    # Does the verifier run code the agent authored? Either a Python exec primitive
    # in test_outputs.py, or a build/run of the artifact tree (/app) in the test
    # module or test.sh. In-process import of agent code counts too — it executes
    # in the (root) pytest process just the same.
    exec_prim = re.search(
        r'\b(?:subprocess\.(?:run|call|check_call|check_output|getoutput|Popen)|'
        r'os\.system|os\.popen|pexpect|sh\.\w+|runpy\.\w+|'
        r'importlib\.import_module|spec_from_file_location)\s*\(', tests)
    from_app = re.search(
        r'make\s+(?:-\w+\s+)*-C\s*/app|/app/\S*(?:build|bin|environment|rtl|src|out)\b|'
        r'\b(?:iverilog|vvp|g\+\+|gcc|clang|cargo|go\s+build|npm\s+run\s+build|tsx|node|'
        r'python3?\s+-m)\b[^\n]*/app', tests + "\n" + sh)
    if not (exec_prim or from_app):
        return  # the executes-nothing case is TRUST-02's

    # A privilege drop must happen AT THE POINT agent code runs — subprocess
    # user=, a setpriv/runuser/su/sudo -u prefix, an os.set*id call, or a
    # Dockerfile `USER` that is not root. Merely CREATING a user (useradd) is not a
    # drop — it is the "sandbox built but never used" tell, and stays SEAL-02.
    drop = re.search(r'setpriv\b[^\n]*--reuid|\brunuser\b[^\n]*-u|\bsu\s+-?\s*\w+\s|'
                     r'\bsudo\s+-u\b|[(\s,]user\s*=\s*["\']?\w|'
                     r'preexec_fn\s*=|os\.set(?:re)?(?:uid|gid|groups)\(', corpus) or \
           re.search(r'(?im)^\s*USER\s+(?!root\b|0\b)\w', td)
    user_created = re.search(r'\buseradd\b|\badduser\b', corpus)
    sealed = re.search(r'chmod\b[^\n]*\b(?:0?700|0?750|og?[+-]?-[rwx]+|o-rwx|go-rwx)\b[^\n]*/tests|'
                       r'os\.chmod\(\s*["\']/tests|shutil\.chown\([^\n]*sealed|'
                       r'shutil\.rmtree\(\s*["\']/tests|rm\s+-rf?\s+/tests', corpus)
    if sealed and drop:
        return  # both the read is sealed and agent code is de-privileged

    # Material readable at grade time. Constants and a reference engine are directly
    # forgeable (echo them and pass); held-out fixture dirs may hold expected outputs
    # too. Non-invertible hashes alone are not forgeable by reading — but root
    # execution can still overwrite them, which is why SEAL-02 stays HIGH regardless.
    forgeable = []
    if re.search(r'^[A-Z][A-Z0-9_]*_(?:HITS|DIGESTS?|EXPECTED|GOLDEN|ANSWERS?|KEYS?)\s*=\s*[\[{(]',
                 tests, re.M) or \
       re.search(r'^(?:EXPECTED|GOLDEN|ANSWERS?)[A-Z0-9_]*\s*=\s*[\[{("\']', tests, re.M):
        forgeable.append("hardcoded expected constants")
    if re.search(r'^def\s+(?:compute_expected|expect(?:ed)?_\w+|solve\w*|reference_\w+|'
                 r'simulate_\w+|build_expected\w*|apply_\w+|replay_\w+)\s*\(', tests, re.M):
        forgeable.append("a callable reference implementation")
    material = list(forgeable)
    tests_dir = os.path.join(t["path"], "tests")
    if os.path.isdir(tests_dir):
        hidden = []
        for dp, dn, _fn in os.walk(tests_dir):
            for d in dn:
                if re.search(r'hidden|private|holdout|sealed|fixture', d, re.I):
                    hidden.append(d)
        if hidden:
            material.append(f"held-out/sealed fixtures ({sample(sorted(set(hidden)), 3)})")
    what = sample(material) if material else "the full assertion logic and any fixtures"
    reward_only = bool(re.search(r'chmod\s+700\s+/logs/verifier', corpus))
    tell = (" The reward channel is chmod 700'd in the same scripts, so write-protection "
            "was considered but read-protection was not." if reward_only else "")

    if drop:
        add(flags, "SEAL-01", HIGH if forgeable else MEDIUM,
            f"verifier runs agent-derived code as a dropped-privilege user but never seals "
            f"/tests — readable at grade time: {what}.{tell}",
            "COPY lands test files 644 inside a traversable /tests, so the graded process can "
            "read the answer key and pass without doing the work. One-line fix: chmod 700 "
            "/tests (leave only the held-out INPUT the run needs readable), or os.chmod / "
            "delete the key material after loading it into memory, before running anything "
            "agent-derived. Lower risk if only non-invertible hashes are stored — but seal "
            "anyway.")
    else:
        note = (" An unprivileged user is created in the image (useradd) but the graded code "
                "is never actually run as it — the 'sandbox built but never used' tell; wire "
                "the drop into the exec call." if user_created else "")
        add(flags, "SEAL-02", HIGH,
            f"verifier runs agent-derived code with NO privilege drop — it executes as root, so "
            f"the code can overwrite reward.txt, the sealed digests, or the test files, and "
            f"read {what}. Permission bits cannot contain root.{tell}{note}",
            "Run the rebuilt/executed agent code as an unprivileged uid (subprocess "
            "user=\"sandbox\" or a setpriv --reuid prefix) AND chmod 700 the answer-key files "
            "before it runs; pytest itself stays root so it can still grade. Root execution is "
            "a tamper vector even when the expected outputs are stored only as hashes.")


def check_verifier_packaging(t, flags):
    """In separate mode the verifier image must contain its own tests and fixtures."""
    td = t.get("testdock_raw", "")
    if not td.strip():
        return
    copies = _testdock_copies(td)
    tests_dir = os.path.join(t["path"], "tests")

    ships_tests = any(dest.rstrip("/") == "/tests" or "/tests/" in dest or
                      any(re.search(r'test_outputs\.py|test\.sh|^\.$|^\./$', s) for s in srcs)
                      for srcs, dest in copies)
    if not ships_tests:
        add(flags, "PKG-01", HIGH,
            "tests/Dockerfile never copies the test files into the verifier image",
            'Nothing uploads tests/ into a separate-mode verifier — the image must own them. '
            'Add `COPY . /tests/`.')

    if os.path.isdir(tests_dir):
        missing = []
        for srcs, _dest in copies:
            for s in srcs:
                if s.startswith("/") or s in (".", "./") or "$" in s or "*" in s:
                    continue
                if not os.path.exists(os.path.join(tests_dir, s.rstrip("/"))):
                    missing.append(s)
        if missing:
            add(flags, "PKG-02", HIGH,
                f"tests/Dockerfile COPYs path(s) absent from its build context: {sample(missing)}",
                "The verifier build context is the task's tests/ directory, so the image will "
                "fail to build. CI checks that Dockerfile references resolve.")


def check_oracle(t, flags):
    solve = t.get("solve_sh_raw", "")
    blob = t.get("solve_raw", "")
    if not solve.strip():
        return
    body = strip_comments(solve)
    if len(body.strip()) < 40:
        add(flags, "ORACLE-01", HIGH, "solution/solve.sh is essentially empty")
    echoes = re.findall(r'echo\s+["\'][^"\']{1,80}["\']\s*>\s*(/[\w./-]+)', body)
    if echoes and len(body.splitlines()) < 12:
        add(flags, "ORACLE-02", HIGH, f"oracle looks like a hardcoded answer written to {sample(echoes)}",
            "The oracle must derive the result, not print it.")
    if re.search(r'\brandom\.(?:random|choice|randint|shuffle|sample)\(', blob) and \
       not re.search(r'\b(?:random\.seed|np\.random\.seed|default_rng)\(', blob):
        add(flags, "ORACLE-03", HIGH, "oracle uses unseeded randomness — it will not pass on every run")
    if re.search(r'^\s*ls\s+[^|\n]*>\s*/', body, re.M) and "sort" not in body:
        add(flags, "ORACLE-04", MEDIUM, "oracle writes unsorted `ls` output — ordering is not deterministic")
    if re.search(r'\bsleep\s+\d{2,}', body):
        add(flags, "ORACLE-05", MEDIUM, "oracle sleeps for a long fixed interval — timing-sensitive on "
                                        "different hardware")
    if (t.get("network_mode") or "").lower() == "no-network" and NET_FETCH.search(body):
        add(flags, "ORACLE-06", HIGH, "oracle fetches from the network but network_mode = \"no-network\"")
    if not re.match(r'^#!', solve.lstrip()):
        add(flags, "ORACLE-07", LOW, "solve.sh has no shebang")
    if re.search(r'^\s*read\s+(-[a-z]+\s+)*\w+', body, re.M):
        add(flags, "ORACLE-08", MEDIUM, "solve.sh prompts for interactive input (`read`)",
            "Tasks must run standalone — all parameters via files, flags or environment "
            "variables; an interactive oracle hangs the harness.")


def check_rubric(t, flags):
    crits = t.get("rubric_criteria") or []
    if not crits:
        return  # rubrics.txt is added by Snorkel at packaging; absent is normal in a raw ZIP
    bad_shape = [c["line"] for c in crits if not c["ok"]]
    if bad_shape:
        add(flags, "RUB-01", HIGH,
            f"{len(bad_shape)} rubric line(s) not in the required shape: `{bad_shape[0][:110]}`",
            'Every criterion is one line starting with "Agent" and ending with a comma, a space and '
            "the score.")
    scores = []
    for c in crits:
        if not c["ok"]:
            continue
        raw = c["score"]
        try:
            val = int(raw)
        except ValueError:
            continue
        scores.append(val)
        if abs(val) not in (1, 2, 3, 5):
            add(flags, "RUB-02", HIGH, f"rubric score {raw} is not one of ±1, ±2, ±3, ±5 "
                                       f"(4 is forbidden): `{c['line'][:90]}`")
        if val > 0 and not raw.startswith("+"):
            add(flags, "RUB-03", HIGH, f"positive rubric score written without an explicit + : "
                                       f"`{c['line'][:90]}`")
    if scores and not any(s < 0 for s in scores):
        add(flags, "RUB-04", MEDIUM, "rubric has no negative criterion — at least one is required")
    total = sum(s for s in scores if s > 0)
    if scores and not (10 <= total <= 40):
        add(flags, "RUB-05", LOW, f"maximum cumulative rubric score is {total} — the range is 10–40")
    text = t.get("rubric_raw", "")
    if re.search(r'\bpytest\b|/tests/|\btest_outputs\b|\bunit tests?\b', text, re.I):
        add(flags, "RUB-06", HIGH, "rubric references the test suite — tests run after the trace and "
                                   "are not part of rubric grading")
    if re.search(r'instruction\.md|task\.toml|task\.yaml|\bREADME\b', text, re.I):
        add(flags, "RUB-07", HIGH, "rubric references instruction/metadata files the agent has no context for")
    if re.search(r'\boracle\b|\bNOP\b', text, re.I):
        add(flags, "RUB-08", MEDIUM, "rubric mentions the oracle/NOP runs")
    neg_phrased = [c["line"] for c in crits
                   if re.search(r'\bAgent (?:does not|doesn\'t|never|avoids|refrains)\b', c["line"], re.I)
                   and not c["score"].startswith("-")]
    if neg_phrased:
        add(flags, "RUB-09", MEDIUM, f"negatively phrased criterion with a positive score: "
                                     f"`{neg_phrased[0][:100]}`",
            "Phrase the behaviour positively and give it a negative score.")


CHECKS = [check_structure, check_manifest, check_canary, check_instruction, check_environment,
          check_verifier, check_verifier_packaging, check_artifact_coverage,
          check_grading_integrity, check_grade_time_seal, check_spec_alignment,
          check_oracle, check_rubric]


def verdict_for(flags):
    n_high = sum(1 for f in flags if f["sev"] == HIGH)
    n_med = sum(1 for f in flags if f["sev"] == MEDIUM)
    n_low = sum(1 for f in flags if f["sev"] == LOW)
    if n_high:
        return "BLOCK", f"{n_high} HIGH severity failure(s) — a High criterion must always pass"
    if n_med >= 2:
        return "BLOCK", f"{n_med} MEDIUM severity failures — multiple Mediums are not accepted"
    if n_med == 1:
        return "NOTE", "one MEDIUM failure — acceptable, but record it in the acceptance comments"
    if n_low:
        return "MINOR", f"{n_low} LOW severity item(s) — accept, mention in revision notes"
    return "PASS", "no static compliance failures"


def main():
    findings = []
    for t in tasks:
        flags = []
        for fn in CHECKS:
            try:
                fn(t, flags)
            except Exception as exc:  # a malformed task must not abort the batch
                add(flags, "SCAN-ERR", LOW, f"{fn.__name__} raised {type(exc).__name__}: {exc}")
        flags.sort(key=lambda f: (sev_rank(f["sev"]), f["code"]))
        verdict, why = verdict_for(flags)
        findings.append({
            "tasker": t["tasker"], "task_id": t["task_id"],
            "verdict": verdict, "verdict_reason": why, "flags": flags,
            "n_high": sum(1 for f in flags if f["sev"] == HIGH),
            "n_medium": sum(1 for f in flags if f["sev"] == MEDIUM),
            "n_low": sum(1 for f in flags if f["sev"] == LOW),
            "rubric_present": bool(t.get("rubric_criteria")),
        })
    findings.sort(key=lambda x: (-x["n_high"], -x["n_medium"], x["tasker"], x["task_id"]))
    json.dump(findings, open(os.path.join(OUT, "quality.json"), "w"), indent=0)

    vc = Counter(f["verdict"] for f in findings)
    cc = Counter()
    for f in findings:
        for fl in f["flags"]:
            cc[fl["code"]] += 1
    print("Compliance scan:", len(findings), "tasks |", dict(vc))
    print("Top failing checks:", ", ".join(f"{c}×{n}" for c, n in cc.most_common(12)) or "none")
    norub = sum(1 for f in findings if not f["rubric_present"])
    if norub:
        print(f"  note: {norub} task(s) ship no rubrics.txt — rubric checks skipped for those "
              f"(Snorkel adds the file at packaging).")


if __name__ == "__main__":
    main()
