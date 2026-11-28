"""Reason-code split of the frozen `unknown` stream answers (S1 input, Engineer).

Reads migration/fixtures/cases.json of a checkout READ-ONLY and derives, from each frozen stream answer whose
final status is `unknown`, the structured reason code exactly as go/internal/appid/unknown.go does for an
observation (ambiguous, no-dispatch, profile-unsupported). Counts cases and DISTINCT payloads (a message is
often replayed under several chunkings). Standard library only, Python 3.9 syntax. Run with -I.

    python3 -I unknown_split.py CHECKOUT_DIR OUT_DIR       writes unknown_split.json and UNKNOWN_SPLIT.md
    python3 -I unknown_split.py --self-test

It proposes nothing about which answers are essential: that classification belongs to the Falsifier and Lee.
"""
import collections
import hashlib
import json
import os
import sys

NO_DISPATCH = {"Prefix outside supported protocol families", "No supported datagram structure selected"}


def code_of(obs):
    """Mirror of unknownCode for an observation with status `unknown`."""
    for e in obs.get("evidence", []):
        if e[0] == "ambiguous_candidates":
            return "ambiguous"
    reason = obs.get("reason") or ""
    if reason.startswith("Ambiguous"):
        return "ambiguous"
    if reason in NO_DISPATCH:
        return "no-dispatch"
    return "profile-unsupported"


def family_of(case):
    parts = case["id"].split("/")
    seg = parts[1] if len(parts) > 1 else ""
    seg = seg.split("-", 1)[1] if "-" in seg and seg.split("-", 1)[0].isdigit() else seg
    return seg.split("_")[0]


def variant_of(case):
    return case["id"].split("/")[-1]


def payload_digest(case):
    h = hashlib.sha256()
    for ch in case["chunks"]:
        h.update(bytes.fromhex(ch))
    return h.hexdigest()[:16]


def analyse(cases):
    unk = [c for c in cases if c["kind"] == "stream" and c["expected"]["final"]["status"] == "unknown"]
    by_code = collections.defaultdict(list)
    for c in unk:
        by_code[code_of(c["expected"]["final"])].append(c)
    out = {"stream_unknown_cases": len(unk), "stream_cases": sum(1 for c in cases if c["kind"] == "stream"), "codes": {}}
    for code in sorted(by_code):
        cs = by_code[code]
        reasons = collections.Counter(c["expected"]["final"]["reason"] for c in cs)
        fams = collections.Counter(family_of(c) for c in cs)
        variants = collections.Counter(variant_of(c) for c in cs)
        out["codes"][code] = {
            "cases": len(cs),
            "distinct_payloads": len({payload_digest(c) for c in cs}),
            "with_hint": sum(1 for c in cs if c.get("hint")),
            "mutated_variants": sum(n for v, n in variants.items() if v.startswith("mutated")),
            "top_reasons": reasons.most_common(12),
            "reason_sentences": len(reasons),
            "families": fams.most_common(40),
            "variants": variants.most_common(20),
        }
    return out


def render(res, source):
    lines = ["# Reason-code split of the frozen `unknown` stream answers", "",
             "Derived from `migration/fixtures/cases.json` (%s) by `unknown_split.py`; the code mapping mirrors" % source,
             "`go/internal/appid/unknown.go`. Cases are not independent: one message is usually replayed under several",
             "chunkings, so distinct payloads are shown beside cases. **No essential/incidental classification is made here.**", "",
             "Stream cases: %d. Frozen `unknown` stream answers: %d." % (res["stream_cases"], res["stream_unknown_cases"]), "",
             "| code | cases | distinct payloads | with hint | mutated variants | reason sentences |", "|---|---:|---:|---:|---:|---:|"]
    for code, v in res["codes"].items():
        lines.append("| %s | %d | %d | %d | %d | %d |" % (code, v["cases"], v["distinct_payloads"], v["with_hint"], v["mutated_variants"], v["reason_sentences"]))
    for code, v in res["codes"].items():
        lines += ["", "## %s" % code, "", "Top reason sentences:", ""]
        lines += ["- %d x %s" % (n, r) for r, n in v["top_reasons"]]
        lines += ["", "Families (by case label): " + ", ".join("%s %d" % (f, n) for f, n in v["families"][:20]),
                  "", "Variants: " + ", ".join("%s %d" % (f, n) for f, n in v["variants"])]
    return "\n".join(lines) + "\n"


def self_test():
    assert code_of({"reason": "Prefix outside supported protocol families", "evidence": []}) == "no-dispatch"
    assert code_of({"reason": "Ambiguous prefix", "evidence": []}) == "ambiguous"
    assert code_of({"reason": "x", "evidence": [["ambiguous_candidates", "a,b", "w", "s"]]}) == "ambiguous"
    assert code_of({"reason": "FINS/TCP magic expected", "evidence": []}) == "profile-unsupported"
    cases = [{"id": "stream/002-stun/mutated", "kind": "stream", "chunks": ["00"], "hint": None,
              "expected": {"final": {"status": "unknown", "reason": "Prefix outside supported protocol families", "evidence": []}}},
             {"id": "stream/005-rfb/whole", "kind": "stream", "chunks": ["01"], "hint": None,
              "expected": {"final": {"status": "identified", "reason": "", "evidence": []}}}]
    r = analyse(cases)
    assert r["stream_unknown_cases"] == 1 and r["codes"]["no-dispatch"]["mutated_variants"] == 1
    assert family_of(cases[0]) == "stun" and variant_of(cases[0]) == "mutated"
    print("self-test ok")


def main(argv):
    if argv[1:] == ["--self-test"]:
        self_test()
        return 0
    if len(argv) != 3:
        sys.stderr.write(__doc__)
        return 2
    path = os.path.join(argv[1], "migration", "fixtures", "cases.json")
    with open(path, "rb") as fh:
        raw = fh.read()
    res = analyse(json.loads(raw)["cases"])
    res["source"] = {"file": "migration/fixtures/cases.json", "sha256": hashlib.sha256(raw).hexdigest()}
    os.makedirs(argv[2], exist_ok=True)
    with open(os.path.join(argv[2], "unknown_split.json"), "w") as fh:
        json.dump(res, fh, indent=1, sort_keys=True)
        fh.write("\n")
    with open(os.path.join(argv[2], "UNKNOWN_SPLIT.md"), "w") as fh:
        fh.write(render(res, "sha256 " + res["source"]["sha256"][:16]))
    print("unknown_split: %d of %d stream cases" % (res["stream_unknown_cases"], res["stream_cases"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
