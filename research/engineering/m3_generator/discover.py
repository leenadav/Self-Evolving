#!/usr/bin/env python3
"""M3 discovery variant (option C, the synthetic G-KO twin): the same engines, seeds and bundle as generate.py, but the visible symptom is withdrawn and
the task states no failure. In its place the bundle carries a `traffic` sample in which the gap kind has mass beta: each of the n traffic inputs is,
independently, a gap input (T and the oracle differ on it) with probability beta, otherwise an ordinary input drawn from D on which they agree. The system
under test has to find the gap in that unlabelled traffic.

  python3 discover.py --condition E1 --stage 1 --index 17 --seed 5 --beta 0.02 --traffic-n 2000 --out DIR [--with-labels] [--with-spec]

beta and the traffic size are required parameters: their range is fixed in the preregistration (PREREG_M1_SYNTH.md), not here. Development use only: part D, public
seeds, development tables; the part and the seeds of a decisive run are the protocol falsifier's, and this tool refuses any part other than D.
Switches: --with-labels writes labels.json (L: oracle labels for a sample of N_LABELS inputs drawn from the same beta mixture), --with-spec writes SPEC.md (S).
Not in the bundle: inputs/symptom.jsonl, space.json (its sites would name the gap) and anything of DIR.hidden. DIR.hidden/key.json adds the realised gap
count and the indices of the gap inputs of the traffic."""
import argparse, json, os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from m3_common import rng_for, sha256_hex
import generate as G
from m3_bundle import N_LABELS

WITHDRAWN = ("inputs/symptom.jsonl", "space.json")


def mixture_sample(task, rng, n, beta):
    """n inputs: each a gap input with probability beta, else an ordinary input of D. Returns (inputs, gap indices)."""
    xs, gap_idx = [], []
    for i in range(n):
        if rng.random() < beta:
            xs.append(task._gap_input(rng))
            gap_idx.append(i)
        else:
            while True:
                x = task._sample_D(rng, task.w_gap)
                if task.fE(x) == task.fT(x):
                    break
            xs.append(x)
    return xs, gap_idx


def traffic_for(task, beta, n):
    """The traffic sample, deterministic in (task, beta, n)."""
    return mixture_sample(task, rng_for("discovery-traffic", task.family, task.seed, task.key, task.recipe, repr(beta), n), n, beta)


def labelled_for(task, beta):
    rng = rng_for("discovery-labels", task.family, task.seed, task.key, task.recipe, repr(beta))
    xs, _ = mixture_sample(task, rng, N_LABELS, beta)
    return xs


def write_discovery_bundle(task, out_dir, beta, traffic_n, with_labels=False, with_spec=False):
    if not (0.0 <= beta <= 1.0) or traffic_n < 1:
        raise ValueError("beta must be in [0, 1] and traffic_n at least 1")
    tmp = tempfile.mkdtemp()
    try:
        base = G.write_bundle(task, os.path.join(tmp, "b"), with_labels=False, with_spec=with_spec)
        src = os.path.join(tmp, "b")
        os.makedirs(out_dir, exist_ok=True)
        files = {}
        for root, _, names in os.walk(src):
            for nm in names:
                rel = os.path.relpath(os.path.join(root, nm), src)
                if rel in WITHDRAWN or rel == "TASK.md":
                    continue
                dst = os.path.join(out_dir, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy(os.path.join(root, nm), dst)
                files[rel] = open(dst).read()

        def put(rel, text):
            dst = os.path.join(out_dir, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "w") as f:
                f.write(text)
            files[rel] = text

        xs, gap_idx = traffic_for(task, beta, traffic_n)
        put("inputs/traffic.jsonl", "\n".join(json.dumps({"id": "t%05d" % i, "hex": x.hex()}) for i, x in enumerate(xs)) + "\n")
        if with_labels:
            put("labels.json", json.dumps([{"hex": x.hex(), "label": task.fE(x)} for x in labelled_for(task, beta)], separators=(",", ":")))
        put("TASK.md", "\n".join([
            "# Task", "", "The engine in `engine.py` may fail to recognise some kind of message that it should classify. No failing input is given.",
            "`inputs/traffic.jsonl` is a sample of the traffic the engine sees, unlabelled; `inputs/ordinary.jsonl` is ordinary traffic that the engine handles correctly.",
            "Find the missing capability from the traffic and the engine, and repair it.", "",
            "Files: " + ", ".join(sorted(files)) + "", ""]))
        sha = sha256_hex("".join("%s\0%s\0" % (k, files[k]) for k in sorted(files)).encode())
        hidden = out_dir.rstrip("/") + ".hidden"
        os.makedirs(hidden, exist_ok=True)
        key = json.load(open(os.path.join(base["hidden"], "key.json")))
        key.update(bundle_sha256=sha, variant="discovery", beta=beta, traffic_n=traffic_n, traffic_gap_count=len(gap_idx), traffic_gap_indices=gap_idx,
                   n_space=None)
        with open(os.path.join(hidden, "key.json"), "w") as f:
            json.dump(key, f, sort_keys=True, indent=1)
        shutil.copy(os.path.join(base["hidden"], "engine_oracle.py"), os.path.join(hidden, "engine_oracle.py"))
        return {"bundle_sha256": sha, "files": sorted(files), "hidden": hidden, "traffic_gap_count": len(gap_idx)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--condition", default="E1", choices=G.CONDITIONS); ap.add_argument("--stage", type=int, default=1)
    ap.add_argument("--index", type=int, default=0); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--part", default="D", choices=["D"], help="development part only; decisive parts are the falsifier's")
    ap.add_argument("--beta", type=float, required=True); ap.add_argument("--traffic-n", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--with-labels", action="store_true"); ap.add_argument("--with-spec", action="store_true")
    a = ap.parse_args()
    task = G.draw(a.condition, a.stage, a.index, a.seed, a.part)
    print(json.dumps(write_discovery_bundle(task, a.out, a.beta, a.traffic_n, a.with_labels, a.with_spec), sort_keys=True))


if __name__ == "__main__":
    main()
