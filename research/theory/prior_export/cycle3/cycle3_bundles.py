#!/usr/bin/env python3
"""Build the cycle-3 K bundles and placebos, one per seed (theorist; deterministic, no hand step).
For seed j: bundle_j = k_to_prior(cycle-1 obs + arm-K cycle-2 obs of seed j), source space = space_c2 (tags the events), target space = space_c3
(K5 placebo texts), taxonomy v1, items K2,K3,K5; outputs K_j and P_j0..P_j4. Only arm K's own events are used (never arm 0 or P events).
  python3 -B -I cycle3_bundles.py build --cycle1 OBS --cycle2-dir DIR --taxonomy T --source-space S2 --target-space S3 --out OUT
  python3 -B -I cycle3_bundles.py --self-test        (cycle-2 files in DIR are named obs_K_seed<j>.jsonl)
"""
import argparse, hashlib, importlib.util, json, os, re, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("k_to_prior", os.path.join(HERE, "..", "k_to_prior.py"))
ktp = importlib.util.module_from_spec(spec); spec.loader.exec_module(ktp)
sha = lambda b: hashlib.sha256(b).hexdigest()

def build(cycle1, c2dir, tax, src, tgt, out):
    seeds = sorted((int(m.group(1)), f) for f in os.listdir(c2dir) for m in [re.fullmatch(r"obs_K_seed(\d+)\.jsonl", f)] if m)
    if not seeds: raise SystemExit("no obs_K_seed<j>.jsonl in " + c2dir)
    c1 = open(cycle1, "rb").read()
    man = {"schema": "cycle3-bundle-manifest/1", "converter_sha256": sha(open(os.path.join(HERE, "..", "k_to_prior.py"), "rb").read()),
           "cycle1_obs_sha256": sha(c1), "taxonomy_sha256": sha(open(tax, "rb").read()), "source_space_sha256": sha(open(src, "rb").read()),
           "target_space_sha256": sha(open(tgt, "rb").read()), "seeds": {}}
    for j, f in seeds:
        c2 = open(os.path.join(c2dir, f), "rb").read()
        d = os.path.join(out, "seed%d" % j); os.makedirs(d, exist_ok=True)
        merged = os.path.join(d, "obs_merged.jsonl")
        open(merged, "wb").write(c1 + (b"" if c1.endswith(b"\n") or not c1 else b"\n") + c2)
        ktp.convert(merged, tax, src, d, tgt)
        print(ktp.verify(merged, tax, src, d, tgt))
        files = {}
        for r, _, fs in os.walk(d):
            for n in fs:
                p = os.path.join(r, n); files[os.path.relpath(p, d)] = sha(open(p, "rb").read())
        man["seeds"][str(j)] = {"cycle2_obs_sha256": sha(c2), "files": dict(sorted(files.items()))}
    b = json.dumps(man, sort_keys=True, separators=(",", ":")) + "\n"
    open(os.path.join(out, "MANIFEST.json"), "w").write(b)
    return sha(b.encode())

def self_test():
    t = tempfile.mkdtemp(prefix="c3b-")
    tax = {"features": ["tag:site=late", "tag:site=early", "tag:kind=list", "tag:kind=no-data", "tag:field=length", "tag:reason=Malformed"], "K2": ["tag:site=", "tag:field=", "tag:reason="], "K3": ["tag:kind="]}
    mk = lambda name, tpls: open(os.path.join(t, name), "w").write(json.dumps({"schema": "proposer-space/1", "templates": tpls}))
    mk("s2.json", [{"id": "N", "text": "n {b}", "slots": {"b": [{"v": "x", "tags": ["site=late", "kind=list", "field=length"]}, {"v": "y", "tags": ["site=late", "kind=no-data"]}]}}])
    mk("s3.json", [{"id": "H", "text": "h {a}", "slots": {"a": [{"v": "p", "tags": ["site=early", "kind=list"]}, {"v": "q", "tags": ["site=early", "kind=no-data"]}]}}])
    open(os.path.join(t, "tax.json"), "w").write(json.dumps(tax))
    ev = lambda c, o, fin: json.dumps({"cycle": 1, "candidate": c, "features": ["tag:site=late", "tag:kind=list", "tag:field=length"] if c == "n x" else (["tag:site=late", "tag:kind=no-data"] if c == "n y" else []), "outcome": o, "final": fin, "deterministic": None})
    open(os.path.join(t, "c1.jsonl"), "w").write(ev("ntp-rule", "fail", False) + "\n")
    os.makedirs(os.path.join(t, "c2"))
    for j in (0, 1):
        open(os.path.join(t, "c2", "obs_K_seed%d.jsonl" % j), "w").write(ev("n y", "fail", False) + "\n" + ev("n x", "pass", True) + "\n")
    h1 = build(os.path.join(t, "c1.jsonl"), os.path.join(t, "c2"), os.path.join(t, "tax.json"), os.path.join(t, "s2.json"), os.path.join(t, "s3.json"), os.path.join(t, "o1"))
    h2 = build(os.path.join(t, "c1.jsonl"), os.path.join(t, "c2"), os.path.join(t, "tax.json"), os.path.join(t, "s2.json"), os.path.join(t, "s3.json"), os.path.join(t, "o2"))
    assert h1 == h2, "not deterministic"
    k2 = json.load(open(os.path.join(t, "o1", "seed0", "k3_prior.json")))["feature_weights"]
    assert k2["tag:kind=list"] > 1 > k2["tag:kind=no-data"], k2
    print("cycle3_bundles self-test: ok")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", nargs="?", choices=["build"]); ap.add_argument("--self-test", action="store_true")
    for n in ("cycle1", "cycle2-dir", "taxonomy", "source-space", "target-space", "out"): ap.add_argument("--" + n)
    a = ap.parse_args()
    if a.self_test: self_test()
    elif a.cmd == "build": print(build(a.cycle1, a.cycle2_dir, a.taxonomy, a.source_space, a.target_space, a.out))
    else: ap.error("command needed")
