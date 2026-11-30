"""E-CUM store representations (PREREG_E_CUM §3, §7 and §10, rev 5 (4)): the one interface every candidate must meet,
so that the pilot can compare three and freeze one, while the solver, the harness, the null-store test and the audit
stay the same code.

  import representations as R
  rep = R.get("kentries/1")
  R.arm_order(rep, cands, store_bytes)     the arm's order: COLD for empty bytes, else the store-first interleave
  python3 -B representations.py --check NAME      the conformance check for one representation
  python3 -B representations.py --self-test

**A representation is a module-like object with:**
- NAME: for example "kentries/1".
- SCHEMA and schema_sha256(): the schema, hashed before T's tasks exist (MF3).
- build(log_path) -> bytes: the store from one arm's log prefix, a pure function of the log's bytes (MF3, point 3). It
  has to run alone in a clean jail under `python3 -I`, with argv --log LOG --out OUT.
- shuffle(store_bytes, seed) -> bytes: the SHUFFLED placebo as a K-builder step with a committed seed. Its argv is
  --shuffle-seed SEED --in STORE --out OUT.
- marginals(store_bytes) -> JSON-able: what the shuffle must preserve. The audit asserts marginals(shuffle(s, seed))
  == marginals(s), as rev 5 (4) requires.
- store_order(cands, store) -> [index, ...]: candidate indices by the store's preference, ties kept in COLD order,
  where store is the parsed store. The interleave is generic and is not the representation's to change: store-first
  at w = 1/2 over COLD (interleave.interleave), so the 2p guard holds for every representation.
- n_entries(store_bytes) -> int: used to truncate IRRELEVANT to SELF's size.
- CLAIMS and claims_sha256(): {"preserved": [...], "permuted": [...]}, what SHUFFLED keeps and what it breaks, hash-frozen
  before the pilot (CF condition 4). The builder file prints the same with --claims (the JSON line, then its sha256),
  and with --marginals --in STORE --out JSON writes {"marginals", "joints"} of one store, for the audit's point 3 on
  the production SHUFFLED stores and their unshuffled sources.
- joints(store_bytes) -> JSON-able: the permuted joints. moved_fraction(orig, shuffled) -> float: the fraction of
  entries whose permuted field SHUFFLED changed (CF condition 5).

**The conformance check (check()):** it runs on toy logs, before a representation enters the pilot.
- build is deterministic, and identical when run from a copy of the log.
- An empty log gives a store whose arm order is COLD exactly. That is the null store, and it is checked on random
  spaces. Conversely, a store with entries puts a logged candidate before an unseen twin of the same key (kind, vrule
  and offset never logged), where the empty store keeps COLD: entry count == 0 iff COLD, so a representation cannot
  treat a store with entries as empty (the CF's trap, MF3 note).
- shuffle is deterministic for one seed, preserves marginals, and changes the store for some seed when there are at
  least 2 distinct keys; the joints differ for some seed; the moved fraction is reported (mean over 20 seeds).
- The builder file alone, in an empty directory under `env -i python3 -I`, gives the same bytes as build() for
  --log/--out and as shuffle() for --shuffle-seed/--in/--out, and its --claims equals CLAIMS and claims_sha256().
- The guard: arm_order puts COLD position p at position 2p or earlier, on random spaces and stores.
- schema_sha256 is a 64-hex string.

Representation 1 is kentries/1 (k_builder.py with interleave.store_order). Representation 2 is kjoint/1
(kjoint_builder.py: a joint recipe table with an explicit applicability test, backing off to the factorised form).
Representation 3 is plib/1 (plib.py, the math lane's primitive library with back-off over form, primitives and
store). All three are registered below."""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import interleave as IL  # noqa: E402
import k_builder as KB  # noqa: E402
import kjoint_builder as KJ  # noqa: E402
import plib as PL  # noqa: E402


class KEntries1:
    NAME = "kentries/1"
    SCHEMA = KB.SCHEMA
    BUILDER_FILE = os.path.join(HERE, "k_builder.py")

    @staticmethod
    def schema_sha256():
        return KB.schema_sha256()

    @staticmethod
    def build(log_path):
        return KB.build(log_path)

    @staticmethod
    def shuffle(store_bytes, seed):
        return KB.shuffle(store_bytes, seed)

    @staticmethod
    def marginals(store_bytes):
        """CLAIMS["preserved"]: the kind, value-rule, offset and key multisets and the entry count (SHUFFLED permutes
        the shape key across entries, so each multiset stays; the joints of key with kind and vrule do not)."""
        return KB.marginals(store_bytes)

    CLAIMS = KB.CLAIMS

    @staticmethod
    def claims_sha256():
        return KB.claims_sha256()

    @staticmethod
    def joints(store_bytes):
        return KB.joints(store_bytes)

    @staticmethod
    def moved_fraction(orig_bytes, shuffled_bytes):
        return KB.moved_fraction(orig_bytes, shuffled_bytes)

    @staticmethod
    def store_order(cands, store):
        return IL.store_order(cands, store)

    @staticmethod
    def n_entries(store_bytes):
        return json.loads(store_bytes)["n_entries"]


class KJoint1:
    """Representation 2: a K-typed joint-table store with an explicit applicability model (kjoint_builder.py)."""
    NAME = "kjoint/1"
    SCHEMA = KJ.SCHEMA
    BUILDER_FILE = os.path.join(HERE, "kjoint_builder.py")

    @staticmethod
    def schema_sha256():
        return KJ.schema_sha256()

    @staticmethod
    def build(log_path):
        return KJ.build(log_path)

    @staticmethod
    def shuffle(store_bytes, seed):
        return KJ.shuffle(store_bytes, seed)

    @staticmethod
    def marginals(store_bytes):
        """The app multiset, the rec multiset and the entry count: what SHUFFLED keeps (it permutes app only)."""
        return KJ.marginals(store_bytes)

    CLAIMS = KJ.CLAIMS

    @staticmethod
    def claims_sha256():
        return KJ.claims_sha256()

    @staticmethod
    def joints(store_bytes):
        return KJ.joints(store_bytes)

    @staticmethod
    def moved_fraction(orig_bytes, shuffled_bytes):
        return KJ.moved_fraction(orig_bytes, shuffled_bytes)

    @staticmethod
    def store_order(cands, store):
        return KJ.store_order(cands, store)

    @staticmethod
    def n_entries(store_bytes):
        return json.loads(store_bytes)["n_entries"]


class PLib1:
    """Representation 3: a primitive library with a Dirichlet back-off applicability model (plib.py, math lane)."""
    NAME = PL.NAME
    SCHEMA = PL.SCHEMA
    CLAIMS = PL.CLAIMS
    BUILDER_FILE = os.path.join(HERE, "plib.py")

    @staticmethod
    def schema_sha256():
        return PL.schema_sha256()

    @staticmethod
    def claims_sha256():
        return PL.claims_sha256()

    @staticmethod
    def build(log_path):
        return PL.build(log_path)

    @staticmethod
    def shuffle(store_bytes, seed):
        return PL.shuffle(store_bytes, seed)

    @staticmethod
    def marginals(store_bytes):
        return PL.marginals(store_bytes)

    @staticmethod
    def joints(store_bytes):
        return PL.joints(store_bytes)

    @staticmethod
    def moved_fraction(orig_bytes, shuffled_bytes):
        return PL.moved_fraction(orig_bytes, shuffled_bytes)

    @staticmethod
    def store_order(cands, store):
        return PL.store_order(cands, store)

    @staticmethod
    def n_entries(store_bytes):
        return PL.n_entries(store_bytes)


REGISTRY = {KEntries1.NAME: KEntries1, KJoint1.NAME: KJoint1, PLib1.NAME: PLib1}


def get(name):
    if name not in REGISTRY:
        raise KeyError("unknown representation %r (registered: %s)" % (name, ", ".join(sorted(REGISTRY))))
    return REGISTRY[name]


def arm_order(rep, cands, store_bytes):
    """COLD for empty store bytes (FRESH, never through the store path); else store-first interleave at w = 1/2."""
    if not store_bytes:
        return list(range(len(cands)))
    return IL.interleave(list(range(len(cands))), rep.store_order(cands, json.loads(store_bytes)))


def _toy_log(d, name, rows):
    p = os.path.join(d, name)
    KB._write_log(p, b"k" * 32, rows)
    return p


ROWS = [(1, "SELF", "s3.set-hi", "k3.r1.a0 set-hi v-next 1"), (1, "SELF", "s1.add-literal", "k1.r0.a1 add-literal v-common 0"),
        (2, "SELF", "s2.mask-both", "k2.r0.a0 mask-both v-mode 2"), (2, "SELF", "s3.set-hi", "k3.r1.a0 set-hi v-next 0"),
        (3, "SELF", "s1.set-lo", "k1.r2.a0 set-lo v-sibling -1")]


def check(rep, n_spaces=200):
    """Raises AssertionError naming the first failed property; returns a summary dict when all pass."""
    d = tempfile.mkdtemp()
    try:
        empty = _toy_log(d, "empty.log", [])
        full = _toy_log(d, "full.log", ROWS)
        b1, b2 = rep.build(full), rep.build(full)
        assert b1 == b2, "build is not deterministic"
        cp = os.path.join(d, "copy.log")
        shutil.copyfile(full, cp)
        assert rep.build(cp) == b1, "build depends on the log's path"
        assert rep.n_entries(b1) == len(ROWS) and rep.n_entries(rep.build(empty)) == 0, "n_entries"
        es = rep.build(empty)
        rng = random.Random("ecum-rep-check:%s" % rep.NAME)
        for _ in range(n_spaces):
            cands = IL._random_space(rng)
            assert arm_order(rep, cands, es) == list(range(len(cands))), "the empty store is not COLD (null store)"
            assert arm_order(rep, cands, b"") == list(range(len(cands))), "FRESH is not COLD"
            rows = []
            for i, c in enumerate(rng.sample(cands, min(len(cands), rng.randint(1, 12)))):
                kind = c["template"].split(".", 1)[1]
                rows.append((1 + i // 4, "SELF", c["template"], "%s %s %s %s" % (c["site"], kind, c["vrule"], c["off"])))
            lg = os.path.join(d, "r.log")
            if os.path.exists(lg):
                os.remove(lg)
            KB._write_log(lg, b"k" * 32, rows)
            order = arm_order(rep, cands, rep.build(lg))  # a store of this representation, built from a real log
            assert sorted(order) == list(range(len(cands))), "the arm order is not a permutation"
            pos = {c: i + 1 for i, c in enumerate(order)}
            assert all(pos[p - 1] <= 2 * p for p in range(1, len(cands) + 1)), "the 2p guard fails"
            # entry count == 0 iff COLD: on the two-candidate space [an unseen twin, a logged candidate] (same key; kind,
            # vrule and offset never logged), a store with entries must put the logged candidate first, where the
            # empty store keeps COLD
            sb = rep.build(lg)
            assert rep.n_entries(sb) > 0
            tid, cand = rows[0][2], rows[0][3].split()
            key = tid[1:].split(".", 1)[0]
            pair = [{"template": "s%s.never-logged" % key, "site": cand[0], "vrule": "v-never-logged", "off": "99"},
                    {"template": tid, "site": cand[0], "vrule": cand[2], "off": cand[3]}]
            assert rep.store_order(pair, json.loads(sb))[0] == 1, \
                "a store with entries does not prefer a logged candidate over an unseen one (emptiness mismatch)"
            assert rep.store_order(pair, json.loads(es)) == [0, 1]
        s1, s2 = rep.shuffle(b1, "seed-a"), rep.shuffle(b1, "seed-a")
        assert s1 == s2, "shuffle is not deterministic for one seed"
        assert rep.marginals(s1) == rep.marginals(b1), "shuffle changes the marginals"
        assert any(rep.shuffle(b1, "seed-%d" % i) != b1 for i in range(20)), "shuffle never changes the store"
        shs = [rep.shuffle(b1, "seed-%d" % i) for i in range(20)]
        assert all(rep.marginals(x) == rep.marginals(b1) for x in shs), "shuffle changes the marginals"
        assert any(rep.joints(x) != rep.joints(b1) for x in shs), "shuffle never changes a claimed joint"
        moved = sum(rep.moved_fraction(b1, x) for x in shs) / len(shs)
        assert rep.moved_fraction(b1, b1) == 0
        _jail_check(rep, full, b1, d)
        h = rep.schema_sha256()
        assert isinstance(h, str) and len(h) == 64, "schema_sha256"
        return {"representation": rep.NAME, "schema_sha256": h, "claims_sha256": rep.claims_sha256(),
                "claims": rep.CLAIMS, "moved_fraction_mean": round(moved, 4), "spaces": n_spaces, "ok": True}

    finally:
        shutil.rmtree(d)


def _jail_check(rep, log, built, d):
    """CF condition 1: the builder file alone, keyless, env -i, python3 -I, byte-identical; --claims as declared."""
    j = tempfile.mkdtemp(dir=d)
    b = os.path.join(j, "builder")
    shutil.copyfile(rep.BUILDER_FILE, b)
    shutil.copyfile(log, os.path.join(j, "log"))

    def run(args):
        r = subprocess.run(["env", "-i", "PATH=/usr/bin:/bin", "python3", "-I", "-B", b] + args, cwd=j,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300, check=False)
        assert r.returncode == 0, "the builder file failed in the jail: %s" % r.stderr.decode()[-300:]
        return r.stdout
    run(["--log", os.path.join(j, "log"), "--out", os.path.join(j, "out")])
    with open(os.path.join(j, "out"), "rb") as f:
        assert f.read() == built, "the builder file in the jail is not byte-identical to build()"
    run(["--shuffle-seed", "seed-a", "--in", os.path.join(j, "out"), "--out", os.path.join(j, "sh")])
    with open(os.path.join(j, "sh"), "rb") as f:
        assert f.read() == rep.shuffle(built, "seed-a"), "the builder's --shuffle-seed step differs from shuffle()"
    for src in ("out", "sh"):
        run(["--marginals", "--in", os.path.join(j, src), "--out", os.path.join(j, src + ".m")])
        with open(os.path.join(j, src), "rb") as f, open(os.path.join(j, src + ".m"), "rb") as g:
            sb = f.read()
            assert json.loads(g.read()) == {"marginals": rep.marginals(sb), "joints": rep.joints(sb)}, \
                "the builder's --marginals step differs from marginals() and joints()"
    line, h = run(["--claims"]).decode().split("\n")[:2]
    assert json.loads(line) == rep.CLAIMS and h == rep.claims_sha256(), "--claims differs from CLAIMS"


def self_test():
    r = check(get("kentries/1"))
    assert r["ok"] and r["schema_sha256"] == KB.schema_sha256()
    r = check(get("kjoint/1"))
    assert r["ok"] and r["schema_sha256"] == KJ.schema_sha256()
    r = check(get("plib/1"))
    assert r["ok"] and r["schema_sha256"] == PL.schema_sha256()

    class Broken(KEntries1):
        NAME = "broken/1"

        @staticmethod
        def shuffle(store_bytes, seed):  # a shuffle that moves the vrule too: marginals must catch it
            s = json.loads(store_bytes)
            vs = [e["vrule"] for e in s["entries"]][::-1]
            es = [dict(e, vrule=v, kind="set-hi") for e, v in zip(s["entries"], vs)]
            return KB.encode(es, {k: v for k, v in s.items() if k not in ("entries", "counts", "n_entries",
                                                                            "schema_sha256")})
    try:
        check(Broken, n_spaces=5)
        raise SystemExit("a marginal-changing shuffle passed the check")
    except AssertionError as e:
        assert "marginals" in str(e), e
    class Inert(KEntries1):
        NAME = "inert/1"

        @staticmethod
        def store_order(cands, store):  # treats every store as empty: entry count > 0 but COLD
            return list(range(len(cands)))
    try:
        check(Inert, n_spaces=5)
        raise SystemExit("a store order that ignores its entries passed the check")
    except AssertionError as e:
        assert "emptiness" in str(e), e
    try:
        get("nope/1")
        raise SystemExit("an unknown representation must be refused")
    except KeyError:
        pass
    print("representations self-test: ok (kentries/1, kjoint/1 and plib/1 conform; a marginal-changing shuffle and an entry-blind order are caught)")


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    if a == ["--self-test"]:
        self_test()
        return 0
    if len(a) == 2 and a[0] == "--check":
        print(json.dumps(check(get(a[1])), sort_keys=True))
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
