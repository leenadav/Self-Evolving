"""E-CUM K-builder (PREREG_E_CUM §3 and §4, MF3): a store is a pure function of one arm's accept log.

  python3 -I -B k_builder.py --log LOG --out STORE           (the audit's argv: the log copy alone, no key)
  python3 -B k_builder.py --log LOG --key KEY --out STORE     (the harness: the HMAC is checked as well)
  python3 -B k_builder.py --log LOG --before-cycle J --out PREFIX   (export the log prefix of cycles < J)
  python3 -B k_builder.py --shuffle-seed SEED --in STORE --out SHUFFLED   (the SHUFFLED placebo)
  python3 -B k_builder.py --schema | --claims | --self-test     (--claims: what SHUFFLED preserves and permutes)
  python3 -I -B k_builder.py --marginals --in STORE --out JSON   (that store's claimed marginals and joints)

This file is self-contained (standard library only, no sibling import). The contract falsifier's audit
(ecum_audit_cf.py, point 3) copies it alone into an empty directory and runs it under `env -i` and `python3 -I`.

The log is one arm's log for one chain, written by accept_log.append (the harness). The store for cycle j is built
from the prefix of that log holding cycles < j (--before-cycle). Without a key, the builder checks everything except
the macs:
- canonical lines;
- the hash chain (seq and prev);
- the schema;
- MF2 (dev-verified only) and E3a (no gate word);
- one arm per log, with cycles non-decreasing.
With --key it checks the macs too. The audit runs it keyless on a log copy the key holder has already verified under
the key.

Store, representation "kentries/1" (representation 1 of 3; the pilot picks one and freezes it by hash):
- One entry per accept, in seq order. Applicability features (shape key, edit kind) and content features (value rule,
  offset) are parsed from the T-space template id "s<key>.<kind>" and the candidate "<site> <kind> <vrule> <off>". The
  site is task-specific and is not stored.
- It also holds the factorised counts P(template) · P(vrule | shape) · P(off).
- It is capped at S_MAX bytes by the frozen eviction rule: the lowest seq is dropped first, until the store fits.
- The store reads no clock and no environment, so a rebuild is byte-identical (MF3).

SHUFFLED permutes the shape key across entries with a committed seed. The marginals of kind, vrule and offset are
unchanged, so it tests the store's joint structure, not whether any counts help."""
import argparse
import hashlib
import hmac
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

LOG_SCHEMA = "ecum-accept/1"
GENESIS = "0" * 64
FIELDS = ("seq", "prev", "cycle", "task", "arm", "template", "candidate", "candidate_sha256", "record", "dev_verified",
          "schema", "mac")
FORBIDDEN = ("word", "gate_word", "hidden", "hidden_result", "hidden_gate", "verdict_word")
ARMS = ("FRESH", "SELF", "SHUFFLED", "IRRELEVANT", "ORACLE", "A0", "PILOT")
S_MAX = 256 * 1024
SCHEMA = {"schema": "ecum-kstore/2", "representation": "kentries/1", "alpha": 1.0, "s_max_bytes": S_MAX,
          "eviction": "drop the lowest seq first until the canonical bytes fit", "input": "one arm's log prefix",
          "entry_fields": ["seq", "cycle", "key", "kind", "vrule", "off"],
          "factorisation": "P(template) * P(vrule | shape) * P(off)", "log_schema": LOG_SCHEMA}


class Broken(Exception):
    pass


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def schema_sha256():
    return sha(canon(SCHEMA).encode())


def _forbidden(obj, path="entry"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in FORBIDDEN:
                raise Broken("%s.%s: the log never holds a gate word or a hidden result (E3a, MF2)" % (path, k))
            _forbidden(v, "%s.%s" % (path, k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _forbidden(v, "%s[%d]" % (path, i))


def check_entry(e):
    if not isinstance(e, dict) or set(e) != set(FIELDS):
        raise Broken("entry fields are not exactly %s" % (FIELDS,))
    if e["schema"] != LOG_SCHEMA:
        raise Broken("schema is not %s" % LOG_SCHEMA)
    if not (isinstance(e["seq"], int) and e["seq"] >= 0 and isinstance(e["cycle"], int) and e["cycle"] >= 1):
        raise Broken("seq or cycle malformed")
    if e["arm"] not in ARMS:
        raise Broken("unknown arm %r" % e["arm"])
    if not (isinstance(e["candidate"], str) and isinstance(e["template"], str) and isinstance(e["task"], str)):
        raise Broken("task, template or candidate is not a string")
    if e["candidate_sha256"] != sha(e["candidate"].encode()):
        raise Broken("candidate_sha256 does not match the candidate")
    if e["dev_verified"] is not True or not isinstance(e["record"], dict) or e["record"].get("dev_gate") != "accept":
        raise Broken("not a development-verified accept (MF2)")
    _forbidden(e)


def mac_of(key, entry):
    body = {k: v for k, v in entry.items() if k != "mac"}
    return hmac.new(key, canon(body).encode(), hashlib.sha256).hexdigest()


def lines_of(path):
    with open(path, "rb") as f:
        data = f.read()
    if data and not data.endswith(b"\n"):
        raise Broken("the log does not end with a newline (a truncated write)")
    return data.split(b"\n")[:-1] if data else []


def verify(path, key=None):
    """The log's entries if it is one arm's well-formed chain (and, with key, every mac checks)."""
    out, prev, arm, cyc = [], GENESIS, None, 0
    for i, line in enumerate(lines_of(path)):
        try:
            e = json.loads(line)
        except ValueError:
            raise Broken("line %d is not JSON" % i)
        if line != canon(e).encode():
            raise Broken("line %d is not in canonical form" % i)
        check_entry(e)
        if e["seq"] != i or e["prev"] != prev:
            raise Broken("line %d breaks the chain" % i)
        if key is not None and not hmac.compare_digest(e["mac"], mac_of(key, e)):
            raise Broken("line %d fails its HMAC" % i)
        if arm is not None and e["arm"] != arm:
            raise Broken("line %d is another arm's entry; a log holds one arm" % i)
        if e["cycle"] < cyc:
            raise Broken("line %d goes back a cycle" % i)
        arm, cyc, prev = e["arm"], e["cycle"], sha(line)
        out.append(e)
    return out


def parse(entry):
    tid = entry["template"]
    if not tid.startswith("s") or "." not in tid:
        raise Broken("template id %r is not s<key>.<kind>" % tid)
    key, kind = tid[1:].split(".", 1)
    parts = entry["candidate"].split()
    if len(parts) != 4 or parts[1] != kind:
        raise Broken("candidate %r does not match its template %r" % (entry["candidate"], tid))
    return {"seq": entry["seq"], "cycle": entry["cycle"], "key": key, "kind": kind, "vrule": parts[2], "off": parts[3]}


def counts(entries):
    c = {"template": {}, "vrule_given_shape": {}, "off": {}}
    for e in entries:
        t = "s%s.%s" % (e["key"], e["kind"])
        c["template"][t] = c["template"].get(t, 0) + 1
        v = c["vrule_given_shape"].setdefault(e["key"], {})
        v[e["vrule"]] = v.get(e["vrule"], 0) + 1
        c["off"][e["off"]] = c["off"].get(e["off"], 0) + 1
    return c


def encode(entries, meta):
    store = dict(meta, schema_sha256=schema_sha256(), entries=entries, counts=counts(entries), n_entries=len(entries))
    return canon(store).encode()


def reduce_entries(entries, meta):
    entries = sorted(entries, key=lambda e: e["seq"])
    evicted = 0
    while True:
        b = encode(entries, dict(meta, evicted=evicted))
        if len(b) <= S_MAX or not entries:
            return b
        entries = entries[1:]
        evicted += 1


def build(log_path, key=None):
    """The store bytes from the whole log (a prefix of one arm's log)."""
    es = verify(log_path, key)
    lines = lines_of(log_path)
    meta = {"arm": es[0]["arm"] if es else None, "log_entries": len(es),
            "log_head_sha256": sha(lines[-1]) if lines else GENESIS}
    return reduce_entries([parse(e) for e in es], meta)


def prefix(log_path, before_cycle):
    """The bytes of the log's prefix holding cycles < before_cycle (the log copy a cycle's store is built from)."""
    verify(log_path)
    keep = []
    for line in lines_of(log_path):
        if json.loads(line)["cycle"] >= before_cycle:
            break
        keep.append(line + b"\n")
    return b"".join(keep)


def shuffle(store_bytes, seed):
    s = json.loads(store_bytes)
    keys = [e["key"] for e in s["entries"]]
    random.Random("ecum-shuffle:%s" % seed).shuffle(keys)
    entries = [dict(e, key=k) for e, k in zip(s["entries"], keys)]
    meta = {k: v for k, v in s.items() if k not in ("entries", "counts", "n_entries", "schema_sha256")}
    meta["shuffled_with_seed_sha256"] = sha(str(seed).encode())
    return encode(entries, meta)


CLAIMS = {"representation": "kentries/1", "shuffle": "permute the shape key across entries with a committed seed",
          "preserved": ["multiset of kind", "multiset of vrule", "multiset of off", "multiset of key", "n_entries"],
          "permuted": ["multiset of (key, kind) = template", "multiset of (key, vrule)"]}


def claims_sha256():
    return sha(canon(CLAIMS).encode())


def marginals(store_bytes):
    """CLAIMS["preserved"]: the kind, vrule, offset and key multisets and the entry count."""
    es = json.loads(store_bytes)["entries"]
    m = {f: sorted(str(e[f]) for e in es) for f in ("kind", "vrule", "off", "key")}
    m["n_entries"] = len(es)
    return m


def joints(store_bytes):
    """The joints SHUFFLED breaks (CLAIMS["permuted"])."""
    es = json.loads(store_bytes)["entries"]
    return {"template": sorted("s%s.%s" % (e["key"], e["kind"]) for e in es),
            "key_vrule": sorted("%s|%s" % (e["key"], e["vrule"]) for e in es)}


def moved_fraction(orig_bytes, shuffled_bytes):
    """The fraction of entries (matched by seq) whose shape key SHUFFLED changed."""
    a = {e["seq"]: e["key"] for e in json.loads(orig_bytes)["entries"]}
    b = {e["seq"]: e["key"] for e in json.loads(shuffled_bytes)["entries"]}
    return (sum(a[q] != b[q] for q in a) / len(a)) if a else 0.0


def _write_log(path, key, rows):
    """A test log written the way accept_log.append writes one (kept here so the self-test needs no sibling)."""
    prev, seq, out = GENESIS, 0, b""
    rec = {"dev_gate": "accept", "precheck": "ok", "build": "ok", "tests": {"passed": 3, "failed": 0}}
    for cy, arm, tid, cand in rows:
        e = {"schema": LOG_SCHEMA, "seq": seq, "prev": prev, "cycle": cy, "task": "t%02d" % seq, "arm": arm,
             "template": tid, "candidate": cand, "candidate_sha256": sha(cand.encode()), "record": rec,
             "dev_verified": True, "mac": ""}
        e["mac"] = mac_of(key, e)
        line = canon(e).encode()
        out += line + b"\n"
        prev, seq = sha(line), seq + 1
    with open(path, "wb") as f:
        f.write(out)


def _expect_broken(fn, why):
    try:
        fn()
    except Broken as ex:
        assert why in str(ex), (why, str(ex))
        return
    raise AssertionError("not detected: " + why)


def self_test():
    d = tempfile.mkdtemp()
    try:
        key = os.urandom(32)
        log = os.path.join(d, "self.log")
        rows = [(1, "SELF", "s3.set-hi", "k3.r1.a0 set-hi v-next 1"),
                (1, "SELF", "s1.add-literal", "k1.r0.a1 add-literal v-common 0"),
                (2, "SELF", "s3.set-hi", "k3.r2.a0 set-hi v-sibling 1"),
                (3, "SELF", "s5.mask-both", "k5.r1.a2 mask-both v-mode 0")]
        _write_log(log, key, rows)
        # the store for cycle 3 is built from the prefix of cycles < 3
        p3 = os.path.join(d, "p3.log")
        with open(p3, "wb") as f:
            f.write(prefix(log, 3))
        s3b = build(p3)
        s3 = json.loads(s3b)
        assert s3["n_entries"] == 3 and s3["arm"] == "SELF", s3
        assert s3["counts"]["vrule_given_shape"]["3"] == {"v-next": 1, "v-sibling": 1}, s3["counts"]
        assert build(p3, key) == s3b  # the keyed and the keyless build agree on a genuine log
        p1 = os.path.join(d, "p1.log")
        with open(p1, "wb") as f:
            f.write(prefix(log, 1))
        assert json.loads(build(p1))["n_entries"] == 0  # cycle 1 starts from an empty store
        # the audit's way (ecum_audit_cf.run_builder): this file copied alone, env -i, python3 -I, argv --log --out
        j = tempfile.mkdtemp()
        try:
            b = os.path.join(j, "builder")
            shutil.copyfile(os.path.abspath(__file__), b)
            shutil.copyfile(p3, os.path.join(j, "log.jsonl"))
            r = subprocess.run(["env", "-i", "PATH=/usr/bin:/bin", "python3", "-I", "-B", b, "--log",
                                os.path.join(j, "log.jsonl"), "--out", os.path.join(j, "out.bin")], cwd=j,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120, check=False)
            assert r.returncode == 0, r.stderr
            with open(os.path.join(j, "out.bin"), "rb") as f:
                assert f.read() == s3b  # MF3: byte-identical in a clean jail
        finally:
            shutil.rmtree(j)

        def mutated(mut, keyed=False):
            p = os.path.join(d, "bad.log")
            with open(p, "wb") as f:
                f.write(b"".join(x + b"\n" for x in mut(lines_of(log))))
            return lambda: build(p, key if keyed else None)
        _expect_broken(mutated(lambda ls: [ls[0], ls[1].replace(b"v-common", b"v-mode00")] + ls[2:]),
                       "candidate_sha256")
        _expect_broken(mutated(lambda ls: [ls[0]] + ls[2:]), "chain")
        _expect_broken(mutated(lambda ls: [ls[1], ls[0]] + ls[2:]), "chain")
        _expect_broken(mutated(lambda ls: [ls[0], ls[1] + b" "] + ls[2:]), "canonical")

        def resign(ls):
            e = json.loads(ls[1])
            e["candidate"] = "k1.r0.a1 add-literal v-mode 0"
            e["candidate_sha256"] = sha(e["candidate"].encode())
            e["mac"] = mac_of(os.urandom(32), e)
            return [ls[0], canon(e).encode()]  # the edited line ends the copy, so the chain still holds
        _expect_broken(mutated(resign, keyed=True), "HMAC")
        mixed = os.path.join(d, "mixed.log")
        _write_log(mixed, key, rows[:2] + [(2, "FRESH", "s2.set-lo", "k2.r0.a0 set-lo v-next 0")])
        _expect_broken(lambda: build(mixed), "one arm")
        back = os.path.join(d, "back.log")
        _write_log(back, key, [(2, "SELF", "s3.set-hi", "k3.r1.a0 set-hi v-next 1"),
                               (1, "SELF", "s3.set-hi", "k3.r1.a1 set-hi v-next 1")])
        _expect_broken(lambda: build(back), "back a cycle")
        word = os.path.join(d, "word.log")
        _write_log(word, key, rows[:1])
        e = json.loads(lines_of(word)[0])
        e["record"]["gate_word"] = "PASS"
        e["mac"] = mac_of(key, e)
        with open(word, "wb") as f:
            f.write(canon(e).encode() + b"\n")
        _expect_broken(lambda: build(word), "gate word")
        # S_MAX eviction: oldest first, deterministic
        many = [{"seq": i, "cycle": 1, "key": str(i % 7), "kind": "set-hi", "vrule": "v-next", "off": "1"}
                for i in range(4000)]
        big = reduce_entries(many, {"arm": "SELF"})
        sb = json.loads(big)
        assert len(big) <= S_MAX and sb["evicted"] > 0 and sb["entries"][0]["seq"] == sb["evicted"]
        assert reduce_entries(many, {"arm": "SELF"}) == big
        # SHUFFLED keeps the marginals and permutes the key
        many2 = [{"seq": i, "cycle": 1, "key": str(i % 5), "kind": "set-hi" if i % 2 else "add-literal",
                  "vrule": "v-next" if i % 3 else "v-common", "off": str(i % 2)} for i in range(40)]
        st = reduce_entries(many2, {"arm": "SELF"})
        sh, orig = json.loads(shuffle(st, 20261130)), json.loads(st)
        for f in ("kind", "vrule", "off", "key"):
            assert sorted(e[f] for e in sh["entries"]) == sorted(e[f] for e in orig["entries"]), f
        assert sh["counts"]["template"] != orig["counts"]["template"]
        assert shuffle(st, 20261130) == shuffle(st, 20261130) and shuffle(st, 1) != shuffle(st, 2)
        # the harness's writer and this reader agree, when the writer sits next to this file
        here = os.path.dirname(os.path.abspath(__file__))
        if os.path.exists(os.path.join(here, "accept_log.py")):
            sys.path.insert(0, here)
            import accept_log as AL
            w = os.path.join(d, "w.log")
            for cy, arm, tid, cand in rows:
                AL.append(w, key, cy, "t", arm, tid, cand, {"dev_gate": "accept", "tests": {"passed": 1}})
            assert len(verify(w, key)) == 4 and len(AL.verify(w, key)) == 4
        print("k_builder self-test: ok (schema %s)" % schema_sha256()[:16])
    finally:
        shutil.rmtree(d)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--log")
    ap.add_argument("--key")
    ap.add_argument("--before-cycle", type=int)
    ap.add_argument("--in", dest="inp")
    ap.add_argument("--shuffle-seed")
    ap.add_argument("--out")
    ap.add_argument("--schema", action="store_true")
    ap.add_argument("--claims", action="store_true")
    ap.add_argument("--marginals", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if a.claims:
        print(canon(CLAIMS))
        print(claims_sha256())
        return 0
    if a.marginals:  # the audit's point 3 on production stores: claimed marginals and joints of one store
        with open(a.inp, "rb") as f:
            sb = f.read()
        with open(a.out, "wb") as f:
            f.write(canon({"marginals": marginals(sb), "joints": joints(sb)}).encode())
        return 0
    if a.schema:
        print(canon(SCHEMA))
        print(schema_sha256())
        return 0
    if a.shuffle_seed is not None:
        with open(a.inp, "rb") as f:
            b = shuffle(f.read(), a.shuffle_seed)
    elif a.before_cycle is not None:
        b = prefix(a.log, a.before_cycle)
    else:
        key = None
        if a.key:
            with open(a.key, "rb") as f:
                key = f.read()
        b = build(a.log, key)
    with open(a.out, "wb") as f:
        f.write(b)
    return 0


if __name__ == "__main__":
    sys.exit(main())
