#!/usr/bin/env python3
"""Relation-type learner (non-decisive prototype; see PREREG_RELATION_LEARNER.md). Python 3.9, standard library only, no LLM, no host code read.
A view is (lineage, src, tgt, idx): src and tgt are byte strings (the same object for an intra-message relation). `mine(views, ...)` returns the admitted relations,
each tagged as acquired from observation. Relation types: affine (k = 0 is echo), xor, length, checksum, counter, table."""
import hashlib, json, math, zlib, collections

SCHEMA = "relation-learner/1"
MAXOFF = 48
WIDTHS = (1, 2, 4)
MIN_VIEWS = 30
MIN_SUPPORT = 0.9
CTRL_MAX = 0.05
MIN_CTRL = 30
S_SET = tuple(range(0, 9))
E_SET = ("field", "end", "end-1", "end-2", "end-4", "end-8")
TYPES = ("affine", "xor", "length", "checksum", "counter", "table")
GAP_TOLERANT = False      # post-hoc variant "posthoc1": a counter hit may skip one corrupted view (t_i - t_{i-2} = 2k)
HO_SUPPORT = None         # post-hoc variant "posthoc1": held-out support floor 0.85 instead of min_support
VARIANTS = {"registered": dict(gap=False, ho=None), "posthoc1": dict(gap=True, ho=0.85)}


def set_variant(name):
    global GAP_TOLERANT, HO_SUPPORT
    GAP_TOLERANT, HO_SUPPORT = VARIANTS[name]["gap"], VARIANTS[name]["ho"]


CFG = dict(maxoff=MAXOFF, min_views=MIN_VIEWS, min_support=MIN_SUPPORT, ctrl_max=CTRL_MAX, s_set=list(S_SET), e_set=list(E_SET), types=list(TYPES))


# ------------------------------------------------------------------ checksum families
def _crc16(data, poly, init, refin, xorout):
    crc = init
    for b in data:
        if refin:
            crc ^= b
            for _ in range(8):
                crc = (crc >> 1) ^ poly if crc & 1 else crc >> 1
        else:
            crc ^= b << 8
            for _ in range(8):
                crc = ((crc << 1) ^ poly) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return (crc ^ xorout) & 0xFFFF


def _words(d):
    if len(d) & 1:
        d = d + b"\x00"
    return [(d[i] << 8) | d[i + 1] for i in range(0, len(d), 2)]


def _inet(d):
    s = sum(_words(d))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return (~s) & 0xFFFF


def _fletcher16(d):
    a = b = 0
    for x in d:
        a = (a + x) % 255
        b = (b + a) % 255
    return (b << 8) | a


FAMILIES = {   # name -> (width in bytes, function)
    "sum8": (1, lambda d: sum(d) & 255), "xor8": (1, lambda d: _xor8(d)),
    "sum16": (2, lambda d: sum(_words(d)) & 0xFFFF), "inet": (2, _inet), "fletcher16": (2, _fletcher16),
    "crc16-ccitt": (2, lambda d: _crc16(d, 0x1021, 0xFFFF, False, 0)), "crc16-arc": (2, lambda d: _crc16(d, 0xA001, 0, True, 0)),
    "adler32": (4, lambda d: zlib.adler32(d) & 0xFFFFFFFF), "crc32": (4, lambda d: zlib.crc32(d) & 0xFFFFFFFF),
}


def _xor8(d):
    r = 0
    for x in d:
        r ^= x
    return r


# ------------------------------------------------------------------ field access
def _field(buf, off, w, e):
    """off >= 0 from the start, off < 0 from the end (-w = the last w bytes). None when out of range."""
    if off < 0:
        off = len(buf) + off
    if off < 0 or off + w > len(buf):
        return None
    return int.from_bytes(buf[off:off + w], "big" if e == "be" else "little")


def _tstart(buf, off):
    return len(buf) + off if off < 0 else off


def _span(src, tstart, w, s, e):
    """Bytes [s, end) of src with the target field zeroed when it lies inside; None if empty. tstart is the target's start in src (intra only)."""
    n = len(src)
    end = {"field": tstart, "end": n, "end-1": n - 1, "end-2": n - 2, "end-4": n - 4, "end-8": n - 8}[e] if tstart is not None or e != "field" else None
    if end is None or end - s < 1 or end > n:
        return None
    seg = bytearray(src[s:end])
    if tstart is not None:
        lo, hi = max(tstart, s), min(tstart + w, end)
        for i in range(lo, hi):
            seg[i - s] = 0
    return bytes(seg)


# ------------------------------------------------------------------ specifications
class Spec:
    __slots__ = ("type", "toff", "w", "e", "a", "b", "c")

    def __init__(self, type_, toff, w, e, a=None, b=None, c=None):
        self.type, self.toff, self.w, self.e, self.a, self.b, self.c = type_, toff, w, e, a, b, c

    def key(self):
        return (self.type, self.toff, self.w, self.e, self.a, self.b, self.c)

    def describe(self):
        d = {"type": self.type, "target": {"offset": self.toff, "width": self.w, "endian": self.e}}
        if self.type in ("affine", "xor"):
            d["source"] = {"offset": self.a}
        elif self.type == "length":
            d["multiplier"] = self.a
        elif self.type == "checksum":
            d["family"] = self.a; d["span"] = {"start": self.b, "end": self.c}
        elif self.type == "table":
            d["selector_offset"] = self.a
        return d


def _residual(sp, src, tgt, intra, prev=None):
    """The quantity that is constant when the relation holds (None when the views do not apply)."""
    t = _field(tgt, sp.toff, sp.w, sp.e)
    if t is None:
        return None
    M = 1 << (8 * sp.w)
    if sp.type == "affine":
        s = _field(src, sp.a, sp.w, sp.e)
        return None if s is None or (intra and abs(sp.a - sp.toff) < sp.w and sp.a >= 0 and sp.toff >= 0) else (t - s) % M
    if sp.type == "xor":
        s = _field(src, sp.a, sp.w, sp.e)
        return None if s is None or (intra and abs(sp.a - sp.toff) < sp.w and sp.a >= 0 and sp.toff >= 0) else t ^ s
    if sp.type == "length":
        return (t - sp.a * len(src)) if intra else None
    if sp.type == "checksum":
        if not intra:
            return None
        sd = _span(src, _tstart(src, sp.toff), sp.w, sp.b, sp.c)
        if sd is None:
            return None
        return t ^ FAMILIES[sp.a][1](sd)
    if sp.type == "counter":
        return None if prev is None else (t - prev) % M
    raise ValueError(sp.type)


def _hit(sp, r, k):
    if sp.type == "counter":
        return r[0] == k or (r[1] is not None and r[1] == (2 * k) % (1 << (8 * sp.w)))
    return r == k


def _log2(x):
    return math.log(x, 2) if x > 0 else 0.0


def _h2(p):
    return 0.0 if p <= 0 or p >= 1 else -(p * _log2(p) + (1 - p) * _log2(1 - p))


def _null_bits(vals, w):
    n = len(vals)
    c = collections.Counter(vals)
    h = -sum(k / n * _log2(k / n) for k in c.values())
    return min(8.0 * w * n, n * h + 8.0 * w * len(c))


def _mode(vals):
    c = collections.Counter(vals)
    k, m = c.most_common(1)[0]
    return k, m


# ------------------------------------------------------------------ enumeration
def _targets(maxoff, intra_views):
    for w in WIDTHS:
        for e in (("be",) if w == 1 else ("be", "le")):
            for off in range(0, maxoff + 1):
                yield off, w, e
            yield -w, w, e


def _enumerate(types, maxoff, intra):
    out = []
    for toff, w, e in _targets(maxoff, intra):
        if "affine" in types:
            for so in range(0, maxoff + 1):
                out.append(Spec("affine", toff, w, e, a=so))
        if "xor" in types:
            for so in range(0, maxoff + 1):
                out.append(Spec("xor", toff, w, e, a=so))
        if "length" in types and intra:
            for a in (1, 2, 4):
                out.append(Spec("length", toff, w, e, a=a))
        if "checksum" in types and intra:
            for fam, (fw, _) in FAMILIES.items():
                if fw != w:
                    continue
                for s in S_SET:
                    for en in E_SET:
                        out.append(Spec("checksum", toff, w, e, a=fam, b=s, c=en))
        if "counter" in types:
            out.append(Spec("counter", toff, w, e))
    return out


def _spec_bits(n_by_type, sp):
    return _log2(n_by_type[sp.type]) + _log2(len(TYPES))     # examined specifications within the type, plus the choice among types


# ------------------------------------------------------------------ scoring
def _residuals(sp, views, intra, limit=None):
    """List of (view index, residual) over applicable views. For counter the previous view of the same lineage is used."""
    out = []
    if sp.type == "counter":
        last, last2, M = {}, {}, 1 << (8 * sp.w)
        for i, v in enumerate(views):
            t = _field(v[2], sp.toff, sp.w, sp.e)
            if t is None:
                continue
            p, p2 = last.get(v[0]), last2.get(v[0])
            last2[v[0]] = p
            last[v[0]] = t
            if p is not None:
                out.append((i, ((t - p) % M, (t - p2) % M if (GAP_TOLERANT and p2 is not None) else None)))
        return out
    for i, v in enumerate(views):
        r = _residual(sp, v[1], v[2], intra)
        if r is not None:
            out.append((i, r))
        if limit and len(out) >= limit:
            break
    return out


def _gain(sp, views, ntype, intra, params=None, charge_model=True):
    """(support, hits, n, learned constant, gain bits) of the spec on the views. If params is given the constant is not re-learned."""
    rs = _residuals(sp, views, intra)
    n = len(rs)
    if n < 1:
        return 0.0, 0, 0, None, -1e9
    ks = [r for _, r in rs]
    k = params if params is not None else _mode([x[0] if sp.type == "counter" else x for x in ks])[0]
    hits = sum(1 for x in ks if _hit(sp, x, k))
    p = hits / n
    tv = [_field(views[i][2], sp.toff, sp.w, sp.e) for i, _ in rs]
    model = (_spec_bits(ntype, sp) + 8.0 * sp.w) if charge_model else 0.0    # held-out scoring: the model was paid for on the learning half
    data = n * _h2(p) + (n - hits) * 8.0 * sp.w
    return p, hits, n, k, _null_bits(tv, sp.w) - model - data


def _table_candidates(views, intra, maxoff):
    out = []
    for w in (1, 2):
        for e in (("be",) if w == 1 else ("be", "le")):
            for toff in range(0, maxoff + 1):
                for d in range(0, maxoff + 1):
                    if intra and d < toff + w and toff < d + 1:
                        continue
                    out.append(Spec("table", toff, w, e, a=d))
    return out


def _table_fit(sp, views, mapping=None, charge_model=True):
    """(support, hits, n, mapping, gain). The table maps the selector byte to the modal target value."""
    pairs = []
    for v in views:
        t = _field(v[2], sp.toff, sp.w, sp.e)
        d = _field(v[1], sp.a, 1, "be")
        if t is not None and d is not None:
            pairs.append((d, t))
    n = len(pairs)
    if n < 1:
        return 0.0, 0, 0, None, -1e9
    if mapping is None:
        by = collections.defaultdict(list)
        for d, t in pairs:
            by[d].append(t)
        if len(by) > 8:
            return 0.0, 0, n, None, -1e9
        mapping = {d: _mode(ts)[0] for d, ts in by.items()}
    hits = sum(1 for d, t in pairs if mapping.get(d) == t)
    p = hits / n
    model = (len(mapping) * (8.0 + 8.0 * sp.w)) if charge_model else 0.0   # the spec index bits are added by the caller
    data = n * _h2(p) + (n - hits) * 8.0 * sp.w
    return p, hits, n, mapping, _null_bits([t for _, t in pairs], sp.w) - model - data


def _prediction(sp, src, k):
    """What the relation predicts for the target of a view, from its source alone (None when it does not apply). Not defined for counter."""
    M = 1 << (8 * sp.w)
    if sp.type == "affine":
        v = _field(src, sp.a, sp.w, sp.e)
        return None if v is None else (v + k) % M
    if sp.type == "xor":
        v = _field(src, sp.a, sp.w, sp.e)
        return None if v is None else v ^ k
    if sp.type == "length":
        return sp.a * len(src) + k
    if sp.type == "checksum":
        sd = _span(src, _tstart(src, sp.toff), sp.w, sp.b, sp.c)
        return None if sd is None else FAMILIES[sp.a][1](sd) ^ k
    if sp.type == "table":
        d = _field(src, sp.a, 1, "be")
        return None if d is None else k.get(d)
    return None


STEPS = (1, 3, 7, 13, 29, 41, 53, 67, 83, 97, 113, 131)


def _controls(sp, views, intra, k, want=300):
    """Mismatched views: source from view i, target from view j, kept only when the model's prediction for i differs from its prediction for j (informative controls:
    under a true relation the expected control support is then 0, also for a many-to-one table)."""
    n = len(views)
    if sp.type == "counter":
        return list(reversed(views)), n
    feats = [_prediction(sp, v[1], k) for v in views]
    out = []
    for st in STEPS:
        for i in range(n):
            j = (i + st) % n
            if j != i and feats[i] is not None and feats[j] is not None and feats[i] != feats[j]:
                out.append((views[i][0], views[i][1], views[j][2], 0))
        if len(out) >= want:
            break
    return out, len(out)


def _split(views, seed="rl"):
    """Two halves of the lineages, balanced by view count: lineages in decreasing size (ties by a seeded hash) go to the half with fewer views so far."""
    cnt = collections.Counter(v[0] for v in views)
    order = sorted(cnt, key=lambda l: (-cnt[l], hashlib.sha256((seed + "|" + str(l)).encode()).digest()))
    a, b, na, nb = set(), set(), 0, 0
    for l in order:
        if na <= nb:
            a.add(l); na += cnt[l]
        else:
            b.add(l); nb += cnt[l]
    return [v for v in views if v[0] in a], [v for v in views if v[0] in b]


def _prune(sp, views, intra, k0=8, keep=0.6):
    """Cheap early abort: on the first applicable views the modal residual must account for most of them."""
    rs = _residuals(sp, views, intra, limit=2 * k0)
    if len(rs) < k0:
        return False
    return _mode([r for _, r in rs])[1] >= keep * len(rs)


def mine(views, intra, types=TYPES, min_views=MIN_VIEWS, min_support=MIN_SUPPORT, heldout=True, control=True, gain_min=0.0, maxoff=MAXOFF, seed="rl", return_rejected=False):
    """Admitted relations of a view list, best gain first, targets non-overlapping. Each relation is a dict (tagged acquired from observation)."""
    types = tuple(types)
    lins = sorted(set(v[0] for v in views))
    specs = _enumerate(types, maxoff, intra)
    tabs = _table_candidates(views, intra, maxoff) if "table" in types else []
    ntype = collections.Counter(sp.type for sp in specs + tabs)
    cands = []
    for sp in specs:
        if sp.type != "counter" and not _prune(sp, views, intra):
            continue
        p, h, n, k, g = _gain(sp, views, ntype, intra)
        if n >= min_views and p >= min_support and g > gain_min:
            cands.append((g, sp, p, n, k))
    for sp in tabs:
        p, h, n, mp, g = _table_fit(sp, views)
        if mp is not None:
            g -= _log2(ntype["table"])
        if n >= min_views and p >= min_support and g > gain_min and mp is not None:
            cands.append((g, sp, p, n, mp))
    cands.sort(key=lambda c: -c[0])
    kept, used, rejected = [], [], []
    A, B = _split(views, seed)
    for g, sp, p, n, k in cands:
        lo = _tstart_nominal(sp)
        if any(_overlap(lo, sp.w, u) for u in used):
            continue
        rec, ok = _validate(sp, views, intra, k, p, n, g, ntype, A, B, lins, control, heldout, min_support)
        if ok:
            kept.append(rec)
            used.append((lo, sp.w))
        elif return_rejected and len(rejected) < 12:
            rejected.append(rec)
    return kept + rejected if return_rejected else kept


def _validate(sp, views, intra, k, p, n, g, ntype, A, B, lins, control=True, heldout=True, min_support=MIN_SUPPORT):
    """Control, held-out lineage split and provenance for one candidate. Returns (record, admitted)."""
    rec = {"spec": sp.describe(), "constant": _jsonable(k), "support": round(p, 4), "views": n, "gain_bits": round(g, 1), "heldout": None, "control_support": None}
    ok = True
    reason, weak = [], False
    if control:
        ctrl_views, nctrl = _controls(sp, views, intra, k)
        rec["control_pairs"] = nctrl
        cs = _ctrl_support(sp, ctrl_views, intra, k)
        rec["control_support"] = round(cs, 4)
        if nctrl < MIN_CTRL:
            ok = False; reason.append("unidentifiable: the source feature barely varies")
        if sp.type == "table":    # a table has chance support (the modal share), so its control is the MDL gain on the mismatched views, which must be <= 0
            rec["control_gain_bits"] = round(_table_fit(sp, ctrl_views, mapping=k)[4], 1)
            ok = ok and rec["control_gain_bits"] <= 0
            if rec["control_gain_bits"] > 0: reason.append("control")
        else:
            ok = ok and cs <= CTRL_MAX
            if cs > CTRL_MAX: reason.append("control")
    if heldout:
        if len(lins) < 2:
            rec["heldout"] = "single-lineage"
            ok = False; reason.append("single-lineage")
        else:
            ho = []
            for tr, te in ((A, B), (B, A)):
                if not tr or not te:
                    ok = False
                    continue
                ho.append(_heldout(sp, tr, te, intra, ntype))
            rec["heldout"] = ho
            floor = HO_SUPPORT if HO_SUPPORT is not None else min_support
            ok = ok and len(ho) == 2 and all(x["support"] >= floor and x["gain_bits"] > 0 for x in ho)
            if ok and not all(x["informative"] for x in ho):
                ok = False; weak = True; reason.append("held-out-uninformative")
    rec["status"] = "admitted" if ok else ("weak" if weak else "rejected")      # weak: passes everything but a held-out half is uninformative, so not lineage-validated
    if not ok and "heldout" not in "".join(reason) and isinstance(rec["heldout"], list):
        reason.append("heldout")
    rec["reasons"] = reason
    rec["provenance"] = {"acquired_from": "observation", "host_extracted": False,
                         "relation_type_origin": "echo-baseline" if (sp.type == "affine" and k == 0) else "acquired-new-type"}
    return rec, ok


def _tstart_nominal(sp):
    return sp.toff if sp.toff >= 0 else 10 ** 6 + sp.toff    # tail targets overlap only with each other


def _overlap(lo, w, u):
    return lo < u[0] + u[1] and u[0] < lo + w


def _jsonable(k):
    return {str(a): b for a, b in k.items()} if isinstance(k, dict) else k


def _ctrl_support(sp, cviews, intra, k):
    if sp.type == "counter":
        rs = _residuals(sp, cviews, intra)
    elif sp.type == "table":
        pr = _table_fit(sp, cviews, mapping=k)
        return pr[0]
    else:
        rs = _residuals(sp, cviews, intra)
    if not rs:
        return 0.0
    return sum(1 for _, r in rs if _hit(sp, r, k)) / len(rs)


def _informative(sp, te, k):
    """A held-out half validates only if it has at least MIN_VIEWS views whose predictions are not all equal (for a counter: whose target values are not all equal)."""
    if k is None:
        return False
    if sp.type == "counter":
        vals = [_field(v[2], sp.toff, sp.w, sp.e) for v in te]
    else:
        vals = [_prediction(sp, v[1], k) for v in te]
    vals = [x for x in vals if x is not None]
    return len(vals) >= MIN_VIEWS and len(set(vals)) >= 2


def _heldout(sp, tr, te, intra, ntype):
    if sp.type == "table":
        _, _, _, mp, _ = _table_fit(sp, tr)
        if mp is None:
            return {"support": 0.0, "gain_bits": -1e9, "views": 0, "informative": False}
        p, h, n, _, g = _table_fit(sp, te, mapping=mp, charge_model=False)
        return {"support": round(p, 4), "gain_bits": round(g, 1), "views": n, "informative": _informative(sp, te, mp)}
    _, _, _, k, _ = _gain(sp, tr, ntype, intra)
    p, h, n, _, g = _gain(sp, te, ntype, intra, params=k, charge_model=False)
    return {"support": round(p, 4), "gain_bits": round(g, 1), "views": n, "informative": _informative(sp, te, k)}


# ------------------------------------------------------------------ report
def run(datasets, types=TYPES, **kw):
    """datasets: {name: (views, intra)}. Returns a relation-learner/1 report."""
    out = {}
    for name, (views, intra) in sorted(datasets.items()):
        out[name] = {"views": len(views), "lineages": len(set(v[0] for v in views)), "intra": intra, "relations": mine(views, intra, types, **kw)}
    cfg = dict(CFG)
    return {"schema": SCHEMA, "config_sha256": hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest(), "provenance_note": "every relation is acquired from observation; none is host-extracted", "datasets": out}


def views_intra(msgs):
    """msgs: [(lineage, bytes)] -> views for intra-message relations."""
    return [(l, m, m, i) for i, (l, m) in enumerate(msgs)]


def views_pair(prs):
    """prs: [(lineage, src, dst)] -> views for cross-message relations."""
    return [(l, s, d, i) for i, (l, s, d) in enumerate(prs)]
