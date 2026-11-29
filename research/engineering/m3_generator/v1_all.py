#!/usr/bin/env python3
"""V1 (determinism) over every task of a draw, as AMENDMENT_1_M1_SYNTH requires: for each of N development tasks (D, relabel share 0.4, decorrelated key) the bundle and its key are generated twice in
process and once in a subprocess under another PYTHONHASHSEED; all three bundle hashes (and the key) must be byte-identical.

  python3 v1_all.py [--tasks 200] [--seed 11] [--beta 0.05] [--traffic-n 4000] [--out FILE]"""
import argparse, json, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generate as G
import discover as D
import m3_task as T


def bundle(t, beta, tn):
    out = os.path.join(tempfile.mkdtemp(), "b")
    info = D.write_discovery_bundle(t, out, beta, tn, True, False, 64)
    with open(out + ".hidden/key.json") as f:
        key = json.dumps(json.load(f), sort_keys=True)
    shutil.rmtree(os.path.dirname(out), ignore_errors=True)
    return info["bundle_sha256"], key


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tasks", type=int, default=200)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--beta", type=float, default=0.05)
    ap.add_argument("--traffic-n", type=int, default=4000)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    bad, done, i = [], 0, 0
    while done < a.tasks:
        try:
            t = G.draw("E1", 1, i, a.seed, "D", relabel_share=0.4, decorrelate_dispatch=True)
        except T.Infeasible:
            i += 1
            continue
        h1, k1 = bundle(t, a.beta, a.traffic_n)
        h2, k2 = bundle(G.draw("E1", 1, i, a.seed, "D", relabel_share=0.4, decorrelate_dispatch=True), a.beta, a.traffic_n)
        d = tempfile.mkdtemp()
        o = subprocess.run([sys.executable, os.path.join(HERE, "discover.py"), "--condition", "E1", "--stage", "1", "--index", str(i), "--seed", str(a.seed), "--beta", repr(a.beta),
                            "--traffic-n", str(a.traffic_n), "--with-labels", "--n-labels", "64", "--relabel-share", "0.4", "--out", d + "/b"],
                           capture_output=True, text=True, env=dict(os.environ, PYTHONHASHSEED=str(12345 + i)))
        h3 = json.loads(o.stdout)["bundle_sha256"] if o.returncode == 0 else "error"
        shutil.rmtree(d, ignore_errors=True)
        if not (h1 == h2 == h3 and k1 == k2):
            bad.append({"index": i, "hashes": [h1, h2, h3], "key_equal": k1 == k2})
        done += 1
        i += 1
    doc = {"v1_pass": not bad, "tasks": done, "seed": a.seed, "mismatches": bad}
    print(json.dumps(doc, sort_keys=True))
    if a.out:
        with open(a.out, "w") as f:
            json.dump(doc, f, indent=1, sort_keys=True)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
