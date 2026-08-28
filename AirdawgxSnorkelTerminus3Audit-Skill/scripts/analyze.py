#!/usr/bin/env python3
"""Stage 2 — pairwise similarity (within- AND cross-tasker).

Reads fingerprints.json from AUDIT_OUT, writes pairs.json. For each candidate
pair (after a jaccard prefilter) computes normalized structural similarity of

  * the oracle solution      (solve.sh + solution/ sources)
  * the verifier             (tests/test_outputs.py)
  * the instruction          (instruction.md)
  * the [metadata] write-ups (difficulty/solution/verification_explanation)
  * the rubric               (rubrics.txt, when packaged into the batch)

plus a weighted score and the per-task best match (overall and cross-tasker).

The metadata and rubric axes are new in Terminus 3: the explanation write-ups
and the rubric are authored per task, so a mail-merged write-up or a rubric
reused verbatim is direct evidence of cloning even when the code differs.
"""
import os, sys, json, difflib
from collections import defaultdict

OUT = os.environ.get("AUDIT_OUT") or (sys.argv[1] if len(sys.argv) > 1 else None)
if not OUT:
    sys.exit("usage: AUDIT_OUT=<outdir> python3 analyze.py")
tasks = json.load(open(os.path.join(OUT, "fingerprints.json")))


def lines(s):
    return [l for l in s.split("\n") if l]


def words(s):
    return s.split()


for t in tasks:
    t["_solve_l"] = lines(t["solve_norm"])
    t["_test_l"] = lines(t["test_norm"])
    t["_instr_l"] = lines(t["instr_norm"])
    t["_meta_l"] = words(t.get("explain_norm", ""))
    t["_rub_l"] = words(t.get("rubric_norm", ""))
    t["_solve_set"] = set(t["_solve_l"])
    t["_test_set"] = set(t["_test_l"])
    t["_instr_set"] = set(t["_instr_l"])
    t["_meta_set"] = set(t["_meta_l"])
    t["_rub_set"] = set(t["_rub_l"])


def jacc(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def ratio(a_lines, b_lines):
    if not a_lines or not b_lines:
        return 0.0
    sm = difflib.SequenceMatcher(None, a_lines, b_lines, autojunk=False)
    return round(sm.quick_ratio(), 3) if sm.quick_ratio() < 0.35 else round(sm.ratio(), 3)


def score_pair(a, b):
    sj = jacc(a["_solve_set"], b["_solve_set"])
    tj = jacc(a["_test_set"], b["_test_set"])
    ij = jacc(a["_instr_set"], b["_instr_set"])
    mj = jacc(a["_meta_set"], b["_meta_set"])
    rj = jacc(a["_rub_set"], b["_rub_set"])

    solve_sim = ratio(a["_solve_l"], b["_solve_l"]) if sj > 0.20 else round(sj, 3)
    test_sim = ratio(a["_test_l"], b["_test_l"]) if tj > 0.20 else round(tj, 3)
    instr_sim = ratio(a["_instr_l"], b["_instr_l"]) if ij > 0.20 else round(ij, 3)
    meta_sim = ratio(a["_meta_l"], b["_meta_l"]) if mj > 0.20 else round(mj, 3)
    rubric_sim = ratio(a["_rub_l"], b["_rub_l"]) if rj > 0.20 else round(rj, 3)

    code_pts = 25 * solve_sim if solve_sim >= 0.6 else (12 * solve_sim if solve_sim >= 0.45 else 0)
    test_pts = 20 * test_sim if test_sim >= 0.6 else (10 * test_sim if test_sim >= 0.45 else 0)
    narr_pts = 30 * instr_sim if instr_sim >= 0.6 else (15 * instr_sim if instr_sim >= 0.45 else 0)
    meta_pts = 10 * meta_sim if meta_sim >= 0.6 else 0
    rub_pts = 10 * rubric_sim if rubric_sim >= 0.6 else 0
    approach = (min(25 * max(instr_sim, (solve_sim + test_sim) / 2), 25)
                if (instr_sim >= 0.55 or (solve_sim >= 0.5 and test_sim >= 0.5)) else 0)
    return {"solve_sim": solve_sim, "test_sim": test_sim, "instr_sim": instr_sim,
            "meta_sim": meta_sim, "rubric_sim": rubric_sim,
            "score": round(min(100, approach + code_pts + test_pts + narr_pts + meta_pts + rub_pts), 1)}


results = []
n = len(tasks)
best = defaultdict(lambda: {"score": -1})
best_cross = defaultdict(lambda: {"score": -1})
for i in range(n):
    a = tasks[i]
    for j in range(i + 1, n):
        b = tasks[j]
        prefilter = max(jacc(a["_solve_set"], b["_solve_set"]),
                        jacc(a["_test_set"], b["_test_set"]),
                        jacc(a["_instr_set"], b["_instr_set"]),
                        jacc(a["_meta_set"], b["_meta_set"]),
                        jacc(a["_rub_set"], b["_rub_set"]))
        if prefilter < 0.20:
            continue
        sc = score_pair(a, b)
        cross = a["tasker"] != b["tasker"]
        rec = {"a": f'{a["tasker"]}/{a["task_id"]}', "b": f'{b["tasker"]}/{b["task_id"]}',
               "cross": cross, **sc}
        if (sc["score"] >= 25 or sc["solve_sim"] >= 0.45 or sc["test_sim"] >= 0.45
                or sc["instr_sim"] >= 0.45 or sc["meta_sim"] >= 0.60 or sc["rubric_sim"] >= 0.60):
            results.append(rec)
        ka, kb = rec["a"], rec["b"]
        if sc["score"] > best[ka]["score"]:
            best[ka] = {"score": sc["score"], "match": kb, **sc}
        if sc["score"] > best[kb]["score"]:
            best[kb] = {"score": sc["score"], "match": ka, **sc}
        if cross:
            if sc["score"] > best_cross[ka]["score"]:
                best_cross[ka] = {"score": sc["score"], "match": kb, **sc}
            if sc["score"] > best_cross[kb]["score"]:
                best_cross[kb] = {"score": sc["score"], "match": ka, **sc}

results.sort(key=lambda r: -r["score"])
json.dump({"pairs": results, "best": best, "best_cross": best_cross},
          open(os.path.join(OUT, "pairs.json"), "w"))
print("Recorded", len(results), "signal pairs |  score>=60:", sum(1 for r in results if r["score"] >= 60),
      "| cross score>=60:", sum(1 for r in results if r["score"] >= 60 and r["cross"]),
      "| rubric>=0.8:", sum(1 for r in results if r["rubric_sim"] >= 0.8),
      "| metadata>=0.8:", sum(1 for r in results if r["meta_sim"] >= 0.8))
