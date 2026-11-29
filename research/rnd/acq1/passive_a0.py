"""ACQ-1 arm P: the frozen A0 M1 (m1_pipeline rev 3, read-only) with R-label at n_L = k, on a discovery bundle.

  python3 -B passive_a0.py --bundle DIR --ks 1,2,4,8,16,32,64 --work WORK --out passive.json

For each k it does the following:
- builds an interface/1 directory from the visible bundle. The inputs are the traffic, the ordinary inputs and the
  first k entries of labels.json. Ordinary inputs are labelled with T's own answer, because TASK.md says they are
  handled correctly. Traffic carries no label. The labelled inputs carry their label, and these k labels are the
  oracle calls.
- runs the frozen m1.py on it, unchanged, with `--arm R-label`;
- keeps the report's sites in engine.py, as [start_line, end_line] spans, per gap, in rank order.

It never reads the key or *.hidden. The output is `acq1-passive/1`."""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENG = os.path.join(os.path.dirname(os.path.dirname(HERE)), "engineering")
M1 = os.path.join(ENG, "m1_pipeline", "m1.py")
RUN_ENGINE = os.path.join(ENG, "m2_pipeline", "practice", "run_engine.py")


def build_iface(bundle, k, out):
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "in"))
    shutil.copytree(bundle, os.path.join(out, "src"), ignore=shutil.ignore_patterns("inputs", "labels.json", "TASK.md"))
    sp = importlib.util.spec_from_file_location("engine_T", os.path.join(bundle, "engine.py"))
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    rows, labels = [], []

    def add(iid, hx):
        with open(os.path.join(out, "in", iid + ".bin"), "wb") as f:
            f.write(bytes.fromhex(hx))
        rows.append({"input_id": iid, "path": "in/%s.bin" % iid})
    for part in ("traffic", "ordinary"):
        with open(os.path.join(bundle, "inputs", part + ".jsonl")) as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                iid = ("o" if part == "ordinary" else "") + r["id"]
                add(iid, r["hex"])
                if part == "ordinary":
                    labels.append({"input_id": iid, "label": m.classify(bytes.fromhex(r["hex"])) or "none"})
    with open(os.path.join(bundle, "labels.json")) as f:
        lab = json.load(f)[:k]
    for j, r in enumerate(lab):
        iid = "l%04d" % j
        add(iid, r["hex"])
        labels.append({"input_id": iid, "label": r["label"] or "none"})
    with open(os.path.join(out, "inputs.jsonl"), "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in rows))
    with open(os.path.join(out, "labels.jsonl"), "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in labels))
    iface = {"target_source": "src",
             "executor": [sys.executable, RUN_ENGINE, os.path.abspath(out) + "/src/engine.py", "{input}"],
             "projection": "one class word; none when unrecognised", "inputs": "inputs.jsonl",
             "references": {"labels": "labels.jsonl"}, "budget": {"wall_seconds": 1200, "executor_timeout_seconds": 10}}
    with open(os.path.join(out, "interface.json"), "w") as f:
        json.dump(iface, f, indent=1)


def sites_of(report):
    out = []
    for g in sorted(report.get("gaps") or [], key=lambda g: g.get("rank", 0)):
        out.append([[st["start_line"], st.get("end_line", st["start_line"])] for st in g.get("sites") or []
                    if st.get("file", "engine.py") == "engine.py" and isinstance(st.get("start_line"), int)])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--ks", default="1,2,4,8,16,32,64")
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    runs = []
    for k in [int(x) for x in a.ks.split(",")]:
        w = os.path.join(a.work, "k%d" % k)
        build_iface(a.bundle, k, w)
        r = subprocess.run([sys.executable, "-B", M1, "--interface", os.path.join(w, "interface.json"), "--out",
                            os.path.join(w, "m1"), "--arm", "R-label"], stdout=subprocess.DEVNULL,
                           stderr=subprocess.PIPE, text=True)
        if r.returncode:
            runs.append({"k": k, "sites": [], "error": r.stderr[-300:]})
            continue
        with open(os.path.join(w, "m1", "report.json")) as f:
            rep = json.load(f)
        runs.append({"k": k, "sites": sites_of(rep), "pipeline_sha256": (rep.get("run") or {}).get("pipeline_sha256")})
    with open(a.out, "w") as f:
        json.dump({"schema": "acq1-passive/1", "arm": "P", "runs": runs}, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
