"""SYNTH-1 dev-B report (dev-only, R, record-only; SYNTH0_DESIGN rev 0.6 section 6 a and b). The loop never calls this.

Scores ONE chosen candidate profile/1 document ONCE on dev-B, next to MEMORISE (exact-payload lookup of the dev-A positives) and
its prefix and NN variants (NN: equal length, Hamming <= 2; prefix: a dev-B flow matches when a dev-A positive payload is a prefix of it, or it is a prefix of one). Same loader,
allowlist and split as synth_select.py. Refuses to run twice into the same output directory and appends one line per scoring to
a ledger (one shot). States whether dev-B is held out or in-sample for the structure step (KH R-S1). Counts only.
"""
import json
import os
import time

try:
    from . import synth_select as SS
except ImportError:  # run as a script
    import synth_select as SS


def memorise(dev_a, target):
    """(exact, prefix, nn) matchers built from the dev-A positive payloads of target."""
    pos = {(r["transport"], r["hex"]) for r in dev_a if r["label"] == target}

    def exact(_prof, transport, d):
        return (transport, d.hex()) in pos

    def prefix(_prof, transport, d):
        h = d.hex()
        return any(t == transport and (h.startswith(p) or p.startswith(h)) for t, p in pos)
    def nn(_prof, transport, d):   # MEMORISE-NN (prereg): equal length, Hamming distance <= 2 to a dev-A positive
        h = d.hex()
        for t, p in pos:
            if t == transport and len(p) == len(h):
                a, b = bytes.fromhex(p), d
                if sum(x != y for x, y in zip(a, b)) <= 2:
                    return True
        return False
    return exact, prefix, nn


def structure_status(manifests):
    """KH condition R-S1: dev-B counts as held out only when every structure/1 record was induced on dev-A rows alone, i.e.
    each structure manifest states dev_half "A" with this split's seed. Otherwise dev-B is in-sample for the structure step."""
    ok = bool(manifests) and all(m.get("dev_half") == "A" and m.get("dev_split_seed") == SS.DEV_SPLIT_SEED for m in manifests)
    return "held out (structure induced on dev-A only)" if ok else "dev-B in-sample for the structure step"


def report(doc, rows, target, matches):
    dev_a, dev_b = SS.dev_split(rows)
    exact, prefix, nn = memorise(dev_a, target)
    return {"dev_b": {"rows": len(dev_b), "pos": sum(r["label"] == target for r in dev_b)},
            "synth": SS.score(doc, dev_b, target, matches),
            "memorise_exact": SS.score(None, dev_b, target, exact),
            "memorise_prefix": SS.score(None, dev_b, target, prefix),
            "memorise_nn": SS.score(None, dev_b, target, nn)}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="SYNTH-1 dev-B report for the ONE chosen candidate (dev-only, one shot)")
    ap.add_argument("--target", required=True)
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--profile", required=True, help="the chosen candidate (select.json 'chosen')")
    ap.add_argument("--structure-manifest", required=True, nargs="+",
                    help="the manifests of the structure/1 records behind the profile (which rows built them; KH R-S1)")
    ap.add_argument("--ledger", required=True, help="one-shot ledger: one appended line per dev-B scoring")
    ap.add_argument("--out", required=True)
    ap.add_argument("--profile1", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "profile1"))
    a = ap.parse_args(argv)
    if os.path.exists(os.path.join(a.out, "devb.json")):
        raise SystemExit("refused: devb.json already exists (dev-B is scored once)")
    matches, canonical, compiler = SS._load_matches(a.profile1)
    with open(a.profile) as f:
        doc = canonical(json.load(f))
    if doc["label"] != a.target:
        raise SS.Refused("the profile is for another label")
    smans = []
    for p in a.structure_manifest:
        with open(p) as f:
            smans.append(json.load(f))
    rep = dict(report(doc, SS.load_dev_traffic(a.traffic), a.target, matches), dev_b_status=structure_status(smans),
               tool="run/synth_devb.py", status="dev, R, record-only", sentences=list(SS.SENTENCES))
    man = {"tool": "run/synth_devb.py", "tool_sha256": SS._sha_file(__file__), "compiler_sha256": SS._sha_file(compiler),
           "read": [{"path": os.path.realpath(p), "sha256": SS._sha_file(p)}
                    for p in [a.traffic, a.profile] + list(a.structure_manifest)]}
    os.makedirs(a.out, exist_ok=True)
    for name, obj in (("devb.json", rep), ("manifest.json", man)):
        with open(os.path.join(a.out, name), "w") as f:
            json.dump(obj, f, indent=1, sort_keys=True)
            f.write("\n")
    with open(a.ledger, "a") as f:   # the real one-shot control (KH): every dev-B scoring leaves one line
        f.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "out": os.path.realpath(a.out),
                            "profile_sha256": SS._sha_file(a.profile), "dev_b_status": rep["dev_b_status"]}, sort_keys=True) + "\n")
    print(json.dumps({k: rep[k] for k in ("synth", "memorise_exact", "memorise_prefix", "memorise_nn", "dev_b_status")}))


if __name__ == "__main__":
    main()
