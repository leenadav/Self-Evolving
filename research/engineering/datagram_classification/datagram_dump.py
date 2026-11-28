#!/usr/bin/env python3
"""Per-case dump of the 1,122 PUBLIC datagram cases for the NTP-override evidence (Engineer, for the falsifier).
Reads CASES_JSON (migration/fixtures/cases.json, read-only) and, when given, the engine's replay results (GO_RESULTS_JSON, what
`protodetect replay` wrote); prints one JSON line per case: id, engine status, reason code, hint (y/n), N/U/I class, confidence, note.
It never reads the hidden companion. Standard library only, Python 3.9 syntax, run with -I.
    python3 -I datagram_dump.py CASES_JSON OUT_JSONL [GO_RESULTS_JSON]
    python3 -I datagram_dump.py --self-test
Classification (N protected / I incidental / U protected pending Lee) follows the principle of the stream table in
research/contracts/falsification/baseline/UNKNOWN_CLASSIFICATION.md, applied to the datagram answers it left out. The rules are PROPOSED.
"""
import collections, hashlib, json, re, sys

NO_STRUCT = "No supported datagram structure selected"
# variants that cut, corrupt or replace the datagram: identifying them would be a guess or a false positive
GARBAGE = {"half", "mutated", "truncated", "zeros", "text", "dns-query"}
# labels (the family part of the case id) whose no-structure answer names an invalid header field
NO_STRUCT_N = re.compile(r"unknown-tag|trailing")


def code_of(obs):
    """Mirror of unknownCode (go/internal/appid/unknown.go) for the answers that are not identified."""
    st = obs["status"]
    if st == "malformed":
        return "malformed"
    if st == "budget_exhausted":
        return "budget-exhausted"
    if st != "unknown":
        return st
    for e in obs.get("evidence", []):
        if e[0] == "ambiguous_candidates":
            return "ambiguous"
    r = obs.get("reason") or ""
    if r.startswith("Ambiguous"):
        return "ambiguous"
    if r == NO_STRUCT:
        return "no-dispatch"
    return "profile-unsupported"


def classify(case, obs):
    """(class, confidence, note) for a datagram answer; identified answers are not classified."""
    st = obs["status"]
    if st == "identified":
        return "-", "-", "identified"
    variant = case["id"].split("/")[-1].replace("-hint", "")
    label = case["id"].split("/")[1]
    if variant in GARBAGE:
        return "N", "high", "cut, mutated or non-datagram payload must not be identified"
    if st == "malformed":
        return "N", "high", "structurally invalid input is not identified"
    if st == "budget_exhausted":
        return "U", "low", "resource limit; a better engine may finish the parse, Lee decides"
    code = code_of(obs)
    if code == "ambiguous":
        return "N", "high", "ambiguity is not guessed (EG-3)"
    if code == "no-dispatch":
        if NO_STRUCT_N.search(label):
            return "N", "medium", "label names an invalid header field"
        return "U", "low", "no datagram structure selected for a whole datagram; purpose not stated"
    return "I", "medium", "documented profile exclusion of a valid variant (PROTOCOLS.md)"


def rows_of(cases, results=None):
    out = []
    for c in cases:
        if c["kind"] != "datagram":
            continue
        obs = (results or {}).get(c["id"]) or c["expected"]["observation"]
        cls, conf, note = classify(c, obs)
        out.append(dict(id=c["id"], status=obs["status"], code=code_of(obs), reason=obs.get("reason") or "", hint="y" if c.get("hint") else "n",
                        cls=cls, conf=conf, note=note, payload=hashlib.sha256(bytes.fromhex(c["payload"])).hexdigest()[:16]))
    # the same bytes under several labels take the most protective class (N over U over I)
    rank = {"N": 0, "U": 1, "I": 2, "-": 3}
    best = {}
    for r in out:
        if r["cls"] != "-" and (r["payload"] not in best or rank[r["cls"]] < rank[best[r["payload"]]]):
            best[r["payload"]] = r["cls"]
    for r in out:
        if r["cls"] != "-":
            r["cls"] = best[r["payload"]]
    return out


def summary(rows):
    s = collections.Counter((r["status"], r["cls"]) for r in rows)
    return {"%s/%s" % k: v for k, v in sorted(s.items())}


def main(argv):
    if argv[0] == "--self-test":
        c = lambda i, st, reason="x": ({"id": i, "kind": "datagram", "hint": None, "payload": "00"}, {"status": st, "reason": reason, "evidence": []})
        assert classify(*c("datagram/a-ntp/half", "unknown"))[0] == "N"
        assert classify(*c("datagram/a-ntp/whole", "malformed"))[0] == "N"
        assert classify(*c("datagram/a-ntp/whole", "unknown", "Only 48-byte unauthenticated NTP messages supported"))[0] == "I"
        assert classify(*c("datagram/a-ntp/whole", "unknown", NO_STRUCT))[0] == "U"
        assert classify(*c("datagram/kerberos-35-unknown-tag/whole", "unknown", NO_STRUCT))[0] == "N"
        assert classify(*c("datagram/a/whole", "budget_exhausted"))[0] == "U"
        assert classify(*c("datagram/a/whole", "identified"))[0] == "-"
        print("self-test ok")
        return
    d = json.load(open(argv[0]))
    results = None
    if len(argv) > 2:
        g = json.load(open(argv[2]))
        items = g["results"] if isinstance(g, dict) and "results" in g else g
        results = {}
        for it in (items.items() if isinstance(items, dict) else ((x["id"], x) for x in items)):
            results[it[0]] = it[1]["observation"] if "observation" in it[1] else it[1]
    rows = rows_of(d["cases"], results)
    with open(argv[1], "w") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    print("datagram cases", len(rows), "by status/class", summary(rows))


if __name__ == "__main__":
    main(sys.argv[1:])
