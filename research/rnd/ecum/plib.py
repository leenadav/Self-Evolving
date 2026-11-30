"""E-CUM store representation 3, "plib/1": a primitive library with an applicability model, built from ONE arm's own log
prefix (cycles < j) and nothing else (math lane, M12 section 4 and M13 point 3; CF condition 2). It is cross-task within
the arm's own chain only. No other chain, pilot chain, demo table or outside file seeds it, and its only constants are
the fixed hyperparameters in SCHEMA. Like kentries/1, the store is a pure function of that log (MF3).

  python3 -I -B plib.py --log LOG --out STORE                    (build; the audit's argv, this file alone, no key)
  python3 -I -B plib.py --shuffle-seed SEED --in STORE --out OUT  (the SHUFFLED placebo)
  python3 -I -B plib.py --marginals --in STORE --out JSON        (that store's claimed marginals and joints)
  python3 -B plib.py --schema | --claims | --self-test [--pool DEMO_POOL]

The interface for representations.py: NAME, SCHEMA, schema_sha256(), build(log_path) -> bytes, shuffle(store_bytes,
seed) -> bytes, marginals(store) -> dict, store_order(cands, store) -> indices, n_entries(store) -> int. Wherever a
store is taken, it may be the bytes or the parsed dict.

**What an entry is.** One per accept: the site's form F, parsed from the template id "s<F>.<kind>" (the atom's form
with constants abstracted, for example "u8@C==C" or "u8@E==xor8@C,E"), and the edit (kind, value rule, offset) from
the candidate text. The form is comparable across tasks and chains, while the site id is task-specific and is not
stored. The form's **primitives** are its tokens: field readers and helpers (u8, u16le, sl, xor8, csum16, tlvcount,
sum, len, E) and operators (==, <=, in, &, >>, +), with the constant placeholders C and T dropped.

**Applicability model (the relational content).** For a candidate at a site of form F, each factor of the edit is
estimated by Dirichlet back-off over three contexts: the exact form F, then F's primitives (the mean over its
tokens), then the store as a whole. With beta = 1:

    P_g(x)     = (n(x) + 1) / (N + V_x)                       V_x = distinct values of the factor in this task's cands
    P_p(x | F) = mean over tokens p of F of (n_p(x) + beta P_g(x)) / (n_p + beta)
    P(x | F)   = (n_F(x) + beta P_p(x | F)) / (n_F + beta)
    score(c)   = P(kind | F) * P(vrule | F, kind-free) * P(off | F)

The model is factorised within each context, as in M11 (H-M-10: a factorised store is the one robust under shift),
and backs off through primitives, so a form never seen in the log still borrows from forms that share its readers
and helpers. That borrowing is the cross-task transfer measured in M12 section 4.

**Empty store.** A store with no entries scores every candidate the same, so store_order is the COLD order exactly,
and the interleave of COLD with COLD is COLD. The self-test checks this on real demo spaces.

**SHUFFLED** permutes the form F across entries with a committed seed. The multiset of forms is unchanged, so every
primitive's count is unchanged, and so is the multiset of (kind, vrule, off). The joint, which edit goes with which
form, is what changes. A gain over SHUFFLED is therefore a gain from applicability, not from base rates (M13, H-CUM-2).

The store is capped at S_MAX bytes: the lowest seq is dropped first. It reads no clock and no environment, and this
file imports nothing outside the standard library, so the audit can copy it alone into a clean jail."""
import argparse
import hashlib
import json
import random
import re
import sys

NAME = "plib/1"
LOG_SCHEMA = "ecum-accept/1"
GENESIS = "0" * 64
FIELDS = ("seq", "prev", "cycle", "task", "arm", "template", "candidate", "candidate_sha256", "record", "dev_verified",
          "schema", "mac")
FORBIDDEN = ("word", "gate_word", "hidden", "hidden_result", "hidden_gate", "verdict_word")
ARMS = ("FRESH", "SELF", "SHUFFLED", "IRRELEVANT", "ORACLE", "A0", "PILOT")
S_MAX = 256 * 1024
BETA = 1.0
TOKEN_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*|==|<=|>=|!=|>>|<<|[&+<>]| in ")
PLACEHOLDERS = ("C", "T")
FACTORS = ("kind", "vrule", "off")
CLAIMS = {"representation": "plib/1",
          "shuffle": "permute the form across entries with a committed seed; the edit (kind, vrule, off) stays",
          "preserved": ["multiset of form", "multiset of primitive tokens over entries", "multiset of kind",
                        "multiset of vrule", "multiset of off"],
          "permuted": ["form <-> (kind, vrule, off)"]}
SCHEMA = {"schema": "ecum-kstore-plib/1", "representation": NAME, "beta": BETA, "s_max_bytes": S_MAX,
          "eviction": "drop the lowest seq first until the canonical bytes fit", "input": "one arm's log prefix",
          "entry_fields": ["seq", "cycle", "form", "kind", "vrule", "off"],
          "primitives": "tokens of the form: identifiers and operators, without the placeholders C and T",
          "model": "P(kind|F) * P(vrule|F) * P(off|F), each by Dirichlet back-off form -> primitives -> store",
          "shuffle": "permute the form across entries; forms, primitives and edits keep their multisets",
          "log_schema": LOG_SCHEMA, "token_re": TOKEN_RE.pattern, "placeholders": list(PLACEHOLDERS),
          "factors": list(FACTORS), "claims": CLAIMS, "external_inputs": "none: the arm's own log prefix only"}


class Broken(Exception):
    pass


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def schema_sha256():
    return sha(canon(SCHEMA).encode())


def claims_sha256():
    return sha(canon(CLAIMS).encode())


# ---- the log: the same checks as k_builder.verify, kept here so this file runs alone (MF3 audit) ----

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


def lines_of(path):
    with open(path, "rb") as f:
        data = f.read()
    if data and not data.endswith(b"\n"):
        raise Broken("the log does not end with a newline (a truncated write)")
    return data.split(b"\n")[:-1] if data else []


def verify(path):
    """The log's entries if it is one arm's well-formed chain. The macs are the key holder's to check."""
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
        if arm is not None and e["arm"] != arm:
            raise Broken("line %d is another arm's entry; a log holds one arm" % i)
        if e["cycle"] < cyc:
            raise Broken("line %d goes back a cycle" % i)
        arm, cyc, prev = e["arm"], e["cycle"], sha(line)
        out.append(e)
    return out


# ---- entries, primitives, counts ----

def split_template(tid):
    if not tid.startswith("s") or "." not in tid:
        raise Broken("template id %r is not s<form>.<kind>" % tid)
    form, kind = tid[1:].rsplit(".", 1)
    return form, kind


def primitives(form):
    """The form's tokens, without the constant placeholders, as a sorted list of distinct strings."""
    toks = {t.strip() for t in TOKEN_RE.findall(form)}
    return sorted(t for t in toks if t and t not in PLACEHOLDERS)


def parse(entry):
    form, kind = split_template(entry["template"])
    parts = entry["candidate"].split()
    if len(parts) != 4 or parts[1] != kind:
        raise Broken("candidate %r does not match its template %r" % (entry["candidate"], entry["template"]))
    return {"seq": entry["seq"], "cycle": entry["cycle"], "form": form, "kind": kind, "vrule": parts[2],
            "off": parts[3]}


def counts(entries):
    """n[factor] over the store, n_form[form][factor] and n_prim[token][factor]: value -> count."""
    g = {f: {} for f in FACTORS}
    by_form, by_prim = {}, {}
    for e in entries:
        ctxs = [g, by_form.setdefault(e["form"], {f: {} for f in FACTORS})]
        for p in primitives(e["form"]):
            ctxs.append(by_prim.setdefault(p, {f: {} for f in FACTORS}))
        for c in ctxs:
            for f in FACTORS:
                c[f][e[f]] = c[f].get(e[f], 0) + 1
    return {"global": g, "form": by_form, "prim": by_prim, "n": len(entries)}


def encode(entries, meta):
    store = dict(meta, schema_sha256=schema_sha256(), representation=NAME, entries=entries, counts=counts(entries),
                 n_entries=len(entries))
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


def build(log_path):
    """The store bytes from the whole log (a prefix of one arm's log)."""
    es = verify(log_path)
    lines = lines_of(log_path)
    meta = {"arm": es[0]["arm"] if es else None, "log_entries": len(es),
            "log_head_sha256": sha(lines[-1]) if lines else GENESIS}
    return reduce_entries([parse(e) for e in es], meta)


def _load(store):
    if store is None or store == b"" or store == "":
        return None
    if isinstance(store, (bytes, bytearray, str)):
        return json.loads(store)
    return store


def shuffle(store, seed):
    s = _load(store)
    forms = [e["form"] for e in s["entries"]]
    random.Random("ecum-plib-shuffle:%s" % seed).shuffle(forms)
    entries = [dict(e, form=f) for e, f in zip(s["entries"], forms)]
    meta = {k: v for k, v in s.items() if k not in ("entries", "counts", "n_entries", "schema_sha256",
                                                    "representation")}
    meta["shuffled_with_seed_sha256"] = sha(str(seed).encode())
    return encode(entries, meta)


def moved_fraction(store, shuffled):
    """The fraction of entries whose form the shuffle changed (CF condition 5)."""
    a, b = _load(store)["entries"], _load(shuffled)["entries"]
    return (sum(x["form"] != y["form"] for x, y in zip(a, b)) / len(a)) if a else 0.0


def joints(store):
    """What SHUFFLED breaks: the multiset of (form, kind, vrule, off) over entries."""
    s = _load(store) or {"entries": []}
    return sorted([e["form"], e["kind"], e["vrule"], str(e["off"])] for e in s["entries"])


def marginals(store):
    """What SHUFFLED must keep: the multisets of forms, of primitives (counted per entry) and of each edit factor."""
    s = _load(store) or {"entries": []}
    m = {"form": {}, "prim": {}}
    for f in FACTORS:
        m[f] = {}
    for e in s["entries"]:
        m["form"][e["form"]] = m["form"].get(e["form"], 0) + 1
        for p in primitives(e["form"]):
            m["prim"][p] = m["prim"].get(p, 0) + 1
        for f in FACTORS:
            m[f][e[f]] = m[f].get(e[f], 0) + 1
    return m


def n_entries(store):
    s = _load(store)
    return int(s.get("n_entries", 0)) if s else 0


# ---- the order ----

def _cand_factors(x):
    form, kind = split_template(x["template"])
    return form, {"kind": kind, "vrule": x["vrule"], "off": str(x["off"])}


def scores(cands, store):
    s = _load(store)
    c = s.get("counts") if s else None
    if not c or not c.get("n"):
        return [1.0] * len(cands)  # an empty store: every candidate the same, so the order is COLD exactly
    parsed = [_cand_factors(x) for x in cands]
    vocab = {f: len({fx[f] for _, fx in parsed}) or 1 for f in FACTORS}
    g, n = c["global"], c["n"]
    prim_cache = {}
    out = []
    for form, fx in parsed:
        if form not in prim_cache:
            prim_cache[form] = primitives(form)
        sc = 1.0
        for f in FACTORS:
            v = fx[f]
            pg = (g[f].get(v, 0) + 1.0) / (n + vocab[f])
            toks = prim_cache[form]
            if toks:
                acc = 0.0
                for p in toks:
                    cp = c["prim"].get(p)
                    if cp:
                        np_ = sum(cp[f].values())
                        acc += (cp[f].get(v, 0) + BETA * pg) / (np_ + BETA)
                    else:
                        acc += pg
                pp = acc / len(toks)
            else:
                pp = pg
            cf = c["form"].get(form)
            if cf:
                nf = sum(cf[f].values())
                pf = (cf[f].get(v, 0) + BETA * pp) / (nf + BETA)
            else:
                pf = pp
            sc *= pf
        out.append(sc)
    return out


def store_order(cands, store):
    """Indices into cands, by descending score, ties in COLD order."""
    s = scores(cands, store)
    return sorted(range(len(cands)), key=lambda i: (-s[i], i))


def interleave(cold, prior):
    """The production store-first interleave at w = 1/2 (a copy of interleave.interleave, for the self-test)."""
    taken, out, a, b, turn = set(), [], 0, 0, 0
    while len(out) < len(cold):
        if turn % 2 == 0:
            while prior[a] in taken:
                a += 1
            pick = prior[a]
        else:
            while cold[b] in taken:
                b += 1
            pick = cold[b]
        taken.add(pick)
        out.append(pick)
        turn += 1
    return out


# ---- self-test ----

def _write_log(path, rows, arm="SELF"):
    prev, out = GENESIS, b""
    rec = {"dev_gate": "accept", "precheck": "ok", "build": "ok", "tests": {"passed": 3, "failed": 0}}
    for seq, (cy, tid, cand) in enumerate(rows):
        e = {"schema": LOG_SCHEMA, "seq": seq, "prev": prev, "cycle": cy, "task": "t%02d" % seq, "arm": arm,
             "template": tid, "candidate": cand, "candidate_sha256": sha(cand.encode()), "record": rec,
             "dev_verified": True, "mac": "x"}
        line = canon(e).encode()
        out += line + b"\n"
        prev = sha(line)
    with open(path, "wb") as f:
        f.write(out)


def _demo_checks(pool, d):
    """On public demo tasks: empty store = COLD exactly; a real log's store obeys the guard; shuffle keeps marginals."""
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, here)
    sys.path.insert(0, os.path.join(os.path.dirname(here), "t_space"))
    import solver as S
    tasks = sorted(t for t in os.listdir(pool) if os.path.isfile(os.path.join(pool, t, "engine.py")))[:30]
    empty = os.path.join(d, "empty.log")
    _write_log(empty, [])
    eb = build(empty)
    spaces, rows = {}, []
    for t in tasks:
        cands = S.cold_candidates(os.path.join(pool, t))
        spaces[t] = cands
        assert store_order(cands, eb) == list(range(len(cands))), t
        assert interleave(list(range(len(cands))), store_order(cands, eb)) == list(range(len(cands))), t
        r = S.solve(os.path.join(pool, t), None, 4096)
        if not r["censored"]:
            rows.append((1 + len(rows) // 8, r["template"], r["candidate"]))
    real = os.path.join(d, "real.log")
    _write_log(real, rows)
    st = build(real)
    assert build(real) == st, "the build is not deterministic"
    worst = 0.0
    for t, cands in spaces.items():
        order = interleave(list(range(len(cands))), store_order(cands, st))
        pos = {c: i + 1 for i, c in enumerate(order)}
        for p in range(1, len(cands) + 1):
            assert pos[p - 1] <= 2 * p
            worst = max(worst, pos[p - 1] / p)
    sh = shuffle(st, 20261130)
    assert marginals(sh) == marginals(st), "the shuffle changed a marginal"
    moved = moved_fraction(st, sh)
    if len({e["form"] for e in json.loads(st)["entries"]}) > 1:
        assert json.loads(sh)["counts"]["form"] != json.loads(st)["counts"]["form"], "the shuffle changed nothing"
        assert moved > 0
    return len(tasks), len(rows), worst, moved


def self_test(pool=None):
    import os
    import shutil
    import subprocess
    import tempfile
    d = tempfile.mkdtemp()
    try:
        assert primitives("u8@E==xor8@C,E") == ["==", "E", "u8", "xor8"], primitives("u8@E==xor8@C,E")
        assert primitives("u16le@C in T") == ["in", "u16le"]
        assert split_template("s(u8@C&C)==C.set-const") == ("(u8@C&C)==C", "set-const")
        rows = [(1, "su8@C==C.set-const", "r1.a0 set-const v-symptom 0"),
                (1, "su8@C==C.set-const", "r2.a0 set-const v-symptom 1"),
                (2, "sC<=u8@C<=C.set-hi", "r0.a1 set-hi v-next 1"),
                (2, "su8@E==xor8@C,E.drop-atom", "r3.a2 drop-atom v-next 0")]
        log = os.path.join(d, "log")
        _write_log(log, rows)
        b = build(log)
        s = json.loads(b)
        assert s["n_entries"] == 4 and n_entries(b) == 4 and s["representation"] == NAME
        assert s["counts"]["prim"]["u8"]["kind"] == {"set-const": 2, "set-hi": 1, "drop-atom": 1}
        assert build(log) == b
        # applicability: a set-const candidate on a u8 equality outranks a set-hi candidate on the same form
        cands = [{"template": "su8@C==C.set-field", "site": "r0.a0", "vrule": "v-next", "off": "0"},
                 {"template": "su8@C==C.set-const", "site": "r0.a0", "vrule": "v-symptom", "off": "0"},
                 {"template": "su16le@C==C.set-const", "site": "r0.a1", "vrule": "v-symptom", "off": "0"},
                 {"template": "su16le@C==C.set-field", "site": "r0.a1", "vrule": "v-next", "off": "0"}]
        o = store_order(cands, b)
        assert o[0] == 1, o
        # back-off: an unseen form (u16le) borrows from the shared token "==", so its set-const beats its set-field
        assert o.index(2) < o.index(3), o
        # empty store: COLD exactly
        e = os.path.join(d, "e")
        _write_log(e, [])
        assert store_order(cands, build(e)) == [0, 1, 2, 3] and store_order(cands, None) == [0, 1, 2, 3]
        # shuffle: marginals kept, joint changed, deterministic, seed-dependent
        many = [(1, "s%s.%s" % (f, k), "r0.a0 %s %s %d" % (k, v, i % 3))
                for i, (f, k, v) in enumerate([("u8@C==C", "set-const", "v-symptom"), ("C<=u8@C<=C", "set-hi", "v-next"),
                                                ("u8@E==xor8@C,E", "drop-atom", "v-next"), ("sl@C,C==C", "set-field", "v-mode")]
                                               * 6)]
        ml = os.path.join(d, "many")
        _write_log(ml, many)
        mb = build(ml)
        sh = shuffle(mb, 20261130)
        assert marginals(sh) == marginals(mb)
        assert json.loads(sh)["entries"] != json.loads(mb)["entries"] and moved_fraction(mb, sh) > 0
        assert joints(sh) != joints(mb)
        assert shuffle(mb, 20261130) == sh and shuffle(mb, 1) != shuffle(mb, 2)
        # S_MAX eviction: oldest first, deterministic
        big = [{"seq": i, "cycle": 1, "form": "u8@C==C", "kind": "set-const", "vrule": "v-symptom", "off": str(i % 7)}
               for i in range(5000)]
        bb = reduce_entries(big, {"arm": "SELF"})
        assert len(bb) <= S_MAX and json.loads(bb)["evicted"] > 0 and reduce_entries(big, {"arm": "SELF"}) == bb
        # a broken log is refused
        with open(log, "rb") as f:
            ls = f.read().split(b"\n")[:-1]
        bad = os.path.join(d, "bad")
        with open(bad, "wb") as f:
            f.write(ls[1] + b"\n" + ls[0] + b"\n")
        try:
            build(bad)
            raise AssertionError("a reordered log was accepted")
        except Broken:
            pass
        # MF3: this file alone in a clean jail, env -i, python3 -I, rebuilds the same bytes
        j = tempfile.mkdtemp()
        try:
            shutil.copyfile(os.path.abspath(__file__), os.path.join(j, "builder"))
            shutil.copyfile(log, os.path.join(j, "log.jsonl"))
            r = subprocess.run(["env", "-i", "PATH=/usr/bin:/bin", "python3", "-I", "-B", os.path.join(j, "builder"),
                                "--log", os.path.join(j, "log.jsonl"), "--out", os.path.join(j, "out")], cwd=j,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120, check=False)
            assert r.returncode == 0, r.stderr
            with open(os.path.join(j, "out"), "rb") as f:
                assert f.read() == b
        finally:
            shutil.rmtree(j)
        msg = "plib self-test: ok"
        if pool:
            n, acc, worst, moved = _demo_checks(pool, d)
            msg += (" (demo: %d tasks, empty store = COLD on all, %d accepts in the real log, worst position ratio %.2f,"
                    " SHUFFLED moved %.2f of entries)") % (n, acc, worst, moved)
        print(msg)
    finally:
        shutil.rmtree(d)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--log")
    ap.add_argument("--out")
    ap.add_argument("--in", dest="inp")
    ap.add_argument("--shuffle-seed")
    ap.add_argument("--schema", action="store_true")
    ap.add_argument("--claims", action="store_true")
    ap.add_argument("--marginals", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--pool")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test(a.pool)
        return 0
    if a.schema:
        print(schema_sha256())
        return 0
    if a.claims:
        print(canon(CLAIMS))
        print(claims_sha256())
        return 0
    if a.marginals:
        with open(a.inp, "rb") as f:
            sb = f.read()
        with open(a.out, "wb") as f:
            f.write(canon({"marginals": marginals(sb), "joints": joints(sb)}).encode())
        return 0
    if a.shuffle_seed is not None:
        with open(a.inp, "rb") as f:
            out = shuffle(f.read(), a.shuffle_seed)
    else:
        out = build(a.log)
    with open(a.out, "wb") as f:
        f.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
