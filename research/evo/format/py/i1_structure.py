"""I1 structure layer (Synthesis lane): repetition and nesting over the typed spans that I1's trace gives.

Interface agreed with M1 (phase4/i1/structure/INTERFACE.md 34fb1d87 and M1's answers, 29 Dec):
  fit(spans_by_seed, ask, budget) -> grammar      spans_by_seed: {seed name: (seed bytes, [span dict, ...])}
  check(grammar, data) -> True / False / None     False = a confirmed structure rule is broken; None = not covered
A span dict has start, end, kind (const|uint|varint|text_number|tag|checksum|free), and may have value_hex, width,
endian, base, use (length|offset|count|skip), target [a, b], loop (opaque site id), iter, confirmed, compared.

Rule kinds (all supplied knowledge, R):
  record template  the spans of one loop iteration at fixed offsets from the record start, constant bytes kept;
  stride           where the next record starts: fixed, or a field's value rounded up to m, plus c;
  tag alternative  one stride per value of a compared tag when a single stride does not fit;
  driver           what ends the repetition: a terminator record, a count value, or filling the region;
  nesting          a loop whose records fill each record of another loop (depth <= 4).
A rule may reject only after the oracle confirmed it on the seeds: duplicating and dropping a record (count adjusted
where the driver is a count) must be accepted, and breaking a constant of the template must be refused.
Uses only the spans, the seed bytes and ask(); reads no parser source, seed makers or test files.
"""
ROUND = (1, 2, 4, 8, 16, 512)
DEPTH = 4


# ---------- reading and writing one field ----------
def _endian(e): return 'big' if e in ('be', 'big') else 'little'


def _dec(f, b, p):
    """Value of field f (kind, w, endian, base) read from b at p, or None."""
    w = f['w']
    if p < 0 or p + w > len(b): return None
    raw = bytes(b[p:p + w]); k = f['kind']
    if k in ('uint', 'tag', 'checksum'): return int.from_bytes(raw, _endian(f.get('endian')))
    if k == 'text_number':
        t = raw.strip(b'\x00 ')
        try: return int(t, f.get('base') or 10) if t else 0
        except ValueError: return None
    if k == 'varint':
        v = s = 0
        for x in raw: v |= (x & 127) << s; s += 7
        return v
    if k == 'const': return raw
    return None


def _enc(f, v):
    """Bytes of value v in field f's encoding and width, or None."""
    w, k = f['w'], f['kind']
    if k in ('uint', 'tag'): return v.to_bytes(w, _endian(f.get('endian'))) if 0 <= v < 1 << (8 * w) else None
    if k == 'text_number':
        base = f.get('base') or 10; digs = ''
        while v or not digs: digs = '0123456789abcdef'[v % base] + digs; v //= base
        return digs.rjust(w - 1, '0').encode() + b'\x00' if len(digs) <= w - 1 else None
    return None


def _fld(sp):
    return {'w': sp['end'] - sp['start'], 'kind': sp['kind'], 'endian': sp.get('endian'), 'base': sp.get('base'),
            'use': sp.get('use')}


# ---------- observed loops ----------
def _usable(sp): return sp.get('confirmed', True) is True and sp.get('loop') is not None  # only confirmed spans


def _iters(spans):
    """{site: [span by iteration order]} for every looping site of one seed."""
    by = {}
    for sp in spans:
        if _usable(sp): by.setdefault(sp['loop'], []).append(sp)
    return {s: sorted(v, key=lambda x: x.get('iter', 0)) for s, v in by.items()}


def _record_fields(spans, lo, hi):
    """{site: span} of the looping spans that start in [lo, hi), first occurrence per site."""
    f = {}
    for sp in sorted(spans, key=lambda x: x['start']):
        if _usable(sp) and lo <= sp['start'] < hi: f.setdefault(sp['loop'], sp)
    return f


# ---------- fitting one loop inside a set of regions ----------
def _fit_stride(rows, uses):
    """rows: [(gap, {site: value})] -> fixed, field-driven, or None."""
    sites = set.intersection(*(set(v) for _, v in rows)) if rows else set()
    # a field the trace saw used as a length or skip comes first: it explains the gaps even when they happen to agree
    for s in sorted(sites, key=lambda s: (uses.get(s) not in ('length', 'skip'), str(s))):
        if not all(isinstance(v[s], int) for _, v in rows): continue
        if uses.get(s) not in ('length', 'skip') and len({v[s] for _, v in rows}) < 2: continue
        for m in ROUND:
            cs = {g - (-(-v[s] // m) * m) for g, v in rows}
            if len(cs) == 1: return {'type': 'field', 'site': s, 'round': m, 'add': cs.pop()}
    gaps = {g for g, _ in rows}
    if len(gaps) == 1: return {'type': 'fixed', 'gap': gaps.pop()}
    return None


def _fit_loop(site, groups, top):
    """groups: [(data, spans, lo, hi, [anchor positions in [lo, hi)])]; at least one group has >= 2 records.
    Returns a rule or None."""
    recs = []  # (data, anchor, next anchor or None, fields, group index)
    for gi, (d, spans, lo, hi, anc) in enumerate(groups):
        for j, p in enumerate(anc):
            q = anc[j + 1] if j + 1 < len(anc) else None
            recs.append((d, p, q, _record_fields(spans, p, hi if q is None else q), gi))
    if not recs or max(len(g[4]) for g in groups) < 2: return None
    inner = [r for r in recs if r[2] is not None]
    common = set.intersection(*(set(r[3]) for r in inner))
    tmpl = {}
    for s in common:
        offs = {r[3][s]['start'] - r[1] for r in inner}
        if len(offs) != 1: continue
        ent = dict(_fld(inner[0][3][s]), off=offs.pop())
        if ent['kind'] == 'const':
            vals = {bytes(r[0][r[1] + ent['off']:r[1] + ent['off'] + ent['w']]) for r in inner}
            if len(vals) != 1: continue
            ent['value'] = vals.pop().hex()
        tmpl[str(s)] = ent
    # bytes that are the same at the same offset in every record (first 16 bytes), traced or not
    allr = [r for r in recs if r[2] is not None] or recs
    k = min([16] + [r[2] - r[1] for r in allr if r[2] is not None])
    off = 0
    while off < k:
        if len({r[0][r[1] + off] if r[1] + off < len(r[0]) else None for r in allr}) == 1 and \
                not any(t['off'] <= off < t['off'] + t['w'] for t in tmpl.values()):
            z = off
            while z < k and len({r[0][r[1] + z] if r[1] + z < len(r[0]) else None for r in allr}) == 1 and \
                    not any(t['off'] <= z < t['off'] + t['w'] for t in tmpl.values()): z += 1
            if z - off >= 2:
                tmpl['bytes@%d' % off] = {'w': z - off, 'kind': 'const', 'endian': None, 'base': None, 'use': None,
                                          'off': off, 'value': bytes(allr[0][0][allr[0][1] + off:allr[0][1] + z]).hex()}
            off = z
        else: off += 1
    rows = [(r[2] - r[1], {s: _dec(t, r[0], r[1] + t['off']) for s, t in tmpl.items()}) for r in inner]
    uses = {k: t.get('use') for k, t in tmpl.items()}
    stride = _fit_stride(rows, uses)
    if stride is None:
        for t in [s for s in tmpl if tmpl[s]['kind'] == 'tag']:
            by = {}
            for g, v in rows: by.setdefault(v.get(t), []).append((g, v))
            per = {k: _fit_stride(r, uses) for k, r in by.items()}
            if all(per.values()): stride = {'type': 'tag', 'site': t, 'per': {str(k): v for k, v in per.items()}}; break
    if stride is None: return None
    # tail: the same bytes end every record (all groups, the last record included), 2..8 bytes
    ends = []
    for d, spans, lo, hi, anc in groups:
        for j, p in enumerate(anc):
            q = anc[j + 1] if j + 1 < len(anc) else _next({'stride': stride, 'tmpl': tmpl}, d, p)
            if q is None or q > hi or q - p < 2: ends = None; break
            ends.append(bytes(d[max(p, q - 8):q]))
        if ends is None: break
    tail = b''
    if ends:
        k = min(len(e) for e in ends)
        while len(tail) < k and len({e[len(e) - len(tail) - 1:] for e in ends}) == 1: tail = ends[0][len(ends[0]) - len(tail) - 1:]
    starts = {g[4][0] - g[2] for g in groups if g[4]}
    if len(starts) != 1: return None
    rule = {'site': str(site), 'tmpl': tmpl, 'stride': stride, 'start': starts.pop(), 'driver': None,
            'tail': tail.hex() if len(tail) >= 2 else None,
            'parent': None, 'confirmed': False}
    # driver 1: terminator = the last anchor's bytes are the same in every group and unlike every earlier anchor
    aw = max(1, min(r[3][site]['end'] - r[3][site]['start'] for r in recs if site in r[3]))
    lastv = {bytes(g[0][g[4][-1]:g[4][-1] + aw]) for g in groups if g[4]}
    earlier = {bytes(r[0][r[1]:r[1] + aw]) for r in inner}
    if len(lastv) == 1 and not lastv & earlier and sum(1 for g in groups if g[4]) >= 2:
        rule['driver'] = {'type': 'terminator', 'value': lastv.pop().hex(), 'w': aw}
        return rule
    # driver 1b: terminator = the same 8 bytes stand where the walk of the last record ends, in every group, and
    # no record starts with them (the parser's end marker, even if the trace shows no comparison there)
    tv, firsts8 = set(), {bytes(r[0][r[1]:r[1] + 8]) for r in recs}
    for d, spans, lo, hi, anc in groups:
        if not anc: continue
        e = _next(rule, d, anc[-1])
        tv.add(None if e is None or e + 8 > hi else bytes(d[e:e + 8]))
    if len(tv) == 1 and None not in tv and not tv & firsts8 and sum(1 for g in groups if g[4]) >= 2:
        rule['driver'] = {'type': 'terminator', 'value': tv.pop().hex(), 'w': 8}
        return rule
    # driver 2 (top level only): count = a non-looping field whose value is the record count in every seed
    if top:
        cand = None
        for d, spans, lo, hi, anc in groups:
            here = {(sp['start'], sp['end'], sp['kind'], sp.get('endian'), sp.get('base')) for sp in spans
                    if sp.get('loop') is None and sp['kind'] in ('uint', 'varint', 'text_number')
                    and _dec(_fld(sp), d, sp['start']) == len(anc)}
            cand = here if cand is None else cand & here
        if cand:
            s0, e0, kd, en, bs = sorted(cand)[0]
            rule['driver'] = {'type': 'count', 'pos': s0, 'w': e0 - s0, 'kind': kd, 'endian': en, 'base': bs}
            return rule
    # driver 3: fill = the last record ends at the same distance from the region's end in every group
    tails = set()
    for d, spans, lo, hi, anc in groups:
        if not anc: continue
        e = _next(rule, d, anc[-1])
        tails.add(None if e is None else hi - e)
    if len(tails) == 1 and None not in tails:
        rule['driver'] = {'type': 'fill', 'trailer': tails.pop()}
        return rule
    return None


# ---------- walking ----------
def _next(rule, d, p):
    st = rule['stride']
    if st['type'] == 'tag':
        t = rule['tmpl'][st['site']]
        st = st['per'].get(str(_dec(t, d, p + t['off'])))
        if st is None: return None
    if st['type'] == 'fixed': return p + st['gap']
    t = rule['tmpl'][st['site']]
    v = _dec(t, d, p + t['off'])
    if not isinstance(v, int): return None
    return p + (-(-v // st['round']) * st['round']) + st['add']


def walk(rule, d, lo=0, hi=None, why=False):
    """One loop over d[lo:hi] -> (verdict, [(start, end) of each record]) and, with why=True, the reason of a False:
    'end' (the data ran out before the repetition ended), 'const' (a template constant differs), 'size' (a record's
    size field gives no next record or one past the region), 'count' (the count field is unreadable)."""
    hi = len(d) if hi is None else hi
    p, recs, drv = lo + rule['start'], [], rule['driver']
    res = lambda v, r=None: (v, recs, r) if why else (v, recs)
    want = _dec(drv, d, drv['pos']) if drv['type'] == 'count' else None
    if drv['type'] == 'count' and want is None: return res(False, 'count')
    while len(recs) <= len(d):
        if drv['type'] == 'terminator' and bytes(d[p:p + drv['w']]).hex() == drv['value']: return res(True)
        if drv['type'] == 'count' and len(recs) == want: return res(True)
        if drv['type'] == 'fill' and p == hi - drv['trailer']: return res(True)
        if drv.get('end_ok') and p == hi: return res(True)
        if p >= hi: return res(False, 'end')
        for t in rule['tmpl'].values():
            if 'value' in t and bytes(d[p + t['off']:p + t['off'] + t['w']]).hex() != t['value']:
                return res(False, 'end' if p + t['off'] + t['w'] > hi else 'const')
        for t in rule['tmpl'].values():
            if t['kind'] in ('text_number', 'varint') and p + t['off'] + t['w'] <= hi and _dec(t, d, p + t['off']) is None:
                return res(False, 'field')
        q = _next(rule, d, p)
        if q is None or q <= p: return res(False, 'size')
        if q > hi: return res(False, 'end')
        tl = rule.get('tail')
        if tl and bytes(d[q - len(tl) // 2:q]).hex() != tl: return res(False, 'tail')
        recs.append((p, q)); p = q
    return res(None)


def _regions(grammar, rule, d):
    """[(lo, hi)] regions in which `rule` is walked: the whole file, or each record of its parent; None if a parent
    is broken."""
    if rule['parent'] is None: return [(0, len(d))]
    par = grammar['rules'][rule['parent']]
    out = []
    for lo, hi in _regions(grammar, par, d) or []:
        v, recs = walk(par, d, lo, hi)
        if v is not True: return None
        out += recs
    return out


# ---------- confirmation ----------
def _resize(grammar, rule, orig, b, p, delta):
    """b (orig changed at or after p by delta bytes) with every ancestor record of orig that contains p told that it
    grew by delta (its stride field rewritten), or None if an ancestor's size is not a plain field. Ancestor fields lie
    before p, so their places are the same in orig and b."""
    while rule['parent'] is not None:
        par = grammar['rules'][rule['parent']]
        regs = _regions(grammar, par, orig)
        if regs is None: return None
        hit = None
        for lo, hi in regs:
            v, recs = walk(par, orig, lo, hi)
            hit = hit or next(((a, z) for a, z in recs if a <= p < z), None)
        st = par['stride']
        if hit is None or st['type'] != 'field': return None
        t = par['tmpl'][st['site']]; a = hit[0] + t['off']
        if a + t['w'] > p: return None
        old = _dec(t, orig, a)
        if not isinstance(old, int) or delta % st['round'] or old % st['round']: return None
        e = _enc(t, old + delta)
        if e is None or len(e) != t['w']: return None
        b = b[:a] + e + b[a + t['w']:]
        rule = par
    return b


def _variants(grammar, rule, d):
    """Variants of seed d: one record duplicated, one dropped (both expected accepted, with a count driver or the
    enclosing records' length fields rewritten), one template constant broken (expected refused)."""
    regs = _regions(grammar, rule, d)
    if not regs: return []
    recs, lo, hi = [], 0, 0
    for lo, hi in regs:
        ok, recs = walk(rule, d, lo, hi)
        if ok is True and recs: break
    else: return []
    (p, q) = recs[0]; rec = d[p:q]; n = q - p
    dup = d[:q] + rec + d[q:]
    drop = (d[:p] + d[q:]) if len(recs) >= 2 else None  # zero records may be refused for other reasons
    drv = rule['driver']
    if drv['type'] == 'count':
        fx = []
        for v, b in ((len(recs) + 1, dup), (len(recs) - 1, drop)):
            e = _enc(drv, v)
            fx.append(None if b is None or e is None or drv['pos'] >= p else b[:drv['pos']] + e + b[drv['pos'] + drv['w']:])
        dup, drop = fx
    if rule['parent'] is not None:
        dup = dup and _resize(grammar, rule, d, dup, p, n)
        drop = drop and _resize(grammar, rule, d, drop, p, -n)
    out = [(dup, True), (drop, True)]
    for key, t in rule['tmpl'].items():  # probes: does the parser check this constant? (dropped if not)
        if 'value' in t:
            a = p + t['off']
            out.append((d[:a] + bytes([d[a] ^ 0x5a]) + d[a + 1:], 'const_ok:' + key))
    if rule.get('tail'):
        out.append((d[:q - 1] + bytes([d[q - 1] ^ 0x5a]) + d[q:], 'tail_ok'))
    if rule['parent'] is None:
        # probes (not votes): may the repetition also end at the end of the file?
        end = recs[-1][1]
        if drv['type'] == 'terminator' and end < len(d): out.append((d[:end], 'end_ok'))
        if drv['type'] == 'fill' and drv['trailer'] > 0: out.append((d[:end], 'end_ok'))
    return [(b, w) for b, w in out if b is not None]


def _shifts(seeds, its, site, grammar, par):
    """Candidate distances from a record's start back to its anchor span: 0; the first anchor's distance from the
    start of its region (records that tile the region from its start); the start of a range that a checksum span in
    the record covers. Each candidate is tried in this order until one is confirmed."""
    out = [0]
    firsts = set()
    for (d, sps), it in zip(seeds, its):
        if site not in it: continue
        a = min(sp['start'] for sp in it[site])
        if par is None: firsts.add(a)
        else:
            regs = _regions(grammar, grammar['rules'][par], d) or []
            for lo, hi in regs:
                v, recs = walk(grammar['rules'][par], d, lo, hi)
                for x, z in recs:
                    if x <= a < z: firsts.add(a - x)
        for sp in sps:
            t = sp.get('target')
            if sp['kind'] == 'checksum' and t and t[0] <= a < t[1]: out.append(a - t[0])
    if len(firsts) == 1: out.append(firsts.pop())
    near = None  # a confirmed constant just before the first anchor, at the same distance in every seed
    for (d, sps), it in zip(seeds, its):
        if site not in it: continue
        a = min(sp['start'] for sp in it[site])
        here = {a - sp['start'] for sp in sps if sp['kind'] == 'const' and sp.get('confirmed', True) is True
                and 0 < a - sp['start'] <= 16}
        near = here if near is None else near & here
    out += sorted(near or ())
    return list(dict.fromkeys(x for x in out if x >= 0))


def _edits(d, r):
    """A generic edit of d (no format knowledge): change, insert or delete a few bytes, cut the end, add bytes at the
    end, or copy a run of the file elsewhere."""
    b = bytearray(d); n = len(b); k = r.randrange(6); p = r.randrange(n + 1)
    if k == 0 and n: b[min(p, n - 1)] ^= 1 << r.randrange(8)
    elif k == 1: b[p:p] = bytes(r.randrange(256) for _ in range(r.randint(1, 16)))
    elif k == 2: del b[p:p + r.randint(1, 16)]
    elif k == 3: del b[p:]
    elif k == 4: b += bytes(r.randrange(256) if r.random() < .5 else 0 for _ in range(r.randint(1, 600)))
    elif n:
        a = r.randrange(n); z = min(n, a + r.randint(1, 600)); b[p:p] = b[a:z]
    return bytes(b)


PROBES = 24


def _chain(seeds, its, site):
    """For a numeric site whose spans include noise, keep the spans that link into chains: span x is followed by a
    span at x.start + roundup(value, m) + c. (m, c) is the pair with the most links over all seeds (at least one link in
    every seed with two or more such spans). Returns per-seed anchor lists, or None."""
    best = None
    for m in ROUND:
        for c in range(-16, 17):
            links, ok = 0, True
            for (d, sps), it in zip(seeds, its):
                v = [sp for sp in it.get(site, []) if sp['kind'] in ('uint', 'text_number', 'varint')]
                if not v: continue
                at = {sp['start'] for sp in v}
                k = 0
                for sp in v:
                    x = _dec(_fld(sp), d, sp['start'])
                    if isinstance(x, int) and (-(-x // m) * m) + c > 0 and sp['start'] + (-(-x // m) * m) + c in at: k += 1
                if k < 1 and len(v) >= 2: ok = False; break
                links += k
            if ok and links and (best is None or links > best[0]): best = (links, m, c)
    if best is None: return None
    _, m, c = best
    out = []
    for (d, sps), it in zip(seeds, its):
        v = sorted((sp for sp in it.get(site, []) if sp['kind'] in ('uint', 'text_number', 'varint')), key=lambda x: x['start'])
        at = {sp['start']: sp for sp in v}
        nxt = {}
        for sp in v:
            x = _dec(_fld(sp), d, sp['start'])
            if isinstance(x, int) and (-(-x // m) * m) + c > 0 and sp['start'] + (-(-x // m) * m) + c in at: nxt[sp['start']] = sp['start'] + (-(-x // m) * m) + c
        heads = [a for a in nxt if a not in nxt.values()]
        chain = [v[0]['start']] if len(v) == 1 else []
        if heads:
            a = min(heads); chain = [a]
            while a in nxt: a = nxt[a]; chain.append(a)
        out.append(chain)
    return out


def fit(spans_by_seed, ask, budget):
    """Grammar for the seeds. ask(bytes) -> bool is one question; at most `budget` questions are asked."""
    seeds = [(bytes(d), sps) for _, (d, sps) in sorted(spans_by_seed.items())]
    its = [_iters(sps) for _, sps in seeds]
    sites = sorted({s for it in its for s, v in it.items() if len(v) >= 2}, key=str)
    grammar = {'version': 1, 'rules': [], 'questions': 0, 'tried': []}
    used = [0]

    def confirm(rule):
        votes, ends = [], []
        for d, _ in seeds:
            for b, want in _variants(grammar, rule, d):
                if used[0] >= budget: break
                used[0] += 1; a = bool(ask(b)); rule.setdefault('log', []).append((len(b), want, a))
                if want == 'end_ok': ends.append(a)
                elif str(want).startswith('const_ok:'):
                    if a: rule['tmpl'].pop(want[9:], None)  # the parser does not check this constant
                elif want == 'tail_ok':
                    if a: rule['tail'] = None  # the parser does not check the record's last bytes
                else: votes.append(a == want)
        if ends and len(set(ends)) == 1: rule['driver']['end_ok'] = ends[0]
        elif ends: votes.append(False)  # the end behaves differently across seeds: not one rule
        # which kinds of break may reject: edits of the seeds that the rule rejects for a reason are asked; a reason
        # is reliable only if every one asked was refused (at least 3 asked)
        rnd = __import__('random').Random(len(rule['site']) * 7919 + rule['start'])
        by = {}
        for _ in range(PROBES * 20):
            if sum(len(v) for v in by.values()) >= PROBES: break
            d = seeds[rnd.randrange(len(seeds))][0]; b = _edits(d, rnd)
            if rule['parent'] is None:
                v, _, why = walk(rule, b, why=True)
            else:
                regs = _regions(grammar, rule, b)
                if not regs: continue
                v = why = None
                for lo, hi in regs:
                    v, _, why = walk(rule, b, lo, hi, why=True)
                    if v is False: break
            if v is False and len(by.get(why, [])) < PROBES // 2: by.setdefault(why, []).append(b)
        rel = []
        for why, bs in by.items():
            ok = True
            for b in bs:
                if used[0] >= budget: ok = False; break
                used[0] += 1; a = bool(ask(b)); rule.setdefault('log', []).append((len(b), 'probe ' + why, a))
                if a: ok = False; break
            if ok and len(bs) >= 3: rel.append(why)
        rule['reliable'] = rel
        rule['votes'] = [sum(votes), len(votes)]
        rule['confirmed'] = len(votes) >= 2 and all(votes)

    def _try(s, shift, par, depth, alt=None):
        groups = []
        for si, ((d, sps), it) in enumerate(zip(seeds, its)):
            anc = [sp['start'] - shift for sp in it.get(s, [])] if alt is None else [a - shift for a in alt[si]]
            if par is None: regs = [(0, len(d))]
            else:
                regs = []
                for lo, hi in _regions(grammar, grammar['rules'][par], d) or []:
                    v, recs = walk(grammar['rules'][par], d, lo, hi)
                    regs += recs if v else []
            for lo, hi in regs: groups.append((d, sps, lo, hi, [x for x in anc if lo <= x < hi]))
        if par is not None and alt is None and sum(len(g[4]) for g in groups) != sum(len(it.get(s, [])) for it in its):
            return None  # not every record of this loop lies inside the parent's records
        r = _fit_loop(s, groups, par is None)
        if r is not None: r['parent'], r['depth'], r['shift'] = par, depth, shift
        return r

    placed = set()
    for depth in range(DEPTH):
        parents = [None] if depth == 0 else [i for i, r in enumerate(grammar['rules'])
                                             if r['confirmed'] and r.get('depth') == depth - 1]
        for par in parents:
            for s in sites:
                if s in placed or (par is not None and grammar['rules'][par]['site'] == str(s)): continue
                chained = _chain(seeds, its, s)
                for shift, alt in [(x, None) for x in _shifts(seeds, its, s, grammar, par)] + \
                        ([(x, chained) for x in _shifts(seeds, its, s, grammar, par)] if chained else []):
                    r = _try(s, shift, par, depth, alt)
                    if r is None: continue
                    grammar['rules'].append(r)
                    confirm(r)
                    if r['confirmed']: placed.add(s); break
                    grammar['tried'].append(grammar['rules'].pop())
    grammar['questions'] = used[0]
    return grammar


def check(grammar, data):
    """False if a confirmed rule is broken, True if every confirmed rule walks cleanly, None if none applies."""
    d, out = bytes(data), None
    for r in grammar['rules']:
        if not r['confirmed']: continue
        regs = _regions(grammar, r, d)
        if regs is None: return False
        for lo, hi in regs:
            v, _, why = walk(r, d, lo, hi, why=True)
            if v is False and why in r.get('reliable', ()): return False
            if v is True: out = True
    return out
