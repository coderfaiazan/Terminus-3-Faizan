#!/usr/bin/env python3
"""Stage 5 — generate deliverables: xlsx + per-tasker reports + global report.

Reads fingerprints.json / pairs.json / boilerplate.json / quality.json /
recalibrated.json from AUDIT_OUT and writes into AUDIT_OUT/reports/. Filenames
are prefixed by AUDIT_NAME (default "Batch").

Every report carries the cross-tasker templating numbers AND quoted evidence
(instruction %, opening-paragraph %, oracle %/lines, identical verifier, shared
sentences, rubric/metadata reuse) plus the Terminus 3 compliance verdict from
Stage 3 with its HIGH/MEDIUM/LOW breakdown.
"""
import os, sys, json, hashlib, re
from collections import Counter, defaultdict
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment

OUT = os.environ.get("AUDIT_OUT") or (sys.argv[1] if len(sys.argv) > 1 else None)
ROOTDIR = os.environ.get("AUDIT_BATCH_ROOT", "")
NAME = os.environ.get("AUDIT_NAME", "Batch")
if not OUT:
    sys.exit("usage: AUDIT_OUT=<outdir> [AUDIT_BATCH_ROOT=..] [AUDIT_NAME=..] python3 regen_outputs.py")
RPT = os.path.join(OUT, "reports")
os.makedirs(RPT, exist_ok=True)

fp = json.load(open(os.path.join(OUT, "fingerprints.json")))
QL = {f'{q["tasker"]}/{q["task_id"]}': q for q in json.load(open(os.path.join(OUT, "quality.json")))}
R = json.load(open(os.path.join(OUT, "recalibrated.json")))
V, C, B, N, M, X, EV = R["VERDICT"], R["CATS"], R["BUCKET"], R["NOTES"], R["MATCH"], R["CROSS"], R["EVID"]
P = json.load(open(os.path.join(OUT, "pairs.json")))["pairs"]
byk = {f'{t["tasker"]}/{t["task_id"]}': t for t in fp}
taskers = sorted({t["tasker"] for t in fp})
ORDER = {"EXACT-DUPLICATE": 0, "MAJOR-TEMPLATE": 1, "MEDIUM-OVERLAP": 2, "MINOR-OVERLAP": 3, "UNIQUE": 4}
FLAGGED = ("EXACT-DUPLICATE", "MAJOR-TEMPLATE", "MEDIUM-OVERLAP", "MINOR-OVERLAP")
CORDER = {"BLOCK": 0, "NOTE": 1, "MINOR": 2, "PASS": 3}


def short(s, n=42):
    return s if len(s) <= n else s[:n - 1] + "…"


def tk_of(k):
    return k.split("/", 1)[0]


def xlsx_safe(val):
    if not isinstance(val, str):
        return val
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", val)


def compliance(k):
    return QL.get(k) or {"verdict": "PASS", "verdict_reason": "no static compliance failures",
                         "flags": [], "n_high": 0, "n_medium": 0, "n_low": 0}


def compliance_note(k, limit=None):
    q = compliance(k)
    if not q["flags"]:
        return ("PASS. No Terminus 3 static compliance failure: manifest complete, verifier wired for "
                "separate mode, no answer leakage, oracle deterministic.")
    bits = [f"{q['verdict']} — {q['verdict_reason']}."]
    flags = q["flags"] if limit is None else q["flags"][:limit]
    for f in flags:
        bits.append(f"[{f['sev']} {f['code']}] {f['msg']}." + (f" {f['hint']}" if f.get("hint") else ""))
    if limit is not None and len(q["flags"]) > limit:
        bits.append(f"(+{len(q['flags']) - limit} more)")
    return " ".join(bits)


def ev_cell(k):
    e = EV.get(k) or {}
    bits = []
    if e.get("primary_trigger"):
        bits.append(f"trigger: {e['primary_trigger'].replace('_', ' ')}")
    if e.get("open_para_pct") is not None:
        bits.append(f"open-para {e['open_para_pct']}%")
    if e.get("instr_pct") is not None:
        bits.append(f"instr {e['instr_pct']}%")
    if e.get("shared_paras"):
        bits.append(f"{e['shared_paras']} shared paras")
    if e.get("sol_lines"):
        total = e.get("sol_total_lines")
        oracle = f"oracle {e['sol_pct']}% ({e['sol_lines']} lines"
        if total and total != e["sol_lines"]:
            oracle += f", {total} total"
        bits.append(oracle + ")")
    if e.get("tests_identical"):
        bits.append("verifier identical")
    if e.get("shared_sentences"):
        bits.append(f"{e['shared_sentences']} shared sentences")
    if e.get("meta_pct", 0) >= 60:
        bits.append(f"metadata {e['meta_pct']}%")
    if e.get("rubric_pct", 0) >= 60:
        bits.append(f"rubric {e['rubric_pct']}%")
    return ", ".join(bits) or "—"


def render_evidence_note(k, task_id, verdict, note, evid):
    lines = [f"- **{task_id}** — {verdict}. {note.split(chr(10))[0]}"]
    eq = evid.get("evidence_quote", "")
    if not eq:
        return lines
    pre, _, code = eq.partition("Shared oracle code (longest block):\n")
    for ln in pre.split("\n"):
        if ln.strip():
            lines.append(f"  - {ln.strip()}")
    if code.strip():
        lines.append("  - Shared oracle code (longest block):")
        lines.append("  ```")
        lines.extend(code.rstrip().split("\n"))
        lines.append("  ```")
    return lines


# ---------------- XLSX ----------------
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Findings"
hdr = ["tasker", "task name", "category", "difficulty", "instructions.md", "similarity verdict", "scope",
       "matches task", "matched tasker", "similarity evidence", "similarity notes",
       "compliance verdict", "HIGH", "MED", "LOW", "compliance findings"]
ws.append(hdr)
for c in range(1, len(hdr) + 1):
    cell = ws.cell(1, c)
    cell.font = Font(bold=True, color="FFFFFF")
    cell.fill = PatternFill("solid", fgColor="305496")
    cell.alignment = Alignment(vertical="top", wrap_text=True)
vfill = {"EXACT-DUPLICATE": "C00000", "MAJOR-TEMPLATE": "F4B084", "MEDIUM-OVERLAP": "FFD966",
         "MINOR-OVERLAP": "FFF2CC", "UNIQUE": "C6EFCE"}
cfill = {"BLOCK": "C00000", "NOTE": "FFD966", "MINOR": "FFF2CC", "PASS": "C6EFCE"}
for k in sorted(byk, key=lambda x: (ORDER[V[x]], CORDER[compliance(x)["verdict"]], x)):
    t = byk[k]
    e = EV.get(k) or {}
    q = compliance(k)
    scope = ("cross-tasker" if X.get(k) else "within-tasker") if V[k] != "UNIQUE" else ""
    cat = "/".join(x for x in (t.get("category", ""), t.get("subcategory", "")) if x)
    row = [xlsx_safe(x) if isinstance(x, str) else x for x in
           [t["tasker"], t["task_id"], cat, t.get("difficulty", ""), t.get("instr_full", ""),
            V[k], scope, (M.get(k, "").split("/", 1)[1] if M.get(k) else ""),
            e.get("match_tasker", ""), ev_cell(k), N[k],
            q["verdict"], q["n_high"], q["n_medium"], q["n_low"], compliance_note(k)]]
    ws.append(row)
    r = ws.max_row
    ws.cell(r, 6).fill = PatternFill("solid", fgColor=vfill.get(V[k], "FFFFFF"))
    if V[k] in ("EXACT-DUPLICATE", "MAJOR-TEMPLATE"):
        ws.cell(r, 6).font = Font(color="FFFFFF" if V[k] == "EXACT-DUPLICATE" else "000000", bold=True)
    ws.cell(r, 12).fill = PatternFill("solid", fgColor=cfill.get(q["verdict"], "FFFFFF"))
    if q["verdict"] == "BLOCK":
        ws.cell(r, 12).font = Font(color="FFFFFF", bold=True)
    for c in range(1, len(hdr) + 1):
        ws.cell(r, c).alignment = Alignment(vertical="top", wrap_text=True)
for i, w in enumerate([12, 34, 20, 11, 62, 17, 13, 32, 12, 42, 70, 12, 6, 6, 6, 80], 1):
    ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
ws.freeze_panes = "A2"

# second sheet: one row per compliance finding, for filtering by check code
ws2 = wb.create_sheet("Compliance findings")
h2 = ["tasker", "task name", "severity", "check", "finding", "how to read it"]
ws2.append(h2)
for c in range(1, len(h2) + 1):
    cell = ws2.cell(1, c)
    cell.font = Font(bold=True, color="FFFFFF")
    cell.fill = PatternFill("solid", fgColor="833C0C")
    cell.alignment = Alignment(vertical="top", wrap_text=True)
sfill = {"HIGH": "F4B084", "MEDIUM": "FFD966", "LOW": "FFF2CC"}
for k in sorted(QL, key=lambda x: (CORDER[QL[x]["verdict"]], x)):
    for f in QL[k]["flags"]:
        ws2.append([xlsx_safe(v) for v in [tk_of(k), k.split("/", 1)[1], f["sev"], f["code"],
                                           f["msg"], f.get("hint", "")]])
        r = ws2.max_row
        ws2.cell(r, 3).fill = PatternFill("solid", fgColor=sfill.get(f["sev"], "FFFFFF"))
        for c in range(1, len(h2) + 1):
            ws2.cell(r, c).alignment = Alignment(vertical="top", wrap_text=True)
for i, w in enumerate([12, 34, 10, 12, 80, 70], 1):
    ws2.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
ws2.freeze_panes = "A2"
wb.save(os.path.join(RPT, f"{NAME}_Task_Similarity_Findings.xlsx"))
print("xlsx written")


def vc(keys):
    return Counter(V[k] for k in keys)


def cvc(keys):
    return Counter(compliance(k)["verdict"] for k in keys)


def mdtab(rows, head):
    o = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    for r in rows:
        o.append("| " + " | ".join(str(x).replace("\n", " ").replace("|", "\\|") for x in r) + " |")
    return "\n".join(o)


# ---------------- per-tasker reports ----------------
for tk in taskers:
    keys = sorted((k for k in byk if tk_of(k) == tk), key=lambda x: (ORDER[V[x]], x))
    c = vc(keys)
    q = cvc(keys)
    L = []
    ncross = {v: sum(1 for k in keys if V[k] == v and X.get(k)) for v in FLAGGED}
    L.append(f"# Terminus 3 Similarity & Compliance Report — {tk}\n")
    L.append(f"**Tasks:** {len(keys)} | EXACT {c.get('EXACT-DUPLICATE', 0)} / MAJOR {c.get('MAJOR-TEMPLATE', 0)} / "
             f"MEDIUM {c.get('MEDIUM-OVERLAP', 0)} / MINOR {c.get('MINOR-OVERLAP', 0)} / "
             f"UNIQUE {c.get('UNIQUE', 0)}\n")
    L.append(f"**Compliance:** BLOCK {q.get('BLOCK', 0)} / NOTE {q.get('NOTE', 0)} / "
             f"MINOR {q.get('MINOR', 0)} / PASS {q.get('PASS', 0)} — BLOCK means at least one High "
             f"criterion failed, or two or more Mediums did.\n")
    L.append(f"**Cross-tasker templating:** {sum(ncross.values())} of this tasker's tasks match a task by a "
             f"DIFFERENT tasker (EXACT {ncross['EXACT-DUPLICATE']}, MAJOR {ncross['MAJOR-TEMPLATE']}, "
             f"MEDIUM {ncross['MEDIUM-OVERLAP']}, MINOR {ncross['MINOR-OVERLAP']}).\n")
    L.append("Tiering: **MAJOR** = opening paragraph mail-merged (only filenames/domain nouns swapped), "
             "near-identical oracle/verifier, or a reused rubric *and* task.toml write-up; "
             "**MEDIUM** = 2-3 paragraphs share boilerplate but sentences differ contextually, a shared "
             "oracle mold, or a cloned rubric/write-up alone; **MINOR** = scattered wording overlap only. "
             "Cross-tasker matches are the most serious.\n")

    cross_rows = [[byk[k]["task_id"], V[k], EV[k].get("match_tasker", ""),
                   short(M[k].split("/", 1)[1]), ev_cell(k)] for k in keys if X.get(k) and V[k] in FLAGGED]
    if cross_rows:
        L.append("## Cross-tasker matches (evidence)")
        L.append(mdtab(cross_rows, ["this task", "verdict", "matched tasker", "matched task", "evidence"]) + "\n")

    L.append("## Per-task verdicts")
    rows = [[byk[k]["task_id"], V[k], ("cross" if X.get(k) else "within") if V[k] != "UNIQUE" else "-",
             (M[k].split("/", 1)[1] if M.get(k) else ""), ev_cell(k),
             compliance(k)["verdict"],
             f"{compliance(k)['n_high']}/{compliance(k)['n_medium']}/{compliance(k)['n_low']}"]
            for k in keys]
    L.append(mdtab(rows, ["task", "similarity", "scope", "matches", "evidence", "compliance", "H/M/L"]))

    L.append("\n## Standalone evidence notes")
    for k in keys:
        L.extend(render_evidence_note(k, byk[k]["task_id"], V[k], N[k], EV.get(k) or {}))

    L.append("\n## Terminus 3 compliance review")
    blocked = [k for k in keys if compliance(k)["verdict"] == "BLOCK"]
    if blocked:
        L.append(f"{len(blocked)} task(s) fail the acceptance rule and must not be accepted as submitted.\n")
    for k in keys:
        qq = compliance(k)
        if not qq["flags"]:
            continue
        L.append(f"- **{byk[k]['task_id']}** — {qq['verdict']} ({qq['verdict_reason']})")
        for f in qq["flags"]:
            L.append(f"  - `{f['sev']}` **{f['code']}** — {f['msg']}"
                     + (f"  \n    _{f['hint']}_" if f.get("hint") else ""))
    if not any(compliance(k)["flags"] for k in keys):
        L.append("_No static compliance failures in this tasker's submissions._")
    open(os.path.join(RPT, f"{tk}__report.md"), "w").write("\n".join(L) + "\n")


# ---------------- global report ----------------
def imd5(k):
    if not ROOTDIR:
        return None
    p = os.path.join(ROOTDIR, k.split("/", 1)[0], k.split("/", 1)[1], "instruction.md")
    try:
        return hashlib.md5(open(p, "rb").read()).hexdigest()
    except Exception:
        return None


allc = vc(list(byk))
allq = cvc(list(byk))
cross_flagged = [k for k in byk if V[k] in FLAGGED and X.get(k)]
G = []
G.append(f"# Terminus 3 Cross-Tasker Similarity & Compliance Report — {NAME}\n")
G.append(f"**Scope:** {len(taskers)} taskers — {len(byk)} tasks\n")
G.append("## 1. Executive summary\n")
G.append(mdtab([["Taskers", len(taskers)], ["Total tasks", len(byk)],
                ["EXACT-DUPLICATE", allc.get('EXACT-DUPLICATE', 0)],
                ["MAJOR-TEMPLATE", allc.get('MAJOR-TEMPLATE', 0)],
                ["MEDIUM-OVERLAP", allc.get('MEDIUM-OVERLAP', 0)],
                ["MINOR-OVERLAP", allc.get('MINOR-OVERLAP', 0)],
                ["UNIQUE", allc.get('UNIQUE', 0)],
                ["Cross-tasker flagged tasks", len(cross_flagged)],
                ["Compliance BLOCK", allq.get('BLOCK', 0)],
                ["Compliance NOTE", allq.get('NOTE', 0)],
                ["Compliance PASS/MINOR", allq.get('PASS', 0) + allq.get('MINOR', 0)]],
               ["Metric", "Value"]))
G.append("\n**Tiers.** *EXACT-DUPLICATE* = the same task again (instruction+solution+tests ~identical). "
         "*MAJOR-TEMPLATE* = opening paragraph matches with only filenames/domain nouns swapped "
         "(mail-merge), near-identical oracle solution/verifier, or a reused rubric *and* task.toml "
         "write-up — the same problem in different clothing. *MEDIUM-OVERLAP* = 2-3 paragraphs share "
         "boilerplate but sentences differ contextually, a shared oracle mold, or a cloned rubric or "
         "write-up on a different problem. *MINOR-OVERLAP* = only scattered words match. *UNIQUE* = "
         "independently authored.\n")
G.append("**Compliance verdicts.** *BLOCK* = at least one High-severity criterion failed, or two or more "
         "Mediums did — not acceptable as submitted. *NOTE* = one Medium failure, acceptable with the "
         "failure recorded in the acceptance comments. *MINOR* = Low-severity only. *PASS* = clean.\n")

G.append("## 2. Per-tasker summary (with cross-tasker counts)")
rows = []
for tk in taskers:
    keys = [k for k in byk if tk_of(k) == tk]
    c = vc(keys)
    q = cvc(keys)
    nc = sum(1 for k in keys if V[k] in FLAGGED and X.get(k))
    rows.append([tk, len(keys), c.get('EXACT-DUPLICATE', 0), c.get('MAJOR-TEMPLATE', 0),
                 c.get('MEDIUM-OVERLAP', 0), c.get('MINOR-OVERLAP', 0), c.get('UNIQUE', 0), nc,
                 q.get('BLOCK', 0), q.get('NOTE', 0)])
rows.append(["TOTAL", len(byk), allc.get('EXACT-DUPLICATE', 0), allc.get('MAJOR-TEMPLATE', 0),
             allc.get('MEDIUM-OVERLAP', 0), allc.get('MINOR-OVERLAP', 0), allc.get('UNIQUE', 0),
             len(cross_flagged), allq.get('BLOCK', 0), allq.get('NOTE', 0)])
G.append(mdtab(rows, ["Tasker", "Tasks", "EXACT", "MAJOR", "MEDIUM", "MINOR", "UNIQUE",
                      "cross-tasker", "BLOCK", "NOTE"]))

cmaj = sum(1 for k in cross_flagged if V[k] == "MAJOR-TEMPLATE")
cmed = sum(1 for k in cross_flagged if V[k] == "MEDIUM-OVERLAP")
cmin = sum(1 for k in cross_flagged if V[k] == "MINOR-OVERLAP")
cexa = sum(1 for k in cross_flagged if V[k] == "EXACT-DUPLICATE")
G.append(f"\n**Cross-tasker templating numbers:** {len(cross_flagged)} tasks match a task authored under a "
         f"different tasker — {cexa} EXACT, {cmaj} MAJOR, {cmed} MEDIUM, {cmin} MINOR.\n")


# §3 same task under different IDs
def _find(par, x):
    while par[x] != x:
        par[x] = par[par[x]]
        x = par[x]
    return x


edges = [p for p in P if p["cross"] and p["solve_sim"] >= 0.97 and p["test_sim"] >= 0.97]
par = {}
for p in edges:
    par.setdefault(p["a"], p["a"])
    par.setdefault(p["b"], p["b"])
for p in edges:
    ra, rb = _find(par, p["a"]), _find(par, p["b"])
    if ra != rb:
        par[ra] = rb
clusters = defaultdict(list)
for nkey in par:
    clusters[_find(par, nkey)].append(nkey)
id_clusters = [sorted(v) for v in clusters.values() if len({tk_of(m) for m in v}) >= 2]


def best_edge(a, b):
    for p in P:
        if {p["a"], p["b"]} == {a, b}:
            return p
    return None


G.append("\n## 3. Same task submitted under different tasker IDs (most serious)\n")
G.append("One task appearing under two or more tasker accounts (identical oracle + verifier; DITTO = "
         "instruction identical too). This is the same task, not a re-skin.\n")
if id_clusters:
    idrows = []
    for cl in sorted(id_clusters, key=lambda c: -len({tk_of(m) for m in c})):
        tks = sorted({tk_of(m) for m in cl})
        e = None
        for i in range(len(cl)):
            for j in range(i + 1, len(cl)):
                if tk_of(cl[i]) != tk_of(cl[j]):
                    e = best_edge(cl[i], cl[j]) or e
        ditto = e and e["instr_sim"] >= 0.99 and e["solve_sim"] >= 0.99 and e["test_sim"] >= 0.99
        md5s = {imd5(m) for m in cl}
        tier = ("DITTO (instruction+solution+tests identical)" if ditto and len([h for h in md5s if h]) == 1
                else "DITTO (solution+tests identical; instruction ~identical)" if ditto
                else "SAME-SOLUTION (identical oracle+verifier; instruction reworded)")
        label = "; ".join(f"{tk_of(m)}: {short(m.split('/', 1)[1], 38)}" for m in cl[:6]) + \
                (" …" if len(cl) > 6 else "")
        sim = (f"instr {int(round(e['instr_sim'] * 100))}%, oracle {int(round(e['solve_sim'] * 100))}%, "
               f"verifier {int(round(e['test_sim'] * 100))}%" if e else "—")
        idrows.append([tier, len(tks), len(cl), label, sim])
    G.append(mdtab(idrows, ["tier", "# taskers", "# submissions", "tasker: task", "similarity"]))
else:
    G.append("_No task was found submitted identically under different tasker IDs._\n")

# §4 all cross-tasker flagged with evidence
G.append("\n## 4. All cross-tasker matches (with evidence)\n")
seen = set()
crows = []
for k in sorted(cross_flagged, key=lambda x: (ORDER[V[x]], -(EV.get(x, {}).get("sol_pct", 0)), x)):
    o = M.get(k)
    if not o:
        continue
    key = tuple(sorted([k, o]))
    if key in seen:
        continue
    seen.add(key)
    crows.append([short(k.split("/", 1)[1]), tk_of(k), short(o.split("/", 1)[1]), tk_of(o), V[k], ev_cell(k)])
G.append(mdtab(crows, ["task A", "tasker A", "task B", "tasker B", "verdict", "evidence"]) if crows else "_None._")

# §4b quoted evidence
G.append("\n## 4b. Quoted evidence for the strongest cross-tasker cases\n")
strongest = sorted((k for k in cross_flagged if (EV.get(k) or {}).get("match")),
                   key=lambda x: -(EV[x].get("open_para_pct", 0) + EV[x].get("sol_pct", 0)))
done = set()
shown = 0
for k in strongest:
    o = M[k]
    key = tuple(sorted([k, o]))
    if key in done:
        continue
    done.add(key)
    e = EV[k]
    G.append(f"**{k}**  ↔  **{o}** — {V[k]}  \n")
    if e.get("evidence_quote"):
        pre, _, code = e["evidence_quote"].partition("Shared oracle code (longest block):\n")
        for part in pre.split("\n"):
            if part.strip():
                G.append(f"  - {part.strip()}  ")
        if code.strip():
            G.append("  - Shared oracle code (longest block):")
            G.append("  ```")
            G.extend(code.rstrip().split("\n"))
            G.append("  ```\n")
    else:
        G.append(f"  *Match:* opening-paragraph {e.get('open_para_pct', 0)}%, "
                 f"instruction {e.get('instr_pct', 0)}%, oracle {e.get('sol_pct', 0)}% "
                 f"({e.get('sol_lines', 0)} lines)"
                 + (", verifier identical" if e.get("tests_identical") else "")
                 + f", {e.get('shared_sentences', 0)} shared sentences.  ")
    G.append("")
    shown += 1
    if shown >= 25:
        break
G.append(f"\n_(Showing the {shown} strongest of {len(seen)} cross-tasker pairs; full list with evidence "
         f"in §4 and the xlsx.)_\n")

# §5 within-tasker families
G.append("## 5. Within-tasker template families\n")
fam_rows = []
for tk in taskers:
    keys = [k for k in byk if tk_of(k) == tk]
    maj = sum(1 for k in keys if V[k] == "MAJOR-TEMPLATE" and not X.get(k))
    med = sum(1 for k in keys if V[k] == "MEDIUM-OVERLAP" and not X.get(k))
    ex = sum(1 for k in keys if V[k] == "EXACT-DUPLICATE" and not X.get(k))
    if ex + maj + med:
        fam_rows.append([tk, ex, maj, med, len(keys)])
fam_rows.sort(key=lambda r: -(r[1] + r[2] + r[3]))
G.append(mdtab(fam_rows, ["tasker", "within EXACT", "within MAJOR", "within MEDIUM", "total"])
         if fam_rows else "_None._")

# §5b factory mold
G.append("\n## 5b. Factory mold / shared scaffold (Stage 2b)\n")
bp_path = os.path.join(OUT, "boilerplate.json")
if os.path.isfile(bp_path):
    bp = json.load(open(bp_path))
    bs = bp.get("summary", {})
    G.append(mdtab([
        ["Factory-style openings", bs.get("factory_opening_count", 0)],
        ["Factory pairs (score ≥35)", bs.get("factory_pair_count", 0)],
        ["…of which cross-tasker", bs.get("factory_pair_cross", 0)],
        ["Opening-template clusters (≥3)", bs.get("cluster_count", 0)],
        ["Identical environment/ scaffold clusters (≥3)", bs.get("scaffold_cluster_count", 0)],
        ["Rubric clusters (≥3 same criteria)", bs.get("rubric_cluster_count", 0)],
        ["Cross-tasker scaffold clusters", bs.get("cross_scaffold_cluster_count", 0)],
    ], ["Metric", "Value"]) + "\n")
    for label, keyname in (("Opening-template clusters", "factory_clusters"),
                           ("Identical environment/ scaffold clusters", "scaffold_clusters"),
                           ("Rubric clusters", "rubric_clusters"),
                           ("Cross-tasker scaffold clusters", "cross_tasker_scaffold_clusters")):
        cls = bp.get(keyname, [])
        if cls:
            G.append(f"\n**{label}:**\n")
            for cl in cls[:10]:
                names = ", ".join(short(t.split("/", 1)[-1], 30) for t in cl.get("tasks", []))
                G.append(f"- **{cl.get('tasker', '*')}** ({cl['size']} tasks): {names}")
    factory_sibling = sum(1 for k in byk if "FACTORY-SIBLING" in " ".join(C.get(k, [])))
    G.append(f"\n**FACTORY-SIBLING verdict tags:** {factory_sibling} tasks.\n")
else:
    G.append("_boilerplate.json not found — run `python3 boilerplate.py` (Stage 2b)._\n")

# §6 compliance
G.append("\n## 6. Terminus 3 compliance (Stage 3)\n")
sev_counts = Counter()
code_counts = Counter()
code_sev = {}
for k, q in QL.items():
    for f in q["flags"]:
        sev_counts[f["sev"]] += 1
        code_counts[f["code"]] += 1
        code_sev[f["code"]] = f["sev"]
G.append(f"{allq.get('BLOCK', 0)} task(s) BLOCK, {allq.get('NOTE', 0)} accept-with-note, "
         f"{allq.get('MINOR', 0)} low-only, {allq.get('PASS', 0)} clean. "
         f"Findings by severity: {sev_counts.get('HIGH', 0)} HIGH, {sev_counts.get('MEDIUM', 0)} MEDIUM, "
         f"{sev_counts.get('LOW', 0)} LOW.\n")
if code_counts:
    G.append(mdtab([[c, code_sev[c], n] for c, n in code_counts.most_common(25)],
                   ["check", "severity", "tasks affected"]))
blockers = sorted((k for k in QL if QL[k]["verdict"] == "BLOCK"),
                  key=lambda x: (-QL[x]["n_high"], x))
if blockers:
    G.append("\n**Tasks that cannot be accepted as submitted:**\n")
    for k in blockers[:40]:
        q = QL[k]
        top = "; ".join(f"{f['code']} {f['msg']}" for f in q["flags"] if f["sev"] == "HIGH")[:400] \
              or q["verdict_reason"]
        G.append(f"- **{k}** — {top}")
    if len(blockers) > 40:
        G.append(f"- _(+{len(blockers) - 40} more — see the xlsx 'Compliance findings' sheet)_")
G.append("\nEvery finding above is a static read of the submitted files. Confirm each HIGH against the "
         "task before acting: the checks are tuned for recall so a reviewer sees the candidate, not so "
         "the script issues the verdict.\n")

# §7 recommendation
G.append("\n## 7. Recommended deliverable set\n")
clean_unique = [k for k in byk if V[k] == "UNIQUE" and compliance(k)["verdict"] in ("PASS", "MINOR")]
G.append(f"Keep the {len(clean_unique)} tasks that are both UNIQUE and compliance-clean. "
         f"Drop the {allc.get('EXACT-DUPLICATE', 0)} EXACT-DUPLICATEs. For each MAJOR-TEMPLATE family "
         f"({allc.get('MAJOR-TEMPLATE', 0)} tasks) keep one representative and drop or rewrite the rest, "
         f"prioritising the cross-tasker cases in §3–§4. MEDIUM-OVERLAP tasks are not duplicates but "
         f"reuse boilerplate or scaffold — keep them and reduce the shared material. MINOR-OVERLAP is a "
         f"light touch-up only. Separately, the {allq.get('BLOCK', 0)} compliance BLOCK tasks need "
         f"revision regardless of how novel they are.\n")
open(os.path.join(RPT, f"{NAME}Findings_CROSS_TASKER_REPORT.md"), "w").write("\n".join(G))
print("reports written:", RPT)
print("similarity:", dict(allc), "| cross-tasker flagged:", len(cross_flagged))
print("compliance:", dict(allq))
