#!/usr/bin/env python3
"""Edge mutation: move dev inputs onto the edges of the detector's own rejecting guards (dev data only).

A knockout that tightens a guard is invisible when no dev input sits in the band it newly rejects (an observation miss).
research/rnd/candidate_expansion/reach.py records, per guard term of the BASE tree, the values the accepted dev inputs
showed. For a reached bound term whose edge no input hits, this generator rewrites an input that reaches it, without any
protocol layout:
  echo    the term's observed value x appears in the input as a 1-, 2- or 4-byte big- or little-endian integer: each
          occurrence is set to a target value t (one mutant per occurrence, at most MAX_ECHO per input and term);
  length  the term's left side is a len(...) expression: the input is padded with zero bytes (t > x) or cut at the end
          (t < x) by t - x bytes.
Targets: the boundary edge (`x < K`: K; `x > K`: K; `<=`: K+1; `>=`: K-1) and, for a bound, the middle of the halve band.
Every mutant is replayed through the UNMODIFIED base detector and kept only if the base identifies it as the input's own
family (len_mutate.py's keep rule; its `keep` command writes the rows). Mutants are proposals: reach.py on the kept rows
shows whether they actually land on the edge.

  python3 edge_mutate.py cases REACH_JSON TRAFFIC_JSONL TEMPLATE_CASES_JSON OUT_CASES_JSON
  python3 len_mutate.py keep OUT_CASES_JSON RESULTS_JSON OUT_DIR
  python3 edge_mutate.py --self-test"""
import json
import sys

MAX_ECHO = 4
MAX_INPUTS_PER_TERM = 3
MAX_LEN = 65535


def targets(op, k):
    edge = {"<": k, "<=": k + 1, ">": k, ">=": k - 1}.get(op)
    if edge is None:
        return []
    mid = (3 * k) // 4 if op in (">", ">=") else (3 * k) // 2
    return [t for t in dict.fromkeys([edge, mid]) if t >= 0]


def echo(b, x, t):
    out = []
    for w in (1, 2, 4):
        if not (0 <= x < 1 << (8 * w)) or not (0 <= t < 1 << (8 * w)):
            continue
        for order in ("big", "little"):
            pat = x.to_bytes(w, order)
            o = b.find(pat)
            while o != -1 and len(out) < MAX_ECHO:
                out.append(b[:o] + t.to_bytes(w, order) + b[o + w:])
                o = b.find(pat, o + 1)
    return out


def length(b, x, t):
    d = t - x
    if d > 0 and len(b) + d <= MAX_LEN:
        return [b + bytes(d)]
    if d < 0 and len(b) + d > 0:
        return [b[:len(b) + d]]
    return []


def mutants(rows, by_id):
    """[(row id, target, kind, input_id, bytes)] for the reached bound terms whose boundary no input hits."""
    out = []
    for r in rows:
        if r["op"] == "!=" or not r["reached"] or r["boundary_observed"]:
            continue
        done = 0
        for iid, x in r.get("accepted", []):
            if iid not in by_id or done >= MAX_INPUTS_PER_TERM:
                continue
            b = bytes.fromhex(by_id[iid]["hex"])
            made = False
            for t in targets(r["op"], r["k"]):
                ms = length(b, x, t) if "len(" in r["lhs"] else echo(b, x, t)
                for m in ms:
                    if m != b:
                        out.append((r["id"], t, "length" if "len(" in r["lhs"] else "echo", iid, m))
                        made = True
            done += int(made)
    return out


def cases(reach_path, traffic, template_path, out_path):
    with open(reach_path) as f:
        rep = json.load(f)
    rows = next(iter(rep["traffic"].values()))["rows"]
    with open(traffic) as f:
        by_id = {r["input_id"]: r for r in (json.loads(x) for x in f if x.strip())}
    with open(template_path) as f:
        tcases = json.load(f)["cases"]
    tmpl = {k: next(c for c in tcases if c["kind"] == k and not c.get("config") and not c.get("hint")) for k in ("stream", "datagram")}
    out, seen = [], set()
    for rid, t, kind, iid, m in mutants(rows, by_id):
        if m in seen:
            continue
        seen.add(m)
        r = by_id[iid]
        k = "datagram" if r["transport"] == "udp" else "stream"
        c = json.loads(json.dumps(tmpl[k]))
        c["id"] = "edgemut/%s/%s/%s/%s=%d/%d" % (k, iid, rid, kind, t, len(out))
        if k == "datagram":
            c["payload"] = m.hex()
        else:
            c["chunks"] = [m.hex()]
        c["_family"] = r["label"]
        out.append(c)
    with open(out_path, "w") as f:
        json.dump({"schema": 1, "canonicalization": {}, "reference": {}, "cases": out}, f)
    print(json.dumps({"mutants": len(out)}))


def self_test():
    assert targets("<", 36) == [36, 54] and targets(">", 400) == [400, 300] and targets("!=", 3) == []
    b = bytes([0, 0, 0, 8]) + b"ABCDEFGH"
    assert bytes([0, 0, 1, 0x90]) + b"ABCDEFGH" in echo(b, 8, 400)
    assert length(b"abc", 3, 5) == [b"abc\x00\x00"] and length(b"abcdef", 6, 4) == [b"abcd"]
    rows = [{"id": "t", "op": ">", "k": 400, "lhs": "length", "reached": True, "boundary_observed": False, "accepted": [["i", 8]]},
            {"id": "u", "op": "<", "k": 4, "lhs": "len(d)", "reached": True, "boundary_observed": True, "accepted": [["i", 12]]}]
    ms = mutants(rows, {"i": {"hex": b.hex()}})
    assert ms and all(r == "t" and kind == "echo" for r, _, kind, _, _ in ms)
    print("edge_mutate self-test ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--self-test"]:
        self_test()
    elif len(a) == 5 and a[0] == "cases":
        cases(*a[1:])
    else:
        sys.exit(__doc__)
