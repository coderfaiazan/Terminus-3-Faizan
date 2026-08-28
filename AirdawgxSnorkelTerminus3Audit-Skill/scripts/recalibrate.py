#!/usr/bin/env python3
"""Stage 4 — assign similarity verdicts + standalone evidence notes.

Reads fingerprints.json + pairs.json (+ boilerplate.json) from AUDIT_OUT and
writes recalibrated.json.

Flagging is driven primarily by instruction.md PARAGRAPH matching, layered on
the oracle / verifier / [metadata] / rubric evidence:

  EXACT-DUPLICATE  the same task again (instruction + solution + tests ~identical).
  MAJOR-TEMPLATE   opening paragraph matches with only filenames / domain nouns
                   swapped (mail-merge), OR the oracle solution / verifier is
                   near-identical, OR the task.toml write-ups AND the rubric are
                   both reused. The same problem wearing different clothing.
  MEDIUM-OVERLAP   2-3 paragraphs share boilerplate but sentences differ
                   contextually, OR a shared solution mold, OR a cloned rubric /
                   cloned [metadata] write-up on a genuinely different problem.
  MINOR-OVERLAP    only scattered words match; cannot be concluded as boilerplate.
  UNIQUE           independently authored.

Both WITHIN-tasker and CROSS-tasker matches are evaluated. Terminus 3 checks
novelty against Terminal-Bench 2.1, Terminal-Bench 3.0 and prior Terminus
editions with embedding similarity, so a re-skin is returned even when the task
is individually well built — cross-tasker reuse is the most serious axis and is
recorded on every flagged task.
"""
import os, sys, re, json, difflib
from collections import defaultdict, Counter

OUT = os.environ.get("AUDIT_OUT") or (sys.argv[1] if len(sys.argv) > 1 else None)
if not OUT:
    sys.exit("usage: AUDIT_OUT=<outdir> python3 recalibrate.py")
fp = json.load(open(os.path.join(OUT, "fingerprints.json")))
P = json.load(open(os.path.join(OUT, "pairs.json")))
byk = {f'{t["tasker"]}/{t["task_id"]}': t for t in fp}
taskers = sorted({t["tasker"] for t in fp})
N = len(byk)

# ---------- factory mold (Stage 2b output — required for a full audit) ----------
BP_PATH = os.path.join(OUT, "boilerplate.json")
BP = {}
FACTORY_BEST = {}
if os.path.isfile(BP_PATH):
    BP = json.load(open(BP_PATH))
    for row in BP.get("factory_pairs", []):
        for side in ("a", "b"):
            k, o = row[side], row["b" if side == "a" else "a"]
            prev = FACTORY_BEST.get(k)
            if prev is None or row["factory_score"] > prev["factory_score"]:
                FACTORY_BEST[k] = {
                    "partner": o,
                    "factory_score": row["factory_score"],
                    "open_sim": row.get("open_sim", 0),
                    "reasons": row.get("reasons", []),
                    "within_tasker": row.get("within_tasker", False),
                }
    per_task_bp = BP.get("per_task", {})
else:
    per_task_bp = {}
    print("⚠ boilerplate.json missing — run boilerplate.py (Stage 2b) before recalibrating.")


def tid(k):
    return k.split("/", 1)[1]


def tk_of(k):
    return k.split("/", 1)[0]


cand = defaultdict(list)
for r in P["pairs"]:
    cand[r["a"]].append((r["b"], r))
    cand[r["b"]].append((r["a"], r))


# ---------- instruction paragraphs (masked) ----------
def paragraphs(text):
    text = "\n".join(l for l in text.splitlines() if "canary" not in l.lower())
    out = []
    for p in re.split(r"\n\s*\n", text):
        p = re.sub(r'^#+\s*', '', p.strip())
        if len(p) >= 40:
            out.append(p)
    return out


def mask(p):
    p = re.sub(r'`[^`]*`', ' C ', p)
    p = re.sub(r'/[\w./*-]+', ' P ', p)
    p = re.sub(r'"[^"]*"', ' S ', p)
    p = re.sub(r"'[^']*'", ' S ', p)
    p = re.sub(r'\b\d[\d.]*\b', ' N ', p)
    p = re.sub(r'[^a-zA-Z ]', ' ', p)
    return re.sub(r'\s+', ' ', p).strip().lower()


para_mask = {k: [mask(p) for p in paragraphs(byk[k]["instr_full"])] for k in byk}


def wratio(a, b):
    if not a or not b:
        return 0.0
    return difflib.SequenceMatcher(None, a.split(), b.split(), autojunk=False).ratio()


def para_evidence(a, b):
    pa, pb = para_mask[a], para_mask[b]
    if not pa or not pb:
        return 0.0, 0
    open_sim = wratio(pa[0], pb[0])
    shared = 0
    used = set()
    for x in pa:
        bi, bs = -1, 0.0
        for i, y in enumerate(pb):
            if i in used:
                continue
            r = wratio(x, y)
            if r > bs:
                bs, bi = r, i
        if bs >= 0.6 and bi >= 0:
            shared += 1
            used.add(bi)
    return open_sim, shared


# ---------- masked instruction sentences (verbatim-quote count) ----------
def sentences(text):
    text = "\n".join(l for l in text.splitlines() if "canary" not in l.lower())
    text = re.sub(r"`[^`]*`", "`X`", text)
    text = re.sub(r"/[\w./*-]+", " PATH ", text)
    text = re.sub(r'"[^"]*"', " STR ", text)
    text = re.sub(r"\b\d[\d.]*\b", " NUM ", text)
    text = re.sub(r"\s+", " ", text)
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) >= 50]


task_sset = {k: set(sentences(byk[k]["instr_full"])) for k in byk}
sfreq = Counter()
for k in byk:
    for s in task_sset[k]:
        sfreq[s] += 1
GENERIC_SENT = {s for s, c in sfreq.items() if c > max(40, 0.10 * N)}


def shared_sents(a, b):
    return (task_sset[a] & task_sset[b]) - GENERIC_SENT


def raw_sentences(text):
    text = "\n".join(l for l in text.splitlines() if "canary" not in l.lower())
    text = re.sub(r"\s+", " ", text)
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if len(s.strip()) >= 50]


raw_sents = {k: raw_sentences(byk[k]["instr_full"]) for k in byk}
rfreq = Counter()
for k in byk:
    for s in set(raw_sents[k]):
        rfreq[s] += 1
RAW_GENERIC = {s for s, c in rfreq.items() if c > max(40, 0.10 * N)}


def raw_shared_sentence(a, b):
    common = (set(raw_sents[a]) & set(raw_sents[b])) - RAW_GENERIC
    return max(common, key=len) if common else ""


# ---------- shared [metadata] write-up quote ----------
def explain_sentences(k):
    txt = re.sub(r"\s+", " ", byk[k].get("explain_raw", ""))
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", txt) if len(s.strip()) >= 40]


expl_sents = {k: set(explain_sentences(k)) for k in byk}
efreq = Counter()
for k in byk:
    for s in expl_sents[k]:
        efreq[s] += 1
EXPL_GENERIC = {s for s, c in efreq.items() if c > max(20, 0.10 * N)}


def shared_explain_sentence(a, b):
    common = (expl_sents[a] & expl_sents[b]) - EXPL_GENERIC
    return max(common, key=len) if common else ""


# ---------- shared rubric criterion ----------
def rubric_bodies(k):
    return {c["body"].strip() for c in byk[k].get("rubric_criteria", []) if len(c.get("body", "")) > 15}


rub_bodies = {k: rubric_bodies(k) for k in byk}
rbfreq = Counter()
for k in byk:
    for s in rub_bodies[k]:
        rbfreq[s] += 1
RUB_GENERIC = {s for s, c in rbfreq.items() if c > max(20, 0.15 * N)}


def shared_rubric_criterion(a, b):
    common = (rub_bodies[a] & rub_bodies[b]) - RUB_GENERIC
    return max(common, key=len) if common else ""


# ---------- substantive oracle lines ----------
GENERIC_LINE = re.compile(
    r"^(#!.*|set -e.*|set -euo.*|export .*|cd .*|make( .*)?|cmake.*|mkdir.*|chmod.*|rm -f .*|rm -rf .*|"
    r"cat ?>.*|cat ?<<.*|[a-z_]+<<.*|eof|rs|hpp|py|ts|go|java|cs|return|else|fi|done|then|break|continue|"
    r"\}|\{|\)|\(|\];|use .*|pub use .*|import .*|from .* import.*|package .*|#include.*|using .*|#pragma.*|"
    r"let mut .*|std::.*|namespace .*|public .*|private .*|tsc .*|node .*|cargo build.*|g\+\+.*|gcc.*|"
    r"go build.*|javac.*|mvn .*|/app/.*|\./.*|echo .*)$", re.I)


def substantive_lines(k):
    out = []
    for ln in byk[k]["solve_raw"].splitlines():
        s = ln.strip()
        if not s or s.startswith("#") or s.startswith("//") or GENERIC_LINE.match(s):
            continue
        out.append(re.sub(r"\s+", " ", s))
    return out


sub_lines = {k: substantive_lines(k) for k in byk}


def shared_block(a, b):
    la, lb = sub_lines[a], sub_lines[b]
    if not la or not lb:
        return 0, 0, ""
    sm = difflib.SequenceMatcher(None, la, lb, autojunk=False)
    total = longest = 0
    sample = ""
    for blk in sm.get_matching_blocks():
        if blk.size >= 2:
            total += blk.size
            if blk.size > longest:
                longest, sample = blk.size, la[blk.a]
    return total, longest, sample


def shared_code_block(a, b, max_lines=5):
    """Longest contiguous shared oracle block, for quoting in the report."""
    la, lb = sub_lines[a], sub_lines[b]
    if not la or not lb:
        return "", 0, 0
    sm = difflib.SequenceMatcher(None, la, lb, autojunk=False)
    blocks = [x for x in sm.get_matching_blocks() if x.size >= 2]
    if not blocks:
        return "", 0, 0
    best = max(blocks, key=lambda x: x.size)
    total = sum(x.size for x in blocks)
    return "\n".join(la[best.a: best.a + min(best.size, max_lines)]), best.size, total


def opening_raw(k, limit=260):
    ps = paragraphs(byk[k]["instr_full"])
    if not ps:
        return ""
    s = re.sub(r"\s+", " ", ps[0]).strip()
    return s if len(s) <= limit else s[: limit - 1] + "…"


def primary_trigger(e, cls):
    if cls == "exact":
        return "instruction+oracle+tests"
    if e["open_sim"] >= 0.85:
        return "opening_para_mailmerge"
    if e["frac"] >= 0.55 and e["blk_n"] >= 10:
        return "oracle_reskin"
    if e["tst"]:
        return "identical_tests"
    if e["rub_sim"] >= RUBRIC_CLONE and e["meta_sim"] >= METADATA_CLONE:
        return "rubric_and_metadata_clone"
    if e["open_sim"] >= 0.65 or e["shared_par"] >= 2:
        return "instruction_boilerplate"
    if e["frac"] >= 0.5:
        return "oracle_mold"
    if e["rub_sim"] >= RUBRIC_CLONE:
        return "rubric_clone"
    if e["meta_sim"] >= METADATA_CLONE:
        return "metadata_clone"
    return "instruction_overlap"


TRIGGER_LABEL = {
    "instruction+oracle+tests": "same task resubmitted (instruction + oracle + tests)",
    "opening_para_mailmerge": "opening paragraph mail-merge (≥85% masked match)",
    "oracle_reskin": "near-identical oracle solution (≥55% code shared)",
    "identical_tests": "identical verifier + shared instruction skeleton",
    "rubric_and_metadata_clone": "rubric and task.toml write-ups both reused",
    "instruction_boilerplate": "shared instruction boilerplate across paragraphs",
    "oracle_mold": "shared oracle code mold on different problem",
    "rubric_clone": "rubric criteria reused near-verbatim",
    "metadata_clone": "task.toml [metadata] write-ups reused near-verbatim",
    "instruction_overlap": "scattered instruction overlap",
}


def build_evidence_bundle(k, sib, e, cls):
    opct = int(round(e["open_sim"] * 100))
    pct = int(round(e["frac"] * 100))
    ipct = int(round(e["isim"] * 100))
    trig = primary_trigger(e, cls)
    open_a, open_b = opening_raw(k), opening_raw(sib)
    code_block, _, blk_total = shared_code_block(k, sib)
    shared_sent = raw_shared_sentence(k, sib)
    if shared_sent in RAW_GENERIC:
        shared_sent = ""
    if not shared_sent and e["ss"]:
        shared_sent = sorted(e["ss"], key=len, reverse=True)[0]
    shared_expl = shared_explain_sentence(k, sib)
    shared_rub = shared_rubric_criterion(k, sib)

    metrics = []
    if trig in ("oracle_reskin", "oracle_mold", "instruction+oracle+tests"):
        metrics.append(f"oracle {pct}% shared ({e['blk_n']} contiguous lines, {blk_total} total)")
    if e["open_sim"] >= 0.42:
        metrics.append(f"opening paragraph {opct}% masked match")
    if e["shared_par"]:
        metrics.append(f"{e['shared_par']} instruction paragraphs ≥60% similar")
    if ipct >= 20:
        metrics.append(f"whole instruction {ipct}% similar")
    if e["tst"]:
        metrics.append("verifier identical")
    if e["n_ss"]:
        metrics.append(f"{e['n_ss']} non-generic shared sentence(s)")
    if e["meta_sim"] >= 0.6:
        metrics.append(f"[metadata] write-ups {int(round(e['meta_sim'] * 100))}% similar")
    if e["rub_sim"] >= 0.6:
        metrics.append(f"rubric {int(round(e['rub_sim'] * 100))}% similar")

    quote_parts = [f"Verdict driven by: {TRIGGER_LABEL.get(trig, trig)}."]
    if metrics:
        quote_parts.append("Metrics: " + "; ".join(metrics) + ".")
    if open_a and open_b and e["open_sim"] >= 0.42:
        quote_parts.append(f'This task opens: "{open_a}"')
        quote_parts.append(f'Matched task opens: "{open_b}"')
    if shared_sent and e["open_sim"] < 0.85:
        quote_parts.append(f'Shared instruction sentence: "{shared_sent[:220]}"')
    if shared_expl:
        quote_parts.append(f'Shared task.toml write-up: "{shared_expl[:200]}"')
    if shared_rub:
        quote_parts.append(f'Shared rubric criterion: "{shared_rub[:160]}"')
    if code_block and e["frac"] >= 0.45:
        quote_parts.append("Shared oracle code (longest block):\n" + code_block)

    return {
        "primary_trigger": trig,
        "opening_a": open_a, "opening_b": open_b,
        "shared_instr_sentence": shared_sent[:240] if shared_sent else "",
        "shared_explain_sentence": shared_expl[:240] if shared_expl else "",
        "shared_rubric_criterion": shared_rub[:200] if shared_rub else "",
        "sample_code_block": code_block,
        "sample_code_total_lines": blk_total,
        "evidence_quote": "\n".join(quote_parts),
    }


def solution_fraction(a, b):
    total, longest, _ = shared_block(a, b)
    return total / max(1, min(len(sub_lines[a]), len(sub_lines[b]))), longest, total


def test_identical(a, b):
    ta, tb = byk[a]["test_norm"], byk[b]["test_norm"]
    if not ta or not tb:
        return False
    sa, sb = set(ta.split("\n")), set(tb.split("\n"))
    return len(sa & sb) / max(1, len(sa | sb)) >= 0.9


def descriptor(k):
    s = re.sub(r"`[^`]*`", "", byk[k]["instr_full"].strip())
    s = re.sub(r"\s{2,}", " ", s).strip()
    m = re.match(r"(.{0,140}?[.!?])", s)
    return (m.group(1) if m else s[:140]).strip()


_fc = {}


def _face(k):
    if k not in _fc:
        _fc[k] = re.sub(r"^the\s+", "", descriptor(k).lower())[:100].rstrip(" .,")
    return _fc[k]


# ---------- evidence + classification ----------
def evidence(a, b, pr):
    frac, blk_n, blk_total = solution_fraction(a, b)
    ss = shared_sents(a, b)
    open_sim, shared_par = para_evidence(a, b)
    # The rubric and write-up axes only carry weight when there is enough authored
    # text on both sides — a two-line rubric or a one-sentence write-up matches by
    # coincidence, not by cloning.
    rub_ok = min(len(rub_bodies[a]), len(rub_bodies[b])) >= 3
    meta_ok = min(len(byk[a].get("explain_raw", "")), len(byk[b].get("explain_raw", ""))) >= 200
    return {"frac": frac, "blk_n": blk_n, "blk_total": blk_total, "ss": ss, "n_ss": len(ss),
            "tst": test_identical(a, b), "isim": pr.get("instr_sim", 0.0),
            "meta_sim": pr.get("meta_sim", 0.0) if meta_ok else 0.0,
            "rub_sim": pr.get("rubric_sim", 0.0) if rub_ok else 0.0,
            "open_sim": open_sim, "shared_par": shared_par}


# A rubric or a set of write-ups this close was not written twice.
RUBRIC_CLONE = 0.85
METADATA_CLONE = 0.85


def instr_tier(e, within_tasker=False, factory_hit=False):
    """Tier implied by instruction PARAGRAPH matching alone."""
    maj_open = 0.70 if (within_tasker or factory_hit) else 0.85
    med_open = 0.55 if (within_tasker or factory_hit) else 0.65
    if e["open_sim"] >= maj_open:
        return "major"
    if e["shared_par"] >= 2 or (e["open_sim"] >= med_open and e["shared_par"] >= 1):
        return "medium"
    if e["n_ss"] >= 1 or e["isim"] >= 0.28 or e["open_sim"] >= 0.42:
        return "minor"
    return None


def classify(e, within_tasker=False, factory_hit=False, factory_score=0):
    """Combine instruction tier with oracle / verifier / rubric / metadata evidence."""
    if e["isim"] >= 0.93 and (e["n_ss"] >= 2 or e["frac"] >= 0.85):
        return "exact"
    it = instr_tier(e, within_tasker=within_tasker, factory_hit=factory_hit)
    reskin_sol = e["frac"] >= 0.55 and e["blk_n"] >= 10
    mold = e["frac"] >= 0.5 and e["blk_n"] >= 8
    rubric_clone = e["rub_sim"] >= RUBRIC_CLONE
    metadata_clone = e["meta_sim"] >= METADATA_CLONE
    factory_major = factory_score >= 50
    factory_medium = factory_score >= 35 and not factory_major
    if (it == "major" or reskin_sol or factory_major or (rubric_clone and metadata_clone)
            or (e["tst"] and it in ("major", "medium"))):
        return "major"
    if it == "medium" or mold or factory_medium or e["tst"] or rubric_clone or metadata_clone:
        return "medium"
    if it == "minor":
        return "minor"
    return None


RANK = {"exact": 4, "major": 3, "medium": 2, "minor": 1, None: 0}
VLABEL = {"exact": "EXACT-DUPLICATE", "major": "MAJOR-TEMPLATE",
          "medium": "MEDIUM-OVERLAP", "minor": "MINOR-OVERLAP"}
BUCKETMAP = {"exact": "<=90%", "major": "<=90%", "medium": "<=60%", "minor": "<=40%"}


def best_partner(k):
    bk = be = bc = None
    bs = -1
    seen = set()
    who = tk_of(k)
    pt = per_task_bp.get(k, {})
    factory_hit = bool(pt.get("factory_opening"))
    for o, pr in cand.get(k, []):
        if o in seen:
            continue
        seen.add(o)
        within = tk_of(o) == who
        e = evidence(k, o, pr)
        fb = FACTORY_BEST.get(k)
        fscore = fb["factory_score"] if fb and fb.get("partner") == o else 0
        cls = classify(e, within_tasker=within, factory_hit=factory_hit, factory_score=fscore)
        if cls is None:
            continue
        sc = (RANK[cls] * 1000 + e["open_sim"] * 100 + e["frac"] * 50 + e["isim"] * 50
              + e["rub_sim"] * 25 + e["meta_sim"] * 25 + e["n_ss"] + fscore)
        if sc > bs:
            bs, bk, be, bc = sc, o, e, cls
    # Factory-only match: the pairwise pipeline found nothing but the mold is shared.
    if bk is None and k in FACTORY_BEST:
        fb = FACTORY_BEST[k]
        if fb["factory_score"] >= 35:
            o = fb["partner"]
            pr = {"instr_sim": fb.get("open_sim", 0)}
            e = evidence(k, o, pr)
            e["open_sim"] = max(e["open_sim"], fb.get("open_sim", 0))
            cls = classify(e, within_tasker=fb.get("within_tasker", False),
                           factory_hit=factory_hit, factory_score=fb["factory_score"])
            if cls:
                bk, be, bc = o, e, cls
    return bk, be, bc


def fam(k, pred):
    return sorted({o for o, pr in cand.get(k, []) if pred(evidence(k, o, pr))})


def names_list(ks, limit=3):
    return ", ".join(tid(x) for x in ks[:limit])


VERDICT, CATS, BUCKET, NOTES, MATCH, CROSS, EVID = {}, {}, {}, {}, {}, {}, {}


def build():
    for k in byk:
        me, who = tid(k), tk_of(k)
        sib, e, cls = best_partner(k)
        if sib is None:
            VERDICT[k] = "UNIQUE"
            BUCKET[k] = "<=25%"
            CATS[k] = ["none (independently authored)"]
            MATCH[k] = ""
            CROSS[k] = False
            EVID[k] = {}
            NOTES[k] = (f"\"{me}\" (by {who}) is independently authored. Its problem — {_face(k)} — does "
                        f"not match any other task: opening paragraph not mail-merged, no shared oracle "
                        f"code, no identical verifier, no reused rubric or task.toml write-up.")
            continue
        cross = tk_of(sib) != who
        scope = "another tasker" if cross else "the same tasker"
        CROSS[k] = cross
        MATCH[k] = sib
        pct = int(round(e["frac"] * 100))
        ipct = int(round(e["isim"] * 100))
        opct = int(round(e["open_sim"] * 100))
        bundle = build_evidence_bundle(k, sib, e, cls)
        EVID[k] = {"match": sib, "match_tasker": tk_of(sib), "cross": cross, "tier": cls,
                   "instr_pct": ipct, "open_para_pct": opct, "shared_paras": e["shared_par"],
                   "sol_pct": pct, "sol_lines": e["blk_n"],
                   "sol_total_lines": bundle["sample_code_total_lines"],
                   "tests_identical": bool(e["tst"]), "shared_sentences": e["n_ss"],
                   "meta_pct": int(round(e["meta_sim"] * 100)),
                   "rubric_pct": int(round(e["rub_sim"] * 100)),
                   "primary_trigger": bundle["primary_trigger"],
                   "opening_a": bundle["opening_a"], "opening_b": bundle["opening_b"],
                   "shared_instr_sentence": bundle["shared_instr_sentence"],
                   "shared_explain_sentence": bundle["shared_explain_sentence"],
                   "shared_rubric_criterion": bundle["shared_rubric_criterion"],
                   "sample_code_block": bundle["sample_code_block"],
                   "evidence_quote": bundle["evidence_quote"],
                   "sample_sentence": bundle["shared_instr_sentence"] or bundle["opening_a"][:240],
                   "sample_code": (bundle["sample_code_block"].split("\n")[0][:160]
                                   if bundle["sample_code_block"] else "")}
        VERDICT[k] = VLABEL[cls]
        BUCKET[k] = BUCKETMAP[cls]
        ev = bundle["evidence_quote"]
        kin_n = len([x for x in fam(k, lambda ee: classify(ee) in ("major", "exact")) if x != sib])

        if cls == "exact":
            CATS[k] = ["same task resubmitted/copied (instruction ~identical)"] + (["CROSS-TASKER"] if cross else [])
            NOTES[k] = (f"\"{me}\" (by {who}) is essentially the SAME task as \"{tid(sib)}\" ({scope}). "
                        f"Keep one.\n{ev}")
            continue
        if cls == "major":
            cats = ["MAJOR: same problem re-skinned"]
            fb = FACTORY_BEST.get(k)
            if fb and fb.get("partner") == sib and fb.get("factory_score", 0) >= 35:
                cats.append("FACTORY-SIBLING: shared task-factory mold")
                cats.extend(fb.get("reasons", [])[:2])
            if bundle["primary_trigger"] == "opening_para_mailmerge":
                cats.append("opening paragraph mail-merged")
            if e["blk_total"] >= 12 or bundle["primary_trigger"] == "oracle_reskin":
                cats.append("near-identical oracle solution")
            if e["tst"]:
                cats.append("identical verifier")
            if e["rub_sim"] >= RUBRIC_CLONE:
                cats.append("RUBRIC-CLONE")
            if e["meta_sim"] >= METADATA_CLONE:
                cats.append("METADATA-CLONE")
            if cross:
                cats.append("CROSS-TASKER")
            CATS[k] = cats
            kin_suffix = (f", plus {kin_n} more in the same family (e.g. "
                          f"{names_list([x for x in fam(k, lambda ee: classify(ee) in ('major', 'exact')) if x != sib], 2)})"
                          if kin_n else "")
            NOTES[k] = (f"\"{me}\" (by {who}) is a MAJOR template match with \"{tid(sib)}\" "
                        f"({scope}{kin_suffix}). Keep one representative; the rest are redundant.\n{ev}")
            continue
        if cls == "medium":
            cats = ["MEDIUM: shared boilerplate across paragraphs (sentences differ contextually)"
                    + (" / shared oracle mold" if e["frac"] >= 0.5 else "")]
            if e["rub_sim"] >= RUBRIC_CLONE:
                cats.append("RUBRIC-CLONE")
            if e["meta_sim"] >= METADATA_CLONE:
                cats.append("METADATA-CLONE")
            if cross:
                cats.append("CROSS-TASKER")
            CATS[k] = cats
            NOTES[k] = (f"\"{me}\" (by {who}) has MEDIUM overlap with \"{tid(sib)}\" ({scope}). "
                        f"Different problems but shared scaffold — reduce boilerplate.\n{ev}")
            continue
        CATS[k] = ["MINOR: scattered wording overlap (not conclusively boilerplate)"] + (["CROSS-TASKER"] if cross else [])
        NOTES[k] = (f"\"{me}\" (by {who}) has MINOR overlap with \"{tid(sib)}\" ({scope}). "
                    f"Keep; light touch-up only.\n{ev}")


build()
if BP:
    fs = BP.get("summary", {})
    print("Factory mold:", fs.get("factory_opening_count", 0), "factory-style openings |",
          fs.get("factory_pair_count", 0), "factory pairs",
          f"({fs.get('factory_pair_cross', 0)} cross-tasker) |",
          fs.get("scaffold_cluster_count", 0), "scaffold clusters |",
          fs.get("rubric_cluster_count", 0), "rubric clusters")
print("Verdict totals:", dict(Counter(VERDICT.values())))
print("Cross-tasker flags (non-UNIQUE):",
      sum(1 for k in VERDICT if VERDICT[k] != "UNIQUE" and CROSS.get(k)))
for tkn in taskers:
    ks = [k for k in byk if tk_of(k) == tkn]
    c = Counter(VERDICT[k] for k in ks)
    print(f"  {tkn:<12} EX={c.get('EXACT-DUPLICATE', 0):<3} MAJ={c.get('MAJOR-TEMPLATE', 0):<3} "
          f"MED={c.get('MEDIUM-OVERLAP', 0):<3} MIN={c.get('MINOR-OVERLAP', 0):<3} "
          f"U={c.get('UNIQUE', 0):<3} n={len(ks)}")
json.dump({"VERDICT": VERDICT, "CATS": CATS, "BUCKET": BUCKET, "NOTES": NOTES, "MATCH": MATCH,
           "CROSS": CROSS, "EVID": EVID}, open(os.path.join(OUT, "recalibrated.json"), "w"))
