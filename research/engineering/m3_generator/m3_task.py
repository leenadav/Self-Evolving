"""M3 generator: plant one gap by the inverse of a repair recipe, define the input distribution D, the visible symptom, the hidden companion,
the candidate space with its fixed tags, and the acceptance gate. Raises Infeasible when a (key, recipe, family, seed) cannot be built; the caller draws another seed."""
import copy, collections, json
from m3_common import (rng_for, KINDS, VRULES, SET_KEYS, THRESH_KEYS, NEW_KEYS, admissible, family_compatible, PARITY_KEYS, parity_combos, parity_modulus)
import m3_engine as E


class Infeasible(Exception):
    pass


class KindShareRefused(Infeasible):
    """Independent kind-share mode: no kind of the key has a traffic share >= beta (or the gap kind has no ordinary input). Counted by generate.draw, never silently capped."""


GUARD_PRIMARY = {3: "hi", 5: "lim", 7: "ver", 8: "max", 12: "r"}
DOMAIN = {3: (1, 255), 5: (3, 30), 7: (1, 12), 8: (20, 250), 12: (1, 24)}
SIGN = {3: 1, 5: 1, 7: -1, 8: 1, 12: 1}


def dispatch_key(model):
    L, D, N, S = model["family"]
    if D in ("D2", "D3"):
        return 6
    return 1 if model["multi_d1"] else 2


def sites_of(model):
    out = []
    dk = dispatch_key(model)
    for kd in model["kinds"]:
        out.append({"id": "k%d.t" % kd["i"], "kind_i": kd["i"], "key": dk, "gi": None})
        for j, g in enumerate(kd["guards"]):
            out.append({"id": "k%d.g%d" % (kd["i"], j), "kind_i": kd["i"], "key": g["key"], "gi": j})
    return out


def site_by_id(model, sid):
    return next(s for s in sites_of(model) if s["id"] == sid)


def _prim(g):
    k = g["key"]
    if k in PARITY_KEYS:
        return parity_combos(k).index(g["fields"]) * 2 + g["c"]
    if k in GUARD_PRIMARY:
        return g[GUARD_PRIMARY[k]]
    if k == 4:
        m = g["mask"]; return m & -m
    return max(g["set"])


def neighbour_const(model, kind_i):
    ks = model["kinds"]
    nb = ks[kind_i - 1] if kind_i > 0 else ks[min(1, len(ks) - 1)]
    return _prim(nb["guards"][0]) if nb["guards"] else nb["types"][0]


def elements(model, site):
    kd = model["kinds"][site["kind_i"]]
    if site["gi"] is None:
        return kd["types"]
    return kd["guards"][site["gi"]].get("set")


def thresh_param(model, site):
    g = model["kinds"][site["kind_i"]]["guards"][site["gi"]]
    return g[GUARD_PRIMARY[g["key"]]]


def native_kind(key):
    return admissible(key)[0][0]


def clone(model):
    return copy.deepcopy(model)


# ------------------------------------------------------------ candidate application
def apply_edit(model, site, kind, value, form):
    """Apply (kind, value) at a site of a model; returns a new model. The edit only takes effect when `kind` is the form of the site (otherwise it lands in dead code)."""
    m = clone(model)
    if kind != form:
        return m
    kd = m["kinds"][site["kind_i"]]
    if site["gi"] is None:
        if value not in kd["types"] and 0 <= value <= 255:
            kd["types"] = sorted(kd["types"] + [value])
        return m
    g = kd["guards"][site["gi"]]
    k = g["key"]
    if k in PARITY_KEYS:   # value = 2 * (index of the field combination) + c; a value outside the declared range changes nothing
        if 0 <= value < parity_modulus(k):
            g["fields"] = list(parity_combos(k)[value // 2])
            g["c"] = value % 2
        return m
    if "set" in g:
        if value not in g["set"]:
            g["set"] = sorted(g["set"] + [value])
    elif k == 4:
        g["mask"] &= ~value & 255
    elif k in GUARD_PRIMARY:
        g[GUARD_PRIMARY[k]] = value
    return m


# ------------------------------------------------------------ rule values
def cluster_stats(model, site, symptom_fields):
    """mode and extreme of the relevant field over the visible symptom cluster (threshold-like sites)."""
    key = site["key"]
    vals = [x for x in symptom_fields.get(key, [])]
    if not vals:
        return None, None
    c = collections.Counter(vals)
    mode = sorted(c.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    ext = max(vals) if SIGN.get(key, 1) > 0 else min(vals)
    return mode, ext


def rule_values(model, site, spec_table, symptom_fields):
    """Value each of the six rules proposes at a site of the (task) model."""
    key = site["key"]
    nb = neighbour_const(model, site["kind_i"])
    st = spec_table.get(site["id"], {})
    out = {}
    if key in PARITY_KEYS:
        g = model["kinds"][site["kind_i"]]["guards"][site["gi"]]
        M = parity_modulus(key)
        cur = parity_combos(key).index(g["fields"]) * 2 + g["c"]
        out.update({"v-next": (cur + 1) % M, "v-mode": (cur + 2) % M, "v-extreme": (cur + 3) % M, "v-sibling": nb % M})
        out["v-spec"] = st.get("v-spec", cur)
        out["v-doc"] = st.get("v-doc", cur)
        return out
    if site["gi"] is None:
        group = [t for kd in model["kinds"] for t in kd["types"]]
        out["v-next"] = min(max(group) + 1, 255)
        out["v-sibling"] = nb & 255
        els0 = elements(model, site)
        cur = els0[0] if els0 else 0
    elif key in THRESH_KEYS:
        P = thresh_param(model, site)
        out["v-next"] = P + SIGN[key]
        out["v-sibling"] = nb
        mode, ext = cluster_stats(model, site, symptom_fields)
        out["v-mode"] = mode if mode is not None else P
        out["v-extreme"] = ext if ext is not None else P
        cur = P
    elif key == 4:
        g = model["kinds"][site["kind_i"]]["guards"][site["gi"]]
        top = 1 << (g["mask"].bit_length() - 1)
        out["v-next"] = top  # the latest (highest) bit of the reject mask
        out["v-sibling"] = nb & -nb if nb & 255 else 4
        cur = g["mask"] & -g["mask"]
    else:
        els = elements(model, site)
        out["v-next"] = max(els) + 1
        out["v-sibling"] = nb
        cur = els[0]
    out["v-spec"] = st.get("v-spec", cur)
    out["v-doc"] = st.get("v-doc", cur)
    return out


# ------------------------------------------------------------ planting
def plant(family, seed, key, recipe, relabel=False, site_id=None):
    """Build E*, the spec table and the inverse (T). Returns a dict with models, the gap site, truth value c and the gap description."""
    kind_r, vrule = recipe
    if (kind_r, vrule) not in admissible(key):
        raise Infeasible("recipe not admissible at key")
    if not family_compatible(family, key):
        raise Infeasible("family not compatible with key")
    rng = rng_for("plant", family, seed, key, recipe)
    mE = E.build_model(family, seed, key, relabel)
    sites = sites_of(mE)
    cand = [s for s in sites if s["key"] == key]
    if not cand:
        raise Infeasible("no site of this key")
    site = rng.choice(cand)
    if site_id is not None:  # placebo planting (V12): the same recipe at a chosen site of the same key; the draw above is still consumed, so a default plant is unchanged
        site = next((s for s in cand if s["id"] == site_id), None)
        if site is None:
            raise Infeasible("placebo site is not a site of this key")
    kd = mE["kinds"][site["kind_i"]]
    spec_table = {}
    info = {"key": key, "recipe": list(recipe), "site": site["id"], "form": kind_r}
    nbc = neighbour_const(mE, site["kind_i"])
    if key in PARITY_KEYS:
        return _plant_parity(mE, site, kd, recipe, key, rng, nbc, spec_table, info)
    if key in SET_KEYS:
        if key == 4:
            g = kd["guards"][site["gi"]]
            free = [b for b in range(2, 8) if not g["mask"] >> b & 1]
            if not free:
                raise Infeasible("mask full")
            top = 1 << (g["mask"].bit_length() - 1)
            above = [b for b in free if (1 << b) > top]
            below = [b for b in free if (1 << b) < top]
            if vrule == "v-next":
                if not above:
                    raise Infeasible("no free bit above the mask")
                c = 1 << rng.choice(above)
            elif vrule == "v-sibling":
                c = nbc & -nbc if nbc & 255 else 0
                if not c or c & g["mask"] or c > 128 or c > top:
                    raise Infeasible("sibling bit unusable")
            else:
                if not below:
                    raise Infeasible("no free bit below the mask top")
                c = 1 << rng.choice(below)
                if c == (nbc & -nbc):
                    raise Infeasible("coincidence")
            if c & g["mask"] or c.bit_length() > 8:
                raise Infeasible("bit taken")
            mT = clone(mE)
            mT["kinds"][site["kind_i"]]["guards"][site["gi"]]["mask"] |= c
            gset_cluster = None
        else:
            els = list(elements(mE, site))
            if site["gi"] is None:
                group = [t for k2 in mE["kinds"] for t in k2["types"]]
                idx = rng.randrange(len(els))
                rest = [t for t in group if t != els[idx]]
                nxt = min(max(rest) + 1, 255)
                if vrule == "v-next":
                    c = nxt
                elif vrule == "v-sibling":
                    c = nbc & 255
                else:
                    c = rng.randrange(16, 251)
                if c in rest or c in els and c != els[idx]:
                    raise Infeasible("value collides with an existing type")
                if vrule not in ("v-next",) and c == nxt:
                    raise Infeasible("coincidence next")
                if vrule != "v-sibling" and c == (nbc & 255):
                    raise Infeasible("coincidence sibling")
                mE["kinds"][site["kind_i"]]["types"] = sorted([t for t in els if t != els[idx]] + [c])
                rem = [t for t in mE["kinds"][site["kind_i"]]["types"] if t != c]
                mT = clone(mE)
                mT["kinds"][site["kind_i"]]["types"] = rem
            else:
                g = kd["guards"][site["gi"]]
                idx = rng.randrange(len(g["set"]))
                rest = [x for i, x in enumerate(g["set"]) if i != idx]
                hi = {9: 250, 10: 15, 11: 255}[key]
                nxt = max(rest) + 1
                if vrule == "v-next":
                    c = nxt
                elif vrule == "v-sibling":
                    c = nbc
                else:
                    c = rng.randrange(0, hi + 1)
                if c > hi or c in rest:
                    raise Infeasible("value unusable")
                if (vrule != "v-next" and c == nxt) or (vrule != "v-sibling" and c == nbc):
                    raise Infeasible("coincidence")
                g["set"] = sorted(rest + [c])
                mT = clone(mE)
                mT["kinds"][site["kind_i"]]["guards"][site["gi"]]["set"] = rest
        info["c"] = c
        for r in ("v-spec", "v-doc"):
            spec_table.setdefault(site["id"], {})[r] = c if vrule == r else _decoy(c, rng, 255)
        info["delta"] = None
    else:
        g = kd["guards"][site["gi"]]
        s = SIGN[key]; pk = GUARD_PRIMARY[key]
        lo_d, hi_d = DOMAIN[key]
        if vrule == "v-next":
            delta = 1
            c = g[pk]
        elif vrule == "v-sibling":
            delta = rng.randrange(2, 7)
            c = nbc
        else:
            delta = rng.randrange(3, 9)
            c = g[pk]
        if key == 12:
            lo_d, hi_d = 1, g["m"] - 1
        if not (lo_d <= c <= hi_d):
            raise Infeasible("c out of domain")
        pT = c - s * delta
        if not (lo_d <= pT <= hi_d) or (key == 3 and pT < g["lo"]):
            raise Infeasible("P_T out of domain")
        g[pk] = c
        mT = clone(mE)
        mT["kinds"][site["kind_i"]]["guards"][site["gi"]][pk] = pT
        if not E._n_ok(mE["kinds"][site["kind_i"]]["guards"]) or not E._n_ok(mT["kinds"][site["kind_i"]]["guards"]):
            raise Infeasible("n unsatisfiable")
        info.update(c=c, delta=delta, p_T=pT, sign=s)
        for r in ("v-spec", "v-doc"):
            spec_table.setdefault(site["id"], {})[r] = c if vrule == r else _decoy(c, rng, 255)
    return {"E": mE, "T": mT, "site": site, "spec_table": spec_table, "info": info, "rng_seed": rng.random()}


def _plant_parity(mE, site, kd, recipe, key, rng, nbc, spec_table, info):
    """Tier S. The true engine's guard (fields, c) is the truth T* = 2 * index + c; the shown engine's guard has another (fields, c) value `cur`, chosen so that exactly the recipe's value rule
    proposes T* (v-next, v-mode, v-extreme: T* = cur + 1, 2, 3 mod M; v-sibling: T* = neighbour constant mod M; v-spec, v-doc: the spec table holds T*) and no other rule does."""
    kind_r, vrule = recipe
    M = parity_modulus(key)
    combos = parity_combos(key)
    g = kd["guards"][site["gi"]]
    star = combos.index(g["fields"]) * 2 + g["c"]
    if vrule == "v-sibling":
        star = nbc % M
        g["fields"], g["c"] = list(combos[star // 2]), star % 2
    elif nbc % M == star:
        raise Infeasible("coincidence sibling")
    shift = {"v-next": 1, "v-mode": 2, "v-extreme": 3}
    if vrule in shift:
        cur = (star - shift[vrule]) % M
    else:
        bad = {star, (star - 1) % M, (star - 2) % M, (star - 3) % M}
        cur = rng.choice([x for x in range(M) if x not in bad])
    mT = clone(mE)
    gT = mT["kinds"][site["kind_i"]]["guards"][site["gi"]]
    gT["fields"], gT["c"] = list(combos[cur // 2]), cur % 2
    for r in ("v-spec", "v-doc"):
        spec_table.setdefault(site["id"], {})[r] = star if vrule == r else _decoy(star, rng, M - 1)
    info.update(c=star, delta=None, p_T=cur)
    return {"E": mE, "T": mT, "site": site, "spec_table": spec_table, "info": info, "rng_seed": rng.random()}


def _decoy(c, rng, hi):
    for _ in range(20):
        d = c + rng.choice((-3, -2, -1, 1, 2, 3, 7))
        if 0 <= d <= hi and d != c:
            return d
    return (c + 1) % (hi + 1)
