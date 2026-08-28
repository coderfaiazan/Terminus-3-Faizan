#!/usr/bin/env python3
"""Stage 1 — fingerprint every Terminus 3 task in a batch.

Reads AUDIT_BATCH_ROOT (or argv[1]) and writes fingerprints.json to AUDIT_OUT
(or argv[2]). Auto-discovers tasker folders (immediate subdirs holding task.toml
somewhere two levels down) and every task folder (one containing task.toml).

Terminus 3 layout captured here:

    <task>/task.toml            (artifacts top-level; descriptive fields in [metadata])
           instruction.md
           environment/Dockerfile | docker-compose.yaml | data...
           solution/solve.sh     (+ helper sources)
           tests/Dockerfile      (separate verifier image)
           tests/test.sh
           tests/test_outputs.py
           rubrics.txt           (added by Snorkel at packaging; present in packaged batches)
           README.md             (added by Snorkel at packaging)

Beyond the Terminus 2 fingerprints this also captures the verifier image, the
[metadata] write-ups, the rubric, and the environment scaffold signature — all
of which are cloning signals in Terminus 3. No reuse of any prior report.
"""
import os, re, json, sys, hashlib

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - py<3.11
    tomllib = None

ROOT = os.environ.get("AUDIT_BATCH_ROOT") or (sys.argv[1] if len(sys.argv) > 1 else None)
OUT = os.environ.get("AUDIT_OUT") or (sys.argv[2] if len(sys.argv) > 2 else None)
if not ROOT or not OUT:
    sys.exit("usage: AUDIT_BATCH_ROOT=<batch> AUDIT_OUT=<outdir> python3 extract.py")
os.makedirs(OUT, exist_ok=True)

SOL_EXT = (".rs", ".cpp", ".cc", ".c", ".h", ".hpp", ".go", ".rb", ".py", ".kt",
           ".ts", ".tsx", ".js", ".jsx", ".java", ".cs", ".scala", ".swift", ".sh",
           ".jq", ".sql", ".v", ".sv", ".lean", ".coq", ".m")

SKIP_BINARY = (".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".gz", ".tar",
               ".whl", ".so", ".dylib", ".bin", ".pcap", ".pcapng", ".db", ".sqlite")

REQUIRED_FILES = ["task.toml", "instruction.md", "environment/Dockerfile",
                  "solution/solve.sh", "tests/Dockerfile", "tests/test.sh",
                  "tests/test_outputs.py"]


def read(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except Exception:
        return ""


def discover_tasks():
    """Accept a batch, a single tasker's folder, or one bare task directory.

    Returns (tasker, task_name, path) triples. Similarity analysis needs at
    least two tasks; a single task still gets the full compliance scan and its
    own Quality Check report.
    """
    if os.path.isfile(os.path.join(ROOT, "task.toml")):
        return [(os.path.basename(os.path.dirname(ROOT.rstrip("/"))) or "single",
                 os.path.basename(ROOT.rstrip("/")), ROOT)]

    out = []
    for name in sorted(os.listdir(ROOT)):
        p = os.path.join(ROOT, name)
        if not os.path.isdir(p):
            continue
        if os.path.isfile(os.path.join(p, "task.toml")):
            out.append((os.path.basename(ROOT.rstrip("/")), name, p))
            continue
        for sub in sorted(os.listdir(p)):
            if os.path.isfile(os.path.join(p, sub, "task.toml")):
                out.append((name, sub, os.path.join(p, sub)))
    return out


# ---------------------------------------------------------------- task.toml --
def parse_toml(text):
    if tomllib:
        try:
            return tomllib.loads(text)
        except Exception:
            pass
    return {}


def toml_get_raw(text, key):
    m = re.search(r'^\s*%s\s*=\s*(.+)$' % re.escape(key), text, re.M)
    return m.group(1).strip() if m else ""


def as_text(v):
    if v is None:
        return ""
    if isinstance(v, (list, tuple)):
        return ", ".join(str(x) for x in v)
    return str(v)


def meta_get(doc, raw, key):
    """Terminus 3 puts descriptive fields under [metadata]; tolerate top-level."""
    md = doc.get("metadata") or {}
    if key in md:
        return md[key]
    if key in doc:
        return doc[key]
    v = toml_get_raw(raw, key)
    return v.strip('"\'') if v else ""


def section_body(raw, section):
    """Raw text of one [section] block, so we can spot mis-nested keys."""
    m = re.search(r'^\s*\[%s\]\s*$(.*?)(?=^\s*\[|\Z)' % re.escape(section),
                  raw, re.M | re.S)
    return m.group(1) if m else ""


# --------------------------------------------------------------- normalizers --
def first_sentence(text):
    lines = [l for l in text.splitlines() if l.strip() and not l.strip().startswith("#")
             and "canary" not in l.lower() and "GUID" not in l]
    body = " ".join(lines)
    m = re.match(r'(.{0,400}?[.!?])(\s|$)', body)
    return (m.group(1) if m else body[:400]).strip()


def opening_para(text):
    lines = [l for l in text.splitlines() if "canary" not in l.lower()]
    for p in re.split(r'\n\s*\n', "\n".join(lines)):
        ps = p.strip()
        if ps and not ps.startswith("#") and len(ps) > 40:
            return ps
    return text[:600].strip()


def normalize_code(text, lang_comment=("#", "//")):
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s or any(s.startswith(c) for c in lang_comment):
            continue
        out.append(re.sub(r'\s+', ' ', s))
    return "\n".join(out)


def normalize_aggressive(text):
    base = normalize_code(text)
    base = re.sub(r'"[^"]*"', '"S"', base)
    base = re.sub(r"'[^']*'", "'S'", base)
    base = re.sub(r'\b\d+\b', 'N', base)
    return base


def normalize_prose(text):
    """Mask paths/code/quotes/numbers so a mail-merged write-up stays visible."""
    t = re.sub(r'`[^`]*`', ' C ', text)
    t = re.sub(r'/[\w./*-]+', ' P ', t)
    t = re.sub(r'"[^"]*"', ' S ', t)
    t = re.sub(r'\b\d[\d.]*\b', ' N ', t)
    t = re.sub(r'[^a-zA-Z ]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip().lower()


FUNC_PATTERNS = [re.compile(r'\bfn\s+([a-zA-Z_]\w*)'), re.compile(r'\bdef\s+([a-zA-Z_]\w*)'),
                 re.compile(r'\bfunc\s+(?:\([^)]*\)\s*)?([a-zA-Z_]\w*)'),
                 re.compile(r'\bstruct\s+([A-Za-z_]\w*)')]


def func_names(text):
    names = set()
    for pat in FUNC_PATTERNS:
        for m in pat.finditer(text):
            names.add(m.group(1))
    return sorted(n for n in names if len(n) > 2 and
                  n not in ("main", "new", "run", "get", "set", "len", "str", "int"))


def test_func_names(text):
    return sorted(set(re.findall(r'def\s+(test_[a-zA-Z_]\w*)', text)))


def find_files(folder, predicate):
    hits = []
    for dp, dn, fn in os.walk(folder):
        if "/zips" in dp or "/.git" in dp or "__pycache__" in dp:
            continue
        for f in fn:
            if predicate(f):
                hits.append(os.path.join(dp, f))
    return sorted(hits)


def oracle_mechanic(solve):
    if re.search(r'fixed/', solve):
        return "cp-fixed"
    if re.search(r'\bpatch\b|\bgit apply\b', solve):
        return "patch"
    if re.search(r"cat\s*>.*<<", solve) or re.search(r"<<\s*'?[A-Z]", solve):
        return "heredoc-write-source"
    if re.search(r'\bcp\s+', solve):
        return "cp-source"
    if re.search(r'python3?\s+\S+\.py', solve):
        return "run-helper"
    return "other"


# ------------------------------------------------------------- env scaffold --
def env_tree(tpath, max_depth=2):
    """Relative paths under environment/, capped in depth — the scaffold shape."""
    env = os.path.join(tpath, "environment")
    if not os.path.isdir(env):
        return []
    rels = []
    for dp, dn, fn in os.walk(env):
        dn[:] = [d for d in dn if d not in (".git", "__pycache__", "node_modules", ".venv")]
        rel_dir = os.path.relpath(dp, env)
        depth = 0 if rel_dir == "." else rel_dir.count(os.sep) + 1
        if depth > max_depth:
            dn[:] = []
            continue
        for f in sorted(fn):
            rels.append(f if rel_dir == "." else os.path.join(rel_dir, f))
        for d in sorted(dn):
            rels.append((d if rel_dir == "." else os.path.join(rel_dir, d)) + "/")
    return sorted(set(rels))


def env_top_level(tpath):
    env = os.path.join(tpath, "environment")
    if not os.path.isdir(env):
        return []
    return sorted(n + ("/" if os.path.isdir(os.path.join(env, n)) else "")
                  for n in os.listdir(env) if not n.startswith(".git"))


def build_context_stats(tpath):
    env = os.path.join(tpath, "environment")
    total = 0
    biggest = ("", 0)
    if not os.path.isdir(env):
        return {"total_bytes": 0, "largest_file": "", "largest_bytes": 0}
    for dp, dn, fn in os.walk(env):
        for f in fn:
            try:
                sz = os.path.getsize(os.path.join(dp, f))
            except OSError:
                continue
            total += sz
            if sz > biggest[1]:
                biggest = (os.path.relpath(os.path.join(dp, f), env), sz)
    return {"total_bytes": total, "largest_file": biggest[0], "largest_bytes": biggest[1]}


def sig(text, n=12):
    return hashlib.md5(text.encode("utf-8", "replace")).hexdigest()[:n]


def script_skeleton(text, keep=8):
    """First N substantive lines — the shape of a shared script template."""
    out = []
    for l in text.splitlines():
        s = l.strip()
        if not s or s.startswith("#"):
            continue
        out.append(re.sub(r'\s+', ' ', s))
        if len(out) >= keep:
            break
    return out


# ------------------------------------------------------------------- rubric --
RUBRIC_LINE = re.compile(r'^\s*(Agent\b.*?),\s*([+-]?\d+)\s*$')


def rubric_criteria(text):
    out = []
    for l in text.splitlines():
        s = l.strip().lstrip("-*").strip()
        if not s:
            continue
        m = RUBRIC_LINE.match(s)
        out.append({"line": s, "ok": bool(m),
                    "score": (m.group(2) if m else ""),
                    "body": (m.group(1) if m else s)})
    return out


def main():
    by_tasker = {}
    for tasker, name, tpath in discover_tasks():
        by_tasker.setdefault(tasker, []).append((name, tpath))
    taskers = sorted(by_tasker)
    print("Taskers:", taskers)
    tasks = []
    for tasker in taskers:
        for name, tpath in sorted(by_tasker[tasker]):
            toml_raw = read(os.path.join(tpath, "task.toml"))
            doc = parse_toml(toml_raw)
            md = doc.get("metadata") or {}
            verifier = doc.get("verifier") or {}
            agent = doc.get("agent") or {}
            envcfg = doc.get("environment") or {}

            instr = read(os.path.join(tpath, "instruction.md"))
            solve = read(os.path.join(tpath, "solution", "solve.sh"))
            test = read(os.path.join(tpath, "tests", "test_outputs.py"))
            testsh = read(os.path.join(tpath, "tests", "test.sh"))
            testdock = read(os.path.join(tpath, "tests", "Dockerfile"))
            dockerfile = read(os.path.join(tpath, "environment", "Dockerfile"))
            compose = (read(os.path.join(tpath, "environment", "docker-compose.yaml")) or
                       read(os.path.join(tpath, "environment", "docker-compose.yml")))
            rubric = read(os.path.join(tpath, "rubrics.txt"))
            dockerignore = read(os.path.join(tpath, "environment", ".dockerignore"))

            # extra pytest files beyond test_outputs.py
            extra_tests = ""
            tests_dir = os.path.join(tpath, "tests")
            if os.path.isdir(tests_dir):
                for p in find_files(tests_dir, lambda f: f.startswith("test_") and f.endswith(".py")
                                    and f != "test_outputs.py"):
                    extra_tests += read(p) + "\n"

            datagen = find_files(tpath, lambda f: re.match(r'(gen|build|generate|make)[-_].*\.py$', f) or
                                 f in ("gen.py", "build.py", "generate.py"))
            datagen_blob = "\n".join(read(p) for p in datagen)

            sol_dir = os.path.join(tpath, "solution")
            sol_src = ""
            if os.path.isdir(sol_dir):
                for p in find_files(sol_dir, lambda f: f.endswith(SOL_EXT) and f != "solve.sh"):
                    sol_src += read(p) + "\n"
            code_blob = solve + "\n" + sol_src

            # environment corpus (spec/doc files the agent can read)
            env_docs = ""
            env_dir = os.path.join(tpath, "environment")
            if os.path.isdir(env_dir):
                for p in find_files(env_dir, lambda f: f.endswith((".md", ".rst", ".txt", ".adoc"))):
                    env_docs += f"\n<<<{os.path.relpath(p, env_dir)}>>>\n" + read(p)

            explain = "\n".join(as_text(md.get(k) or meta_get(doc, toml_raw, k)) for k in (
                "difficulty_explanation", "solution_explanation", "verification_explanation"))
            relevant_exp = as_text(meta_get(doc, toml_raw, "relevant_experience"))

            artifacts_top = doc.get("artifacts")
            artifacts_nested = verifier.get("artifacts")

            tree = env_tree(tpath)
            missing = [f for f in REQUIRED_FILES if not os.path.isfile(os.path.join(tpath, f))]

            tasks.append({
                "tasker": tasker, "task_id": name, "path": tpath,
                # ---- manifest -------------------------------------------------
                "toml_raw": toml_raw,
                "toml_parsed": bool(doc),
                "toml_norm": normalize_aggressive(toml_raw),
                "name_field": as_text(doc.get("name") or md.get("name") or
                                      toml_get_raw(toml_raw, "name").strip('"\'')),
                "artifacts": artifacts_top if isinstance(artifacts_top, list) else [],
                "artifacts_nested": artifacts_nested if isinstance(artifacts_nested, list) else [],
                "artifacts_declared": "artifacts" in toml_raw,
                "category": as_text(meta_get(doc, toml_raw, "category")),
                "subcategory": as_text(meta_get(doc, toml_raw, "subcategory")),
                "tags": [str(x) for x in (md.get("tags") or doc.get("tags") or [])] or
                        re.findall(r'"([^"]+)"', toml_get_raw(toml_raw, "tags")),
                "languages": [str(x) for x in (md.get("languages") or doc.get("languages") or [])] or
                             re.findall(r'"([^"]+)"', toml_get_raw(toml_raw, "languages")),
                "difficulty": as_text(meta_get(doc, toml_raw, "difficulty")).lower(),
                "expert_hours": as_text(meta_get(doc, toml_raw, "expert_time_estimate_hours")),
                "author": as_text(meta_get(doc, toml_raw, "author_name")),
                "author_email": as_text(meta_get(doc, toml_raw, "author_email")),
                "is_multi_container": bool(md.get("is_multi_container") or doc.get("is_multi_container")),
                "env_mode": as_text(verifier.get("environment_mode") or
                                    toml_get_raw(toml_raw, "environment_mode").strip('"\'')),
                "agent_timeout": agent.get("timeout_sec"),
                "verifier_timeout": verifier.get("timeout_sec"),
                "network_mode": as_text(envcfg.get("network_mode") or
                                        toml_get_raw(toml_raw, "network_mode").strip('"\'')),
                "build_timeout": envcfg.get("build_timeout_sec"),
                "cpus": envcfg.get("cpus"), "memory_mb": envcfg.get("memory_mb"),
                "storage_mb": envcfg.get("storage_mb"), "gpus": envcfg.get("gpus"),
                "metadata_section_raw": section_body(toml_raw, "metadata"),
                "toplevel_descriptive": sorted(k for k in (
                    "author_name", "author_email", "category", "subcategory", "tags", "languages",
                    "difficulty", "expert_time_estimate_hours", "difficulty_explanation",
                    "solution_explanation", "verification_explanation", "relevant_experience")
                    if k in doc),
                "missing_required_files": missing,
                # ---- instruction ----------------------------------------------
                "instr_len": len(instr), "instr_first": first_sentence(instr),
                "instr_open": opening_para(instr), "instr_norm": normalize_aggressive(instr.lower()),
                "instr_full": instr,
                # ---- oracle ----------------------------------------------------
                "solve_len": len(code_blob), "solve_raw": code_blob,
                "solve_norm": normalize_aggressive(code_blob),
                "solve_sh_raw": solve,
                "oracle_mechanic": oracle_mechanic(solve), "helper_fns": func_names(code_blob),
                # ---- verifier --------------------------------------------------
                "test_raw": test + ("\n" + extra_tests if extra_tests else ""),
                "test_norm": normalize_aggressive(test + "\n" + extra_tests),
                "test_helpers": test_func_names(test + "\n" + extra_tests),
                "testsh_raw": testsh, "testsh_norm": normalize_aggressive(testsh),
                "testsh_skeleton": script_skeleton(testsh),
                "testdock_raw": testdock, "testdock_norm": normalize_code(testdock),
                "testdock_skeleton": script_skeleton(testdock),
                # ---- environment -----------------------------------------------
                "dockerfile_raw": dockerfile,
                "dockerfile_norm": normalize_code("\n".join(
                    l for l in dockerfile.splitlines() if not l.strip().lower().startswith("from"))),
                "compose_raw": compose,
                "dockerignore": dockerignore,
                "env_tree": tree, "env_tree_sig": sig("|".join(tree)),
                "env_top_level": env_top_level(tpath),
                "env_docs": env_docs,
                "build_context": build_context_stats(tpath),
                "datagen_norm": normalize_aggressive(datagen_blob),
                # ---- metadata write-ups + rubric --------------------------------
                "explain_raw": explain, "explain_norm": normalize_prose(explain),
                "relevant_experience": relevant_exp,
                "relevant_experience_norm": normalize_prose(relevant_exp),
                "rubric_raw": rubric, "rubric_norm": normalize_prose(rubric),
                "rubric_criteria": rubric_criteria(rubric),
            })

    json.dump(tasks, open(os.path.join(OUT, "fingerprints.json"), "w"))
    print("Extracted", len(tasks), "tasks")
    from collections import Counter
    c = Counter(t["tasker"] for t in tasks)
    for k in taskers:
        print(f"  {c[k]:>4}  {k}")
    nrub = sum(1 for t in tasks if t["rubric_raw"].strip())
    ntd = sum(1 for t in tasks if t["testdock_raw"].strip())
    print(f"  rubrics.txt present: {nrub}/{len(tasks)} | tests/Dockerfile present: {ntd}/{len(tasks)}")
    broken = [t for t in tasks if t["toml_raw"] and not t["toml_parsed"]]
    if broken:
        print(f"  ⚠ task.toml failed to parse in {len(broken)} task(s) — regex fallback used")


if __name__ == "__main__":
    main()
