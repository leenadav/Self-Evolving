#!/usr/bin/env python3
"""Summarise the oracle dev run (run_oracle.py output) into per-protocol coverage, conflicts (V15), abstentions (V16) and the deep-offset diagnostic."""
import json, sys, os, hashlib, math, collections
OUT, RES = sys.argv[1], sys.argv[2]
SALT = "cgate-v1"
def in_s(u): return hashlib.sha256((SALT + "\x00" + u).encode()).digest()[0] & 1 == 0
OWNER = {"DHCP": "DHCP", "SMB2": "SMBv23", "DNSSEC-EDNS": "DNS"}
inp = json.load(open(f"{OUT}/summary_inputs.json")); flows = inp["flows"]; meta = inp["rule_meta"]
lens = [len(l) // 2 for l in (json.loads(x)["hex"] for x in open(f"{OUT}/msgs.jsonl"))]
VARS = ["A", "A-ANCH", "C-W320", "D", "NEG", "C-ALL", "D-ALL", "NEG-ALL"]
R = {}
for v in VARS:
    L = [json.loads(l) for l in open(f"{OUT}/out_{v}.jsonl")]
    R[v] = {"h": L[0], "m": L[1:-1], "s": L[-1]}
merged = json.load(open(f"{OUT}/merged.compiled.json"))
rules = {r["ID"]: r for r in merged["rules"]}
def cp_upper(k, n, a=0.05):
    if n <= 0 or k >= n: return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(80):
        p = (lo + hi) / 2
        cdf = sum(math.exp(math.lgamma(n+1)-math.lgamma(i+1)-math.lgamma(n-i+1)+i*math.log(p)+(n-i)*math.log(1-p)) for i in range(k+1))
        lo, hi = (p, hi) if cdf > a else (lo, p)
    return hi
def owner(label): return label

labels = sorted({(m[1], m[2]) for m in meta.values() if m[0] == "frame"})
rows = []
for label, tr in labels:
    idx = [i for i, f in enumerate(flows) if f["dpi"] and f["transport"] == tr and f["label"] == label]
    units = {flows[i]["unit"] for i in idx}
    rids = [rid for rid, m in meta.items() if m[1] == label and m[2] == tr and m[0] == "frame"]
    ext = max([rules[r]["extent"] for r in rids] or [0])
    row = {"protocol": label, "transport": tr, "flows": len(idx), "captures": len(units),
           "rules": len(rids), "bits": {r: round(rules[r]["Bits"], 1) for r in rids},
           "unsupported": [r for r in rids if rules[r].get("unsupported")]}
    c_rej = R["C-W320"]["h"]["load"]["rejected"]
    row["admitted_C"] = [r for r in rids if r not in c_rej]
    row["rejected_C"] = {r: c_rej[r] for r in rids if r in c_rej}
    row["theta"] = round(R["C-W320"]["h"]["load"]["theta"], 1)
    if idx:
        row["reach_unknown"] = round(sum(R["C-W320"]["m"][i]["auth"]["status"] == "unknown" for i in idx) / len(idx), 3)
        row["shorter_than_rule_extent"] = sum(lens[i] < ext for i in idx)
    for v in ("A", "A-ANCH", "C-W320", "D", "NEG"):
        hit = [i for i in idx if R[v]["m"][i]["exp"]["result"] == "match" and R[v]["m"][i]["exp"].get("protocol") == label]
        row[f"recall_{v}"] = len(hit)
        row[f"capt_hit_{v}"] = len({flows[i]["unit"] for i in hit})
        # false positives of this protocol's rule on held-out (V) DPI-labelled flows of other protocols
        fp = [i for i, f in enumerate(flows) if f["transport"] == tr and f["dpi"] and f["label"] != label and not in_s(f["unit"])
              and R[v]["m"][i]["exp"]["result"] == "match" and R[v]["m"][i]["exp"].get("protocol") == label]
        row[f"fp_V_{v}"] = len(fp)
        un = [i for i, f in enumerate(flows) if f["transport"] == tr and not f["dpi"] and R[v]["m"][i]["exp"]["result"] == "match" and R[v]["m"][i]["exp"].get("protocol") == label]
        row[f"unlabelled_matches_{v}"] = len(un)
    rows.append(row)

def tally(key): return sum(1 for r in rows if r.get(key, 0) > 0)
frame_protocols = sorted({r["protocol"] for r in rows})
summary = {"protocols_described": len(frame_protocols), "protocol_transport_pairs": len(rows),
           "rules_frame": sum(1 for m in meta.values() if m[0] == "frame"),
           "pairs_with_flows": sum(1 for r in rows if r["flows"] > 0)}
for v in ("A", "A-ANCH", "C-W320", "D", "NEG"):
    full = [r for r in rows if r["flows"] > 0 and r[f"recall_{v}"] == r["flows"]]
    some = [r for r in rows if r["flows"] > 0 and r[f"recall_{v}"] > 0]
    summary[v] = {"pairs_recall_all": len(full), "pairs_recall_any": len(some),
                  "pairs_with_2plus_captures_and_any": sum(1 for r in some if r["captures"] >= 2),
                  "fp_V_total": sum(r[f"fp_V_{v}"] for r in rows), "unlabelled_matches": sum(r[f"unlabelled_matches_{v}"] for r in rows)}
n_nonDPI = sum(1 for f in flows if not f["dpi"])
summary["unlabelled_flows"] = n_nonDPI; summary["dpi_flows"] = len(flows) - n_nonDPI

# V15: conflicts on known-family units (authoritative verdict identified), shadow-all variants
conf = {}
for v in ("C-ALL", "D-ALL", "NEG-ALL"):
    m = R[v]["m"]
    adm = R[v]["h"]["load"]["admitted"]
    known = [i for i, f in enumerate(flows) if f["dpi"] and m[i]["auth"]["status"] == "identified"]
    kunits = {flows[i]["unit"] for i in known}
    bad = [i for i in known if m[i]["exp"]["result"] == "match" and m[i]["exp"].get("protocol") not in (None, flows[i]["label"], OWNER.get(m[i]["exp"].get("protocol"), None))]
    bunits = {flows[i]["unit"] for i in bad}
    unk = [i for i, f in enumerate(flows) if not f["dpi"] and m[i]["exp"]["result"] == "match"]
    conf[v] = {"admitted_rules": adm, "known_family_flows": len(known), "known_family_units": len(kunits), "conflict_flows": len(bad), "conflict_units": len(bunits),
               "conflict_unit_rate": round(len(bunits) / max(1, len(kunits)), 4), "conflict_unit_upper95": round(cp_upper(len(bunits), len(kunits)), 4),
               "conflict_flow_rate": round(len(bad) / max(1, len(known)), 4), "conflict_flow_upper95": round(cp_upper(len(bad), len(known)), 4),
               "unlabelled_flows_matched": len(unk), "unlabelled_flows_total": n_nonDPI,
               "worst_case_conflict_unit_rate_if_unlabelled_all_conflict": None}
    # worst case: every unlabelled flow that matched is a conflict (units are captures)
    uu = {flows[i]["unit"] for i in unk} | bunits
    conf[v]["worst_case_conflict_units"] = len(uu)
    conf[v]["worst_case_unit_rate"] = round(len(uu) / max(1, len(kunits | {flows[i]["unit"] for i in unk})), 4)
    # strictest worst case: EVERY unlabelled flow counted as a conflict (matched or not), in flows
    conf[v]["worst_case_all_unlabelled_flow_rate"] = round((len(bad) + n_nonDPI) / max(1, len(known) + n_nonDPI), 4)
    conf[v]["by_protocol"] = dict(collections.Counter(m[i]["exp"].get("protocol") for i in bad).most_common(8))
neg, ref = conf["NEG-ALL"], conf["C-ALL"]
conf["forced_vs_gated"] = {"neg_unit_rate": neg["conflict_unit_rate"], "gated_unit_upper95": ref["conflict_unit_upper95"],
                           "ratio_lower_bound": round(neg["conflict_unit_rate"] / ref["conflict_unit_upper95"], 1) if ref["conflict_unit_upper95"] else None,
                           "note": "NEG point rate over the gated variant's one-sided 95% upper bound (a conservative lower bound of the ratio); gated has 0 conflicts"}
summary["V15"] = conf

# V16: abstentions
ab = {}
for v in ("C-W320", "D", "C-ALL", "D-ALL", "NEG-ALL"):
    m = R[v]["m"]
    c = collections.Counter()
    for x in m:
        e = x["exp"]
        if e["result"] == "match": c["match"] += 1
        elif e["result"] == "abstain": c["abstain:" + (e.get("abstain_reason") or "")] += 1
        else: c["no_match"] += 1
    mm = c["match"] + c["abstain:multi-protocol-match"]
    ab[v] = {"counts": dict(c), "ambiguity_share_of_matches": round(c["abstain:multi-protocol-match"] / mm, 4) if mm else None,
             "budget_abstentions": sum(n for k, n in c.items() if k.startswith("abstain:cap")), "flows": len(m)}
summary["V16"] = ab

diag = json.load(open(f"{OUT}/diag.json"))
deep = [d for d in diag if d["diagnostic"]["HighAtoms"] > 0]
summary["deep_offset_diagnostic"] = [{"id": d["id"], "set": d["set"], "extent": d["extent"], **{k: (round(v, 2) if isinstance(v, float) else v) for k, v in d["diagnostic"].items()}, "s_units": d["s_units"]} for d in deep]
summary["diag_all_rules"] = len(diag)
json.dump({"summary": summary, "rows": rows}, open(RES, "w"), indent=1)
print(json.dumps(summary, indent=1)[:6000])
