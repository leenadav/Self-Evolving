"""E-CUM accept log (PREREG_E_CUM §4, MF1 and MF2): a hash-chained, HMAC-keyed log written by the harness, never by an
arm.

One log holds one arm of one chain, so a cycle's store is built from a prefix of it (k_builder.prefix).

Each line is one JSON entry, written in canonical form (sorted keys, no spaces):
  {"seq": n, "prev": sha256 of the previous line's bytes (64 zeros for the first), "cycle": j, "task": id,
   "arm": "SELF" | ..., "template": "s<key>.<kind>", "candidate": the accepted candidate's text,
   "candidate_sha256": sha256 of that text, "record": {"precheck": ..., "build": ..., "tests": ...},
   "dev_verified": true, "mac": HMAC-SHA256(key, the canonical entry without "mac")}

Rules enforced on write and on verify:
- MF2: only a development-verified accept is written ("dev_verified" must be true, and the harness's record must say
  the dev gate accepted it). A hidden-gate result never enters the log.
- E3a: no entry holds the gate word. Any key named in FORBIDDEN, at any depth, is refused.
- The chain: seq runs 0, 1, 2, ...; each prev is the sha256 of the previous line; each mac checks under the key.
  verify() stops at the first broken link and raises Broken, naming the line.

The HMAC key file lives in the harness uid only. The arm never reads it, and the K-builder reads it only to verify.

  python3 -B accept_log.py --self-test"""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import k_builder as KB  # noqa: E402  one definition of the entry rules, shared with the K-builder

SCHEMA = KB.LOG_SCHEMA
GENESIS = KB.GENESIS
Broken = KB.Broken
canon, sha, mac_of, check_entry = KB.canon, KB.sha, KB.mac_of, KB.check_entry


def read_key(path):
    with open(path, "rb") as f:
        k = f.read()
    if len(k) < 32:
        raise Broken("the HMAC key is shorter than 32 bytes")
    return k


def last_link(path):
    """(next seq, prev hash, the log's arm, its last cycle) for appending to the log at path."""
    if not os.path.exists(path):
        return 0, GENESIS, None, 0
    lines = KB.lines_of(path)
    if not lines:
        return 0, GENESIS, None, 0
    last = json.loads(lines[-1])
    return last["seq"] + 1, sha(lines[-1]), last["arm"], last["cycle"]


def append(path, key, cycle, task, arm, template, candidate, record):
    """Write one accept. The harness calls this after the dev gate accepted the candidate; record is its accept
    record (public pre-check, build and test results, with dev_gate "accept"). Returns the entry."""
    seq, prev, arm0, cyc0 = last_link(path)
    if arm0 is not None and arm != arm0:
        raise Broken("this log is %s's; one log holds one arm (point 8)" % arm0)
    if cycle < cyc0:
        raise Broken("cycle %d is before the log's last cycle %d" % (cycle, cyc0))
    e = {"schema": SCHEMA, "seq": seq, "prev": prev, "cycle": cycle, "task": task, "arm": arm, "template": template,
         "candidate": candidate, "candidate_sha256": sha(candidate.encode()), "record": record, "dev_verified": True}
    e["mac"] = ""
    check_entry(e)
    e["mac"] = mac_of(key, e)
    with open(path, "ab") as f:
        f.write(canon(e).encode() + b"\n")
    return e


def verify(path, key):
    """Every entry of the log, in order, if the whole chain holds under the key; Broken at the first bad line."""
    if key is None:
        raise Broken("the harness verifies under the key; the keyless check is k_builder.verify")
    return KB.verify(path, key)


def self_test():
    d = tempfile.mkdtemp()
    try:
        key = os.urandom(32)
        log = os.path.join(d, "accept.log")
        rec = {"dev_gate": "accept", "precheck": "ok", "build": "ok", "tests": {"passed": 12, "failed": 0}}
        append(log, key, 1, "t01", "SELF", "s3.set-hi", "k3.r1.a0 set-hi v-next 1", rec)
        append(log, key, 1, "t02", "SELF", "s1.add-literal", "k1.r0.a1 add-literal v-common 0", rec)
        append(log, key, 2, "t05", "SELF", "s3.set-hi", "k3.r2.a0 set-hi v-next 1", rec)
        es = verify(log, key)
        assert [e["seq"] for e in es] == [0, 1, 2] and es[0]["prev"] == GENESIS, es

        def broken(mutate, why):
            p = os.path.join(d, "m.log")
            with open(log, "rb") as f:
                lines = f.read().split(b"\n")[:-1]
            with open(p, "wb") as f:
                f.write(b"\n".join(mutate(lines)) + b"\n")
            try:
                verify(p, key)
            except Broken as ex:
                assert why in str(ex), (why, str(ex))
                return
            raise AssertionError("not detected: " + why)
        flip = lambda ls: [ls[0], ls[1].replace(b"v-common", b"v-mode0"), ls[2]]  # noqa: E731
        broken(flip, "candidate_sha256")
        def remac(ls):
            e = json.loads(ls[1])
            e["candidate"] = "k1.r0.a1 add-literal v-mode 0"
            e["candidate_sha256"] = sha(e["candidate"].encode())
            e["mac"] = mac_of(os.urandom(32), e)  # an edit re-signed without the harness key
            return [ls[0], canon(e).encode(), ls[2]]
        broken(remac, "HMAC")
        broken(lambda ls: [ls[0], ls[2]], "chain")          # a dropped entry
        broken(lambda ls: [ls[1], ls[0], ls[2]], "chain")   # reordered entries
        broken(lambda ls: [ls[0], ls[1] + b" ", ls[2]], "canonical")
        try:
            verify(log, os.urandom(32))
            raise AssertionError("a wrong key verified")
        except Broken as ex:
            assert "HMAC" in str(ex)
        with open(os.path.join(d, "t.log"), "wb") as f:
            with open(log, "rb") as g:
                f.write(g.read()[:-5])
        try:
            verify(os.path.join(d, "t.log"), key)
            raise AssertionError("a truncated log verified")
        except Broken as ex:
            assert "truncated" in str(ex)
        for bad, why in ((dict(rec, dev_gate="reject"), "MF2"), ({"precheck": "ok"}, "MF2"),
                         (dict(rec, gate_word="PASS"), "gate word"), (dict(rec, tests={"hidden": 1}), "gate word")):
            try:
                append(log, key, 3, "t09", "SELF", "s3.set-hi", "x", bad)
                raise AssertionError("refused record written: " + why)
            except Broken as ex:
                assert why in str(ex), (why, str(ex))
        assert len(verify(log, key)) == 3  # a refused write leaves the log unchanged
        for args, why in (((3, "t10", "FRESH"), "one log holds one arm"), ((1, "t11", "SELF"), "before the log")):
            try:
                append(log, key, args[0], args[1], args[2], "s3.set-hi", "k3.r1.a0 set-hi v-next 1", rec)
                raise AssertionError("written: " + why)
            except Broken as ex:
                assert why in str(ex), (why, str(ex))
        print("accept_log self-test: ok")
    finally:
        shutil.rmtree(d)


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        print(__doc__)
