#!/usr/bin/env python3
"""Hash-identity check of the legacy sampler (CF requirement 4 of the kind-share fix): the outputs that the other consumers of this generator freeze (E-CUM chains, the M3 pilot,
the repair and discovery bundles) must be byte-identical before and after the change. It builds the same fixed draws with two copies of the generator and compares
the sha256 of every output file and key.

  python3 -B legacy_hash_check.py --base /path/to/checkout/research/engineering/m3_generator [--new .] [--n 12]

Draws: conditions E1..E5 at stage 1 (the pilot's draws, seed 31, size classes unrestricted) and E1 at stages 1-2 (seeds 3, 5, 11), repair bundles with labels and spec, and discovery
bundles (beta 0.02, 500 inputs, 64 labels, relabel share 0.4, decorrelated dispatch). Exit 0 only if every digest matches. The legacy path is the default of generate.draw / Task.
"""
import argparse, hashlib, json, os, subprocess, sys

CHILD = r'''
import hashlib, json, os, sys, tempfile
sys.path.insert(0, sys.argv[1])
import generate as G, discover as D
import m3_task as T
n = int(sys.argv[2])
out = {}
def digest_dir(d):
    h = hashlib.sha256()
    for root, _, names in sorted(os.walk(d)):
        for nm in sorted(names):
            p = os.path.join(root, nm)
            h.update(os.path.relpath(p, d).encode() + b"\0" + open(p, "rb").read() + b"\0")
    return h.hexdigest()
def key_digest(hidden):
    k = json.load(open(os.path.join(hidden, "key.json")))
    k.pop("bundle_sha256", None)
    return hashlib.sha256(json.dumps(k, sort_keys=True).encode()).hexdigest()
cases = [("E%d" % c, 1, i, 31) for c in range(1, 6) for i in range(max(2, n // 4))] + [("E1", st, i, sd) for st in (1, 2) for sd in (3, 5, 11) for i in range(max(2, n // 4))]
for cond, st, i, sd in cases:
    try:
        t = G.draw(cond, st, i, sd, "D")
    except T.Infeasible:
        out["%s/%d/%d/%d" % (cond, st, i, sd)] = "infeasible"
        continue
    d = os.path.join(tempfile.mkdtemp(), "b")
    G.write_bundle(t, d, with_labels=True, with_spec=True)
    out["repair/%s/%d/%d/%d" % (cond, st, i, sd)] = [digest_dir(d), key_digest(d + ".hidden")]
for i in range(n):
    try:
        t = G.draw("E1", 1, i, 11, "D", relabel_share=0.4, decorrelate_dispatch=True)
    except T.Infeasible:
        continue
    d = os.path.join(tempfile.mkdtemp(), "b")
    D.write_discovery_bundle(t, d, 0.02, 500, True, False, 64)
    out["discovery/%d" % i] = [digest_dir(d), key_digest(d + ".hidden")]
print(json.dumps(out, sort_keys=True))
'''


def run(gen_dir, n):
    r = subprocess.run([sys.executable, "-B", "-c", CHILD, os.path.abspath(gen_dir), str(n)], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("child failed for %s:\n%s" % (gen_dir, r.stderr[-2000:]))
    return json.loads(r.stdout.strip().splitlines()[-1])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True)
    ap.add_argument("--new", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--n", type=int, default=12)
    a = ap.parse_args()
    b, c = run(a.base, a.n), run(a.new, a.n)
    bad = sorted(k for k in set(b) | set(c) if b.get(k) != c.get(k))
    print("compared %d outputs; %d differ" % (len(set(b) | set(c)), len(bad)))
    for k in bad[:20]:
        print("DIFF", k)
    print("legacy hash check:", "ok" if not bad else "FAILED")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
