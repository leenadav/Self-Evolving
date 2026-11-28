#!/usr/bin/env python3
"""E0-S tally per E0S_COUNT_METHOD_v2.md (Python 3.9, stdlib only). Usage: e0s_tally.py [--self-test]"""
import json, math, sys, os, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
def theta(R, eps): return math.log2(2.0 * R / eps)
CELLS = [(R, e) for R in (1, 10, 90) for e in (1e-3, 1e-4, 1e-6)]
THRESH = [(('R%d eps%g' % c), theta(*c)) for c in CELLS] + [('20', 20.0), ('27.4', 27.4)]
def integ_bits(it):
    k = it['k']; a = it['algo']
    if a == 'crc' or a == 'digest': b = k
    elif a == 'ones': b = k - 1
    elif a == 'additive': b = k - 2
    elif a == 'adler': b = k - 8
    elif a in ('pk-aead', 'pk-signature'): b = min(k, 128)
    else: raise ValueError(a)
    if it['coverage_bytes'] < math.ceil(2 * k / 8): return 0.0
    return float(b)
def length_class(items, H):
    ls = [i for i in items if i['cls'] == 'length']
    tl = [i for i in items if i['cls'] == 'tiling']
    b = 0.0
    if ls: b += max(0.0, H - math.log2(ls[0]['slack']))
    b += 2.0 * (len(ls) - 1 if ls else 0) + 2.0 * len(tl)
    return min(b, 8.0)
def grammar_bits(items, H, use):
    its = [i for i in items if use(i)]
    lc = length_class(its, H)
    en = min(12.0, sum(max(0.0, min(i['b'] - math.log2(i['k']), 0.375 * i['b'])) for i in its if i['cls'] == 'enum'))
    rd = min(32.0, sum(min(i['b'], 16) for i in its if i['cls'] == 'redundancy'))
    return min(32.0, lc + en + rd)
def echo_bits(items, use, ok):
    best = {}
    for i in items:
        if i['cls'] != 'echo' or not use(i) or not ok(i): continue
        b = min(8 * i['w'], 32, i.get('eff_bits', 32))
        best[i['pair']] = max(best.get(i['pair'], 0), b)
    return min(32.0, sum(best.values()))
def build(path=None):
    d = json.load(open(path or os.path.join(HERE, 'e0s_structures.json')))
    m1 = json.load(open(os.path.join(HERE, 'e0s_m1_from_e0e.json')))['m1']
    S = d['structures']
    place = {}
    for k, v in S.items():
        for i in v['items']:
            if i['cls'] == 'echo': place.setdefault((i['placement']), set()).add(k.split('|')[0])
    return d, S, m1, place
def scores(S, m1, place, H=3.5, low=False, ignoreD=False, turn=False):
    out = {}
    use = lambda i: (i['conf'] in ('high', 'med') or low)
    for k, v in S.items():
        h = k.split('|')[0]
        its = v['items']
        a = sum(integ_bits(i) for i in its if i['cls'] == 'integrity' and use(i) and not i['keyed'] and (i['turn'] == 1 or turn))
        clean = lambda i: ignoreD or (i['high_entropy'] and len(place[i['placement']] - {h}) == 0)
        dd = echo_bits(its, use, clean)
        b = grammar_bits(its, H, use)
        out[k] = dict(a=a, d=dd, b=b, m1=m1.get(k, 0), A=v['a_turn1'])
    return out
def tally(sc, mode):
    heads = {}
    for k, s in sc.items(): heads.setdefault(k.split('|')[0], []).append((k, s))
    res = {}
    for name, th in THRESH:
        cap = out_a = strict = 0
        for h, subs in heads.items():
            def val(s):
                if mode == 'sum': return s['a'] + s['d'] + s['b']
                if mode == 'const': return s['a'] + s['d'] + s['b'] + 6.88 * s['m1']
                return max(s['a'], s['d'], s['b'])
            capable = [(k, s) for k, s in subs if val(s) >= th]
            if capable:
                cap += 1
                if any(not s['A'] for k, s in capable): out_a += 1
                if all(not s['A'] for k, s in subs) and capable: strict += 1
        res[name] = dict(capable=cap, outside_A=out_a, strict_outside_A=strict, theta=round(th, 2))
    return res
def main():
    d, S, m1, place = build()
    sc = {}
    sc['primary'] = scores(S, m1, place)
    sc['S-low'] = scores(S, m1, place, low=True)
    sc['S-D'] = scores(S, m1, place, ignoreD=True)
    sc['S-turn'] = scores(S, m1, place, turn=True)
    sc['Hlen3'] = scores(S, m1, place, H=3.0)
    sc['Hlen6'] = scores(S, m1, place, H=6.0)
    T = {'primary': tally(sc['primary'], 'max'), 'S-sum': tally(sc['primary'], 'sum'), 'S-const': tally(sc['primary'], 'const'),
         'S-low': tally(sc['S-low'], 'max'), 'S-D': tally(sc['S-D'], 'max'), 'S-turn': tally(sc['S-turn'], 'max'),
         'Hlen3': tally(sc['Hlen3'], 'max'), 'Hlen6': tally(sc['Hlen6'], 'max')}
    P = sc['primary']
    heads = sorted(set(k.split('|')[0] for k in P))
    ka1 = [k for k, s in P.items() if s['a'] >= 28 or (s['a'] >= 16 and s['m1'] >= 2)]
    kd1 = [k for k, s in P.items() if s['d'] >= 24]
    kb1 = [k for k, s in P.items() if s['b'] >= 20]
    Hs = lambda ks: sorted(set(k.split('|')[0] for k in ks))
    res = dict(structures_sha256=hashlib.sha256(open(os.path.join(HERE, 'e0s_structures.json'), 'rb').read()).hexdigest(),
               n_subprotocols=len(S), n_headings_with_structure=len(heads),
               scores_primary={k: {x: (round(y, 2) if isinstance(y, float) else y) for x, y in s.items()} for k, s in P.items()},
               tallies=T,
               kills=dict(K_A1=dict(n=len(Hs(ka1)), headings=Hs(ka1), killed=len(Hs(ka1)) < 3),
                          K_D1=dict(n=len(Hs(kd1)), headings=Hs(kd1), killed=len(Hs(kd1)) < 2),
                          K_B1=dict(n=len(Hs(kb1)), headings=Hs(kb1), killed=len(Hs(kb1)) < 2)))
    c = T['primary']['R10 eps1e-06']
    res['K_AUTH'] = dict(cell_eps1e6_R10=c, capable_lt_3=c['capable'] < 3, outside_A_zero=c['outside_A'] == 0, killed_v2=(c['capable'] < 3 and c['outside_A'] == 0))
    json.dump(res, open(os.path.join(HERE, 'e0s_tally.json'), 'w'), indent=1)
    print(json.dumps(dict(T=T['primary'], kills=res['kills']), indent=1))
def selftest():
    assert abs(theta(10, 1e-6) - 24.253) < 0.01 and abs(theta(90, 1e-6) - 27.4) < 0.05
    assert integ_bits(dict(k=16, algo='crc', coverage_bytes=4)) == 16 and integ_bits(dict(k=16, algo='crc', coverage_bytes=3)) == 0
    assert integ_bits(dict(k=16, algo='ones', coverage_bytes=8)) == 15
    its = [dict(cls='length', slack=4, conf='high'), dict(cls='tiling', conf='high')]
    assert abs(length_class(its, 3.5) - 3.5) < 1e-9
    assert abs(grammar_bits([dict(cls='enum', b=8, k=16, conf='high')], 3.5, lambda i: True) - 3.0) < 1e-9
    print('self-test ok')
if __name__ == '__main__':
    selftest() if '--self-test' in sys.argv else main()
