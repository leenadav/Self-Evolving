"""Plant primitives on the FIX side. A task has labels, each with a rule: fixed base forms plus SITE forms. At a site the oracle holds the fix form and the shown engine holds the pre-fix form.
Pre-fix forms are always literal comparisons (`T == K`, `(T & M) == K`, `T < K`), the same shapes that primitive-free tasks show; so the shown engine carries no relation text (rule (b)).
One primitive per site, never two at one site (Theorist, 30 Nov). Offsets, widths and constants come from the task's own seeded draw; tasks sharing a pid share nothing else."""
import hashlib
import errors as E
import random

import engine_model as EM

LABEL_POOL = ["ochre", "indigo", "dune", "umber", "sable", "cobalt", "russet", "fawn", "ivory", "teal"]
MASKS = [0x0f, 0x3c, 0xf0, 0x7e]


def _rng(*parts):
    return random.Random("taskgen2:" + ":".join(str(p) for p in parts))


class Alloc:
    """Byte allocator for the body of one rule's message (offsets from 8); a random gap before each take keeps offsets from marking a primitive."""
    def __init__(self, L, start=8):
        self.L, self.cur = L, start

    def take(self, n, rng):
        self.cur += rng.randrange(0, 3)
        o = self.cur
        E.require(o + n <= self.L, "message too short for the planned forms", E.PlanRefusal)
        self.cur += n
        return o


def literal_site(rng, al):
    """A primitive-free gap: oracle form and engine form have the same SHAPE and different constants. Returns (oracle_form, engine_form)."""
    shape = rng.choice(["eq1", "eq2", "mask", "lt"])
    if shape == "eq1":
        o = al.take(1, rng); a, b = rng.sample(range(256), 2)
        return dict(t="eq", o=o, w=1, k=a), dict(t="eq", o=o, w=1, k=b)
    if shape == "eq2":
        o = al.take(2, rng); a, b = rng.sample(range(1, 65536), 2)
        return dict(t="eq", o=o, w=2, k=a), dict(t="eq", o=o, w=2, k=b)
    if shape == "mask":
        o = al.take(1, rng); mk = rng.choice(MASKS); a, b = rng.sample([v for v in range(256) if v & ~mk == 0], 2)
        return dict(t="eq", o=o, w=1, k=a, mask=mk), dict(t="eq", o=o, w=1, k=b, mask=mk)
    o = al.take(1, rng); a = rng.randrange(20, 256); b = rng.randrange(2, a // 2 + 1)   # engine bound below the oracle's, so oracle witnesses disagree on a real share
    return dict(t="lt", o=o, k=a), dict(t="lt", o=o, k=b)


def primitive_site(entry, rng, al, L):
    """Instantiate one V entry at a fresh site: (oracle rel form, engine pre-fix literal form). Offsets, constants, mask and the sum range are this task's draw."""
    k, fw = entry["atom_kind"], entry["field_widths"]
    if k == "feq":
        w = fw[0]; o = al.take(w, rng); ob = al.take(w, rng)
        f = dict(t="rel", atom=k, o=o, w=w, ob=ob)
        e = dict(t="eq", o=o, w=w, k=rng.randrange(1, 256 if w == 1 else 65536))
    elif k == "lenrel":
        o = al.take(2, rng); c = rng.randrange(0, 12)
        f = dict(t="rel", atom=k, o=o, w=2, c=c)
        e = dict(t="eq", o=o, w=2, k=rng.choice([v for v in rng.sample(range(1, 65536), 8) if v != L - c]))   # a wrong literal drawn from the whole range, NOT near L - c (a reader comparing it with the probe lengths would get the kind)
    elif k == "sum8":
        ob = al.take(rng.randrange(3, 6), rng); oe = al.cur; o = al.take(1, rng)
        f = dict(t="rel", atom=k, o=o, w=1, ob=ob, oe=oe)
        e = dict(t="eq", o=o, w=1, k=rng.randrange(256))
    elif k == "mask_eq":
        o = al.take(1, rng); ob = al.take(1, rng); mk = rng.choice(MASKS)
        f = dict(t="rel", atom=k, o=o, w=1, ob=ob, mask=mk)
        e = dict(t="eq", o=o, w=1, k=rng.choice([v for v in range(256) if v & ~mk == 0]), mask=mk)
    elif k == "lt_field":
        o = al.take(1, rng); ob = al.take(1, rng)
        f = dict(t="rel", atom=k, o=o, w=1, ob=ob)
        e = dict(t="lt", o=o, k=rng.randrange(2, 40))   # R is uniform in 1..255 on witnesses, so T >= K (a disagreement) is common
    elif k == "parity":   # tier S, outside the rev 6 vocabulary: k = len(field_widths) single-byte fields, XOR of their bit 0 equals c
        n = len(fw)
        o = al.take(1, rng); srcs = [al.take(1, rng) for _ in range(n - 1)]
        f = dict(t="rel", atom=k, o=o, w=1, srcs=srcs, c=rng.randrange(2))
        e = dict(t="eq", o=o, w=1, k=rng.randrange(256))
    else:
        raise ValueError(k)
    return f, e


def make_task(seed, vocab, pids, n_labels=3, L=None, n_plain=None, parity_free=False, pad_rules=False):
    """pids: the declared primitive ids to plant, one per site, in order. Sites are spread over the labels' rules round-robin. n_plain primitive-free literal gaps are added
    (default: one if pids is empty, else none). Returns a dict with the engine and oracle sources, the rules and the site list."""
    rng = _rng("task", seed)
    by_pid = {e["pid"]: e for e in vocab}
    L = L or rng.randrange(40, 49)
    labels = rng.sample(LABEL_POOL, n_labels)
    n_plain = (1 if not pids else 0) if n_plain is None else n_plain
    plan = [("prim", p) for p in pids] + [("plain", None)] * n_plain
    rules_o, rules_e, cursors, sites, site_ids = [], [], [8] * n_labels, [], []
    for lab in labels:
        base = [dict(t="eq", o=0, w=2, k=rng.randrange(1, 65536)), dict(t="eq", o=2, w=2, k=rng.randrange(1, 65536)),
                (dict(t="eq", o=4, w=2, k=rng.randrange(1, 65536)) if pad_rules else dict(t="lenfield", o=4)),   # pad_rules: no atom is shared in form across rules (a shared length-field line has one truth rate in every rule and is always the top-rate line)
                dict(t="in", o=6, w=1, ks=sorted(rng.sample(range(256), 3)))]
        rules_o.append((lab, list(base))); rules_e.append((lab, list(base)))
    rule_perm = rng.sample(range(n_labels), n_labels) if pad_rules else list(range(n_labels))   # pad_rules: which rule receives the first site is random, so the gap line's position in the source is not fixed
    for j, (kind, pid) in enumerate(plan):
        i = rule_perm[j % n_labels]
        al = Alloc(L, cursors[i])
        f, e = primitive_site(by_pid[pid], rng, al, L) if kind == "prim" else literal_site(rng, al)
        cursors[i] = al.cur
        rules_o[i][1].append(f); rules_e[i][1].append(e)
        sites.append({"label": labels[i], "pid": pid, "site": j})
        site_ids.append({"label": labels[i], "fix_sha": hashlib.sha256((EM.src(f) + "|" + EM.src(e)).encode()).hexdigest()[:16], "edit": "relation replaced by a literal" if kind == "prim" else "literal changed"})
    if pad_rules:   # every rule gets the same number of atoms: a rule with fewer atoms than the longest gets a CORRECT literal atom (engine = oracle) of the literal-gap shape distribution, so no rule is distinguished by its atom count
        kmax = max(len(r[1]) for r in rules_o)
        g = max(cursors)   # padding atoms read bytes that no other atom of ANY rule reads (a shared cursor beyond every site), so planting a marker on the gap line cannot move another line's truth
        for i in range(n_labels):
            while len(rules_o[i][1]) < kmax:
                al = Alloc(L, g)
                f, _ = literal_site(rng, al)
                g = al.cur
                rules_o[i][1].append(f); rules_e[i][1].append(dict(f))
    if pad_rules:   # the atoms of each rule are put in a random order (the same order in engine and oracle: a conjunction is order-free), so the gap line's index is uniform among the rule's lines
        for i in range(n_labels):
            pm = rng.sample(range(len(rules_o[i][1])), len(rules_o[i][1]))
            rules_o[i] = (rules_o[i][0], [rules_o[i][1][k] for k in pm]); rules_e[i] = (rules_e[i][0], [rules_e[i][1][k] for k in pm])
    out = {"seed": seed, "L": L, "labels": labels, "sites": sites, "site_ids": site_ids, "rules_oracle": rules_o, "rules_engine": rules_e,
           "oracle_src": EM.render(rules_o, labels), "engine_src": EM.render(rules_e, labels)}
    if parity_free:
        out["parity_free"] = True   # tier S: witnesses leave the parity bits as coin flips (probes.py passes it on); absent for every rev 6 task
    return out
