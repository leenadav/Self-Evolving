#!/usr/bin/env python3
"""Frozen E6 evaluation runner (PREREG.md sha256 d8e8d871...). Writes results/e6_eval.jsonl."""
import json, multiprocessing as mp, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import axd

OUT = pathlib.Path(__file__).resolve().parents[2] / "results" / "e6_eval.jsonl"
EVAL = ["V1", "V2", "V3", "V4"]
CHAIN = ["D1", "D2", "V1", "V2", "V3", "V4"]


def single(job):
    name, arm, seed = job
    r = axd.run(name, arm, seed)
    r.pop("exp_out")
    return [r]


def chain(job):
    arm, seed = job
    exp, rows = {}, []
    for name in CHAIN:
        r = axd.run(name, arm, seed, exp=json.loads(json.dumps(exp)) if exp else None)
        kind = axd.ENGINES[name]["kind"]
        eo = r.pop("exp_out")
        prev = exp.get(kind, {"w": {}, "admitted": []})
        w = dict(prev["w"])
        for o, (s, t) in eo["w"].items():  # accumulate process experience per input type
            ps, pt = w.get(o, (0.0, 0.0))
            w[o] = (ps + s, pt + t)
        exp[kind] = {"w": w, "admitted": eo["admitted"] + [l for l in prev["admitted"] if l not in eo["admitted"]]}
        r["experience_in"] = name != CHAIN[0]
        rows.append(r)
    return rows


def run_job(job):
    return chain(job[1:]) if job[0] == "chain" else single(job[1:])


if __name__ == "__main__":
    jobs = [("chain", a, s) for s in range(1, 6) for a in ("axd-exp", "axd-shuffled")]
    jobs += [("one", n, a, s) for s in range(1, 6) for n in EVAL for a in ("random", "fixed", "qbc", "qbc-L0", "axd-fresh")]
    with mp.Pool(4) as pool, open(OUT, "w") as f:
        for rows in pool.imap_unordered(run_job, jobs):
            for r in rows:
                f.write(json.dumps(r) + "\n")
            f.flush()
    print("done", OUT)
