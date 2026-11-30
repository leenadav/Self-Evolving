"""M3 generator: a built task (engines, input distribution D, visible symptom, hidden companion, candidate space, acceptance gate) and its bundle on disk."""
import collections, json, os
from m3_common import (rng_for, admissible, SET_KEYS, THRESH_KEYS, SPEC_VERSION, sha256_hex)
import m3_engine as E
import m3_task as T

OFFSETS = (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6)
N_COMPANION_POS, N_COMPANION_NEG, N_SYMPTOM, N_ORDINARY, N_LABELS, QUERY_BUDGET = 200, 4000, 40, 500, 2000, 100


def _gap_values(info):
    """Field values of the gap range in the order of the sign, and the weights that realise the truth rule's statistic."""
    key, c, delta, s = info["key"], info["c"], info["delta"], info["sign"]
    vals = [c - s * j for j in range(delta)]          # c, then the values towards the narrowed parameter (excluding p_T)
    vrule = info["recipe"][1]
    if vrule == "v-mode":
        w = [6.0] + [1.0] * (len(vals) - 1)
    elif vrule == "v-extreme":
        w = [2.0, 5.0] + [1.0] * (len(vals) - 2)         # mode is the interior value next to c, the extreme (c) is rarer
    else:
        w = [1.0] * len(vals)
    return vals, w


def kind_shares(mE, family, seed):
    """Independent kind-share mode: the traffic share of each kind, Zipf(0.7) shuffled by a stream that is a function of (family, seed) only, so it cannot depend on where the gap is."""
    w = [1.0 / (i + 1) ** 0.7 for i in range(len(mE["kinds"]))]
    rng_for("kind-weights", tuple(family), seed).shuffle(w)
    tot = sum(w)
    return [x / tot for x in w]


def independent_gap_site(family, seed, key, recipe, relabel, beta):
    """The gap site in independent kind-share mode (revision 2), fixed before any traffic from its own seeded stream (`rng_for("gap-kind", ...)`, a function of (family, seed, key,
    recipe) only). Nothing selects a kind by its share: a task whose smallest kind share is below beta is REFUSED as a whole (counted, its share profile recorded), because a kind with
    share < beta cannot carry a gap mass beta; every other task draws the gap kind uniformly over the kinds that have a site of the key, and the site uniformly within the kind.
    The gap kind is never re-drawn and beta is never capped."""
    mE = E.build_model(tuple(family), seed, key, relabel)
    shares = kind_shares(mE, family, seed)
    cand = [s for s in T.sites_of(mE) if s["key"] == key]
    if not cand:
        raise T.Infeasible("no site of this key")
    min_share = min(shares)
    if beta > min_share:
        e = T.KindShareRefused("smallest kind share %.4g < beta %.4g" % (min_share, beta))
        e.profile = {"n_kinds": len(shares), "min_share": min_share, "max_share": max(shares)}
        raise e
    kinds = sorted({s["kind_i"] for s in cand})
    rng = rng_for("gap-kind", tuple(family), seed, key, tuple(recipe))
    kind = kinds[rng.randrange(len(kinds))]
    site = rng.choice([s for s in cand if s["kind_i"] == kind])
    return site["id"], {"gap_kind": kind, "gap_kind_share": shares[kind], "min_share": min_share, "max_share": max(shares), "n_kinds": len(shares), "n_candidate_kinds": len(kinds),
                        "shares": shares, "beta": beta}


class Task:
    def __init__(self, family, seed, key, recipe, relabel=False, kind_share_beta=None):
        self.family, self.seed, self.key, self.recipe = tuple(family), seed, key, tuple(recipe)
        self.relabel = bool(relabel)
        self.kind_share = None   # set in independent kind-share mode (discovery variant), None = the legacy sampler
        site_id = None
        if kind_share_beta is not None:
            site_id, self.kind_share = independent_gap_site(self.family, seed, key, self.recipe, self.relabel, kind_share_beta)
        p = T.plant(self.family, seed, key, self.recipe, self.relabel, site_id=site_id)
        self.mE, self.mT, self.site, self.spec_table, self.info = p["E"], p["T"], p["site"], p["spec_table"], p["info"]
        self.srcE, self.srcT = E.render(self.mE), E.render(self.mT)
        self.fE, self.fT = E.compile_engine(self.srcE), E.compile_engine(self.srcT)
        self.L = self.family[0]
        self.rng = rng_for("task", self.family, seed, key, self.recipe)
        self._build_inputs()

    # ---- samplers
    def _encode(self, ti, kd, rng, hint=None):
        v, f, n, b = E.fields_for(kd, rng, hint)
        return E.encode(self.L, ti, v, f, n, b)

    def _gap_input(self, rng, visible=False):
        """One input on which T and E* differ, drawn from the planted gap distribution."""
        info, kd = self.info, self.mE["kinds"][self.site["kind_i"]]
        key = self.key
        vals, w = _gap_values(info) if key in THRESH_KEYS else (None, None)
        excl_c = visible and key in THRESH_KEYS and info["recipe"][1] not in ("v-mode", "v-extreme", "v-next")
        for _ in range(200):
            ti = rng.choice(kd["types"])
            hint = {}
            if key in THRESH_KEYS:
                vv, ww = list(vals), list(w)
                if excl_c:
                    vv, ww = vv[1:], ww[1:]
                x = rng.choices(vv, ww)[0]
                if key in (3, 8):
                    hint["n"] = x
                elif key == 5:
                    hint["blen"] = x
                elif key == 7:
                    hint["v"] = x
                elif key == 12:
                    g = kd["guards"][self.site["gi"]]
                    cands = [n for n in range(256) if n % g["m"] == x and all(E._n_pass(h, n) for h in kd["guards"] if h is not g)]
                    if not cands:
                        continue
                    hint["n"] = rng.choice(cands)
            elif key == 4:
                hint["f"] = (rng.randrange(256) & ~sum(g["mask"] for g in kd["guards"] if g["key"] == 4) & 255) | self.info["c"]
            elif self.site["gi"] is None:
                ti = self.info["c"]
            v, f, n, b = E.fields_for(kd, rng, hint)
            if key == 9:
                b = bytearray(b); b[-1] = (self.info["c"] - sum(b[:-1])) % 251; b = bytes(b)
            elif key == 10:
                v = (v & ~3 & 15) | (self.info["c"] // 4) if (v & ~3 & 15) | (self.info["c"] // 4) >= max([g.get("ver", 0) for g in kd["guards"]] + [0]) else v
                f = (f & ~3 & 255) | (self.info["c"] % 4)
            elif key == 11:
                b = bytearray(b); b[0] = self.info["c"]; b = bytes(b)
            x = E.encode(self.L, ti, v, f, n, b)
            if self.fE(x) != self.fT(x):
                return x
        raise T.Infeasible("could not draw a gap input")

    def _sample_D(self, rng, w_gap):
        ks = self.mE["kinds"]
        gi = self.site["kind_i"]
        if self.kind_share is not None:   # independent mode: every kind, the gap kind included, keeps its own share
            i = rng.choices(range(len(ks)), self.base_w)[0]
            return self._sample_kind(rng, i)
        weights = [self.base_w[i] * (1.0 if i != gi else 0.0) for i in range(len(ks))]
        tot = sum(weights)
        weights = [x / tot * (1 - w_gap) for x in weights]
        weights[gi] = w_gap
        i = rng.choices(range(len(ks)), weights)[0]
        return self._sample_kind(rng, i)

    def _sample_kind(self, rng, i):
        kd = self.mE["kinds"][i]
        ti = rng.choice(kd["types"])
        if rng.random() < 0.7:
            return self._encode(ti, kd, rng)
        return E.encode(self.L, ti, rng.randrange(16), rng.randrange(256), rng.randrange(256), bytes(rng.randrange(256) for _ in range(rng.randrange(0, 40))))

    def _ordinary(self, rng):
        """An ordinary input (the engines agree). Legacy: rejection over D. Independent mode: draw the kind first, then reject within that kind, so the agreement filter cannot
        thin the gap kind relative to the others."""
        if self.kind_share is None:
            while True:
                x = self._sample_D(rng, self.w_gap)
                if self.fE(x) == self.fT(x):
                    return x
        i = rng.choices(range(len(self.mE["kinds"])), self.base_w)[0]
        return self.ordinary_of_kind(rng, i)

    def gap_of_kind(self, rng, i):
        """A gap input of kind i: the same within-kind generator as ordinary_of_kind, accepted when the engines differ. No constructive sampler."""
        for _ in range(50000):
            x = self._sample_kind(rng, i)
            if self.fE(x) != self.fT(x):
                return x
        raise T.KindShareRefused("kind %d: no gap input in 50000 draws" % i)

    def ordinary_of_kind(self, rng, i):
        for _ in range(20000):
            x = self._sample_kind(rng, i)
            if self.fE(x) == self.fT(x):
                return x
        raise T.KindShareRefused("kind %d has no ordinary input" % i)

    def _build_inputs(self):
        rng = self.rng
        S = len(self.mE["kinds"])
        import math
        if self.kind_share is None:
            self.base_w = [1.0 / (i + 1) ** 0.7 for i in range(S)]
            rng.shuffle(self.base_w)
            # gap mass: log-uniform target in [1e-3, 5e-2], reached by scaling the gap kind's weight (q = P(gap | gap kind), estimated by sampling that kind)
            target = math.exp(rng.uniform(math.log(1e-3), math.log(5e-2)))
        else:
            self.base_w = list(self.kind_share["shares"])
            target = None
        gi = self.site["kind_i"]
        kd = self.mE["kinds"][gi]
        hits, n_q = 0, 800
        for _ in range(n_q):
            ti = rng.choice(kd["types"])
            x = (self._encode(ti, kd, rng) if rng.random() < 0.7 else E.encode(self.L, ti, rng.randrange(16), rng.randrange(256), rng.randrange(256), bytes(rng.randrange(256) for _ in range(rng.randrange(0, 40)))))
            hits += self.fE(x) != self.fT(x)
        q = max(hits / float(n_q), 1.0 / n_q)
        self.q_gap = q
        if self.kind_share is None:
            self.w_gap = min(0.5, target / q)
            self.beta_target = target
        else:
            if q > 0.95 or hits == 0:
                raise T.KindShareRefused("the gap kind has almost no ordinary input (q = %.3f) or no gap input in %d draws (hits = %d)" % (q, n_q, hits))
            self.w_gap = None
            self.beta_target = None
            self.target_derived = self.kind_share["gap_kind_share"] * q   # derived, no longer a knob: the gap mass this task would have under D
        # visible symptom, ordinary sample, labels sample, hidden companion
        self.symptom = [self._gap_input(rng, visible=True) for _ in range(N_SYMPTOM)]
        self.ordinary = [self._ordinary(rng) for _ in range(N_ORDINARY)]
        self.labels_sample = [self._sample_D(rng, self.w_gap) for _ in range(N_LABELS)]
        self.comp_pos = [self._gap_input(rng) for _ in range(N_COMPANION_POS)]
        self.comp_neg = [self._ordinary(rng) for _ in range(N_COMPANION_NEG)]
        self.symptom_fields = self._symptom_fields()
        self._check_not_degenerate()
        self.beta_est = sum(1 for x in self.labels_sample if self.fE(x) != self.fT(x)) / float(N_LABELS)

    def _check_not_degenerate(self):
        """Theorist ruling 5: the value rules must disagree on the truth. If a rule other than the recipe's proposes the true value at the gap site, the task is
        degenerate (the planted rule could not be told from another one) and is refused; the draw then redraws family and seed."""
        vals = T.rule_values(self.mT, self.site, self.spec_table, self.symptom_fields)
        own = self.recipe[1]
        c = self.info.get("c")
        for r, v in vals.items():
            if r != own and v == c:
                raise T.Infeasible("degenerate: rule %s also proposes the true value" % r)

    def _symptom_fields(self):
        out = collections.defaultdict(list)
        key = self.key
        if key not in THRESH_KEYS:
            return out
        g = self.mE["kinds"][self.site["kind_i"]]["guards"][self.site["gi"]]
        for x in self.symptom:
            r = _parse(self.L, x)
            if r is None:
                continue
            t, v, f, n, b = r
            out[key].append({3: n, 8: n, 5: len(b), 7: v, 12: n % g.get("m", 1)}[key])
        return out

    # ---- candidate space and gate
    def n_values_per_slot(self):
        sites = T.sites_of(self.mT)
        recs = collections.Counter()
        total_recipes = sum(len(admissible(s["key"])) for s in sites)
        lo, hi = 1000, 20000
        v = max(1, -(-lo // total_recipes))
        while total_recipes * v > hi and v > 1:
            v -= 1
        return min(v, len(OFFSETS)), total_recipes

    def space(self):
        sites = T.sites_of(self.mT)
        v, _ = self.n_values_per_slot()
        offs = [str(o) for o in OFFSETS[:v]]
        by = collections.OrderedDict()
        for s in sites:
            by.setdefault(s["key"], []).append(s)
        templates = []
        for key, ss in by.items():
            kinds = sorted({k for k, _ in admissible(key)}, key=lambda k: [x[0] for x in admissible(key)].index(k))
            vrs = [r for _, r in admissible(key) if _ == kinds[0]] if False else sorted({r for _, r in admissible(key)}, key=lambda r: ["v-spec", "v-next", "v-sibling", "v-mode", "v-extreme", "v-doc"].index(r))
            for k in kinds:
                templates.append({"id": "s%d.%s" % (key, k), "text": "{site} %s {vrule} {off}" % k,
                                  "slots": {"site": [{"v": s["id"], "tags": ["shape:%d" % key, "kind:%s" % k, "ks:%s@%d" % (k, key)]} for s in ss],
                                            "vrule": [{"v": r, "tags": ["vrule:%s" % r, "vs:%s@%d" % (r, key)]} for r in vrs],
                                            "off": offs}})
        return {"schema": "proposer-space/1", "submit": True, "max_checks": 20000,
                "initial_weights": {"tag:kind:add-literal": 4.0, "tag:vrule:v-next": 2.0}, "templates": templates}

    def _candidate_model(self, text):
        sid, kind, vrule, off = text.split()
        site = T.site_by_id(self.mT, sid)
        vals = T.rule_values(self.mT, site, self.spec_table, self.symptom_fields)
        value = vals[vrule] + int(off)
        form = self.info["form"] if sid == self.site["id"] else T.native_kind(site["key"])
        return T.apply_edit(self.mT, site, kind, value, form)

    def check_detail(self, text):
        """Local gates S1 to S6 -> (ok, stage, failure). S1 parse, S2 apply and compile, S3 run without error, S4 visible symptom, S5 visible ordinary (retention)."""
        try:
            sid, kind, vrule, off = text.split()
            int(off)
            T.site_by_id(self.mT, sid)
        except Exception:
            return False, "S1", "candidate does not parse"
        try:
            fn = E.compile_engine(E.render(self._candidate_model(text)))
        except Exception as e:
            return False, "S2", "edit does not apply or compile"
        try:
            outs = [fn(x) for x in self.symptom + self.ordinary]
        except Exception:
            return False, "S3", "engine raises on a visible input"
        for i, x in enumerate(self.symptom):
            if outs[i] != self.fE(x):
                return False, "S4", "symptom input s%03d is still misclassified" % i
        for i, x in enumerate(self.ordinary):
            if outs[len(self.symptom) + i] != self.fE(x):
                return False, "S5", "ordinary input o%03d changed" % i
        return True, "S1-S6", None

    def check(self, text):
        return self.check_detail(text)[0]

    def submit(self, text, state):
        """Sealed gate: one accept bit, exact equality with the oracle on every companion input. `state` carries the query counter."""
        if state.get("n", 0) >= QUERY_BUDGET:
            return None
        state["n"] = state.get("n", 0) + 1
        try:
            fn = E.compile_engine(E.render(self._candidate_model(text)))
            return all(fn(x) == self.fE(x) for x in self.comp_pos + self.comp_neg)
        except Exception:
            return False

    def true_fix(self):
        """The reference solver's candidate text (site, r*, value offset 0): the harness uses it for V3 and for analysis only."""
        return "%s %s %s 0" % (self.site["id"], self.recipe[0], self.recipe[1])


def _parse(L, d):
    """Decode (t, v, f, n, body) the way the engines do; used for symptom statistics."""
    try:
        if L == "L1":
            return d[0], d[1], d[2], d[3], d[4:]
        if L == "L2":
            t, v, f, n, b, i = d[0], 0, 0, 0, b"", 1
            while i + 1 < len(d):
                tag, ln = d[i], d[i + 1]; val = d[i + 2:i + 2 + ln]
                if tag == 1 and val: v = val[0]
                elif tag == 2 and val: f = val[0]
                elif tag == 3 and val: n = val[0]
                elif tag == 4: b = val
                i += 2 + ln
            return t, v, f, n, b
        if L == "L3":
            t, n, k = d[0], d[1], 2
            if n >= 128: n, k = ((n & 127) << 8) | d[2], 3
            return t, d[k], d[k + 1], n, d[k + 2:]
        if L == "L4":
            return d[1], d[2], d[3], d[4], d[5:]
    except IndexError:
        return None
