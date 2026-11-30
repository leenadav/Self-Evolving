#!/usr/bin/env python3
"""Primitive sets and the chain-assembly rule for E-CUM (clarification of PREREG_E_CUM section 2 rev 5; see CLARIFICATION_PRIMITIVE_SET.md).
Python 3.9 syntax, standard library only. It imports the FROZEN labeller (research/falsification/mf9_label.py, sha256 d37294a9...) and never edits it.

  primset(engine_src, oracle_src) -> {"level": ..., "forms": sorted list of hashes, "ops": sorted list}  the task's declared primitive set
  assemble(tasks, k_target)       -> the fixed greedy assembly (cycles of 32), see below
  python3 -I -B primset.py --self-test

PRIMITIVE SET P(t) = { H(FORM(l)) : l a line of a level-deciding hunk side, FORM(l) in no line of the other source }  U  { "op:" + c : c in new_ops }.
This is exactly the set whose size mf9_label.py reports as `productions` (the self-test checks len(P) == productions on its own cases and
on 200 metamorphic variants). H = sha256 of the FORM text, first 16 hex digits, so the key holder can export sets without exporting source lines.
"""
import hashlib, importlib.util, os, sys, difflib, random

_HERE = os.path.dirname(os.path.abspath(__file__))
_MF9 = os.path.join(_HERE, "..", "..", "..", "falsification", "mf9_label.py")
MF9_SHA256 = "d37294a9c9fd882d408fc8e12adf1d61ba0401b00fa71aed2fa194ff9c1f4822"

def load_mf9(path=_MF9):
    data = open(path, "rb").read()
    if hashlib.sha256(data).hexdigest() != MF9_SHA256:
        raise SystemExit("mf9_label.py is not the frozen d37294a9...")
    spec = importlib.util.spec_from_file_location("mf9_label_frozen", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

def h(form):
    return hashlib.sha256(form.encode()).hexdigest()[:16]

def primset(engine_src, oracle_src, mf9=None):
    """The same walk as mf9_label.label(), returning the set instead of its size (a copy of the production rule, checked against label())."""
    m = mf9 or load_mf9()
    el, ol = m.lines_of(engine_src), m.lines_of(oracle_src)
    if el == ol:
        return {"level": "none", "forms": [], "ops": []}
    cn = m.class_nodes(oracle_src); eo, oo = m.opclasses(engine_src), {c for c, _ in cn}; new_ops = oo - eo
    eforms = {m.form(l) for l in el if l.strip()}; oforms = {m.form(l) for l in ol if l.strip()}
    sm = difflib.SequenceMatcher(None, el, ol, autojunk=False); prod = set(); levels = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal": continue
        E = el[i1:i2]; O = ol[j1:j2]
        has_new = any(c in new_ops and j1 + 1 <= ln <= j2 for c, ln in cn)
        if new_ops and has_new: lv = 4; prod |= {m.form(l) for l in O if m.form(l) not in eforms}
        elif O and E and len(O) == len(E) and all(m.form(a) == m.form(b) for a, b in zip(O, E)): lv = 1
        elif (not E and O and all(m.form(l) in eforms for l in O if l.strip())) or (not O and E and all(m.form(l) in oforms for l in E if l.strip())): lv = 2
        else: lv = 3; prod |= {m.form(l) for l in (O or E) if l.strip() and m.form(l) not in (eforms if O else oforms)}
        levels.append(lv)
    return {"level": "L%d" % max(levels), "forms": sorted(h(f) for f in prod), "ops": sorted(new_ops)}

def pset(rec):
    return set(rec["forms"]) | {"op:" + c for c in rec["ops"]}

def order_key(task_id):
    """The fixed order: sha256 of the task id (never of any content), ascending."""
    return hashlib.sha256(task_id.encode()).hexdigest()

def assemble(tasks, cycle=32, k_max=6):
    """tasks: {task_id: {"P": set, "ids": set}}  (P = declared primitive set; ids = the task's MF4 id values: engine hash, gap id, site id, hidden-set id).
    Units: tasks that share any MF4 id value form one unit (connected components), and a unit enters a cycle whole; a unit larger than a cycle is dropped.
    Cycle 1: the `cycle` units (by order_key of the unit's least task id) with the most primitive-sharing partners (degree, ties by order_key), filled by
    whole units up to exactly `cycle` tasks.  Cycle j > 1: scan the unassigned units in order_key order; take a unit only if EVERY task in it shares a
    primitive with some task of an EARLIER cycle (never the same cycle); stop at exactly `cycle` tasks. If fewer than `cycle` qualify, the chain ends: K = j - 1.
    Returns {"cycles": [[task ids]], "K": K, "shared": per task the sorted primitives it shares with earlier cycles}.  Greedy, not claimed optimal."""
    ids = sorted(tasks, key=order_key)
    parent = {t: t for t in ids}
    def find(x):
        while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    byid = {}
    for t in ids:
        for v in tasks[t]["ids"]:
            if v in byid: parent[find(t)] = find(byid[v])
            else: byid[v] = t
    comp = {}
    for t in ids: comp.setdefault(find(t), []).append(t)
    units = sorted((sorted(v, key=order_key) for v in comp.values() if len(v) <= cycle), key=lambda u: order_key(u[0]))
    deg = {}
    for t in ids:
        deg[t] = sum(1 for u in ids if u != t and tasks[t]["P"] & tasks[u]["P"])
    def udeg(u): return sum(deg[t] for t in u)
    cycles = []; used = set()
    first = []; n = 0
    for u in sorted(units, key=lambda u: (-udeg(u), order_key(u[0]))):
        if n + len(u) <= cycle: first.append(u); n += len(u)
        if n == cycle: break
    if n < cycle:
        return {"cycles": [], "K": 0, "shared": {}}
    cycles.append([t for u in first for t in u]); used |= set(cycles[0])
    earlier = set().union(*[tasks[t]["P"] for t in cycles[0]])
    shared = {}
    while len(cycles) < k_max:
        nxt = []; n = 0
        for u in units:
            if any(t in used for t in u): continue
            if all(tasks[t]["P"] & earlier for t in u) and n + len(u) <= cycle:
                nxt.append(u); n += len(u)
            if n == cycle: break
        if n < cycle: break
        c = [t for u in nxt for t in u]
        for t in c: shared[t] = sorted(tasks[t]["P"] & earlier)
        cycles.append(c); used |= set(c); earlier |= set().union(*[tasks[t]["P"] for t in c])
    return {"cycles": cycles, "K": len(cycles), "shared": shared}

def self_test():
    m = load_mf9()
    base = "def classify(m):\n    if len(m) < 2:\n        return 'unknown'\n    if m[0] == 1:\n        return 'a'\n    if m[0] == 2 and m[1] == 3:\n        return 'b'\n    return 'unknown'\n"
    e2 = "def classify(m):\n    if len(m) + 1 == 6 and m[0] == 1:\n        return 'a'\n    if m[0] == 2:\n        return 'b'\n    if (m[1] & 15) == 3:\n        return 'd'\n    return 'unknown'\n"
    cases = [(base, base.replace("m[0] == 1", "m[0] == 7")), (e2, e2.replace("    return 'unknown'", "    if len(m) + 1 == 8 and m[0] == 3:\n        return 'c'\n    return 'unknown'")),
             (e2, e2.replace("    return 'unknown'", "    if (m[1] & 15) == m[0] + 1:\n        return 'c'\n    return 'unknown'")), (e2, e2.replace("    return 'unknown'", "    if sum(m[2:]) % 256 == m[1]:\n        return 'c'\n    return 'unknown'")), (base, base)]
    rng = random.Random(7); extra = ["    if m[1] <= 5:\n        return 'z'\n", "    if not m[1]:\n        return 'z'\n", "    if m[1] + %d == 5:\n        return 'z'\n", "    if (m[1] & %d) == m[0]:\n        return 'z'\n"]
    for _ in range(200):
        s = rng.choice(extra); s = s % rng.randint(1, 99) if "%d" in s else s
        cases.append((e2, e2.replace("    return 'unknown'", s + "    return 'unknown'")))
    for e, o in cases:
        r = primset(e, o, m)
        assert len(pset(r)) == m.label(e, o)["productions"], (len(pset(r)), m.label(e, o))
    # assembly: determinism, the sharing rule, MF4 units, a task with an empty set cannot enter cycle 2
    T = {}
    for i in range(300):
        T["t%03d" % i] = {"P": {"p%d" % (i % 7), "q%d" % (i % 11)} if i % 10 else set(), "ids": {"e%d" % i, "g%d" % i}}
    a1 = assemble(T); a2 = assemble(dict(reversed(list(T.items()))))
    assert a1 == a2, "order dependence"
    assert a1["K"] >= 4 and all(len(c) == 32 for c in a1["cycles"])
    seen = set()
    for j, c in enumerate(a1["cycles"]):
        if j > 0:
            earlier = set().union(*[T[t]["P"] for cc in a1["cycles"][:j] for t in cc])
            assert all(T[t]["P"] & earlier for t in c)
        assert not (set(c) & seen); seen |= set(c)
    T["t001"]["ids"].add("e002")                       # two tasks sharing an MF4 id land in one cycle
    a3 = assemble(T); cyc = {t: j for j, c in enumerate(a3["cycles"]) for t in c}
    assert ("t001" not in cyc) or ("t002" not in cyc) or cyc["t001"] == cyc["t002"]
    print("primset self-test ok: %d cases, K=%d on the synthetic set" % (len(cases), a1["K"]))

if __name__ == "__main__":
    if "--self-test" in sys.argv: self_test(); sys.exit(0)
    print(__doc__)
