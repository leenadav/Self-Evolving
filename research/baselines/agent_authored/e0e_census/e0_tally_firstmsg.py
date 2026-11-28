#!/usr/bin/env python3
"""E0 tally implementing E0_COUNT_METHOD.md exactly. Standard library only. Reads the spec-derived descriptions."""
import json, math, sys, statistics, hashlib
D = sys.argv[1] if len(sys.argv) > 1 else "../descriptions/agent_descriptions.json"
OUT = sys.argv[2] if len(sys.argv) > 2 else "e0_tally.json"
doc = json.load(open(D))
STRICT_NOT = {0x00, 0xFF, 0x20, 0x0D, 0x0A}
THETAS = {"R90": 27.4, "R41": 26.3, "R10": 24.3}
GRID = [20, 40, 72, 100, 190, 909]
LAM = 1.609

def supplement(entry):
    # Browser Elections: derived offsets (see method, Supplement)
    if entry["heading"] == "Browser Elections":
        m = entry["protocols"][0]["messages"][0]
        m["fields"].append({"name": "supp_word_count_0x11", "offset": 114, "length": 1, "kind": "const", "values": ["11"]})
        m["fields"].append({"name": "supp_mailslot_name", "offset": 151, "length": 17, "kind": "const", "values": [b"\\MAILSLOT\\BROWSE\x00".hex()]})

def runs(fields, extra):
    cons = {}
    for f in fields:
        if f.get("kind") == "const" and "offset" in f and not f.get("from_end"):
            b = bytes.fromhex(f["values"][0])
            for i, x in enumerate(b):
                cons[f["offset"] + i] = x
    rs = []
    for o in sorted(cons):
        if rs and rs[-1][0] + len(rs[-1][1]) == o:
            rs[-1][1].append(cons[o])
        else:
            rs.append([o, bytearray([cons[o]])])
    if extra:  # S2: window literals and from_end constants, each as its own run (offset unknown: use window start / -1)
        for f in fields:
            if f.get("kind") == "window":
                rs.append([f["window"][0], bytearray(bytes.fromhex(f["values"][0]))])
            if f.get("kind") == "const" and f.get("from_end"):
                rs.append([-1, bytearray(bytes.fromhex(f["values"][0]))])
    return [(o, bytes(b)) for o, b in rs]

def blocks(rs, lenient):
    n = 0; end = 0
    for o, b in rs:
        for i in range(0, len(b) - 3, 4):
            blk = b[i:i + 4]
            rare = (sum(1 for x in blk if x not in STRICT_NOT) >= 3) if not lenient else (not all(x in (0, 255) for x in blk))
            if rare:
                n += 1; end = max(end, o + i + 4)
    return n, end

def nreq(m, theta):
    return math.inf if m == 0 else LAM * 2 ** (theta / m)

rows = []
for e in doc["entries"]:
    if e["group"] != "H4":
        continue
    supplement(e)
    best = None
    for p in e.get("protocols", []):
        for msg in p["messages"]:
            fs = msg["fields"]
            for tag, (lenient, extra) in {"P": (False, False), "S1": (True, False), "S2": (False, True)}.items():
                pass
            rp = runs(fs, False); m, end = blocks(rp, False)
            longest = max([len(b) for _, b in rp], default=0)
            if best is None or m > best["m"] or (m == best["m"] and longest > best["longest_const_run"]):
                m1, _ = blocks(rp, True)
                m2, _ = blocks(runs(fs, True), False)
                best = {"protocol": p["protocol"], "message": msg["name"], "m": m, "m_lenient": m1, "m_with_window_and_from_end": m2,
                        "longest_const_run": longest, "reach_end_offset": end, "confidence": p["confidence"],
                        "runs": [[o, b.hex()] for o, b in rp]}
    conf_low = best is None or best["confidence"].lower().startswith("low")
    status = "not applicable" if e["applicability"].startswith("not applicable") else ("no described structure" if best is None else "described")
    row = {"heading": e["heading"], "status": status, "low_confidence": conf_low}
    if best:
        row.update(best)
        row["A_expressible"] = best["longest_const_run"] >= 7
        row["N_req"] = {k: (None if math.isinf(nreq(best["m"], t)) else round(nreq(best["m"], t), 1)) for k, t in THETAS.items()}
        row["N_req_lenient_R90"] = None if best["m_lenient"] == 0 else round(nreq(best["m_lenient"], 27.4), 1)
        row["N_req_S2_R90"] = None if best["m_with_window_and_from_end"] == 0 else round(nreq(best["m_with_window_and_from_end"], 27.4), 1)
    rows.append(row)

def cap(row, key, N, thetaname="R90"):
    v = row.get(key) if key != "N_req" else row["N_req"][thetaname]
    return v is not None and N >= v

summary = {}
for variant, key in [("primary_strict_R90", "N_req"), ("S1_lenient_R90", "N_req_lenient_R90"), ("S2_window_fromend_R90", "N_req_S2_R90")]:
    tab = {}
    for N in GRID:
        capable = [r for r in rows if r["status"] == "described" and cap(r, key, N)]
        conf = [r for r in capable if not r["low_confidence"]]
        tab[N] = {"capable_all": len(capable), "capable_confident": len(conf),
                  "A_covered_all": sum(r["A_expressible"] for r in capable), "A_covered_confident": sum(r["A_expressible"] for r in conf),
                  "C_only_all": sum(not r["A_expressible"] for r in capable), "C_only_confident": sum(not r["A_expressible"] for r in conf),
                  "C_only_names": [r["heading"] for r in capable if not r["A_expressible"]]}
    summary[variant] = tab
for tn in ("R41", "R10"):
    tab = {}
    for N in GRID:
        capable = [r for r in rows if r["status"] == "described" and cap(r, "N_req", N, tn)]
        tab[N] = {"capable_all": len(capable), "C_only_all": sum(not r["A_expressible"] for r in capable), "C_only_confident": sum((not r["A_expressible"]) and not r["low_confidence"] for r in capable)}
    summary["theta_" + tn] = tab
nonA = [r for r in rows if r["status"] == "described" and not r["A_expressible"] and r["N_req"]["R90"] is not None]
med = statistics.median([r["N_req"]["R90"] for r in nonA]) if nonA else None
unknown = [r["heading"] for r in rows if r["status"] != "described" or r["m"] == 0 and r["low_confidence"] or r["low_confidence"]]
out = {"inputs_sha256": hashlib.sha256(open(D, "rb").read()).hexdigest(), "n_protocols": len(rows), "rows": rows, "summary": summary,
       "median_N_req_nonA_described_R90": med, "n_nonA_with_finite_N": len(nonA),
       "unknown_or_low_confidence": unknown}
json.dump(out, open(OUT, "w"), indent=1)
print(json.dumps({"n": len(rows), "status": {s: sum(r["status"] == s for r in rows) for s in ("described", "not applicable", "no described structure")}}))
for r in rows:
    if r["status"] == "described":
        print("%-34s m=%d len=%2d A=%s Nreq90=%s lenient=%d S2=%d low=%s" % (r["heading"][:34], r["m"], r["longest_const_run"], r["A_expressible"], r["N_req"]["R90"], r["m_lenient"], r["m_with_window_and_from_end"], r["low_confidence"]))
for v, tab in summary.items():
    print(v, {N: (t.get("capable_all"), t.get("C_only_all"), t.get("C_only_confident")) for N, t in tab.items()})
print("median N_req non-A (finite):", med, "n:", len(nonA))
