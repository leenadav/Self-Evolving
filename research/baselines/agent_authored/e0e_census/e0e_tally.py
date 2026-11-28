#!/usr/bin/env python3
"""E0-E tally implementing E0E_COUNT_METHOD.md. Standard library only."""
import json, math, hashlib, sys
DESC = "../descriptions/agent_descriptions.json"; STR = "e0e_structures.json"; OUT = "e0e_tally.json"
NOTRARE = {0x00, 0xFF, 0x20, 0x0D, 0x0A}
LAM = 1.609; NMAX = 190; GRID = [20, 40, 72, 100, 190, 909]
THETAS = {"27.4": 27.4, "17.6": 17.6, "11.0": 11.0}; KAPPAS = [1.0, 0.5, 0.0]
doc = json.load(open(DESC)); st = json.load(open(STR))["structures"]

def const_runs(fields):
    cons = {}
    for f in fields:
        if f.get("kind") == "const" and "offset" in f and not f.get("from_end"):
            for i, x in enumerate(bytes.fromhex(f["values"][0])): cons[f["offset"] + i] = x
    rs = []
    for o in sorted(cons):
        if rs and rs[-1][0] + len(rs[-1][1]) == o: rs[-1][1].append(cons[o])
        else: rs.append([o, bytearray([cons[o]])])
    return [(o, bytes(b)) for o, b in rs]

def rare_blocks(runs):
    out = []
    for o, b in runs:
        for i in range(0, len(b) - 3, 4):
            blk = b[i:i + 4]
            if sum(1 for x in blk if x not in NOTRARE) >= 3: out.append(blk)
    return out

def supplement(e):
    if e["heading"] == "Browser Elections":
        m = e["protocols"][0]["messages"][0]
        m["fields"].append({"name": "s", "offset": 114, "length": 1, "kind": "const", "values": ["11"]})
        m["fields"].append({"name": "s2", "offset": 151, "length": 17, "kind": "const", "values": [b"\\MAILSLOT\\BROWSE\x00".hex()]})

def score(blocks_t1, comps, mode):
    seen = set(blocks_t1); m_other = 0.0; pairs = set(); fields = set()
    for c in comps:
        if c["conf"] == "low" and not mode["low"]: continue
        if c["type"] == "const":
            for blk in rare_blocks([(c["off"], bytes.fromhex(c["hex"]))]):
                if blk not in seen: seen.add(blk); m_other += 1
        else:
            if c["width"] < 4: continue
            if not c["fixed_offsets"] and not mode["text"]: continue
            key = tuple(c["pair"])
            if key in pairs or c["field"] in fields: continue
            pairs.add(key); fields.add(c["field"]); m_other += 1
    return m_other

MODES = {"primary": {"low": False, "text": False}, "S2_text_echo": {"low": False, "text": True}, "S3_low_conf": {"low": True, "text": False}}
rows = []; unknown = []; na = []
for e in doc["entries"]:
    if e["group"] != "H4": continue
    supplement(e)
    if not e.get("protocols"):
        na.append(e["heading"]); continue
    for i, p in enumerate(e["protocols"]):
        key = "%s|%d" % (e["heading"], i); s = st.get(key)
        row = {"key": key, "heading": e["heading"], "protocol": p["protocol"]}
        if s is None or s["unknown"] or not p["messages"]:
            row["status"] = "unknown"; unknown.append(key); rows.append(row); continue
        best = None
        for msg in p["messages"]:
            rs = const_runs(msg["fields"]); bl = rare_blocks(rs); longest = max([len(b) for _, b in rs], default=0)
            if best is None or len(bl) > len(best[0]) or (len(bl) == len(best[0]) and longest > best[1]): best = (bl, longest)
        bl, longest = best
        row.update({"status": "scored", "m1": len(bl), "longest_run_turn1": longest, "A_primary_covered": longest >= 7,
                    "other_const_runs_ge7": any(c["type"] == "const" and len(c["hex"]) // 2 >= 7 for c in s["components"]),
                    "low_confidence_description": p["confidence"].lower().startswith("low")})
        row["A_strict_covered"] = row["A_primary_covered"] or row["other_const_runs_ge7"]
        row["m_other"] = {mn: score(bl, s["components"], md) for mn, md in MODES.items()}
        row["turns"] = s["turns"]; rows.append(row)
def bits(N): return math.log2(N / LAM)
def capable(r, mode, kappa, theta, N=NMAX):
    return r["status"] == "scored" and (r["m1"] + kappa * r["m_other"][mode]) * bits(N) >= theta
summary = {}
for mode in MODES:
    for strict in (False, True):
        for tn, th in THETAS.items():
            for k in KAPPAS:
                names = sorted({r["heading"] for r in rows if capable(r, mode, k, th) and not (r["A_strict_covered"] if strict else r["A_primary_covered"])})
                summary["%s|%s|theta=%s|kappa=%s" % (mode, "A_strict" if strict else "A_primary", tn, k)] = names
grid = {}
for k in KAPPAS:
    for N in GRID:
        grid["kappa=%s|N=%d" % (k, N)] = sorted({r["heading"] for r in rows if capable(r, "primary", k, 27.4, N) and not r["A_primary_covered"]})
cands = [r for r in rows if r["status"] == "scored" and not r["A_primary_covered"]]
mx = {k: max((r["m1"] + k * r["m_other"]["primary"] for r in cands), default=0) for k in KAPPAS}
mxn = {k: [r["key"] for r in cands if abs(r["m1"] + k * r["m_other"]["primary"] - mx[k]) < 1e-9] for k in KAPPAS}
out = {"inputs": {"descriptions_sha256": hashlib.sha256(open(DESC, "rb").read()).hexdigest(), "structures_sha256": hashlib.sha256(open(STR, "rb").read()).hexdigest()},
       "n_headings_h4": 40, "headings_without_ip_first_message": na, "unknown_subprotocols": unknown, "rows": rows,
       "summary": {k: {"count": len(v), "headings": v} for k, v in summary.items()},
       "N_grid_primary_theta27.4": {k: {"count": len(v), "headings": v} for k, v in grid.items()},
       "max_m_eff_among_C_only_primary": {str(k): [mx[k], mxn[k]] for k in KAPPAS}}
json.dump(out, open(OUT, "w"), indent=1)
for k in KAPPAS: print("max m_eff (C-only primary) kappa=%s: %.2f %s" % (k, mx[k], mxn[k]))
for k, v in summary.items():
    if v: print(k, len(v), v)
print("configs with count>0 listed above; unknown:", unknown)
print("N for m_eff=4 at theta 27.4:", round(1.609 * 2 ** (27.4 / 4), 1))
for r in rows:
    if r["status"] == "scored": print("%-55s m1=%d other=%s A1=%s A4=%s" % (r["key"][:55], r["m1"], r["m_other"], r["A_primary_covered"], r["A_strict_covered"]))
