"""In-space coverage of the T-space on the public demo pool.

For each demo task: build the space (t_space.build over t_adapter's inputs), materialise every candidate, and count
the task covered when some candidate's edited engine agrees with every training probe; report also agreement with
the holdout probes (never used to build the space). Ground truth is the probes' oracle labels only; oracle.py and
claims.json are withheld and not read."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import t_adapter as TA  # noqa: E402
import t_space as TS  # noqa: E402


def task_coverage(d):
    t = TA.task(d)
    tab = TA.table(d)
    sp = TS.build(TA.sites(d), tab["admissible"], tab["vrule_order"], TA.offsets(), tab["initial_weights"])
    hold = TA.read_probes(d, "probes_holdout.jsonl")
    fn0 = TA._classify(t.src)
    base = sum(fn0(m) != lab for m, lab in t.probes)
    n, valid, first_train, first_all, best = 0, 0, None, None, base
    seen = set()
    for tp in sp["templates"]:
        kind = tp["text"].split()[1]
        for s in tp["slots"]["site"]:
            for r in tp["slots"]["vrule"]:
                for o in tp["slots"]["off"]:
                    n += 1
                    text = "%s %s %s %s" % (s["v"], kind, r["v"], o)
                    src = t.materialise(text)
                    if src is None or src in seen:
                        continue
                    seen.add(src)
                    valid += 1
                    try:
                        fn = TA._classify(src)
                        wrong = [fn(m) != lab for m, lab in t.probes]
                        # a partial fix: fewer training disagreements, none on a probe T already got right
                        if sum(wrong) < best and not any(w and fn0(m) == lab for w, (m, lab) in zip(wrong, t.probes)):
                            best = sum(wrong)
                        if not any(wrong):
                            if first_train is None:
                                first_train = text
                            if all(fn(m) == lab for m, lab in hold):
                                first_all = text
                                return {"space": TS.size(sp), "symptoms": len(t.symptom), "covered_train": True, "best_left": 0,
                                        "covered_all": True, "fix": first_all, "checked": n}
                    except Exception:
                        continue
    return {"space": TS.size(sp), "distinct": valid, "symptoms": len(t.symptom), "covered_train": first_train is not None,
            "covered_all": False, "fix": first_train, "checked": n, "best_left": best}


def main():
    pool = sys.argv[1]
    out = {}
    for tid in sorted(os.listdir(pool)):
        d = os.path.join(pool, tid)
        if os.path.isfile(os.path.join(d, "engine.py")):
            with open(os.path.join(d, "task.json")) as f:
                tj = json.load(f)
            r = task_coverage(d)
            r["stage"] = tj.get("stage")
            out[tid] = r
            print(tid, json.dumps(r), flush=True)
    with open(sys.argv[2], "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
