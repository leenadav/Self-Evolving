"""Probes in the public style: {"hex","label"} lines with provenance tags pos:<label>, mut:<label>, rand, rand_prefixed, splice. The tag distribution and the order are the same for every task,
whatever it plants (the tags are not allowed to carry the primitive); only if a part has fewer than MIN_DISAGREE disagreeing probes are extra pos witnesses of the SITE rules appended (the only
place where the primitive's rule shapes the set, and then only through which label is witnessed), up to a cap, and the part fails loudly if it still has too few."""
import random
import errors as E

import engine_model as EM

MIN_DISAGREE = 6
N_SITE = 12
MAX_EXTRA = 60
BOUNDARY = (0x00, 0x01, 0x02, 0x7f, 0x80, 0x81, 0xfe, 0xff)


def _witness(task, i, rng):
    free = task.get("parity_free", False)
    if free and "parity_agree_share" in task:   # tier S graded control: this fraction of witnesses is agreement-conditioned (the old leak)
        free = rng.random() >= task["parity_agree_share"]
    return EM.build_witness(task["rules_oracle"][i][1], task["L"], rng, free_parity=free)


def _witness_engine(task, i, rng):
    """A witness of the SHOWN engine's rule i (every atom of the engine's conjunction holds, the broken atom of a gap rule included)."""
    free = task.get("parity_free", False)
    if free and "parity_agree_share" in task:
        free = rng.random() >= task["parity_agree_share"]
    return EM.build_witness(task["rules_engine"][i][1], task["L"], rng, free_parity=free)


def _near_miss(task, i, j, rng, tries=60):
    """A witness on which atom j of rule i's ENGINE conjunction is false and (when atom j is a gap atom, engine != oracle there) the oracle's atom holds, i.e. a witness that
    satisfies the rest of the rule and violates atom j: for an ordinary atom it is the engine's rule without j with j violated; for a gap atom it is the ORACLE's whole rule with the shown (broken) atom violated.
    The violation is made by re-drawing the atom's own free bytes (bytes no other atom of the base rule reads) until it is false.
    Every atom of every rule gets the same number of them, so no atom is less often true than another by construction."""
    fe, fo = task["rules_engine"][i][1], task["rules_oracle"][i][1]
    free_parity = task.get("parity_free", False)
    base = fo if fe[j] != fo[j] else fe[:j] + fe[j + 1:]
    m = bytearray(EM.build_witness(base, task["L"], rng, free_parity=free_parity))
    used = set()
    for f in base:
        used.update(_atom_positions(f))
    free = [p for p in _atom_positions(fe[j]) if p not in used and p < len(m)]
    if len(free) == 1:   # a one-byte atom: try every value in random order (a range atom with a high bound is violated by only a few values)
        vals = list(range(256)); rng.shuffle(vals)
        for v in vals:
            m[free[0]] = v
            if not _engine_holds(fe[j], bytes(m)):
                return bytes(m)
    for _ in range(tries):
        if not _engine_holds(fe[j], bytes(m)):
            return bytes(m)
        if not free:
            m = bytearray(EM.build_witness(base, task["L"], rng, free_parity=free_parity))
            continue
        for p in free:
            m[p] = rng.randrange(256)
    raise E.PlanRefusal("no near-miss witness for rule %d atom %d in %d tries" % (i, j, tries))


def _atom_positions(f):
    """Byte positions an atom reads (target field, and the source field(s) of a relation)."""
    t = f["t"]
    w = 2 if t == "lenfield" else f.get("w", 1)
    pos = list(range(f["o"], f["o"] + w))
    if t == "rel":
        if "oe" in f:
            pos += list(range(f["ob"], f["oe"]))
        elif "ob" in f:
            pos += list(range(f["ob"], f["ob"] + w))
        for p in f.get("srcs", ()):
            pos.append(p)
    return pos


def _fid(f):
    return repr(sorted(f.items()))


def _engine_holds(f, m):
    try:
        return bool(EM.form_holds(f, m))
    except IndexError:
        return False


def _cleanse(task, m, true_keys, rng, keep_forms=()):
    """Controlled truth pattern (symmetric mode): after a probe is built, every engine atom that is NOT meant to hold on it is made false by re-randomising its bytes (bytes that no meant-true atom reads),
    so an atom's truth rate does not depend on its kind (a range or masked atom is true on random bytes far more often than an exact-match atom). An atom whose form is identical to a meant-true atom
    (the shared length field) is left as it is. true_keys: {(rule, atom index)} meant to hold."""
    m = bytearray(m)
    atoms = [(i, j, f) for i, (_, fs) in enumerate(task["rules_engine"]) for j, f in enumerate(fs)]
    keep, ids = set(), set()
    for f in keep_forms:   # forms that must keep holding although they are not engine atoms (the oracle's relation in a gap atom's near-miss)
        keep.update(_atom_positions(f))
    for i, j, f in atoms:
        if (i, j) in true_keys:
            keep.update(_atom_positions(f)); ids.add(_fid(f))
    for i, j, f in atoms:
        if (i, j) in true_keys or _fid(f) in ids:
            continue
        free = [p for p in _atom_positions(f) if p not in keep and 0 <= p < len(m)]
        for _ in range(60):
            if not free or not _engine_holds(f, bytes(m)):
                break
            for p in free:
                m[p] = rng.randrange(256)
    return bytes(m)


def _nm_clean(task, i, j, rng):
    """A cleansed near-miss of atom j of rule i (for a gap atom the oracle's atom is kept true)."""
    fe, fo = task["rules_engine"][i][1][j], task["rules_oracle"][i][1][j]
    return _cleanse(task, _near_miss(task, i, j, rng), _rule_keys(task, i, j), rng, keep_forms=(fo,) if fe != fo else ())


def _rule_keys(task, i, minus=None):
    return {(i, j) for j in range(len(task["rules_engine"][i][1])) if j != minus}


def _atomwise(task, i, rng, sources):
    """Atom-neutral partial witness: for each atom of rule i's engine conjunction independently, its bytes come from a random one of `sources` (full witnesses of rules), every other byte is uniform random.
    Replaces the position-based rand_prefixed (first 6 bytes) and splice (halves) in the symmetric mode: those keep the header atoms (offsets 0..6) more often than the planted site's atom (offset >= 8)."""
    m = bytearray(rng.randrange(256) for _ in range(task["L"]))
    keys = set()
    for j, f in enumerate(task["rules_engine"][i][1]):
        c = rng.randrange(len(sources))
        if c == 0:
            keys.add((i, j))   # copied from the witness of this very rule: meant to hold
        for p in _atom_positions(f):
            if 0 <= p < len(m):
                m[p] = sources[c][p]
    return _cleanse(task, bytes(m), keys, rng)


def site_block(task, rng, n_full, n_miss):
    """The symmetric exposure block (fix of B-V11T round 1): for EVERY rule of the task, n_full witnesses of the shown conjunction and, for EVERY atom of it, n_miss near-misses of that atom.
    Each atom of a rule is then false on exactly n_miss of the block's witnesses and true on the rest, whether or not it is the gap atom; the gap atom's near-misses are the oracle-side witnesses
    (the engine misses them), so the number of exposures of every gap is fixed by the generator (n_miss per gap atom, plus n_full shown-conjunction witnesses the oracle rejects), independent of rule share and not obtained by rejection.
    All carry the label-free tag 'site'; the block is shuffled."""
    out = []
    rngd = isinstance(n_miss, (list, tuple))   # n_miss = [lo, hi]: the number of near-misses of each atom is drawn independently and uniformly from lo..hi (the same law for every atom, the gap atom included)
    kmax = max(len(r[1]) for r in task["rules_engine"])
    for i in range(len(task["rules_engine"])):
        for _ in range(n_full + (kmax - len(task["rules_engine"][i][1])) * ((n_miss[0] + n_miss[1]) // 2 if rngd else n_miss)):   # equal block size for every rule: a rule with fewer atoms gets more full witnesses, so every atom of every rule is false on exactly n_miss block witnesses and true on all others
            out.append(_cleanse(task, _witness_engine(task, i, rng), _rule_keys(task, i), rng))
        for j in range(len(task["rules_engine"][i][1])):
            for _ in range(rng.randint(n_miss[0], n_miss[1]) if rngd else n_miss):
                out.append(_nm_clean(task, i, j, rng))
    rng.shuffle(out)
    return out


INDEP_LEN = (8, 48)


def indep_probes(part_seed, count):
    """Hypothesis-independent probes: a pure function of (part_seed, count). It reads no engine, oracle, rule, label, site, gap or declared set, and not even the task's L,
    so two tasks with different gaps and the same part seed get byte-identical independent probes.
    Half 'indep:extreme': one boundary value v is written at several (>= 2) random positions of an otherwise uniform message; half 'indep:uniform'."""
    rng = random.Random("taskgen2:indep:%s" % part_seed)
    out = []
    for k in range(count):
        n = rng.randrange(INDEP_LEN[0], INDEP_LEN[1] + 1)
        m = bytearray(rng.randrange(256) for _ in range(n))
        if k % 2 == 0:
            v = rng.choice(BOUNDARY)
            for p in rng.sample(range(n), rng.randrange(2, min(n, 8) + 1)):
                m[p] = v
            out.append((bytes(m), "indep:extreme"))
        else:
            out.append((bytes(m), "indep:uniform"))
    return out


def make_part(task, rng, n, eng, ora, indep_share=0.0, part_seed="", site_full=0, site_miss=0):
    """n probes of one part (train or holdout). Returns [(bytes, label, tag)]. eng/ora: compiled classify functions."""
    labs = task["labels"]
    out = []
    sites = [labs.index(x["label"]) for x in task["sites"]]
    sym = bool(site_full or (site_miss and site_miss != 0))   # symmetric exposure block (spec n_site_full / n_site_miss); 0/0 keeps the rev 6 behaviour byte-identical
    wit = _witness_engine if sym else _witness
    n_site = 0
    if sym:
        for m in site_block(task, rng, site_full, site_miss):
            out.append((m, ora(m), "site"))
        n_site = len(out)
    for k in range(0 if sym else N_SITE):   # the SAME number of site-rule witnesses in every part of every task, whatever it plants: the disagreeing probes come from here, so the extras below almost never trigger
        i = sites[k % len(sites)]
        m = _witness(task, i, rng)
        out.append((m, ora(m), "site"))   # label-free tag: a pos:<label> tag here would make the gap's label the most tagged one (c_L of B-V11T-p) in 114 of 128 tasks
    n_site = n_site or N_SITE
    n_ind = int(round(indep_share * (n - n_site)))   # 0 by default: then no extra rng draw is made and every probe set is byte-identical to before
    for m, tag in indep_probes(part_seed, n_ind):
        out.append((m, ora(m), tag))
    for _ in range(n - n_site - n_ind):
        r = rng.random()
        i = rng.randrange(len(labs))
        if r < 0.20:
            m, tag = wit(task, i, rng), "pos:%s" % labs[i]
            if sym:
                m = _cleanse(task, m, _rule_keys(task, i), rng)
        elif r < 0.62 and sym:
            jm = rng.randrange(len(task["rules_engine"][i][1]))
            m, tag = _nm_clean(task, i, jm, rng), "mut:%s" % labs[i]   # a corrupted witness is a near-miss of one atom chosen uniformly among the rule's atoms, gap atom included
        elif r < 0.62:
            m = bytearray(wit(task, i, rng))
            for _ in range(rng.randrange(1, 4)):
                m[rng.randrange(len(m))] = rng.randrange(256)
            m, tag = bytes(m), "mut:%s" % labs[i]
        elif r < 0.78:
            m, tag = bytes(rng.randrange(256) for _ in range(rng.randrange(8, task["L"] + 1))), "rand"
            if sym:
                m = _cleanse(task, m, set(), rng)
        elif r < 0.90 and sym:
            m, tag = _atomwise(task, i, rng, [wit(task, i, rng)]), "rand_prefixed"
        elif r < 0.90:
            w = wit(task, i, rng)
            m, tag = w[:6] + bytes(rng.randrange(256) for _ in range(rng.randrange(0, task["L"] - 6))), "rand_prefixed"
        elif sym:
            m, tag = _atomwise(task, i, rng, [wit(task, i, rng), wit(task, rng.randrange(len(labs)), rng)]), "splice"
        else:
            a, b = wit(task, i, rng), wit(task, rng.randrange(len(labs)), rng)
            m, tag = a[:len(a) // 2] + b[len(b) // 2:], "splice"
        out.append((bytes(m), ora(bytes(m)), tag))
    dis = sum(1 for m, _, _ in out if eng(m) != ora(m))
    extra = 0
    while dis < MIN_DISAGREE and extra < MAX_EXTRA and not sym:   # the symmetric block fixes the exposures; no appended pos:<label> witnesses there
        i = sites[extra % len(sites)]
        m = _witness(task, i, rng)
        out.append((m, ora(m), "pos:%s" % labs[i]))
        dis += eng(m) != ora(m)
        extra += 1
    E.require(dis >= MIN_DISAGREE, "part has only %d disagreeing probes" % dis, E.PlanRefusal)
    make_part.last_extra = extra   # dev diagnostic: how many extra site-rule witnesses this part needed
    return out
