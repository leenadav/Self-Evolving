"""Score M2's rank-1 candidate on the bundle's VISIBLE data only (symptoms recognised, labels right, ordinary unchanged)."""
import importlib.util, json, os, shutil, subprocess, sys, tempfile
b, f = sys.argv[1], sys.argv[2]
def load(p):
    sp = importlib.util.spec_from_file_location("e%d" % abs(hash(p)), p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
base = load(b + "/engine.py")
S = [bytes.fromhex(json.loads(x)["hex"]) for x in open(b + "/inputs/symptom.jsonl")]
O = [bytes.fromhex(json.loads(x)["hex"]) for x in open(b + "/inputs/ordinary.jsonl")]
L = [(bytes.fromhex(r["hex"]), r["label"]) for r in json.load(open(b + "/labels.json"))]
rep = json.load(open(f + "/m1/report.json")); m2 = f + "/m2"
row = {"task": os.path.basename(b), "m1_gaps": len(rep["gaps"]),
       "gap_sizes": [len(g["input_cluster"]["input_ids"]) for g in rep["gaps"]],
       "gap_symptom_share": [round(sum(i.startswith("s") for i in g["input_cluster"]["input_ids"]) / max(1, len(g["input_cluster"]["input_ids"])), 2) for g in rep["gaps"]],
       "without_space": json.load(open(m2 + "/gaps_without_space.json")) if os.path.exists(m2 + "/gaps_without_space.json") else None,
       "base_label_wrong": sum(base.classify(d) != l for d, l in L)}
best = None
for g in rep["gaps"]:
    gd = m2 + "/spaces/" + g["gap_id"]
    if not os.path.isdir(gd): continue
    log = [json.loads(x) for x in open(gd + "/search_log.jsonl")]
    cands = {json.loads(x)["candidate_id"]: json.loads(x)["diff"] for x in open(gd + "/candidates.jsonl")}
    top = log[0]; t = tempfile.mkdtemp(); shutil.copy(b + "/engine.py", t + "/engine.py")
    ok = subprocess.run(["git", "apply", "-p1"], cwd=t, input=cands[top["candidate_id"]].encode(), capture_output=True).returncode == 0
    m = load(t + "/engine.py") if ok else None
    r = {"gap": g["gap_id"], "size": len(log), "top": {k: top[k] for k in ("template", "value", "gain", "harm", "line")},
         "symptoms_fixed": sum(m.classify(d) is not None for d in S) if m else None,
         "labels_wrong": sum(m.classify(d) != l for d, l in L) if m else None,
         "ordinary_changed": sum(m.classify(d) != base.classify(d) for d in O) if m else None}
    row.setdefault("spaces", []).append(r)
print(json.dumps(row))
with open(os.path.dirname(b) + "/results.jsonl", "a") as fh: fh.write(json.dumps(row) + "\n")
