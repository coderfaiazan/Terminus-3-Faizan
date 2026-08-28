#!/usr/bin/env python3
"""Stage 2b — factory mold / shared-scaffold detection.

Reads fingerprints.json from AUDIT_OUT, writes boilerplate.json.

Pairwise instruction/oracle similarity under-detects task-factory batches: tasks
with genuinely different code that were nonetheless stamped from one mold. In
Terminus 3 a mold shows up across six surfaces, and this stage scores all of them:

  1. instruction opening paragraph, masked (filenames/nouns neutralised)
  2. environment/ scaffold — the exact tree of directories and files
  3. tests/test.sh skeleton
  4. tests/Dockerfile skeleton (weak on its own — the published skeleton is shared)
  5. solution/solve.sh mold (copy-build-run, run-helper)
  6. task.toml [metadata] write-ups + rubrics.txt criteria — mail-merged prose

recalibrate.py consumes this and tags matches FACTORY-SIBLING. Unlike Terminus 2
this runs on cross-tasker pairs too: one factory feeding several submitter
accounts is the most serious form of the pattern.
"""
import os, re, sys, json, difflib
from collections import defaultdict

OUT = os.environ.get("AUDIT_OUT") or (sys.argv[1] if len(sys.argv) > 1 else None)
if not OUT:
    sys.exit("usage: AUDIT_OUT=<outdir> python3 boilerplate.py")

fp = json.load(open(os.path.join(OUT, "fingerprints.json")))
byk = {f'{t["tasker"]}/{t["task_id"]}': t for t in fp}

# Openings that read as stamped from a generator rather than written by a person.
FACTORY_OPENING_RES = [
    re.compile(r"^(complete|finish|implement)\s+the\s+\w+", re.I),
    re.compile(r"under\s+`?/app/(src|work)/", re.I),
    re.compile(r"(compiled|release)\s+binary", re.I),
    re.compile(r"writes?\s+.+\s+to\s+`?/app/(output|results?)/", re.I),
    re.compile(r"prints?\s+`?DONE`?", re.I),
    re.compile(r"the\s+driver\s+.+\s+handles?\s+", re.I),
    re.compile(r"\ba (?:spec|schema|contract) (?:file )?(?:is|lives) (?:at|in) `?/app/", re.I),
    re.compile(r"do not (?:modify|change) (?:the )?(?:tests|driver|harness)", re.I),
    re.compile(r"exit(?:s)? (?:with )?(?:status |code )?`?0`?\s+on success", re.I),
]


def opening_para(text):
    lines = [l for l in text.splitlines() if l.strip() and "canary" not in l.lower()]
    for p in re.split(r"\n\s*\n", "\n".join(lines)):
        ps = p.strip()
        if ps and len(ps) > 40:
            return ps
    return text[:400].strip()


def mask_opening(s):
    s = re.sub(r"`[^`]+`", " P ", s)
    s = re.sub(r"\b(?:Rust|Go|Java|C\+\+|Ruby|Python|TypeScript|JavaScript|C#)\b", " LANG ", s, flags=re.I)
    s = re.sub(r"\b[a-z][a-z0-9_-]+\.(?:rs|go|java|cpp|c|h|rb|py|ts|js|cs|csv|toml|json|yaml|sql)\b",
               " F ", s, flags=re.I)
    s = re.sub(r"/[\w./*-]+", " P ", s)
    s = re.sub(r"\b\d+\b", " N ", s)
    s = re.sub(r"[^a-zA-Z ]", " ", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def factory_opening_score(text):
    op = opening_para(text)
    hits = sum(1 for pat in FACTORY_OPENING_RES if pat.search(op))
    return hits, op


def wratio(a, b):
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a.split(), b.split(), autojunk=False).ratio()


def jacc(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a and b else 0.0


def rubric_bodies(t):
    """Masked rubric criterion bodies — a reused rubric survives noun swaps."""
    out = []
    for c in t.get("rubric_criteria", []):
        body = re.sub(r"`[^`]+`", " P ", c.get("body", ""))
        body = re.sub(r"/[\w./*-]+", " P ", body)
        body = re.sub(r"[^a-zA-Z ]", " ", body)
        body = re.sub(r"\s+", " ", body).strip().lower()
        if len(body) > 12:
            out.append(body)
    return out


per_task = {}
for k, t in byk.items():
    tasker, tid = k.split("/", 1)
    instr = t.get("instr_full", "")
    fos, raw_open = factory_opening_score(instr)
    solve = t.get("solve_sh_raw", "")
    per_task[k] = {
        "tasker": tasker,
        "factory_opening_hits": fos,
        "factory_opening": fos >= 4,
        "opening_masked": mask_opening(raw_open),
        "env_tree": t.get("env_tree", []),
        "env_tree_sig": t.get("env_tree_sig", ""),
        "env_top_level": t.get("env_top_level", []),
        "testsh_skeleton": t.get("testsh_skeleton", []),
        "testdock_skeleton": t.get("testdock_skeleton", []),
        "solve_copy_build": bool(re.search(r"cp\s+.*\.(go|rs|rb|cpp|c|java|py|ts|cs)", solve, re.I)
                                 and re.search(r"cd\s+/app", solve)),
        "oracle_mechanic": t.get("oracle_mechanic", ""),
        "explain_norm": t.get("explain_norm", ""),
        "relevant_experience_norm": t.get("relevant_experience_norm", ""),
        "rubric_bodies": rubric_bodies(t),
        "artifacts": sorted(t.get("artifacts", [])),
        "category": f'{t.get("category", "")}/{t.get("subcategory", "")}',
        "difficulty": t.get("difficulty", ""),
        "tags": sorted(t.get("tags", [])),
    }

# ------------------------------------------------------------ pairwise mold --
pairs = []
keys = sorted(byk.keys())
for i in range(len(keys)):
    for j in range(i + 1, len(keys)):
        a, b = keys[i], keys[j]
        pa, pb = per_task[a], per_task[b]
        within = pa["tasker"] == pb["tasker"]

        open_sim = wratio(pa["opening_masked"], pb["opening_masked"])
        same_tree = bool(pa["env_tree_sig"]) and pa["env_tree_sig"] == pb["env_tree_sig"]
        tree_j = jacc(pa["env_tree"], pb["env_tree"])
        same_testsh = bool(pa["testsh_skeleton"]) and pa["testsh_skeleton"] == pb["testsh_skeleton"]
        same_testdock = bool(pa["testdock_skeleton"]) and pa["testdock_skeleton"] == pb["testdock_skeleton"]
        both_factory_open = pa["factory_opening"] and pb["factory_opening"]
        explain_sim = wratio(pa["explain_norm"], pb["explain_norm"])
        rexp_sim = wratio(pa["relevant_experience_norm"], pb["relevant_experience_norm"])
        rubric_j = jacc(pa["rubric_bodies"], pb["rubric_bodies"])

        factory_score = 0
        reasons = []
        if open_sim >= 0.70:
            factory_score += 40
            reasons.append(f"opening_masked {open_sim:.0%}")
        elif open_sim >= 0.55:
            factory_score += 25
            reasons.append(f"opening_masked {open_sim:.0%}")
        if both_factory_open:
            factory_score += 20
            reasons.append("both factory-style openings")
        if same_tree:
            factory_score += 20
            reasons.append(f"identical environment/ scaffold ({len(pa['env_tree'])} entries)")
        elif tree_j >= 0.75:
            factory_score += 10
            reasons.append(f"environment/ scaffold {tree_j:.0%} shared")
        if explain_sim >= 0.70:
            factory_score += 20
            reasons.append(f"[metadata] write-ups {explain_sim:.0%} similar")
        elif explain_sim >= 0.55:
            factory_score += 10
            reasons.append(f"[metadata] write-ups {explain_sim:.0%} similar")
        if rubric_j >= 0.70:
            factory_score += 20
            reasons.append(f"rubric criteria {rubric_j:.0%} shared")
        elif rubric_j >= 0.50:
            factory_score += 10
            reasons.append(f"rubric criteria {rubric_j:.0%} shared")
        if rexp_sim >= 0.90 and len(pa["relevant_experience_norm"]) > 60:
            factory_score += 15
            reasons.append("identical relevant_experience write-up")
        if same_testsh:
            factory_score += 10
            reasons.append("identical test.sh skeleton")
        if same_testdock:
            # The published tests/Dockerfile template is shared by design — weak alone.
            factory_score += 5
            reasons.append("identical tests/Dockerfile skeleton")
        if pa["solve_copy_build"] and pb["solve_copy_build"]:
            factory_score += 10
            reasons.append("both copy-build-run solve.sh")
        if within:
            factory_score += 5

        if factory_score >= 35:
            pairs.append({
                "a": a, "b": b,
                "within_tasker": within,
                "factory_score": factory_score,
                "open_sim": round(open_sim, 3),
                "explain_sim": round(explain_sim, 3),
                "rubric_jacc": round(rubric_j, 3),
                "env_tree_shared": round(tree_j, 3),
                "reasons": reasons,
            })

pairs.sort(key=lambda x: -x["factory_score"])


def cluster_on(keyfn, minsize=3, scope_by_tasker=True):
    buckets = defaultdict(list)
    for k, pt in per_task.items():
        val = keyfn(pt)
        if not val:
            continue
        buckets[((pt["tasker"] if scope_by_tasker else "*"), val)].append(k)
    return [{"tasker": tk if tk != "*" else ", ".join(sorted({x.split("/", 1)[0] for x in v})),
             "key": str(val)[:120], "tasks": sorted(v), "size": len(v)}
            for (tk, val), v in buckets.items() if len(v) >= minsize]


opening_clusters = cluster_on(lambda p: p["opening_masked"][:80])
scaffold_clusters = cluster_on(lambda p: p["env_tree_sig"])
rubric_clusters = cluster_on(lambda p: "|".join(sorted(p["rubric_bodies"]))[:120])
# Cross-tasker: one scaffold appearing under several accounts is the loudest signal.
cross_scaffold = [c for c in cluster_on(lambda p: p["env_tree_sig"], minsize=2, scope_by_tasker=False)
                  if len({t.split("/", 1)[0] for t in c["tasks"]}) >= 2]

out = {
    "per_task": per_task,
    "factory_pairs": pairs,
    "factory_clusters": sorted(opening_clusters, key=lambda x: -x["size"]),
    "scaffold_clusters": sorted(scaffold_clusters, key=lambda x: -x["size"]),
    "rubric_clusters": sorted(rubric_clusters, key=lambda x: -x["size"]),
    "cross_tasker_scaffold_clusters": sorted(cross_scaffold, key=lambda x: -x["size"]),
    "summary": {
        "tasks": len(per_task),
        "factory_opening_count": sum(1 for p in per_task.values() if p["factory_opening"]),
        "factory_pair_count": len(pairs),
        "factory_pair_cross": sum(1 for p in pairs if not p["within_tasker"]),
        "cluster_count": len(opening_clusters),
        "scaffold_cluster_count": len(scaffold_clusters),
        "rubric_cluster_count": len(rubric_clusters),
        "cross_scaffold_cluster_count": len(cross_scaffold),
    },
}
json.dump(out, open(os.path.join(OUT, "boilerplate.json"), "w"), indent=2)
s = out["summary"]
print("Factory mold scan:", s["tasks"], "tasks | factory openings:", s["factory_opening_count"],
      "| factory pairs:", s["factory_pair_count"], f"({s['factory_pair_cross']} cross-tasker)",
      "| opening clusters:", s["cluster_count"], "| scaffold clusters:", s["scaffold_cluster_count"],
      "| rubric clusters:", s["rubric_cluster_count"],
      "| cross-tasker scaffold clusters:", s["cross_scaffold_cluster_count"])
