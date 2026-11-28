#!/usr/bin/env python3
"""Dev-evidence oracle run: spec-derived descriptions -> specc (leave-one-protocol-out negatives) -> variants on the public nDPI dev corpus.

Dev corpus = first client-to-server message of each flow of the nDPI public test captures (labels from nDPI's own DPI). Unit = capture file.
Nothing here is held-out evidence; the falsifier owns the real sample T (H4). Usage: run_oracle.py <expvariant binary> <labelled.jsonl> <outdir>
"""
import json, os, sys, subprocess, hashlib, collections, math
sys.path.insert(0, os.path.dirname(__file__))
import make_descriptions as md

EV, LAB, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
SALT = "cgate-v1"
def in_s(unit): return hashlib.sha256((SALT + "\x00" + unit).encode()).digest()[0] & 1 == 0

flows = []
for l in open(LAB):
    f = json.loads(l)
    if not f.get("c2s"): continue
    flows.append({"unit": f["pcap"], "transport": f["proto"], "hex": f["c2s"], "label": f["label"], "dpi": f["confidence"].startswith("DPI")})
print("flows", len(flows), "dpi", sum(f["dpi"] for f in flows), "units", len({f["unit"] for f in flows}))

def cp_upper(k, n, alpha=0.05):
    if n <= 0: return 1.0
    if k >= n: return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(100):
        p = (lo + hi) / 2
        cdf = sum(math.exp(math.lgamma(n+1)-math.lgamma(i+1)-math.lgamma(n-i+1)+i*math.log(p)+(n-i)*math.log(1-p)) for i in range(k+1))
        if cdf > alpha: lo = p
        else: hi = p
    return hi

# which nDPI label owns each description (for leave-one-out negatives)
OWNER = {"DHCP": "DHCP", "SMB2": "SMBv23", "DNSSEC-EDNS": "DNS"}
descs = []
for tag, entries in (("frame", md.P), ("deep", md.DEEP)):
    for (label, transport), es in sorted(md.build(entries).items()):
        descs.append((tag, label, transport, md.desc_for(label, transport, es)))

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0: raise SystemExit(f"{cmd}: {r.stderr}")
    return r.stdout

merged = {"version": "specc-1", "desc_sha256": "merged", "train_sha256": "per-protocol leave-one-out", "partition_salt": SALT, "eps": 1e-6,
          "rules": [], "a_signatures": [], "a_inexpressible": []}
diag_rows = []
rule_meta = {}   # new id -> (tag, label, transport)
for tag, label, transport, d in descs:
    owner = OWNER.get(label, label)
    base = f"{OUT}/w_{tag}_{label}_{transport}"
    json.dump(d, open(base + ".desc.json", "w"))
    with open(base + ".train.jsonl", "w") as t:
        for f in flows:
            if f["dpi"] and f["transport"] == transport and f["label"] != owner:
                t.write(json.dumps({"unit": f["unit"], "transport": transport, "direction": "c2s", "hex": f["hex"]}) + "\n")
    run([EV, "specc", "--desc", base + ".desc.json", "--train", base + ".train.jsonl", "--out", base + ".compiled.json"])
    run([EV, "diag", "--desc", base + ".desc.json", "--train", base + ".train.jsonl", "--out", base + ".diag.json"])
    c = json.load(open(base + ".compiled.json"))
    for r in c["rules"]:
        old = r["ID"]; new = f"{old}/{transport}" if True else old
        r["ID"] = new; rule_meta[new] = (tag, label, transport)
        merged["rules"].append(r)
    for s in (c["a_signatures"] or []):
        s["Name"] = f'{s["Name"]}/{transport}'; merged["a_signatures"].append(s)
    merged["a_inexpressible"] += [f"{x}/{transport}" for x in (c["a_inexpressible"] or [])]
    for row in json.load(open(base + ".diag.json")):
        row["id"] = f'{row["id"]}/{transport}'; row["set"] = tag; diag_rows.append(row)
json.dump(merged, open(f"{OUT}/merged.compiled.json", "w"), indent=1)
json.dump(diag_rows, open(f"{OUT}/diag.json", "w"), indent=1)

with open(f"{OUT}/msgs.jsonl", "w") as m:
    for i, f in enumerate(flows):
        m.write(json.dumps({"id": str(i), "unit": f["unit"], "transport": f["transport"], "direction": "c2s", "hex": f["hex"]}) + "\n")

VARS = ["A", "A-ANCH", "C-W320", "D", "NEG", "C-ALL", "D-ALL", "NEG-ALL"]
res = {}
for v in VARS:
    run([EV, "run", "--variant", v, "--compiled", f"{OUT}/merged.compiled.json", "--in", f"{OUT}/msgs.jsonl", "--out", f"{OUT}/out_{v}.jsonl", "--seg", "whole"])
    L = [json.loads(l) for l in open(f"{OUT}/out_{v}.jsonl")]
    res[v] = {"header": L[0], "msgs": L[1:-1], "summary": L[-1]}
print("variants run:", VARS)
pickle_path = f"{OUT}/summary_inputs.json"
json.dump({"flows": [{k: f[k] for k in ("unit", "transport", "label", "dpi")} for f in flows], "rule_meta": rule_meta}, open(pickle_path, "w"))
