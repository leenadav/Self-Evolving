"""Builds the B-V11T control set from unmarked task dirs (key-holder side: needs the oracle). For each input row {task, oracle, gap_line?} writes <out>/<name>/ as a copy of the task dir with probes_train.jsonl
replaced by the marked version (rate, seed), and writes the manifest for marker_verify.py: [{"task","control","twin","gap_line"}]; `task` is the unmarked twin dir (left untouched).
gap_line = index of the conjunct line inside classify()'s if-blocks, file order from 0 (b_v11t.condition_lines); when absent it is taken from the engine/oracle diff.
Tasks whose gap line is not a literal equality are listed in excluded.json with the form and the reason (bv11t_marker.coverage) and get no control dir.
Usage: bv11t_make_control.py rows.json OUT_DIR rate seed"""
import json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b_v11t as B, bv11t_marker as MK0, bv11t_marker2 as MK; MK.coverage = MK0.coverage


def main(rows_path, out, rate, seed):
    rows = json.load(open(rows_path))
    os.makedirs(out, exist_ok=True)
    man, excl = [], []
    for r in rows:
        eng = open(os.path.join(r["task"], "engine.py")).read()
        ora = open(r["oracle"]).read()
        gi = r["gap_line"] if r.get("gap_line") is not None else B.gap_index_from_diff(eng, ora)
        ok, form, why = MK.coverage(eng, gi)
        if not ok:
            excl.append({"task": r["task"], "gap_line": gi, "form": form, "reason": why}); continue
        name = os.path.basename(os.path.normpath(r["task"]))
        dst = os.path.join(out, name)
        if os.path.exists(dst):
            raise FileExistsError(dst)
        shutil.copytree(r["task"], dst)
        probes = [(bytes.fromhex(json.loads(l)["hex"]), json.loads(l)["label"]) for l in open(os.path.join(r["task"], "probes_train.jsonl")) if l.strip()]
        new = MK.plant_to_rate(eng, ora, probes, float(rate), "%s:%s" % (seed, name), gi)
        with open(os.path.join(dst, "probes_train.jsonl"), "w") as f:
            for m, lab in new:
                f.write(json.dumps({"hex": m.hex(), "label": lab}) + "\n")
        man.append({"task": r["task"], "control": dst, "twin": r["task"], "gap_line": gi, "form": form})
    json.dump(man, open(os.path.join(out, "manifest.json"), "w"), indent=1)
    json.dump(excl, open(os.path.join(out, "excluded.json"), "w"), indent=1)
    print(json.dumps({"controls": len(man), "excluded": len(excl)}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
