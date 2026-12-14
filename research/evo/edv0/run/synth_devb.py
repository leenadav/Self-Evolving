"""SYNTH-1 dev-B report (dev-only, R, record-only; SYNTH0_DESIGN rev 0.6 section 6 a and b). The loop never calls this.

Scores ONE chosen candidate profile/1 document ONCE on dev-B, next to MEMORISE (exact-payload lookup of the dev-A positives) and
its prefix variant (a dev-B flow matches when a dev-A positive payload is a prefix of it, or it is a prefix of one). Same loader,
allowlist and split as synth_select.py. Refuses to run twice into the same output directory (one shot). Counts only.
"""
import json
import os

try:
    from . import synth_select as SS
except ImportError:  # run as a script
    import synth_select as SS


def memorise(dev_a, target):
    """(exact, prefix) matchers built from the dev-A positive payloads of target."""
    pos = {(r["transport"], r["hex"]) for r in dev_a if r["label"] == target}

    def exact(_prof, transport, d):
        return (transport, d.hex()) in pos

    def prefix(_prof, transport, d):
        h = d.hex()
        return any(t == transport and (h.startswith(p) or p.startswith(h)) for t, p in pos)
    return exact, prefix


def report(doc, rows, target, matches):
    dev_a, dev_b = SS.dev_split(rows)
    exact, prefix = memorise(dev_a, target)
    return {"dev_b": {"rows": len(dev_b), "pos": sum(r["label"] == target for r in dev_b)},
            "synth": SS.score(doc, dev_b, target, matches),
            "memorise_exact": SS.score(None, dev_b, target, exact),
            "memorise_prefix": SS.score(None, dev_b, target, prefix)}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="SYNTH-1 dev-B report for the ONE chosen candidate (dev-only, one shot)")
    ap.add_argument("--target", required=True)
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--profile", required=True, help="the chosen candidate (select.json 'chosen')")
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
    rep = dict(report(doc, SS.load_dev_traffic(a.traffic), a.target, matches),
               tool="run/synth_devb.py", status="dev, R, record-only", sentences=list(SS.SENTENCES))
    man = {"tool": "run/synth_devb.py", "tool_sha256": SS._sha_file(__file__), "compiler_sha256": SS._sha_file(compiler),
           "read": [{"path": os.path.realpath(p), "sha256": SS._sha_file(p)} for p in (a.traffic, a.profile)]}
    os.makedirs(a.out, exist_ok=True)
    for name, obj in (("devb.json", rep), ("manifest.json", man)):
        with open(os.path.join(a.out, name), "w") as f:
            json.dump(obj, f, indent=1, sort_keys=True)
            f.write("\n")
    print(json.dumps({k: rep[k] for k in ("synth", "memorise_exact", "memorise_prefix")}))


if __name__ == "__main__":
    main()
