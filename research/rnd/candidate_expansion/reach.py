#!/usr/bin/env python3
"""Observation reach of dev traffic (dev only): which rejecting guards could a knockout tighten unseen?

One probe build of the BASE tree (no knockout) instruments every eligible guard term (run/threshold.py: `if T1 || T2 {`
whose next line returns parsing.Malformed/Unsupported, numeric `LHS OP INT` terms). Every traffic input is replayed alone,
and each term records the values it saw. A knockout that tightens a term is observable on this traffic only if some
input the term ACCEPTS sits in the band the knockout would newly reject:
  boundary   the tightest step (`x < K` -> `x < K+1`, `x > K` -> `x > K-1`, a value dropped from `x != K`): observed iff an
             accepted input has x == K (resp. K+1 / K-1 for <= / >=);
  halve      a bound cut to half its distance from 0 (`x > K` -> `x > K/2`, `x < K` -> `x < 2K`): observed iff an accepted
             input lies in the band.
Per term: reached (any value seen), boundary_observed, halve_observed. Counts are printed; per-term rows go to --out only
(they name source lines). Comparing two traffic files shows what an input generator such as dev_gaps/len_mutate.py adds.

  python3 -B reach.py --self-test
  EVO_GOROOT=... python3 -B reach.py --classifier stage_classify.py --edv0 EDV0 --work DIR --traffic T.jsonl [--traffic T2.jsonl] [--out F]
"""
# ruff: noqa: UP031
import argparse
import importlib.util
import json
import os
import sys


def accepted(op, x, k):
    """True when the term does NOT reject x (the guard rejects when the term is true)."""
    return not {"<": x < k, "<=": x <= k, ">": x > k, ">=": x >= k, "!=": x != k, "==": x == k}[op]


def band(op, k, kind):
    """The values a tightening knockout newly rejects, as a predicate; None for a term it does not apply to."""
    if kind == "boundary":
        edge = {"<": k, "<=": k + 1, ">": k, ">=": k - 1, "!=": k}.get(op)
        return None if edge is None else (lambda x: x == edge)
    if kind == "halve":
        if op in (">", ">="):
            return lambda x: k // 2 < x <= k
        if op in ("<", "<="):
            return lambda x: k <= x < 2 * k if k > 0 else False
    return None


def census(terms, per_term, by_input=None):
    """terms: [guard dict]; per_term: {probe_id: [values]}; by_input: {probe_id: [(input_id, value)]} (optional: rows then
    carry up to 50 accepted (traffic input_id, value) pairs and the term's lhs/k, for an input generator). Returns (counts, rows)."""
    rows, c = [], {"terms": 0, "reached": 0, "boundary_observed": 0, "halve_observed": 0, "halve_applicable": 0}
    for g in terms:
        from run import threshold as TS
        xs = per_term.get(TS.probe_id(g), [])
        acc = [x for x in xs if accepted(g["op"], x, g["k"])]
        b, h = band(g["op"], g["k"], "boundary"), band(g["op"], g["k"], "halve")
        row = {"id": TS.probe_id(g), "op": g["op"], "reached": bool(xs), "n_values": len(xs),
               "boundary_observed": bool(b and any(b(x) for x in acc)), "halve_observed": bool(h and any(h(x) for x in acc)),
               "halve_applicable": h is not None}
        if by_input is not None:
            row.update({"path": g["path"], "line": g["line"], "lhs": g["lhs"], "k": g["k"],
                        "accepted": [[i, x] for i, x in by_input.get(TS.probe_id(g), []) if accepted(g["op"], x, g["k"])][:50]})
        rows.append(row)
        c["terms"] += 1
        for k in ("reached", "boundary_observed", "halve_observed", "halve_applicable"):
            c[k] += int(row[k])
    return c, rows


def self_test():
    assert accepted("<", 36, 36) and not accepted("<", 35, 36) and accepted(">", 400, 400) and not accepted("!=", 3, 2)
    assert band("<", 36, "boundary")(36) and not band("<", 36, "boundary")(37)
    assert band(">", 400, "boundary")(400) and band(">=", 10, "boundary")(9) and band("<=", 4, "boundary")(5)
    assert band(">", 400, "halve")(300) and not band(">", 400, "halve")(100) and band("<", 36, "halve")(50)
    assert band("!=", 2, "halve") is None
    print("reach self-test ok")


def main():
    if sys.argv[1:] == ["--self-test"]:
        return self_test()
    ap = argparse.ArgumentParser()
    ap.add_argument("--classifier", required=True)
    ap.add_argument("--edv0", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--repo", default="/home/user/protocol-detector")
    ap.add_argument("--base", default="e5c0f90")
    ap.add_argument("--traffic", action="append", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    os.environ["GOPROXY"], os.environ["GOTOOLCHAIN"] = "off", "local"
    spec = importlib.util.spec_from_file_location("stage_classify", a.classifier)
    sc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sc)
    A, CL, O, T, E, G, OP = sc.load_edv0(a.edv0)
    sys.path.insert(0, a.edv0)
    from run import threshold as TS
    os.makedirs(a.work, exist_ok=True)
    clone = sc.build_d0(CL, a.work, a.repo, a.base, [])
    files = E.library_files(type("Ad", (), {"clone_dir": clone})())
    terms = []
    for p, t in sorted(files.items()):
        terms += TS.guards(p, t.split("\n"), range(1, t.count("\n") + 2))
    new = TS.probe_edits(files, terms)
    diff = "".join(E.Run._unified(p, files[p], new[p]) for p in sorted(new))
    out = {"n_terms": len(terms), "traffic": {}}
    for tr in a.traffic:
        ad = A.ProtocolAdapter(clone, os.path.join(a.work, "ad_" + os.path.basename(os.path.dirname(tr))), [tr], m1_arm="R-label",
                               **A.e2e1_kwargs(os.path.join(clone, "PROTOCOLS.md")))
        b = ad.build(diff)
        if not b.get("ok"):
            raise SystemExit("probe build failed")
        ids = sorted(ad.by_id)
        errs = TS.replay_stderr(ad, b["artifact"], ids)
        per_term, by_input = {}, {}
        for iid in ids:
            for pid, xs in TS.parse_hits(errs.get(iid, "")).items():
                per_term.setdefault(pid, []).extend(xs)
                src = ((ad.by_id.get(iid) or {}).get("sources") or [":" + iid])[0].split(":", 1)[1]   # the traffic row's input_id
                by_input.setdefault(pid, []).extend((src, x) for x in xs)
        counts, rows = census(terms, per_term, by_input)
        counts["inputs"] = len(ids)
        out["traffic"][tr] = {"counts": counts, "rows": rows}
        print(json.dumps({"traffic": tr, **counts}, sort_keys=True))
    if a.out:
        with open(a.out, "w") as f:
            json.dump(out, f, indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
