"""E-CUM K-builder for representation 2, "kjoint/1" (PREREG_E_CUM §3, §7 and §10): a K-typed joint-table store with an
explicit applicability model. Like kentries/1, the store is a pure function of one arm's accept log (MF3).

  python3 -I -B kjoint_builder.py --log LOG --out STORE           (the audit's argv: the log copy alone, no key)
  python3 -B kjoint_builder.py --log LOG --key KEY --out STORE     (the harness: the HMAC is checked as well)
  python3 -B kjoint_builder.py --shuffle-seed SEED --in STORE --out SHUFFLED   (the SHUFFLED placebo)
  python3 -B kjoint_builder.py --schema | --claims | --self-test     (--claims: what SHUFFLED preserves and permutes)
  python3 -I -B kjoint_builder.py --marginals --in STORE --out JSON   (that store's claimed marginals and joints)

This file is self-contained (standard library only, no sibling import), so the audit can copy it alone into an empty
directory and run it under `env -i` and `python3 -I`. The log checks (canonical lines, hash chain, schema, MF2, E3a,
one arm, cycles non-decreasing, and the macs with a key) are k_builder.py's, copied verbatim; the self-test fails if
the two copies drift apart.

**Why this representation.** The #248 result (research/rnd/knowledge_store/joint_vs_factorised, SUPPORTED): with the
same 800 fixes, a joint recipe table P(kind, vrule | key) gains 0.45 bits more than the factorised store when the
recipe tables are unchanged (E1), and loses 0.88 bits against it, ending below COLD, when they are fresh (E3). So a
joint store is only safe with a test of whether its table applies to the task in hand. kjoint/1 makes that test
explicit and part of the representation.

**Store.** One entry per accept, in seq order, split into two parts:
- app, the applicability condition: {"key": shape key}. It says where the entry applies.
- rec, the recommendation: {"kind", "vrule", "off"}. It says what the entry recommends there.
The derived table holds, per key, the joint recipe counts n(kind, vrule | key) and the factorised counts n(kind | key)
and n(vrule | key), plus n(key) and n(off). The store is capped at S_MAX bytes by the same eviction rule as kentries/1
(the lowest seq first). It reads no clock and no environment.

**Applicability model (frozen: THETA = 1/2, M_MIN = 2, alpha = 1).** For a task, let R_k be the set of (kind, vrule)
pairs among the task's candidates of key k. The store's entries with app key k number n_k, and their coverage is the
fraction of them whose (kind, vrule) is in R_k. The joint table of key k applies to this task when n_k >= M_MIN and
coverage >= THETA. Then a candidate of key k scores P(key) * P(kind, vrule | key) * P(off). Otherwise the store backs
off to the factorised form, P(key) * P(kind | key) * P(vrule | key) * P(off), which #248 found robust to a table shift.
Each P is add-alpha over the task's own vocabulary for that factor. An empty store scores every candidate the same, so
the order is COLD exactly (the null store).

**SHUFFLED** permutes app across entries with a committed seed and leaves every rec where it is. The multiset of app
values (so n(key)) and the multiset of rec tuples (so n(kind, vrule, off)) are unchanged. What it breaks is the link
between where an entry applies and what it recommends, which is the store's joint structure."""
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
ALPHA = 1.0
THETA = 0.5  # frozen: the joint table of a key applies when at least half its entries' recipes exist in the task
M_MIN = 2  # frozen: and the key has at least two entries
SCHEMA = {"schema": "ecum-kstore-joint/1", "representation": "kjoint/1", "alpha": ALPHA, "s_max_bytes": S_MAX,
          "eviction": "drop the lowest seq first until the canonical bytes fit", "input": "one arm's log prefix",
          "entry_fields": {"seq": "int", "cycle": "int", "app": ["key"], "rec": ["kind", "vrule", "off"]},
          "applicability": "joint P(kind, vrule | key) for key k iff n_k >= M_MIN and the fraction of key k's entries "
                           "whose (kind, vrule) is among the task's candidates of key k is >= THETA; else "
                           "P(kind | key) * P(vrule | key)",
          "theta": THETA, "m_min": M_MIN, "score": "P(key) * recipe term * P(off), add-alpha on task vocabularies",
          "shuffle": "permute app across entries with a committed seed; rec stays",
          "marginals": ["multiset of app.key", "multiset of (rec.kind, rec.vrule, rec.off)", "n_entries"],
          "log_schema": LOG_SCHEMA}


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



def entry_of(p):
    """A kjoint/1 entry from a parsed log entry (k_builder's parse)."""
    return {"seq": p["seq"], "cycle": p["cycle"], "app": {"key": p["key"]},
            "rec": {"kind": p["kind"], "vrule": p["vrule"], "off": p["off"]}}


def _inc(d, k):
    d[k] = d.get(k, 0) + 1


def table(entries):
    t = {"key": {}, "recipe": {}, "kind": {}, "vrule": {}, "off": {}}
    for e in entries:
        k, r = e["app"]["key"], e["rec"]
        _inc(t["key"], k)
        _inc(t["recipe"].setdefault(k, {}), r["kind"] + "|" + r["vrule"])
        _inc(t["kind"].setdefault(k, {}), r["kind"])
        _inc(t["vrule"].setdefault(k, {}), r["vrule"])
        _inc(t["off"], r["off"])
    return t


def encode(entries, meta):
    store = dict(meta, schema_sha256=schema_sha256(), entries=entries, table=table(entries), n_entries=len(entries))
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
    meta = {"representation": "kjoint/1", "arm": es[0]["arm"] if es else None, "log_entries": len(es),
            "log_head_sha256": sha(lines[-1]) if lines else GENESIS}
    return reduce_entries([entry_of(parse(e)) for e in es], meta)


def shuffle(store_bytes, seed):
    s = json.loads(store_bytes)
    apps = [e["app"] for e in s["entries"]]
    random.Random("ecum-kjoint-shuffle:%s" % seed).shuffle(apps)
    entries = [dict(e, app=a) for e, a in zip(s["entries"], apps)]
    meta = {k: v for k, v in s.items() if k not in ("entries", "table", "n_entries", "schema_sha256")}
    meta["shuffled_with_seed_sha256"] = sha(str(seed).encode())
    return encode(entries, meta)


def marginals(store_bytes):
    """What SHUFFLED keeps: the app multiset, the rec multiset and the entry count."""
    es = json.loads(store_bytes)["entries"]
    return {"app": sorted(e["app"]["key"] for e in es),
            "rec": sorted("%s|%s|%s" % (e["rec"]["kind"], e["rec"]["vrule"], e["rec"]["off"]) for e in es),
            "n_entries": len(es)}


CLAIMS = {"representation": "kjoint/1", "shuffle": "permute app across entries with a committed seed; rec stays",
          "preserved": ["multiset of app.key", "multiset of (rec.kind, rec.vrule, rec.off)", "n_entries"],
          "permuted": ["multiset of (app.key, rec.kind, rec.vrule) = the joint recipe table"]}


def claims_sha256():
    return sha(canon(CLAIMS).encode())


def joints(store_bytes):
    """The joint SHUFFLED breaks (CLAIMS["permuted"])."""
    es = json.loads(store_bytes)["entries"]
    return {"key_recipe": sorted("%s|%s|%s" % (e["app"]["key"], e["rec"]["kind"], e["rec"]["vrule"]) for e in es)}


def moved_fraction(orig_bytes, shuffled_bytes):
    """The fraction of entries (matched by seq) whose app SHUFFLED changed."""
    a = {e["seq"]: e["app"] for e in json.loads(orig_bytes)["entries"]}
    b = {e["seq"]: e["app"] for e in json.loads(shuffled_bytes)["entries"]}
    return (sum(a[q] != b[q] for q in a) / len(a)) if a else 0.0


def _cand(x):
    key, kind = x["template"][1:].split(".", 1)
    return key, kind, x["vrule"], str(x["off"])


def applicability(cands, store):
    """{key: {"n": n_k, "coverage": c, "joint": bool}} for the keys of this task's candidates."""
    t = store.get("table", {}) if store else {}
    rk = {}
    for x in cands:
        k, kind, v, _ = _cand(x)
        rk.setdefault(k, set()).add(kind + "|" + v)
    out = {}
    for k, pairs in rk.items():
        rec = t.get("recipe", {}).get(k, {})
        n = sum(rec.values())
        cov = (sum(c for r, c in rec.items() if r in pairs) / n) if n else 0.0
        out[k] = {"n": n, "coverage": cov, "joint": n >= M_MIN and cov >= THETA}
    return out


def scores(cands, store):
    t = store.get("table", {}) if store else {}
    n_all = sum(t.get("key", {}).values())
    if n_all == 0:
        return [1.0] * len(cands)  # the null store: every candidate the same, so the order is COLD exactly
    ap = applicability(cands, store)
    xs = [_cand(x) for x in cands]
    v_key = len({k for k, _, _, _ in xs})
    v_off = len({o for _, _, _, o in xs})
    v_pair, v_kind, v_vrule = {}, {}, {}
    for k, kind, v, _ in xs:
        v_pair.setdefault(k, set()).add(kind + "|" + v)
        v_kind.setdefault(k, set()).add(kind)
        v_vrule.setdefault(k, set()).add(v)
    out = []
    for k, kind, v, o in xs:
        nk = t["key"].get(k, 0)
        s = (nk + ALPHA) / (n_all + ALPHA * v_key) * (t["off"].get(o, 0) + ALPHA) / (n_all + ALPHA * v_off)
        if ap[k]["joint"]:
            s *= (t["recipe"][k].get(kind + "|" + v, 0) + ALPHA) / (nk + ALPHA * len(v_pair[k]))
        else:
            s *= ((t.get("kind", {}).get(k, {}).get(kind, 0) + ALPHA) / (nk + ALPHA * len(v_kind[k]))
                  * (t.get("vrule", {}).get(k, {}).get(v, 0) + ALPHA) / (nk + ALPHA * len(v_vrule[k])))
        out.append(s)
    return out


def store_order(cands, store):
    """Indices into cands by descending score, ties in COLD order (the interleave over COLD is the caller's)."""
    s = scores(cands, store)
    return sorted(range(len(cands)), key=lambda i: (-s[i], i))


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


SHARED = ("Broken", "canon", "sha", "_forbidden", "check_entry", "mac_of", "lines_of", "verify", "parse", "_write_log",
          "_expect_broken")
SHARED_CONST = ("LOG_SCHEMA", "GENESIS", "FIELDS", "FORBIDDEN", "ARMS", "S_MAX")


def _defs(path):
    """name -> source text of each top-level def, class and constant of a file (for the drift check)."""
    import ast
    with open(path) as f:
        src = f.read()
    out = {}
    for node in ast.parse(src).body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            out[node.name] = ast.get_source_segment(src, node)
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            out[node.targets[0].id] = ast.get_source_segment(src, node)
    return out


def _c(key, kind, vrule, off="0", site=None):
    return {"template": "s%s.%s" % (key, kind), "site": site or "k%s.r0" % key, "vrule": vrule, "off": off}


def self_test():
    here = os.path.dirname(os.path.abspath(__file__))
    kb = os.path.join(here, "k_builder.py")
    if os.path.exists(kb):  # the log checks are k_builder's, verbatim
        mine, theirs = _defs(os.path.abspath(__file__)), _defs(kb)
        for name in SHARED + SHARED_CONST:
            assert mine[name] == theirs[name], "%s drifted from k_builder.py" % name
    d = tempfile.mkdtemp()
    try:
        key = os.urandom(32)
        log = os.path.join(d, "self.log")
        rows = [(1, "SELF", "s1.set-hi", "k1.r0.a0 set-hi v-mode 0"), (1, "SELF", "s1.set-hi", "k1.r1.a0 set-hi v-mode 0"),
                (1, "SELF", "s1.set-hi", "k1.r2.a0 set-hi v-mode 1"),
                (2, "SELF", "s1.add-literal", "k1.r0.a1 add-literal v-next 0"),
                (2, "SELF", "s1.add-literal", "k1.r1.a1 add-literal v-next 0"),
                (2, "SELF", "s1.add-literal", "k1.r2.a1 add-literal v-next 1"),
                (2, "SELF", "s2.mask-both", "k2.r0.a0 mask-both v-common 0")]
        _write_log(log, key, rows)
        sb = build(log)
        s = json.loads(sb)
        assert s["n_entries"] == 7 and s["representation"] == "kjoint/1" and build(log, key) == sb
        assert s["table"]["recipe"]["1"] == {"set-hi|v-mode": 3, "add-literal|v-next": 3}, s["table"]
        empty = os.path.join(d, "empty.log")
        open(empty, "wb").close()
        es = json.loads(build(empty))
        assert es["n_entries"] == 0 and es["arm"] is None
        # MF3 in a clean jail: this file alone, env -i, python3 -I
        j = tempfile.mkdtemp()
        try:
            b = os.path.join(j, "builder")
            shutil.copyfile(os.path.abspath(__file__), b)
            shutil.copyfile(log, os.path.join(j, "log.jsonl"))
            r = subprocess.run(["env", "-i", "PATH=/usr/bin:/bin", "python3", "-I", "-B", b, "--log",
                                os.path.join(j, "log.jsonl"), "--out", os.path.join(j, "out.bin")], cwd=j,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120, check=False)
            assert r.returncode == 0, r.stderr
            with open(os.path.join(j, "out.bin"), "rb") as f:
                assert f.read() == sb
        finally:
            shutil.rmtree(j)
        # in distribution: the task offers the learned recipes, so the joint table applies and separates
        # (set-hi, v-mode) from (set-hi, v-next), which the factorised form scores the same
        same = [_c(1, "set-hi", "v-next"), _c(1, "add-literal", "v-mode"), _c(1, "set-hi", "v-mode"),
                _c(1, "add-literal", "v-next"), _c(2, "mask-both", "v-common")]
        ap = applicability(same, s)
        assert ap["1"] == {"n": 6, "coverage": 1.0, "joint": True} and ap["2"]["joint"] is False, ap
        sc = scores(same, s)
        assert sc[2] > sc[0] and sc[3] > sc[1], sc
        assert store_order(same, s)[:2] == [2, 3], store_order(same, s)
        # a table shift: none of key 1's learned recipes is offered in this task, so the store backs off to the
        # factorised form, where the learned kinds and value rules still count
        shift = [_c(1, "set-hi", "v-next"), _c(1, "add-literal", "v-mode"), _c(1, "set-hi", "v-common"),
                 _c(1, "add-literal", "v-common")]
        ap = applicability(shift, s)
        assert ap["1"]["joint"] is False and ap["1"]["coverage"] == 0.0, ap
        sc = scores(shift, s)
        # factorised: set-hi and add-literal 3 each; v-mode and v-next 3 each, v-common 0
        assert sc[0] == sc[1] and sc[2] == sc[3] and sc[0] > sc[2], sc
        # (under the joint table every offered pair would have count 0 and the ranking would be lost)
        # coverage of exactly THETA applies
        half = [_c(1, "set-hi", "v-mode"), _c(1, "add-literal", "v-mode")]
        assert applicability(half, s)["1"]["coverage"] == 0.5 and applicability(half, s)["1"]["joint"] is True
        one = os.path.join(d, "one.log")
        _write_log(one, key, rows[:1])
        assert applicability(same, json.loads(build(one)))["1"]["joint"] is False  # n_k < M_MIN
        # the null store
        for st in (None, {}, es):
            assert scores(same, st) == [1.0] * len(same) and store_order(same, st) == list(range(len(same)))
        # SHUFFLED: deterministic, keeps the marginals, breaks the app-rec link
        many = [{"seq": i, "cycle": 1, "app": {"key": str(i % 5)},
                 "rec": {"kind": "set-hi" if i % 2 else "add-literal", "vrule": "v-next" if i % 3 else "v-common",
                         "off": str(i % 2)}} for i in range(40)]
        st = reduce_entries(many, {"arm": "SELF"})
        a, b2 = shuffle(st, "x"), shuffle(st, "x")
        assert a == b2 and shuffle(st, 1) != shuffle(st, 2) and marginals(a) == marginals(st)
        sh, orig = json.loads(a), json.loads(st)
        assert sh["table"]["key"] == orig["table"]["key"] and sh["table"]["off"] == orig["table"]["off"]
        assert sh["table"]["recipe"] != orig["table"]["recipe"]
        assert [e["rec"] for e in sh["entries"]] == [e["rec"] for e in orig["entries"]]
        assert joints(a) != joints(st) and 0 < moved_fraction(st, a) <= 1 and moved_fraction(st, st) == 0
        # S_MAX eviction: oldest first, deterministic
        big_es = [dict(many[i % 40], seq=i) for i in range(4000)]
        big = reduce_entries(big_es, {"arm": "SELF"})
        bs = json.loads(big)
        assert len(big) <= S_MAX and bs["evicted"] > 0 and bs["entries"][0]["seq"] == bs["evicted"]
        assert reduce_entries(big_es, {"arm": "SELF"}) == big
        # the log checks are live here too
        _expect_broken(lambda: _swapped_log(d, key), "chain")
        print("kjoint_builder self-test: ok (schema %s)" % schema_sha256()[:16])
    finally:
        shutil.rmtree(d)


def _swapped_log(d, key):
    """A log with its two lines swapped: the copied chain check must refuse it."""
    p = os.path.join(d, "bad.log")
    _write_log(p, key, [(1, "SELF", "s1.set-hi", "k1.r0.a0 set-hi v-mode 0"),
                        (1, "SELF", "s1.set-hi", "k1.r1.a0 set-hi v-mode 0")])
    ls = lines_of(p)
    with open(p, "wb") as f:
        f.write(ls[1] + b"\n" + ls[0] + b"\n")
    return build(p)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--log")
    ap.add_argument("--key")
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
