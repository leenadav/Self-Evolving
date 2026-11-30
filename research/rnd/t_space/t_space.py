"""T-space builder (PREREG_E_CUM section 3): the M3 generator's space() construction, with its three T-native inputs
made explicit, emitting the `proposer-space/1` schema that A0 already consumes.

  python3 -B t_space.py --self-test
  python3 -B t_space.py --adapter ADAPTER.py --task DIR --out space.json     (once T's public adapter exists)

The construction is `m3_bundle.Task.space()`, unchanged in logic:
- one template per (site key, edit kind), text "{site} <kind> {vrule} {off}";
- the site slot holds every site with that key, tagged shape, kind and kind@key;
- the vrule slot holds the key's admissible value rules, in the declared rule order;
- the off slot holds the first v offsets, where v is the largest count that keeps the space within [lo, hi] candidates
  (default [1000, 20000]), never above the offset list's length.

The three T-native inputs, supplied by an adapter (a module with these three functions), read only from T's public
documentation and the public demo pool, never the sealed generator:
- sites(task_dir) -> [{"id": str, "key": int|str}]: the site enumerator;
- table() -> {"admissible": {key: [[kind, vrule], ...]}, "vrule_order": [vrule, ...]}: the admissible triples;
- offsets() -> [int, ...]: the offset list.

The self-test rebuilds, from the M3 generator's own three inputs, the exact space that the generator's space()
emits, on development draws, so the port is checked byte for byte against the original."""
import argparse
import collections
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(os.path.dirname(os.path.dirname(HERE)), "engineering", "m3_generator")

LO, HI = 1000, 20000
INITIAL_WEIGHTS = {"tag:kind:add-literal": 4.0, "tag:vrule:v-next": 2.0}  # A0's M3 defaults; an adapter may override


def n_values(sites, admissible, n_offsets, lo=LO, hi=HI):
    total = sum(len(admissible[s["key"]]) for s in sites)
    if total == 0:
        return 0, 0
    v = max(1, -(-lo // total))
    while total * v > hi and v > 1:
        v -= 1
    return min(v, n_offsets), total


def build(sites, admissible, vrule_order, offsets, initial_weights=None, lo=LO, hi=HI, max_checks=20000):
    """The proposer-space/1 document for one task."""
    adm = {k: [tuple(x) for x in v] for k, v in admissible.items()}
    unknown = sorted({str(s["key"]) for s in sites if s["key"] not in adm})
    if unknown:
        raise ValueError("sites with no admissible row: keys %s" % ", ".join(unknown))
    v, _ = n_values(sites, adm, len(offsets), lo, hi)
    offs = [str(o) for o in offsets[:v]]
    by = collections.OrderedDict()
    for s in sites:
        by.setdefault(s["key"], []).append(s)
    templates = []
    for key, ss in by.items():
        rows = adm[key]
        kinds = list(collections.OrderedDict.fromkeys(k for k, _ in rows))
        vrs = sorted({r for _, r in rows}, key=vrule_order.index)
        for k in kinds:
            templates.append({"id": "s%s.%s" % (key, k), "text": "{site} %s {vrule} {off}" % k,
                              "slots": {"site": [{"v": s["id"], "tags": ["shape:%s" % key, "kind:%s" % k,
                                                                         "ks:%s@%s" % (k, key)]} for s in ss],
                                        "vrule": [{"v": r, "tags": ["vrule:%s" % r, "vs:%s@%s" % (r, key)]}
                                                  for r in vrs],
                                        "off": offs}})
    return {"schema": "proposer-space/1", "submit": True, "max_checks": max_checks,
            "initial_weights": dict(INITIAL_WEIGHTS if initial_weights is None else initial_weights),
            "templates": templates}


def size(space):
    n = 0
    for t in space["templates"]:
        s = t["slots"]
        n += len(s["site"]) * len(s["vrule"]) * len(s["off"])
    return n


def in_space(space, candidate):
    """True when a candidate text '<site> <kind> <vrule> <off>' is one of the space's candidates (MF6's static rule)."""
    try:
        sid, kind, vrule, off = candidate.split()
    except ValueError:
        return False
    for t in space["templates"]:
        if t["text"].split()[1] != kind:
            continue
        s = t["slots"]
        if (any(x["v"] == sid for x in s["site"]) and any(x["v"] == vrule for x in s["vrule"]) and off in s["off"]):
            return True
    return False


def load_adapter(path):
    sp = importlib.util.spec_from_file_location("t_adapter", path)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    for fn in ("sites", "table", "offsets"):
        if not callable(getattr(m, fn, None)):
            raise SystemExit("adapter lacks %s()" % fn)
    return m


def self_test(n=60):
    sys.path.insert(0, GEN)
    import generate as G
    import m3_bundle as B
    import m3_common as C
    import m3_task as T
    order = ["v-spec", "v-next", "v-sibling", "v-mode", "v-extreme", "v-doc"]
    checked = 0
    for c in ("E1", "E2", "E3", "E4", "E5"):
        for st in (1, 2, 3):
            for i in range(1, 9):
                try:
                    task = G.draw(c, st, i, 5, "D")
                except Exception:
                    continue
                sites = [{"id": s["id"], "key": s["key"]} for s in T.sites_of(task.mT)]
                keys = {s["key"] for s in sites}
                adm = {k: [list(x) for x in C.admissible(k)] for k in keys}
                mine = build(sites, adm, order, list(B.OFFSETS))
                ref = task.space()
                assert json.dumps(mine, sort_keys=True) == json.dumps(ref, sort_keys=True), (c, st, i)
                checked += 1
                if checked >= n:
                    break
    assert checked >= 30, checked
    # MF6 membership and a refusal
    sp = build([{"id": "a", "key": 1}, {"id": "b", "key": 1}], {1: [["k1", "r1"], ["k2", "r1"]]}, ["r1"], [0, 1, -1])
    assert size(sp) == 2 * 2 * 1 * 3 and in_space(sp, "a k2 r1 -1") and not in_space(sp, "a k3 r1 0")
    assert not in_space(sp, "a k1 r1 7") and not in_space(sp, "garbage")
    try:
        build([{"id": "a", "key": 9}], {1: []}, [], [0])
        raise AssertionError("an unknown key must be refused")
    except ValueError:
        pass
    print("t_space self-test: ok (%d M3 draws byte-identical to m3_bundle.space())" % checked)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--adapter")
    ap.add_argument("--task")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    m = load_adapter(a.adapter)
    tab = m.table()
    sp = build(m.sites(a.task), tab["admissible"], tab["vrule_order"], m.offsets(), tab.get("initial_weights"))
    with open(a.out, "w") as f:
        json.dump(sp, f, indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
