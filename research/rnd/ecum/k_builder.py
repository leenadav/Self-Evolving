"""E-CUM K-builder (PREREG_E_CUM §3 and §4, MF3): the store at the start of cycle j is a pure function of the verified
accept log.

  python3 -B k_builder.py --log accept.log --key KEY --cycle J --arm SELF --out store.json
  python3 -B k_builder.py --shuffle-seed SEED --in store.json --out shuffled.json     (the SHUFFLED placebo)
  python3 -B k_builder.py --self-test

build():
- verifies the whole chain (accept_log.verify) and refuses a broken one;
- keeps the entries with cycle < j written for the given arm. They are dev-verified by construction (MF2);
- reduces them with the frozen representation of SCHEMA (below) into canonical JSON bytes. It reads no clock, no
  environment and no file but the log and the key, so a rebuild in a clean jail is byte-identical. One differing byte
  invalidates the chain (MF3);
- caps the store at S_MAX bytes by the frozen eviction rule: drop the oldest entries (lowest seq) first, until it fits.

Representation "kentries/1" (representation 1 of 3; the pilot picks one and freezes it by hash). The store is a list
of entries, one per accepted candidate, in seq order. Each entry has its applicability features (shape key, edit kind)
and its content features (value rule, offset), parsed from the T-space template id "s<key>.<kind>" and the candidate
text "<site> <kind> <vrule> <off>". The site is task-specific and is not stored. It also holds the derived factorised
counts that the solver's prior reads: P(template) · P(vrule | shape) · P(off), with alpha = 1.

shuffle(): SHUFFLED permutes the applicability features (the shape key) across entries, with a seed committed by hash.
The marginal counts of kind, vrule and off are unchanged, so it tests whether the store's joint structure matters, not
whether any counts help."""
import argparse
import hashlib
import json
import os
import random
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import accept_log as AL  # noqa: E402

S_MAX = 256 * 1024
SCHEMA = {"schema": "ecum-kstore/1", "representation": "kentries/1", "alpha": 1.0, "s_max_bytes": S_MAX,
          "eviction": "drop the lowest seq first until the canonical bytes fit",
          "entry_fields": ["seq", "cycle", "key", "kind", "vrule", "off"],
          "factorisation": "P(template) * P(vrule | shape) * P(off)", "log_schema": AL.SCHEMA}


def schema_sha256():
    return hashlib.sha256(AL.canon(SCHEMA).encode()).hexdigest()


def parse(entry):
    """Applicability and content features of one accept: from the template id and the candidate text."""
    tid = entry["template"]
    if not tid.startswith("s") or "." not in tid:
        raise AL.Broken("template id %r is not s<key>.<kind>" % tid)
    key, kind = tid[1:].split(".", 1)
    parts = entry["candidate"].split()
    if len(parts) != 4 or parts[1] != kind:
        raise AL.Broken("candidate %r does not match its template %r" % (entry["candidate"], tid))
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
    return AL.canon(store).encode()


def reduce_entries(entries, meta):
    """Canonical store bytes, with the frozen eviction rule applied."""
    entries = sorted(entries, key=lambda e: e["seq"])
    evicted = 0
    while True:
        b = encode(entries, dict(meta, evicted=evicted))
        if len(b) <= S_MAX or not entries:
            return b
        entries = entries[1:]
        evicted += 1


def build(log_path, key_path, cycle, arm):
    """The store bytes for arm at the start of cycle (entries of cycles < cycle only)."""
    es = AL.verify(log_path, AL.read_key(key_path))
    kept = [parse(e) for e in es if e["cycle"] < cycle and e["arm"] == arm]
    head = AL.sha(open(log_path, "rb").read().split(b"\n")[len(es) - 1]) if es else AL.GENESIS
    meta = {"arm": arm, "for_cycle": cycle, "log_entries": len(es), "log_head_sha256": head}
    return reduce_entries(kept, meta)


def shuffle(store_bytes, seed):
    """SHUFFLED: the applicability feature (key) permuted across entries; marginals of kind, vrule and off kept."""
    s = json.loads(store_bytes)
    keys = [e["key"] for e in s["entries"]]
    random.Random("ecum-shuffle:%s" % seed).shuffle(keys)
    entries = [dict(e, key=k) for e, k in zip(s["entries"], keys)]
    meta = {k: v for k, v in s.items() if k not in ("entries", "counts", "n_entries", "schema_sha256")}
    meta["shuffled_with_seed_sha256"] = hashlib.sha256(str(seed).encode()).hexdigest()
    return encode(entries, meta)


def self_test():
    d = tempfile.mkdtemp()
    try:
        kp = os.path.join(d, "key")
        with open(kp, "wb") as f:
            f.write(os.urandom(32))
        key = AL.read_key(kp)
        log = os.path.join(d, "accept.log")
        rec = {"dev_gate": "accept", "precheck": "ok", "build": "ok", "tests": {"passed": 3, "failed": 0}}
        rows = [(1, "SELF", "s3.set-hi", "k3.r1.a0 set-hi v-next 1"), (1, "SELF", "s1.add-literal", "k1.r0.a1 add-literal v-common 0"),
                (1, "FRESH", "s2.set-lo", "k2.r0.a0 set-lo v-next 0"), (2, "SELF", "s3.set-hi", "k3.r2.a0 set-hi v-sibling 1"),
                (3, "SELF", "s5.mask-both", "k5.r1.a2 mask-both v-mode 0")]
        for i, (cy, arm, tid, cand) in enumerate(rows):
            AL.append(log, key, cy, "t%02d" % i, arm, tid, cand, rec)
        b2, b3 = build(log, kp, 2, "SELF"), build(log, kp, 3, "SELF")
        s2, s3 = json.loads(b2), json.loads(b3)
        assert s2["n_entries"] == 2 and s3["n_entries"] == 3, (s2["n_entries"], s3["n_entries"])
        assert s3["counts"]["vrule_given_shape"]["3"] == {"v-next": 1, "v-sibling": 1}, s3["counts"]
        assert all(e["cycle"] < 3 for e in s3["entries"]) and "s2.set-lo" not in s3["counts"]["template"]  # FRESH's accept is not SELF's
        assert json.loads(build(log, kp, 1, "SELF"))["n_entries"] == 0  # cycle 1 starts from an empty store
        # MF3: a rebuild from a copy of the log in a fresh directory is byte-identical
        d2 = tempfile.mkdtemp()
        try:
            shutil.copy(log, os.path.join(d2, "accept.log"))
            shutil.copy(kp, os.path.join(d2, "key"))
            assert build(os.path.join(d2, "accept.log"), os.path.join(d2, "key"), 3, "SELF") == b3
        finally:
            shutil.rmtree(d2)
        # a tampered log builds nothing
        with open(log, "rb") as f:
            data = f.read()
        bad = os.path.join(d, "bad.log")
        with open(bad, "wb") as f:
            f.write(data.replace(b"v-sibling", b"v-mode00"))
        try:
            build(bad, kp, 3, "SELF")
            raise AssertionError("a tampered log built a store")
        except AL.Broken:
            pass
        # a later entry changes the head hash, so a store names exactly the log it came from
        assert s3["log_head_sha256"] != AL.GENESIS and s3["log_entries"] == 5
        # the S_MAX eviction drops the oldest entries first and is deterministic
        many = [{"seq": i, "cycle": 1, "key": str(i % 7), "kind": "set-hi", "vrule": "v-next", "off": "1"} for i in range(4000)]
        big = reduce_entries(many, {"arm": "SELF", "for_cycle": 2})
        sb = json.loads(big)
        assert len(big) <= S_MAX and sb["evicted"] > 0 and sb["entries"][0]["seq"] == sb["evicted"], (len(big), sb["evicted"])
        assert reduce_entries(many, {"arm": "SELF", "for_cycle": 2}) == big
        # SHUFFLED keeps the marginals of kind, vrule and off and permutes the key across entries
        many2 = [{"seq": i, "cycle": 1, "key": str(i % 5), "kind": "set-hi" if i % 2 else "add-literal",
                  "vrule": "v-next" if i % 3 else "v-common", "off": str(i % 2)} for i in range(40)]
        st = reduce_entries(many2, {"arm": "SELF", "for_cycle": 2})
        sh = json.loads(shuffle(st, 20261130))
        orig = json.loads(st)
        for f in ("kind", "vrule", "off"):
            assert sorted(e[f] for e in sh["entries"]) == sorted(e[f] for e in orig["entries"]), f
        assert sorted(e["key"] for e in sh["entries"]) == sorted(e["key"] for e in orig["entries"])
        assert sh["counts"]["template"] != orig["counts"]["template"]  # the joint (key, kind) changes
        assert shuffle(st, 20261130) == shuffle(st, 20261130) and shuffle(st, 1) != shuffle(st, 2)
        assert len(schema_sha256()) == 64
        print("k_builder self-test: ok (schema %s)" % schema_sha256()[:16])
    finally:
        shutil.rmtree(d)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--log")
    ap.add_argument("--key")
    ap.add_argument("--cycle", type=int)
    ap.add_argument("--arm", default="SELF")
    ap.add_argument("--in", dest="inp")
    ap.add_argument("--shuffle-seed")
    ap.add_argument("--out")
    ap.add_argument("--schema", action="store_true", help="print the schema and its sha256")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if a.schema:
        print(AL.canon(SCHEMA))
        print(schema_sha256())
        return 0
    if a.shuffle_seed is not None:
        with open(a.inp, "rb") as f:
            b = shuffle(f.read(), a.shuffle_seed)
    else:
        b = build(a.log, a.key, a.cycle, a.arm)
    with open(a.out, "wb") as f:
        f.write(b)
    print(hashlib.sha256(b).hexdigest(), len(b))
    return 0


if __name__ == "__main__":
    sys.exit(main())
