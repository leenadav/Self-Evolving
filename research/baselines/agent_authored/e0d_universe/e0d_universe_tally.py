#!/usr/bin/env python3
"""E0-D universe tally per E0D_UNIVERSE_METHOD.md (Python 3.9, stdlib only). --self-test available."""
import json, math, os, re, sys, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, '..', 'e0s_census', 'e0s_structures.json')
def theta(R, e): return math.log2(2.0 * R / e)
CELLS = [(R, e) for R in (1, 10, 90) for e in (1e-3, 1e-4, 1e-6)]
TH = [('R%d eps%g' % c, theta(*c)) for c in CELLS] + [('20', 20.0), ('27.4', 27.4)]
PL = re.compile(r'^(tcp|udp) (c2s|s2c)@(\d+)->(c2s|s2c)@(\d+)$')
def pkey(pl):
    m = PL.match(pl)
    return None if not m else (m.group(1), m.group(2), int(m.group(3)), m.group(4), int(m.group(5)))
def load():
    u = json.load(open(os.path.join(HERE, 'e0d_universe_structures.json')))['universe']
    s = json.load(open(SAMPLE))['structures']
    items = []  # (origin, family, a_nz, a_zero, item)
    for f, v in u.items():
        for i in v['items']: items.append(('U', f, v['a_nz'], v['a_zero'], i))
    for k, v in s.items():
        for i in v['items']:
            if i['cls'] == 'echo':
                d = dict(name=i['name'], w=i['w'], placement=i['placement'] + ('' if i['placement'].startswith('hdr') else ''), high_entropy=i['high_entropy'],
                         conf=i['conf'], turn=1 if i['pair'] == '1-2' else 9, pair=i['pair'], derived=False)
                if 'eff_bits' in i: d['eff_bits'] = i['eff_bits']
                items.append(('S', k, bool(v['a_turn1']), bool(v['a_turn1']), d))
    return items
def collides(me, items, mode, only_origin=None):
    fam = me[1].split('|')[0] if me[0] == 'S' else me[1]
    k = pkey(me[4]['placement'])
    for o in items:
        if o is me: continue
        ofam = o[1].split('|')[0] if o[0] == 'S' else o[1]
        if ofam == fam: continue
        if only_origin and o[0] != only_origin: continue
        ok = pkey(o[4]['placement'])
        if k is None or ok is None:
            if o[4]['placement'] == me[4]['placement']: return True
            continue
        if mode == 'tuple' and (ok[:5] == k[:5] and o[4]['w'] == me[4]['w']): return True
        if mode == 'impl' and ok[:5] == k[:5] and o[4]['w'] >= me[4]['w']: return True
    return False
def scores(items, low=False, ignore=False, turn=False, mode='tuple', noderived=False, only_origin=None):
    best = {}
    for it in items:
        o, fam, anz, azr, i = it
        if i['conf'] not in ('high', 'med') and not low: continue
        if i['turn'] > 4 and not turn: continue
        if noderived and i['derived']: continue
        if not ignore:
            if not i['high_entropy']: continue
            if collides(it, items, mode, only_origin): continue
        b = min(8 * i['w'], 32, i.get('eff_bits', 32))
        key = (o, fam)
        d = best.setdefault(key, dict(pairs={}, a_nz=anz, a_zero=azr))
        d['pairs'][i['pair']] = max(d['pairs'].get(i['pair'], 0), b)
    return {k: dict(bits=min(32, sum(v['pairs'].values())), a_nz=v['a_nz'], a_zero=v['a_zero']) for k, v in best.items()}
def fam_of(k): return k[1].split('|')[0] if k[0] == 'S' else k[1]
def tally(sc, which):
    res = {}
    for name, th in TH:
        fams = {}
        for k, v in sc.items():
            if which != 'all' and k[0] != which: continue
            if v['bits'] >= th:
                f = fams.setdefault(fam_of(k) if k[0] == 'S' else k[1], [])
                f.append(v)
        cap = len(fams)
        out_nz = sum(1 for f in fams.values() if any(not x['a_nz'] for x in f))
        out_strict = sum(1 for f in fams.values() if any((not x['a_nz']) and (not x['a_zero']) for x in f))
        res[name] = dict(capable=cap, outside_A_nz=out_nz, outside_A_strict=out_strict, theta=round(th, 2))
    return res
def names(sc, th, which, outside=None):
    r = []
    for k, v in sc.items():
        if (which == 'all' or k[0] == which) and v['bits'] >= th and (outside is None or not v['a_nz']):
            r.append('%s%s (%g)' % (k[1].split('|')[0] if k[0] == 'S' else k[1], '[S]' if k[0] == 'S' else '', v['bits']))
    return sorted(set(r))
def main():
    items = load()
    SC = {'primary': scores(items), 'S-D': scores(items, ignore=True), 'S-low': scores(items, low=True), 'S-turn': scores(items, turn=True),
          'S-impl': scores(items, mode='impl'), 'S-uni': scores(items, only_origin='U'), 'S-noderived': scores(items, noderived=True),
          'S-impl+low+turn': scores(items, mode='impl', low=True, turn=True)}
    res = dict(structures_sha256=hashlib.sha256(open(os.path.join(HERE, 'e0d_universe_structures.json'), 'rb').read()).hexdigest(),
               n_universe_families=len(set(i[1] for i in items if i[0] == 'U')), tallies={}, members={})
    for m, sc in SC.items():
        res['tallies'][m] = {w: tally(sc, w) for w in ('U', 'S', 'all')}
    for m in ('primary', 'S-impl'):
        res['members'][m] = {w: {'24.3': names(SC[m], theta(10, 1e-6), w), '17.6': names(SC[m], theta(10, 1e-4), w),
                                 '24.3_outsideA': names(SC[m], theta(10, 1e-6), w, True), '17.6_outsideA': names(SC[m], theta(10, 1e-4), w, True)} for w in ('U', 'S', 'all')}
    json.dump(res, open(os.path.join(HERE, 'e0d_universe_tally.json'), 'w'), indent=1)
    for m in ('primary', 'S-impl', 'S-D'):
        for w in ('U', 'all'):
            t = res['tallies'][m][w]
            print(m, w, '24.3:', t['R10 eps1e-06']['capable'], '/', t['R10 eps1e-06']['outside_A_nz'], '/', t['R10 eps1e-06']['outside_A_strict'], ' 17.6:', t['R10 eps0.0001']['capable'], '/', t['R10 eps0.0001']['outside_A_nz'], '/', t['R10 eps0.0001']['outside_A_strict'])
    print(json.dumps(res['members']['primary']['all'], indent=1)); print(json.dumps(res['members']['S-impl']['all'], indent=1))
def selftest():
    assert pkey('tcp c2s@4->s2c@8') == ('tcp', 'c2s', 4, 's2c', 8) and pkey('hdr x') is None
    a = ('U', 'A', False, False, dict(placement='udp c2s@4->s2c@4', w=4, high_entropy=True, conf='high', turn=2, pair='1-2', derived=False, name='a'))
    b = ('U', 'B', False, False, dict(placement='udp c2s@4->s2c@4', w=8, high_entropy=False, conf='high', turn=2, pair='1-2', derived=False, name='b'))
    assert not collides(a, [a, b], 'tuple') and collides(a, [a, b], 'impl') and not collides(b, [a, b], 'impl')
    assert abs(theta(10, 1e-6) - 24.25) < 0.01
    print('self-test ok')
if __name__ == '__main__':
    selftest() if '--self-test' in sys.argv else main()
