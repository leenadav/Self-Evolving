#!/usr/bin/env python3
"""Holdout scope v2 for the EDv0 backend (B2, week goal 14 Dec): credit a protocol family that has no usable frozen cases.

Why. With the v1 scope, gain is counted only on held-out rows that name a frozen case id, and every frozen case is under exact
retention (migration/parity/compare.py normalizes nothing). A family F whose detection rules were removed entirely therefore can
never gain: if F's frozen cases stay, a correct new profile changes their answers without reproducing the reference's exact
reason and evidence text (REJECT B:retention); if they go, no held-out row is replayed (gain 0).

What v2 changes, only when criteria/backend.json has "holdout_scope": "v2" (the key holder's three conditions, 14 Dec):
  1. Exclusion. private/<exclude_file> is a JSON list of frozen case ids whose sha256 equals criteria "exclude_sha256" (frozen
     before D0). The gate checks it against base cases.json: every id exists, all ids have ONE family (compare.family_of of the
     label), the list is that family's COMPLETE set, and it has at least criteria "exclude_min" ids. Anything else is ERROR. The
     excluded cases leave the replay input and retention; every other frozen case stays under the exact comparator.
  2. Own-input rows. A held-out row may carry "input" (a frozen-case-shaped input: kind and its fields, no id, label or expected)
     instead of a source case id. Those rows are replayed in the same build-replay job, under opaque ids that are shuffled with
     the frozen cases by a KH-private salt (gate/private scope file, its hash in criteria), so position does not tell a held-out row from a frozen case.
     Their labels are opaque tokens (criteria "f_label": F's token; any other label is a negative or decoy). Inputs and labels
     stay gate-side: never in a learner-visible path or reason.
     Label-level retention on own-input rows (dev and holdout split alike): a row whose label changed from the parent and is not
     the truth is a regression, REJECT B:holdout-retention n. With F's token never emitted by the parent, this rejects every
     false F label on a negative. A holdout with no F row is REJECT B:empty-f-holdout. Gain counts holdout-split rows only,
     with the v1 definition (the candidate matches the truth, the parent did not).
     Minimums (KH R1), frozen in criteria: "f_holdout_min" (at least 1), "neg_min" and "dev_min". Fewer F holdout rows, negative
     holdout rows or F dev rows than that is ERROR A:holdout-*-below-min, checked before any replay, so one F row with gain 1
     can never pass. Family scope: compare.family_of(label) is the label before its first "/" ("x/5.0" and "x/3.1.1" are one
     family x); the exclusion must cover all of a family's labels, because a removed family's rules serve all its versions.
  3. Flags absent: nothing here runs, and the backend is byte-identical to v1 (tests/test_holdout_scope.py runs the main-branch
     backend and this one through a stub broker and compares stdout and metrics byte for byte).

Residual risks, by design: label-level retention on F's rows is weaker than exact retention (the reason and evidence text of a new
profile is not checked); the token map (which opaque token is F) exists only in KH custody and the criteria.

This module is pure (no I/O beyond what the caller passes); the backend calls it.
"""
import hashlib
import json

SCOPE = "holdout-scope/v2"
INPUT_KEYS = {"stream": {"kind", "chunks", "config", "end", "hint"},
              "datagram": {"kind", "payload", "config", "hint"},
              "session": {"kind", "packets", "finish", "options"}}


class ScopeError(Exception):
    """A v2 configuration the gate refuses: the backend turns it into ERROR A:<code>."""

    def __init__(self, code):
        Exception.__init__(self, code)
        self.code = code


def check_exclusion(raw, want_sha, cases, family_of, min_n):
    """raw: the exclusion file's bytes. Returns the excluded id set, or raises ScopeError."""
    if hashlib.sha256(raw).hexdigest() != want_sha:
        raise ScopeError("exclude-changed")
    try:
        ex = json.loads(raw)
    except ValueError:
        raise ScopeError("exclude-shape") from None
    if not isinstance(ex, list) or not all(isinstance(x, str) for x in ex) or len(set(ex)) != len(ex):
        raise ScopeError("exclude-shape")
    by_id = {c["id"]: c for c in cases}
    if not all(x in by_id for x in ex):
        raise ScopeError("exclude-unknown-id")
    fams = {family_of(by_id[x]["label"]) for x in ex}
    if len(fams) != 1:
        raise ScopeError("exclude-not-one-family")
    fam = fams.pop()
    complete = {c["id"] for c in cases if family_of(c["label"]) == fam}
    if set(ex) != complete:
        raise ScopeError("exclude-incomplete")
    if len(ex) < int(min_n):
        raise ScopeError("exclude-too-small")
    return set(ex)


def check_input(inp):
    """A held-out row's own input must have exactly the shape of a frozen case's input, nothing else."""
    if not isinstance(inp, dict) or inp.get("kind") not in INPUT_KEYS:
        return False
    keys = INPUT_KEYS[inp["kind"]]
    return set(inp) <= keys and "kind" in inp and len(set(inp)) >= 2


def parse_rows(lines, f_label):
    """Held-out jsonl lines -> (v1 rows [(case id, label)], own rows [{key, label, split, input}]). Raises ScopeError."""
    v1, own = [], []
    for n, line in enumerate(lines):
        if not line.strip():
            continue
        x = json.loads(line)
        if "input" in x:
            if not check_input(x["input"]) or not isinstance(x.get("label"), str):
                raise ScopeError("holdout-row-shape")
            split = x.get("split", "holdout")
            if split not in ("holdout", "dev"):
                raise ScopeError("holdout-row-shape")
            own.append({"key": "h%06d" % n, "label": x["label"], "split": split, "input": x["input"]})
        else:
            v1.append((x["source"].rsplit("id=", 1)[-1], x["label"]))
    return v1, own


PRIVATE_KEYS = ("holdout_file", "exclude_file", "exclude_sha256", "exclude_min", "f_label", "opaque_salt", "f_holdout_min",
                "neg_min", "dev_min")


def load_private(raw, sha, crit):
    """GATE-PRIV-1: every v2 parameter lives in gate/private (0600, gate uid), never in the criteria (criteria/ is 0644 in the
    learner's read-only gate/ bind). The public criteria carry only the scope flag, the private file's name and its sha256."""
    leaked = sorted(k for k in PRIVATE_KEYS if k in crit)
    if leaked:
        raise ScopeError("private-key-in-criteria")
    if not isinstance(sha, str) or hashlib.sha256(raw).hexdigest() != sha:
        raise ScopeError("scope-changed")
    try:
        scope = json.loads(raw)
    except ValueError:
        raise ScopeError("scope-shape")
    if not isinstance(scope, dict) or sorted(scope) != sorted(PRIVATE_KEYS):
        raise ScopeError("scope-shape")
    if not isinstance(scope["opaque_salt"], str) or len(scope["opaque_salt"]) < 16:
        raise ScopeError("salt-too-short")
    return scope


def check_token(f_label, cases, family_of):
    """CF(1): F's opaque token must not be, or share a family with, any frozen case label (else a frozen answer could match it)."""
    if not isinstance(f_label, str) or not f_label or f_label.startswith("!"):
        raise ScopeError("f-label-invalid")
    labels = {c.get("label") or "" for c in cases}
    if f_label in labels or family_of(f_label) in {family_of(x) for x in labels}:
        raise ScopeError("f-label-collides")


def token_in_parent(f_label, parent, label_of):
    """CF(1): the parent D_k must never emit F's token (label-level retention and the false-F rule rely on it)."""
    return any(label_of(v) == f_label for v in parent.values() if isinstance(v, dict))


def check_minimums(own, f_label, f_holdout_min, neg_min, dev_min):
    """Criteria-frozen minimums on the own-input rows, checked when the rows are loaded, before any replay or gain (KH R1):
    F holdout rows >= f_holdout_min (at least 1), negative/decoy holdout rows >= neg_min, F dev rows >= dev_min."""
    if int(f_holdout_min) < 1:
        raise ScopeError("holdout-min-invalid")
    f_hold = sum(1 for r in own if r["split"] == "holdout" and r["label"] == f_label)
    neg = sum(1 for r in own if r["split"] == "holdout" and r["label"] != f_label)
    dev = sum(1 for r in own if r["split"] == "dev" and r["label"] == f_label)
    if f_hold < int(f_holdout_min):
        raise ScopeError("holdout-f-below-min")
    if neg < int(neg_min):
        raise ScopeError("holdout-neg-below-min")
    if dev < int(dev_min):
        raise ScopeError("holdout-dev-below-min")
    return {"f_holdout": f_hold, "neg_holdout": neg, "f_dev": dev}


def opaque_map(frozen_ids, own_keys, salt):
    """Opaque id -> real id ("case" ids, or "own:<key>" for own-input rows), assigned in an order fixed by the salt."""
    real = list(frozen_ids) + ["own:" + k for k in own_keys]
    order = sorted(real, key=lambda r: hashlib.sha256((salt + "\n" + r).encode()).hexdigest())
    return {"c%05d" % i: r for i, r in enumerate(order)}


def score_own(own, parent, cand, label_of, f_label):
    """parent/cand: real id -> answer. Returns (gain, regressions, metrics) on own-input rows (label level)."""
    gain, regress = 0, []
    m = {"rows": len(own), "holdout_rows": 0, "dev_rows": 0, "f_holdout_rows": 0, "f_tp": 0, "f_fn": 0, "f_fp": 0,
         "neg_rows": 0, "regressions": 0, "parent_wrong_identified_f": 0}
    for r in own:
        rid = "own:" + r["key"]
        t = r["label"]
        p = label_of(parent.get(rid, {}))
        c = label_of(cand.get(rid, {}))
        m[r["split"] + "_rows"] += 1
        if c != p and c != t:
            regress.append(r["key"])
        if t == f_label and p is not None and not p.startswith("!") and p != t:
            m["parent_wrong_identified_f"] += 1
        if r["split"] != "holdout":
            continue
        if c == t and p != t:
            gain += 1
        if t == f_label:
            m["f_holdout_rows"] += 1
            m["f_tp" if c == t else "f_fn"] += 1
        else:
            m["neg_rows"] += 1
            m["f_fp"] += c == f_label
    m["regressions"] = len(regress)
    return gain, regress, m


def self_test():
    fam = lambda lab: lab.split("/", 1)[0]  # noqa: E731
    cases = [{"id": "s/1", "label": "alpha/1"}, {"id": "s/2", "label": "alpha/2"}, {"id": "s/3", "label": "beta"}]
    raw = json.dumps(["s/1", "s/2"]).encode()
    sha = hashlib.sha256(raw).hexdigest()
    assert check_exclusion(raw, sha, cases, fam, 2) == {"s/1", "s/2"}
    for bad, code in ((json.dumps(["s/1"]).encode(), "exclude-incomplete"), (json.dumps(["s/1", "s/3"]).encode(),
                      "exclude-not-one-family"), (json.dumps(["s/9"]).encode(), "exclude-unknown-id"),
                      (b'{"a": 1}', "exclude-shape"), (json.dumps(["s/1", "s/1"]).encode(), "exclude-shape")):
        try:
            check_exclusion(bad, hashlib.sha256(bad).hexdigest(), cases, fam, 1)
            raise AssertionError(code)
        except ScopeError as e:
            assert e.code == code, (e.code, code)
    for args, code in (((raw, "0" * 64, cases, fam, 1), "exclude-changed"), ((raw, sha, cases, fam, 3), "exclude-too-small")):
        try:
            check_exclusion(*args)
            raise AssertionError(code)
        except ScopeError as e:
            assert e.code == code
    check_token("T1", cases, fam)
    for tok, code in (("alpha/9", "f-label-collides"), ("beta", "f-label-collides"), ("!unknown", "f-label-invalid"),
                      ("", "f-label-invalid")):
        try:
            check_token(tok, cases, fam)
            raise AssertionError(code)
        except ScopeError as e:
            assert e.code == code, (e.code, code)
    mins_own = [{"split": "holdout", "label": "T1"}, {"split": "holdout", "label": "beta"}, {"split": "dev", "label": "T1"}]
    assert check_minimums(mins_own, "T1", 1, 1, 1) == {"f_holdout": 1, "neg_holdout": 1, "f_dev": 1}
    for args, code in (((1, 2, 1), "holdout-neg-below-min"), ((2, 1, 1), "holdout-f-below-min"), ((1, 1, 2), "holdout-dev-below-min"),
                       ((0, 0, 0), "holdout-min-invalid")):
        try:
            check_minimums(mins_own, "T1", *args)
            raise AssertionError(code)
        except ScopeError as e:
            assert e.code == code, (e.code, code)
    assert check_input({"kind": "stream", "chunks": ["00"], "config": {}, "end": None, "hint": None})
    assert not check_input({"kind": "stream", "chunks": ["00"], "label": "x"})
    assert not check_input({"kind": "datagram", "chunks": ["00"]}) and not check_input({"kind": "stream"})
    lines = [json.dumps({"source": "x id=s/3", "label": "beta"}),
             json.dumps({"input": {"kind": "datagram", "payload": "aa", "config": {}, "hint": None}, "label": "T1"}),
             json.dumps({"input": {"kind": "datagram", "payload": "bb", "config": {}, "hint": None}, "label": "beta",
                         "split": "holdout"}),
             json.dumps({"input": {"kind": "datagram", "payload": "cc", "config": {}, "hint": None}, "label": "T1", "split": "dev"})]
    v1, own = parse_rows(lines, "T1")
    assert v1 == [("s/3", "beta")] and [r["split"] for r in own] == ["holdout", "holdout", "dev"]
    om = opaque_map(["s/3"], [r["key"] for r in own], "salt")
    assert sorted(om.values()) == sorted(["s/3"] + ["own:" + r["key"] for r in own])
    assert opaque_map(["s/3"], [r["key"] for r in own], "salt") == om
    assert opaque_map(["s/3"], [r["key"] for r in own], "other") != om or len(om) < 3

    def ans(lab):
        return {"final": {"status": "identified", "application_protocol": lab}} if lab else {"final": {"status": "unknown"}}

    def label_of(v):
        o = v.get("final")
        if not isinstance(o, dict):
            return None
        return o["application_protocol"] if o.get("status") == "identified" else "!" + str(o.get("status"))

    k = {r["input"]["payload"]: "own:" + r["key"] for r in own}
    parent = {k["aa"]: ans(None), k["bb"]: ans("beta"), k["cc"]: ans(None)}
    good = {k["aa"]: ans("T1"), k["bb"]: ans("beta"), k["cc"]: ans("T1")}
    g, reg, m = score_own(own, parent, good, label_of, "T1")
    assert (g, reg, m["f_tp"], m["f_fp"], m["f_holdout_rows"], m["neg_rows"]) == (1, [], 1, 0, 1, 1), (g, reg, m)
    greedy = {k["aa"]: ans("T1"), k["bb"]: ans("T1"), k["cc"]: ans("T1")}  # labels the negative F too
    g, reg, m = score_own(own, parent, greedy, label_of, "T1")
    assert reg == [own[1]["key"]] and m["f_fp"] == 1, (reg, m)
    wrongdev = {k["aa"]: ans("T1"), k["bb"]: ans("beta"), k["cc"]: ans("gamma")}  # a dev F row moved to a wrong label
    assert score_own(own, parent, wrongdev, label_of, "T1")[1] == [own[2]["key"]]
    print("holdout_scope self-test: ok (%s)" % SCOPE)


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        sys.exit("usage: holdout_scope.py --self-test")
