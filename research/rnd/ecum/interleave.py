"""E-CUM production interleave: the order in which the arm checks a task's candidates, given the store.

  import interleave as IL
  order = IL.arm_order(cands, store_bytes)            # what the SELF, SHUFFLED, IRRELEVANT and ORACLE arms check
  python3 -B interleave.py --self-test

- cands is the task's candidate list in the COLD order (the T-space builder's own order, as FRESH and A0 check it).
  Each candidate is a dict with "template" ("s<key>.<kind>"), "site", "vrule" and "off".
- The store's order sorts the candidates by descending score under the store's counts, with ties kept in COLD order.
- The interleave is **store-first at w = 1/2 (W, frozen)**: positions 1, 3, 5, ... take the next untaken candidate in
  the store's order, and positions 2, 4, 6, ... take the next untaken candidate in the COLD order.

**The guard.** A candidate at COLD position p is checked at position ≤ 2p, whatever the store holds. By position 2p
the COLD side has made p picks, each the first untaken COLD candidate, so the first p COLD candidates are all taken.
So the arm's log2 cost is at most 1 bit above COLD on every task, which is the worst case the harm stop is set
against (PREREG_E_CUM §5). The self-test checks the bound on random stores and spaces.

**Score.** With the store's factorised counts and alpha = 1, as in kentries/1:

    s(c) = (n_t + 1)/(N + V_t) · (n_v|k + 1)/(N_k + V_v|k) · (n_o + 1)/(N + V_o)

Here n is a count from the store and N a total. The vocabulary sizes V are taken from the task's own candidate list,
so each one is the number of distinct values that factor takes in this task's space. An empty store gives every
candidate the same score, so the order is COLD exactly. That makes FRESH the same arm with an empty store.

**FRESH, as the harness defines it (harness.py, solver.py).** FRESH = the COLD order checked directly (never
through the store path). The harness hands FRESH empty store bytes, and arm_order(cands, b"") returns
list(range(len(cands))) at once, before any store is parsed, scored or interleaved. Its cost is the COLD position of
the first dev accept. A store that parses but holds no entries (empty counts, as SELF's at cycle 1) does go through
the store path. There, the explicit branch in scores() gives every candidate the same score, and the interleave of
two identical orders is that order, so it is also COLD exactly and bit-identical to FRESH. That is the harm stop's
condition (i), PREREG_E_CUM §5. The self-test checks it on 400 random spaces whose keys have different vocabulary
sizes."""
import json
import random
import sys

W = 0.5  # frozen: store-first, one store pick then one COLD pick


def _key_kind(template):
    key, kind = template[1:].split(".", 1)
    return key, kind


def scores(cands, store):
    c = store.get("counts", {}) if store else {}
    ct, cv, co = c.get("template", {}), c.get("vrule_given_shape", {}), c.get("off", {})
    n_all = sum(ct.values())
    if n_all == 0:
        # An empty store (no store, or one with no entries) scores every candidate the same, so the order is COLD
        # exactly. Without this branch the add-one smoothing would still rank by the task's own vocabulary sizes V.
        return [1.0] * len(cands)
    vt = len({x["template"] for x in cands}) or 1
    vo = len({str(x["off"]) for x in cands}) or 1
    vv = {}
    for x in cands:
        vv.setdefault(_key_kind(x["template"])[0], set()).add(x["vrule"])
    out = []
    for x in cands:
        k = _key_kind(x["template"])[0]
        ck = cv.get(k, {})
        nk = sum(ck.values())
        s = ((ct.get(x["template"], 0) + 1.0) / (n_all + vt)
             * (ck.get(x["vrule"], 0) + 1.0) / (nk + len(vv[k]))
             * (co.get(str(x["off"]), 0) + 1.0) / (n_all + vo))
        out.append(s)
    return out


def store_order(cands, store):
    """Indices into cands, by descending score, ties in COLD order."""
    s = scores(cands, store)
    return sorted(range(len(cands)), key=lambda i: (-s[i], i))


def interleave(cold, prior):
    """Store-first alternation of two orders of the same indices; each index appears once."""
    taken, out = set(), []
    a = b = 0
    n = len(cold)
    turn = 0
    while len(out) < n:
        src_prior = turn % 2 == 0  # W = 1/2, store first
        if src_prior:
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


def arm_order(cands, store_bytes=None):
    """The production order: candidate indices the arm checks, in order."""
    if not store_bytes:
        return list(range(len(cands)))  # FRESH: the COLD order directly, never through the store path
    return interleave(list(range(len(cands))), store_order(cands, json.loads(store_bytes)))


def _random_space(rng):
    cands = []
    for key in range(1, rng.randint(2, 5)):
        for kind in rng.sample(["set-hi", "set-lo", "add-literal", "mask-both", "drop-atom"], rng.randint(1, 3)):
            for site in range(rng.randint(1, 3)):
                for vrule in rng.sample(["v-next", "v-common", "v-mode", "v-sibling"], rng.randint(1, 3)):
                    for off in range(rng.randint(1, 3)):
                        cands.append({"template": "s%d.%s" % (key, kind), "site": "k%d.r%d" % (key, site),
                                      "vrule": vrule, "off": str(off)})
    return cands


def _random_store(rng, cands):
    pick = [rng.choice(cands) for _ in range(rng.randint(0, 30))]
    c = {"template": {}, "vrule_given_shape": {}, "off": {}}
    for x in pick:
        k = _key_kind(x["template"])[0]
        c["template"][x["template"]] = c["template"].get(x["template"], 0) + 1
        c["vrule_given_shape"].setdefault(k, {})
        c["vrule_given_shape"][k][x["vrule"]] = c["vrule_given_shape"][k].get(x["vrule"], 0) + 1
        c["off"][x["off"]] = c["off"].get(x["off"], 0) + 1
    return json.dumps({"counts": c}).encode()


def self_test():
    rng = random.Random("ecum-interleave-selftest")
    worst = 0.0
    for _ in range(400):
        cands = _random_space(rng)
        order = arm_order(cands, _random_store(rng, cands))
        assert sorted(order) == list(range(len(cands)))  # a permutation: every candidate checked once
        pos = {c: i + 1 for i, c in enumerate(order)}
        for p in range(1, len(cands) + 1):
            assert pos[p - 1] <= 2 * p, (p, pos[p - 1])  # the guard: COLD position p -> arm position <= 2p
            worst = max(worst, pos[p - 1] / p)
    assert worst <= 2.0
    for _ in range(400):  # empty store: exactly COLD, on spaces whose keys have different vocabulary sizes
        cands = _random_space(rng)
        for st in (None, b"", json.dumps({"counts": {"template": {}, "vrule_given_shape": {}, "off": {}}}).encode(),
                   json.dumps({"counts": {}, "entries": [], "n_entries": 0}).encode()):
            assert arm_order(cands, st) == list(range(len(cands)))
    # the regression found by the #261 audit: two keys with 1 and 3 value rules gave two empty-store scores
    two = [{"template": "s1.set-hi", "site": "a", "vrule": v, "off": "0"} for v in ("v-next", "v-mode", "v-common")]
    two = two + [{"template": "s2.set-lo", "site": "b", "vrule": "v-next", "off": "0"}]
    assert len(set(scores(two, None))) == 1 and arm_order(two, None) == [0, 1, 2, 3]
    cands = _random_space(rng)
    assert arm_order(cands, json.dumps({"counts": {"template": {}, "vrule_given_shape": {}, "off": {}}}).encode()) \
        == list(range(len(cands)))
    # a store that favours one template puts that template's first candidate first, and COLD's first second
    t = cands[-1]["template"]
    st = json.dumps({"counts": {"template": {t: 9}, "vrule_given_shape": {}, "off": {}}}).encode()
    o = arm_order(cands, st)
    assert cands[o[0]]["template"] == t and (o[1] == 0 or cands[0]["template"] == t)
    assert interleave([0, 1, 2, 3], [3, 2, 1, 0]) == [3, 0, 2, 1]
    print("interleave self-test: ok (worst position ratio %.2f over 400 random spaces)" % worst)


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        print(__doc__)
