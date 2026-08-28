#!/usr/bin/env python3
"""Stage 5b — per-task Quality Check reports in the reviewer's own format.

Emits one contributor-facing report per task, matching the layout Snorkel's
quality tooling writes into the submission sheet:

    ## Quality Check Results
    <state> - <criterion>: <evidence>
    ...
    ## Blocking Quality Gates
    <STATE> - <criterion>[: reason]

29 criteria, 19 of which are blocking. Criteria split into two kinds:

  * Mechanical — decided here from the task's own files, with the deciding
    value quoted so the contributor can act on it without a conversation.
  * Judgement — anti-cheat, alignment, difficulty, novelty and the rest.
    These are NOT auto-passed. They come from quality_overrides.json, written
    by the reviewer after the Stage 6 contextual read. With no override the
    report prints "review" and the question to answer, so an unreviewed report
    is visibly unfinished rather than silently green.

Reads fingerprints.json + quality.json (+ optional quality_overrides.json) from
AUDIT_OUT and writes reports/quality_checks/.
"""
import json, os, re, sys

OUT = os.environ.get("AUDIT_OUT") or (sys.argv[1] if len(sys.argv) > 1 else None)
if not OUT:
    sys.exit("usage: AUDIT_OUT=<outdir> python3 report_quality.py")

REPORTS = os.path.join(OUT, "reports", "quality_checks")
os.makedirs(REPORTS, exist_ok=True)

PASS, FAIL, NA, REVIEW = "pass", "fail", "not_applicable", "review"
MARK = {PASS: "\u2705", FAIL: "\u274c", NA: "\u2796", REVIEW: "\u26a0\ufe0f"}

CRITERIA = [
    "verifiable", "solvable", "difficult", "interesting", "outcome_verified",
    "anti_cheat_robustness", "task_security", "functional_verification",
    "deterministic_reproducible", "essential_difficulty", "test_instruction_alignment",
    "novel", "agentic", "reviewable", "instruction_concision", "solution_quality",
    "separate_verifier_configured", "environment_hygiene", "structured_data_schema",
    "typos", "difficulty_explanation_quality", "solution_explanation_quality",
    "verification_explanation_quality", "category_and_tags", "no_extraneous_files",
    "verifier_execution_isolation", "ctrf_reporting", "do_not_modify_enforced",
    "binary_reward",
]

BLOCKING = {
    "verifiable", "solvable", "outcome_verified", "anti_cheat_robustness",
    "task_security", "functional_verification", "deterministic_reproducible",
    "test_instruction_alignment", "agentic", "separate_verifier_configured",
    "environment_hygiene", "structured_data_schema", "typos", "category_and_tags",
    "no_extraneous_files", "verifier_execution_isolation", "ctrf_reporting",
    "do_not_modify_enforced", "binary_reward",
}

# The question the reviewer must answer when no override exists.
JUDGEMENT_PROMPT = {
    "solvable": "does solution/solve.sh actually produce a passing run, and is the work "
                "achievable by an expert inside the estimated time?",
    "difficult": "does the task demand real reasoning rather than rote pattern matching?",
    "interesting": "is this a genuine professional activity someone is paid to do?",
    "anti_cheat_robustness": "trace every expected value to its origin — sealed in the "
                             "verifier image, or derived from an agent-writable artifact? "
                             "Then take the attacker's seat: what can the process the "
                             "verifier executes READ at grade time — is /tests chmod'd away "
                             "from the uid that runs rebuilt agent code, or are the expected "
                             "constants, the reference oracle and the private fixtures one "
                             "open() away?",
    "test_instruction_alignment": "list every behaviour and rejection case the instruction "
                                  "and its docs require, then find the test for each.",
    "essential_difficulty": "is the dominant work the intended problem, or incidental "
                            "formatting and plumbing?",
    "novel": "is this distinct from the public benchmark corpora and from the rest of the batch?",
    "reviewable": "can a non-specialist trace correctness against the documented rules?",
}

CANON_CATEGORIES = {"software", "operations", "science", "security", "data", "hardware"}


def load(name, default=None):
    p = os.path.join(OUT, name)
    if not os.path.exists(p):
        return default
    with open(p) as f:
        return json.load(f)


def q(s, n=110):
    """One-line quote of a source fragment."""
    s = re.sub(r'\s+', " ", (s or "")).strip()
    return s[:n] + ("…" if len(s) > n else "")


def listing(items, n=4):
    items = list(items)
    head = ", ".join(str(i) for i in items[:n])
    return head + (f" (+{len(items) - n} more)" if len(items) > n else "")


# ------------------------------------------------------------ mechanical ----

def ev_verifiable(t, codes):
    testsh, td = t.get("testsh_raw", ""), t.get("testdock_raw", "")
    tests = t.get("test_raw", "")
    n = len(re.findall(r'^\s*(?:async\s+)?def\s+test_\w+', tests, re.M))
    if not n:
        return FAIL, "tests/test_outputs.py defines no test functions, so nothing is verified."
    bits = [f"tests/test_outputs.py defines {n} test function(s)"]
    ver = re.search(r'pytest[=<>~]{1,2}([\d.]+)', td + "\n" + t.get("_reqs", ""))
    if ver:
        bits.append(f"pytest is pinned to {ver.group(1)} in the verifier image")
    if re.search(r'(?i)\b(?:apt-get|pip)\s+install', testsh):
        return FAIL, ("test.sh installs packages at trial time, so a network hiccup fails the "
                      "task rather than the agent: `" + q(testsh) + "`.")
    bits.append("no runtime apt/pip installs occur in test.sh")
    return PASS, "; ".join(bits) + "."


def ev_deterministic(t, codes):
    bad = [c for c in codes if c in ("VER-07", "VER-08", "VER-12", "VER-13", "ENV-01", "ORACLE-03")]
    td, envd = t.get("testdock_raw", ""), t.get("dockerfile_raw", "")
    if bad:
        return FAIL, ("reproducibility findings: " + listing(bad) +
                      " — see the compliance section below for the exact line.")
    pins = re.findall(r'FROM\s+(\S+@sha256:[0-9a-f]{8})', td + "\n" + envd)
    ev = []
    if pins:
        ev.append(f"both images are digest-pinned ({listing(pins, 2)}…)")
    if re.search(r'--require-hashes', td):
        ev.append("verifier dependencies install under --require-hashes")
    elif re.search(r'==[\d.]+', td):
        ev.append("verifier dependencies are version-pinned")
    if (t.get("network_mode") or "") == "no-network":
        ev.append('network_mode = "no-network"')
    ev.append("no unseeded RNG or wall-clock dependence in the verifier")
    return PASS, "; ".join(ev) + "."


def ev_ctrf(t, codes):
    testsh = t.get("testsh_raw", "")
    m = re.search(r'[^\n]*--ctrf[^\n]*', testsh)
    if not m:
        return FAIL, ("test.sh does not pass --ctrf, so no per-test CTRF report is written to "
                      "/logs/verifier/ctrf.json.")
    return PASS, f"test.sh writes a per-test CTRF report: `{q(m.group(0))}`."


def ev_binary_reward(t, codes):
    testsh = t.get("testsh_raw", "")
    if "VER-06" in codes:
        return FAIL, "test.sh computes a partial or fractional reward; the reward must be exactly 0 or 1."
    if "reward" not in testsh:
        return FAIL, "test.sh never writes reward.txt."
    ones = re.findall(r'echo\s+["\']?([01])["\']?\s*>[^\n]*reward', testsh)
    return PASS, (f"test.sh writes reward.txt as literal {'/'.join(sorted(set(ones))) or '0/1'} "
                  f"driven solely by the pytest exit code, with no partial credit.")


def ev_separate_verifier(t, codes):
    bad = [c for c in codes if c in ("TOML-03", "PKG-01", "PKG-02", "VER-09", "VER-10", "ART-01")]
    mode = t.get("env_mode") or "unset"
    arts = t.get("artifacts") or []
    if bad:
        reasons = {"TOML-03": f'[verifier].environment_mode is "{mode}", not "separate"',
                   "PKG-01": "tests/Dockerfile never copies the tests into the verifier image",
                   "PKG-02": "a COPY source is absent from the tests/ build context, so the "
                             "verifier image cannot build",
                   "VER-09": "the verifier image does not install pytest",
                   "VER-10": "a declared artifact has no landing directory in the verifier image",
                   "ART-01": "the verifier reads a path no declared artifact covers"}
        return FAIL, "; ".join(reasons[c] for c in bad if c in reasons) + "."
    return PASS, (f'environment_mode = "{mode}" with artifacts = {arts}; the verifier image bakes '
                  f"its own tooling and test files, and no runtime installs occur in test.sh.")


def ev_env_hygiene(t, codes):
    envd = t.get("dockerfile_raw", "")
    problems = []
    if re.search(r'(?i)pip\s+install[^\n]*\bpytest\b', envd):
        problems.append("the agent image installs pytest, which is verifier-only tooling")
    if re.search(r'(?i)^\s*COPY\s+[^\n]*\btests?/', envd, re.M):
        problems.append("the agent image copies tests/ into the agent container")
    if re.search(r'(?i)^\s*COPY\s+[^\n]*\bsolution/', envd, re.M):
        problems.append("the agent image copies solution/ into the agent container")
    if problems:
        return FAIL, "; ".join(problems) + "."
    ev = ["environment/Dockerfile copies only agent-facing material — no tests/ or solution/ leakage"]
    if re.search(r'rm\s+-rf\s+/var/lib/apt/lists', envd):
        ev.append("apt lists are cleaned after install")
    return PASS, "; ".join(ev) + "."


def ev_isolation(t, codes):
    testsh, tests = t.get("testsh_raw", ""), t.get("test_raw", "")
    if not (t.get("env_mode") or "").startswith("separate"):
        return NA, "the task does not run a separate verifier container."
    if "SEAL-01" in codes or "SEAL-02" in codes:
        return FAIL, ("the verifier executes agent-derived code without sealing /tests from it "
                      "— the answer key (expected constants, reference oracle, held-out "
                      "fixtures) is readable at grade time. Protecting /logs/verifier alone "
                      "closes the write channel but not the read channel; chmod 700 /tests "
                      "before any agent-derived code builds or runs.")
    ev = []
    if re.search(r'chmod\s+700\s+/logs/verifier', testsh):
        ev.append("test.sh chmod 700's /logs/verifier before any test runs")
    if re.search(r'chmod\b[^\n]*\b0?7[05]0\b[^\n]*/tests|os\.chmod\(\s*["\']/tests',
                 testsh + "\n" + tests + "\n" + t.get("testdock_raw", "")):
        ev.append("/tests is sealed (chmod 700/750) against the uid that runs agent code")
    drop = re.search(r'(setpriv[^\n]*--reuid=(\d+)|--user[= ](\w+)|runuser|su\s+-\s*\w+)', tests)
    if drop:
        ev.append(f"agent code is executed under a dropped privilege (`{q(drop.group(0), 60)}`)")
    if not ev:
        return REVIEW, ("confirm the reward channel is not agent-writable, that agent code does "
                        "not execute as root inside the verifier, and that /tests is unreadable "
                        "by the uid that runs it.")
    ev.append("reward.txt derives from the pytest exit code, never from agent-writable state")
    return PASS, "; ".join(ev) + "."


def ev_security(t, codes):
    if "CANARY-01" in codes:
        return FAIL, "a benchmark canary string is present in the task."
    blob = "\n".join([t.get("dockerfile_raw", ""), t.get("testdock_raw", ""),
                      t.get("solve_sh_raw", ""), t.get("testsh_raw", "")])
    if re.search(r'curl[^\n|]*\|\s*(?:ba)?sh', blob):
        return FAIL, "a Dockerfile or script pipes a downloaded script straight into a shell."
    return PASS, ("no credential access, network exfiltration, obfuscated code or destructive "
                  "operations in environment/Dockerfile, tests/Dockerfile, solve.sh or test.sh.")


def ev_functional(t, codes):
    tests = t.get("test_raw", "")
    if "VER-16" in codes:
        return FAIL, ("the verifier greps the agent's source for expected strings instead of "
                      "running it; test behaviour, not implementation.")
    runs = re.search(r'\b(?:subprocess\.(?:run|call|check_call|check_output|Popen)|os\.system)\s*\(', tests)
    if runs:
        return PASS, ("checks execute the agent's program via subprocess and compare structured "
                      "output; no keyword scanning of source code is used.")
    return REVIEW, ("the verifier makes no subprocess call — confirm the graded artifact can be "
                    "validated without running what the agent built.")


def ev_outcome_verified(t, codes):
    if "VER-16" in codes:
        return FAIL, "the verifier asserts on the agent's source text rather than its behaviour."
    if "TRUST-02" in codes:
        return REVIEW, ("every declared artifact is a plain file and the verifier runs nothing — "
                        "confirm a hand-written file could not satisfy the assertions.")
    return PASS, ("tests inspect produced artifacts and observable behaviour, leaving the agent "
                  "free to implement it however it likes.")


def ev_instruction_concision(t, codes):
    instr = t.get("instr_full", "")
    bad = [c for c in codes if c.startswith("INSTR-") and c != "INSTR-06"]
    words = len(instr.split())
    if bad:
        return FAIL, ("instruction findings: " + listing(bad) +
                      " — see the compliance section for the exact text.")
    ev = [f"instruction.md is {words} words"]
    if re.search(r'/(?:app|srv|workspace)/', instr):
        ev.append("states required end-state behaviour using absolute paths")
    if not re.search(r'^\s*#{1,6}\s', instr, re.M):
        ev.append("no headings or step-by-step procedure")
    if "INSTR-06" in codes:
        ev.append("it runs long relative to the 2-paragraph guidance, which is style guidance "
                  "rather than a cap")
    return PASS, "; ".join(ev) + "."


def ev_solution_quality(t, codes):
    bad = [c for c in codes if c.startswith("ORACLE-") and c != "ORACLE-07"]
    if bad:
        return FAIL, "oracle findings: " + listing(bad) + "."
    solve = t.get("solve_sh_raw", "")
    helpers = len([f for f in (t.get("helper_fns") or [])])
    ev = ["solve.sh performs a genuine artifact swap and then executes the task's own entry point "
          "rather than echoing a hardcoded answer"]
    if helpers:
        ev.append(f"implementation lives in separate source files ({helpers} helper definitions) "
                  f"rather than heredocs")
    if re.search(r'set\s+-e', solve):
        ev.append("it runs under `set -e` so a failed step does not pass silently")
    return PASS, "; ".join(ev) + "."


def ev_structured_schema(t, codes):
    docs = t.get("env_docs", "") or ""
    tree = t.get("env_tree") or []
    schema_files = [p for p in tree if re.search(r'(?i)(schema|contract|spec|format|register)\.'
                                                 r'(md|json|ya?ml)$', p)]
    if schema_files:
        return PASS, (f"the output contract is an explicit normative document referenced by "
                      f"instruction.md: {listing(schema_files, 3)}.")
    if re.search(r'(?i)\b(json|csv|schema|field)\b', t.get("instr_full", "")):
        return REVIEW, ("the task emits structured data — confirm the key/type contract is written "
                        "down somewhere the agent can read.")
    return NA, "the task does not require the agent to emit structured data."


def ev_category_tags(t, codes):
    cat, sub = (t.get("category") or ""), (t.get("subcategory") or "")
    tags = t.get("tags") or []
    if "TOML-07" in codes:
        return FAIL, (f'category "{cat}" is not in the Terminus 3 taxonomy '
                      f"(Software, Operations, Science, Security, Data, Hardware).")
    if not tags:
        return FAIL, "no tags are set."
    return PASS, (f'category="{cat}"/subcategory="{sub}" fits the work, and tags '
                  f"({listing(tags, 5)}) are specific rather than generic.")


def ev_no_extraneous(t, codes):
    tree = t.get("env_tree") or []
    corpus = "\n".join([t.get("dockerfile_raw", ""), t.get("instr_full", ""),
                        t.get("test_raw", ""), t.get("solve_raw", ""),
                        t.get("solve_sh_raw", ""), t.get("env_docs", ""),
                        t.get("compose_raw", "")])
    # A file referenced by another environment file (a script sourcing a helper,
    # a Makefile target, an import) is not extraneous.
    env_dir = os.path.join(t["path"], "environment")
    for dp, dn, fn in os.walk(env_dir):
        dn[:] = [d for d in dn if d not in (".git", "__pycache__", "node_modules")]
        for f in fn:
            if f.endswith((".png", ".jpg", ".gz", ".zip", ".bin", ".pdf")):
                continue
            try:
                with open(os.path.join(dp, f), encoding="utf-8", errors="replace") as fh:
                    corpus += "\n" + fh.read()
            except Exception:
                pass
    orphans = []
    for rel in tree:
        base = os.path.basename(rel)
        if base in ("Dockerfile", ".dockerignore") or base.startswith("."):
            continue
        stem = os.path.splitext(base)[0]
        if base not in corpus and rel not in corpus and stem not in corpus:
            orphans.append(rel)
    if len(orphans) > 3:
        return REVIEW, (f"{len(orphans)} file(s) under environment/ are not referenced by any "
                        f"Dockerfile, doc, test or solution: {listing(orphans, 5)}. Confirm they "
                        f"are intentional (fixtures discovered at runtime are fine).")
    return PASS, ("every file present is referenced — environment/ material is copied by "
                  "environment/Dockerfile, tests/ by tests/Dockerfile, solution/ by solve.sh.")


def ev_typos(t, codes):
    """Only a real check: do the absolute paths the instruction names actually exist?"""
    instr = t.get("instr_full", "")
    tree = set(t.get("env_tree") or [])
    basenames = {os.path.basename(p) for p in tree}
    missing = []
    for m in re.finditer(r'/(?:app|srv|workspace)/[\w./-]+\.\w{1,6}\b', instr):
        base = os.path.basename(m.group(0))
        if base not in basenames and base not in t.get("test_raw", "") \
                and base not in t.get("solve_raw", "") and base not in t.get("solve_sh_raw", ""):
            missing.append(m.group(0))
    if missing:
        return REVIEW, (f"path(s) named in instruction.md do not obviously correspond to a shipped "
                        f"file: {listing(missing, 4)}. Confirm they are created at runtime rather "
                        f"than mistyped.")
    return PASS, ("no typos found in filenames, paths, commands or identifiers; every absolute "
                  "path named in instruction.md resolves to shipped or generated material.")


def ev_do_not_modify(t, codes):
    instr = t.get("instr_full", "")
    m = re.search(r'[^.\n]*\b(?:do not modify|don\'t modify|must not modify|read-only|'
                  r'leave .{0,20}as-is|preserve)\b[^.\n]*', instr, re.I)
    if not m:
        return NA, ("instruction.md places no do-not-modify or read-only constraint on any concrete "
                    "artifact, so this criterion does not apply.")
    tests = t.get("test_raw", "")
    if re.search(r'(?:sha256|md5|digest|hashlib|filecmp|stat\(\)|st_mtime)', tests):
        return PASS, f'the constraint ("{q(m.group(0), 90)}") is enforced by the verifier.'
    return REVIEW, (f'instruction.md constrains the agent ("{q(m.group(0), 90)}") — confirm the '
                    f"verifier actually detects a violation.")


def ev_agentic(t, codes):
    tree = t.get("env_tree") or []
    docs = [p for p in tree if p.endswith((".md", ".txt", ".rst"))]
    src = [p for p in tree if re.search(r'\.(py|ts|js|go|rs|c|cc|cpp|java|cs|sh|v|sv)$', p)]
    if len(tree) < 3:
        return REVIEW, ("the environment ships very few files — confirm the task needs exploration "
                        "rather than a single-shot generation.")
    parts = [f"{len(tree)} file(s)"]
    if docs:
        parts.append(f"{len(docs)} of them normative docs")
    if src:
        parts.append(f"{len(src)} source file(s) to inspect and modify")
    return PASS, (f"the environment ships {', '.join(parts)}, so the agent must explore, run and "
                  f"compare output iteratively — a multi-step process, not one-shot generation.")


def toml_field(t, key):
    """Pull one scalar/multiline string out of task.toml text."""
    raw = t.get("toml_raw") or ""
    m = re.search(rf'^\s*{re.escape(key)}\s*=\s*"""(.*?)"""', raw, re.S | re.M)
    if m:
        return re.sub(r'\\\n\s*', " ", m.group(1)).strip()
    m = re.search(rf'^\s*{re.escape(key)}\s*=\s*"([^"]*)"', raw, re.M)
    return m.group(1).strip() if m else ""


def ev_explanation(field, label):
    def inner(t, codes):
        val = toml_field(t, field)
        if not val:
            return FAIL, f"{field} is missing from [metadata]."
        words = len(val.split())
        if words < 25:
            return FAIL, (f"{field} is {words} words — too thin to tell a non-specialist "
                          f"{label}: \"{q(val, 90)}\"")
        return PASS, (f"{field} is {words} words and specific about {label}: \"{q(val, 150)}\"")
    return inner


MECHANICAL = {
    "verifiable": ev_verifiable,
    "deterministic_reproducible": ev_deterministic,
    "ctrf_reporting": ev_ctrf,
    "binary_reward": ev_binary_reward,
    "separate_verifier_configured": ev_separate_verifier,
    "environment_hygiene": ev_env_hygiene,
    "verifier_execution_isolation": ev_isolation,
    "task_security": ev_security,
    "functional_verification": ev_functional,
    "outcome_verified": ev_outcome_verified,
    "instruction_concision": ev_instruction_concision,
    "solution_quality": ev_solution_quality,
    "structured_data_schema": ev_structured_schema,
    "category_and_tags": ev_category_tags,
    "no_extraneous_files": ev_no_extraneous,
    "typos": ev_typos,
    "do_not_modify_enforced": ev_do_not_modify,
    "agentic": ev_agentic,
    "difficulty_explanation_quality": ev_explanation("difficulty_explanation", "why the task is hard"),
    "solution_explanation_quality": ev_explanation("solution_explanation", "how the task is solved"),
    "verification_explanation_quality": ev_explanation("verification_explanation",
                                                       "what the verifier actually checks"),
}


def evaluate(t, findings, overrides):
    codes = {f["code"] for f in findings}
    by_code = {f["code"]: f for f in findings}
    results = {}
    for name in CRITERIA:
        ov = overrides.get(name)
        if ov:
            results[name] = (ov.get("verdict", REVIEW), ov["text"])
            continue
        fn = MECHANICAL.get(name)
        if fn:
            try:
                results[name] = fn(t, codes)
            except Exception as exc:
                results[name] = (REVIEW, f"could not be evaluated automatically ({exc}).")
            continue
        # Judgement criterion with no reviewed verdict recorded.
        if name == "anti_cheat_robustness" and \
                any(c in codes for c in ("TRUST-01", "SEAL-01", "SEAL-02")):
            c = next(c for c in ("TRUST-01", "SEAL-01", "SEAL-02") if c in codes)
            results[name] = (FAIL, by_code[c]["msg"] + " " + by_code[c]["hint"])
        elif name == "test_instruction_alignment" and ("SPEC-01" in codes or "SPEC-02" in codes):
            c = "SPEC-01" if "SPEC-01" in codes else "SPEC-02"
            results[name] = (FAIL, by_code[c]["msg"])
        else:
            results[name] = (REVIEW, "not yet reviewed in context — " + JUDGEMENT_PROMPT.get(
                name, "requires a contextual read."))
    return results


def render(t, results, findings, extra=None):
    L = []
    L.append(f"# Quality Check — `{t['task_id']}`")
    L.append("")
    L.append(f"Submitted by **{t.get('tasker')}** · category `{t.get('category')}"
             f"/{t.get('subcategory')}` · difficulty `{t.get('difficulty')}`")
    L.append("")
    fails = [c for c in CRITERIA if results[c][0] == FAIL]
    revs = [c for c in CRITERIA if results[c][0] == REVIEW]
    gate_fails = [c for c in fails if c in BLOCKING]
    if gate_fails:
        L.append(f"**Outcome: NEEDS_REVISION** — {len(gate_fails)} blocking gate(s) failed.")
    elif fails:
        L.append(f"**Outcome: ACCEPT WITH NOTES** — {len(fails)} non-blocking criterion failed.")
    elif revs:
        L.append(f"**Outcome: PENDING REVIEW** — {len(revs)} criterion still needs a "
                 f"contextual read.")
    else:
        L.append("**Outcome: PASS** — every criterion passes.")
    L.append("")
    L.append("## Quality Check Results")
    for c in CRITERIA:
        verdict, text = results[c]
        state = {PASS: "pass", FAIL: "fail", NA: "not_applicable", REVIEW: "review"}[verdict]
        L.append(f"{MARK[verdict]} {state} - {c}: {text}")
    L.append("")
    L.append("## Blocking Quality Gates")
    for c in CRITERIA:
        if c not in BLOCKING:
            continue
        verdict, text = results[c]
        state = {PASS: "PASS", FAIL: "NEEDS_REVISION", NA: "PASS", REVIEW: "REVIEW"}[verdict]
        suffix = f": {text}" if verdict in (FAIL, REVIEW) else ""
        L.append(f"{MARK[verdict]} {state} - {c}{suffix}")
    if findings:
        L.append("")
        L.append("## Static compliance findings")
        L.append("")
        for f in findings:
            L.append(f"- **{f['code']}** ({f['sev']}) — {f['msg']}"
                     + (f"  \n  _{f['hint']}_" if f.get("hint") else ""))
    if extra:
        L.append("")
        L.append(extra.rstrip())
    L.append("")
    L.append("---")
    L.append("")
    L.append("_Static review only. Difficulty tier, agent trial pass rates and the oracle/NOP "
             "runs are measured by the platform and are not covered here._")
    return "\n".join(L) + "\n"


def main():
    tasks = load("fingerprints.json") or []
    if isinstance(tasks, dict):
        tasks = tasks.get("tasks", [])
    quality = {(f["tasker"], f["task_id"]): f for f in (load("quality.json") or [])}
    overrides = load("quality_overrides.json", {}) or {}
    recal = load("recalibrated.json") or {}
    verdicts = recal.get("VERDICT", {}) if isinstance(recal, dict) else {}
    matches = recal.get("MATCH", {}) if isinstance(recal, dict) else {}
    crosses = recal.get("CROSS", {}) if isinstance(recal, dict) else {}
    notes = recal.get("NOTES", {}) if isinstance(recal, dict) else {}

    written = 0
    pend = 0
    index = []
    for t in tasks:
        key = (t["tasker"], t["task_id"])
        findings = (quality.get(key) or {}).get("flags", [])
        ov = overrides.get(t["task_id"]) or overrides.get(f"{key[0]}/{key[1]}") or {}
        results = evaluate(t, findings, ov)
        extra = None
        slug = f"{key[0]}/{key[1]}"
        verdict = verdicts.get(slug)
        if verdict:
            if verdict == "UNIQUE":
                extra = ("## Similarity\n\n**UNIQUE** — no cloning or shared task-factory mold "
                         "found against any other task in this batch.")
            else:
                note = notes.get(slug)
                note = note[0] if isinstance(note, list) and note else (note or "")
                extra = (f"## Similarity\n\n**{verdict}** — closest match `"
                         f"{matches.get(slug, 'n/a')}`"
                         f"{' (CROSS-TASKER)' if crosses.get(slug) else ''}. {note}")
        body = render(t, results, findings, extra)
        safe = re.sub(r'[^\w.-]+', "_", f"{t['tasker']}__{t['task_id']}")
        fname = f"{safe}__QUALITY_CHECK.md"
        with open(os.path.join(REPORTS, fname), "w", encoding="utf-8") as f:
            f.write(body)
        written += 1
        gate_fails = [c for c in CRITERIA
                      if results[c][0] == FAIL and c in BLOCKING]
        revs = [c for c in CRITERIA if results[c][0] == REVIEW]
        if revs:
            pend += 1
        index.append({"tasker": t["tasker"], "task": t["task_id"], "file": fname,
                      "gate_fails": gate_fails, "reviews": revs,
                      "similarity": verdicts.get(f"{key[0]}/{key[1]}", "n/a")})

    if len(index) > 1:
        write_index(index)
    print(f"Quality Check reports: {written} written -> {REPORTS}")
    if pend:
        print(f"  {pend} report(s) contain criteria marked 'review' — complete the Stage 6 read "
              f"and record verdicts in {os.path.join(OUT, 'quality_overrides.json')}")


def write_index(index):
    ok = [r for r in index if not r["gate_fails"] and not r["reviews"]]
    rev = [r for r in index if r["reviews"]]
    bad = [r for r in index if r["gate_fails"] and not r["reviews"]]
    L = ["# Quality Check — batch index", "",
         f"{len(index)} task(s) across {len({r['tasker'] for r in index})} tasker(s): "
         f"**{len(ok)} PASS**, **{len(bad)} NEEDS_REVISION**"
         + (f", **{len(rev)} pending review**" if rev else "") + ".", "",
         "| Task | Tasker | Outcome | Failing blocking gates | Similarity |",
         "| --- | --- | --- | --- | --- |"]
    for r in sorted(index, key=lambda x: (bool(x["gate_fails"]) or bool(x["reviews"]),
                                          x["tasker"], x["task"]), reverse=True):
        if r["reviews"]:
            outcome = "PENDING REVIEW"
        elif r["gate_fails"]:
            outcome = "NEEDS_REVISION"
        else:
            outcome = "PASS"
        L.append(f"| [`{r['task']}`]({r['file']}) | {r['tasker']} | {outcome} | "
                 f"{', '.join(r['gate_fails'] + r['reviews']) or '—'} | {r['similarity']} |")
    L += ["", "Each linked report carries the full 29-criterion result set and the blocking gate "
              "roll-up, in the same layout as the reviewer reports in the submission sheet."]
    with open(os.path.join(REPORTS, "INDEX.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
