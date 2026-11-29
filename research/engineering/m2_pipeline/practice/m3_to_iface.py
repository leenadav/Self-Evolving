"""Convert an M3 dev-split bundle (its visible part only) to an interface/1 directory, for M2 practice.

  python3 -B m3_to_iface.py BUNDLE OUTDIR

Inputs are symptom.jsonl and ordinary.jsonl as files, plus the bundle's labelled examples (labels.json) as extra
inputs. Labels: the labelled examples keep their label; ordinary inputs are labelled with the engine's own answer, because
TASK.md states that ordinary traffic is handled correctly; symptom inputs get no label. The tree copied as
target_source leaves out inputs/, labels.json, space.json and TASK.md. It never reads BUNDLE.hidden. The executor is
run_engine.py, which loads the engine file it is given (rewritten to the scratch copy during the search)."""
import json, os, shutil, sys
b, out = sys.argv[1], sys.argv[2]
os.makedirs(out + "/in", exist_ok=True)
if os.path.exists(out + "/src"): shutil.rmtree(out + "/src")
shutil.copytree(b, out + "/src", ignore=shutil.ignore_patterns("inputs", "labels.json", "space.json", "TASK.md"))
lab = {r["hex"]: r["label"] for r in json.load(open(b + "/labels.json"))}
import importlib.util
_sp = importlib.util.spec_from_file_location("engine", b + "/engine.py"); _m = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_m)
ORD = lambda d: _m.classify(d) or "none"
rows, labels = [], []
for part in ("symptom", "ordinary"):
    for line in open("%s/inputs/%s.jsonl" % (b, part)):
        r = json.loads(line); iid = r["id"]
        open("%s/in/%s.bin" % (out, iid), "wb").write(bytes.fromhex(r["hex"]))
        rows.append({"input_id": iid, "path": "in/%s.bin" % iid})
        if part == "ordinary":  # TASK.md: ordinary traffic is handled correctly, so its answer is its label
            labels.append({"input_id": iid, "label": ORD(bytes.fromhex(r["hex"]))})
for k, r in enumerate(json.load(open(b + "/labels.json"))):
    iid = "l%04d" % k
    open("%s/in/%s.bin" % (out, iid), "wb").write(bytes.fromhex(r["hex"]))
    rows.append({"input_id": iid, "path": "in/%s.bin" % iid})
    labels.append({"input_id": iid, "label": r["label"] or "none"})
open(out + "/inputs.jsonl", "w").write("\n".join(json.dumps(r) for r in rows) + "\n")
open(out + "/labels.jsonl", "w").write("\n".join(json.dumps(r) for r in labels) + "\n")
here = os.path.dirname(os.path.abspath(__file__))
iface = {"target_source": "src", "executor": [sys.executable, here + "/run_engine.py", os.path.abspath(out) + "/src/engine.py", "{input}"],
         "projection": "one class word; none when unrecognised", "inputs": "inputs.jsonl",
         "references": {"labels": "labels.jsonl"}, "budget": {"wall_seconds": 600, "executor_timeout_seconds": 10}}
json.dump(iface, open(out + "/interface.json", "w"), indent=1)
print(len(rows), "inputs", len(labels), "labels")
