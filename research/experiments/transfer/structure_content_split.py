#!/usr/bin/env python3
"""Structure-vs-content split of first-message templates (transfer track, step 0).

Pre-registered method: see PREREGISTRATION_STRUCTURE_SHARE.md. Read-only on the
protocol-detector fixtures. Python 3.9+ standard library only. Deterministic
(seeded). Do not edit after the pre-registration commit; deviations go in the
report, not here.
"""
import argparse, json, math, random, statistics, sys, collections

TAG = math.log2(6)  # MF segment type tag
SEED = 20261128
BOOT = 10000

def gamma(x):  # Elias-gamma length of integer x >= 1
    return 2 * int(math.floor(math.log2(x))) + 1

class Code:
    def __init__(self, alt=False):
        self.alt = alt
    def tag(self):
        return 3.0 if self.alt else TAG
    def integer(self, x):  # x >= 1
        return 8.0 if self.alt else float(gamma(x))

def printable(b):
    return 0x20 <= b <= 0x7e or b in (9, 10, 13)

def load(path, min_distinct=10):
    d = json.load(open(path))
    fam = collections.defaultdict(set)
    for c in d['cases']:
        if c['kind'] != 'stream' or c.get('hint') or c.get('config'):
            continue
        fin = c['expected']['final']
        ap = fin.get('application_protocol')
        if fin.get('status') != 'identified' or not ap:
            continue
        fam[ap.split('/')[0]].add(bytes.fromhex(''.join(c['chunks'])))
    return {k: sorted(v) for k, v in fam.items() if len(v) >= min_distinct}

def is_text(msgs, W):
    tot = pr = 0
    for m in msgs:
        for b in m[:W]:
            tot += 1
            pr += printable(b)
    return tot > 0 and pr / tot >= 0.90

def find_len(msgs, W, detect=True):
    if not detect or len({len(m) for m in msgs}) < 3:
        return None
    for off in range(0, W):
        for w in (1, 2, 4):
            if off + w > W:
                continue
            for endian in ('big', 'little'):
                deltas = {int.from_bytes(m[off:off + w], endian) - (len(m) - off - w) for m in msgs}
                if len(deltas) == 1:
                    dl = deltas.pop()
                    if -16 <= dl <= 16:
                        return (off, w, endian, dl)
    return None

def template(msgs, W, set_cap=8, detect_len=True):
    """Return list of segments (kind, width, params) and per-position classes."""
    n = len(msgs)
    W = min(W, min(len(m) for m in msgs))
    lenseg = find_len(msgs, W, detect_len)
    cls = []
    for i in range(W):
        if lenseg and lenseg[0] <= i < lenseg[0] + lenseg[1]:
            cls.append(('LEN', None)); continue
        vals = {m[i] for m in msgs}
        if len(vals) == 1:
            cls.append(('CONST', next(iter(vals))))
        elif len(vals) <= set_cap and len(vals) <= n / 2:
            cls.append(('SET', len(vals)))
        else:
            cls.append(('VAR', None))
    segs = []
    i = 0
    while i < W:
        k = cls[i][0]
        if k == 'SET':
            segs.append(('SET', 1, cls[i][1])); i += 1; continue
        if k == 'LEN':
            segs.append(('LEN', lenseg[1], lenseg)); i += lenseg[1]; continue
        j = i
        while j < W and cls[j][0] == k:
            j += 1
        segs.append((k, j - i, None)); i = j
    return segs, W

def cost(segs, code):
    st = ct = 0.0
    dat = 0.0
    st += code.integer(len(segs))
    for k, w, p in segs:
        st += code.tag()
        if k == 'CONST':
            st += code.integer(w); ct += 8 * w
        elif k == 'SET':
            st += code.integer(p); ct += 8 * p; dat += math.log2(p)
        elif k == 'VAR':
            st += code.integer(w); dat += 8 * w
        elif k == 'LEN':
            st += code.integer(w) + 1 + code.integer(abs(p[3]) + 1) + 1
    return st, ct, dat

def share(msgs, W, set_cap, code, detect_len):
    segs, W2 = template(msgs, W, set_cap, detect_len)
    st, ct, dat = cost(segs, code)
    return st / (st + ct), st, ct, dat

VARIANTS = {
    'primary': dict(W=24, set_cap=8, alt=False, detect_len=True),
    'W16': dict(W=16, set_cap=8, alt=False, detect_len=True),
    'W32': dict(W=32, set_cap=8, alt=False, detect_len=True),
    'setcap16': dict(W=24, set_cap=16, alt=False, detect_len=True),
    'altcode': dict(W=24, set_cap=8, alt=True, detect_len=True),
    'nolen': dict(W=24, set_cap=8, alt=False, detect_len=False),
}

def run_variant(fams, v):
    out = {}
    for f, msgs in fams.items():
        out[f] = share(msgs, v['W'], v['set_cap'], Code(v['alt']), v['detect_len'])
    return out

def two_stage_boot(fams, v, rng):
    names = sorted(fams)
    meds = []
    for _ in range(BOOT):
        pick = [rng.choice(names) for _ in names]
        vals = []
        for f in pick:
            ms = fams[f]
            samp = [rng.choice(ms) for _ in ms]
            if len(set(samp)) < 2:
                continue
            vals.append(share(sorted(set(samp)), v['W'], v['set_cap'], Code(v['alt']), v['detect_len'])[0])
        if vals:
            meds.append(statistics.median(vals))
    meds.sort()
    return meds[int(0.025 * len(meds))], meds[int(0.975 * len(meds))]

def self_test():
    # synthetic: 2-byte const magic, 1 byte length (rest), 1 byte type in {1,2,3}, 4 random bytes
    rng = random.Random(1)
    msgs = []
    for _ in range(60):
        body = bytes(rng.randrange(256) for _ in range(rng.randrange(4, 12)))
        t = rng.choice([1, 2, 3])
        rest = bytes([t]) + body
        msgs.append(b'\xca\xfe' + bytes([len(rest)]) + rest)
    msgs = sorted(set(msgs))
    segs, W = template(msgs, 24)
    kinds = [s[0] for s in segs]
    assert kinds[:3] == ['CONST', 'LEN', 'SET'], kinds
    s, st, ct, _ = share(msgs, 24, 8, Code(), True)
    assert 0 < s < 1 and ct >= 16 + 8 * 3
    print('self-test ok', kinds[:4], round(s, 3))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cases')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    self_test()
    allf = load(a.cases)
    result = {'fixtures': a.cases, 'families_loaded': len(allf), 'variants': {}}
    fams = {}
    for f, ms in allf.items():
        W = min(24, min(len(m) for m in ms))
        if W < 4 or is_text(ms, W):
            result.setdefault('excluded', {})[f] = 'text' if W >= 4 else 'short'
        else:
            fams[f] = ms
    result['included'] = {f: len(m) for f, m in sorted(fams.items())}
    rng = random.Random(SEED)
    for name, v in VARIANTS.items():
        per = run_variant(fams, v)
        vals = [x[0] for x in per.values()]
        lo, hi = two_stage_boot(fams, v, rng)
        fam_boot = sorted(statistics.median([vals[i] for i in [rng.randrange(len(vals)) for _ in vals]]) for _ in range(BOOT))
        result['variants'][name] = {
            'median_share': statistics.median(vals), 'mean_share': statistics.mean(vals),
            'ci95_two_stage': [lo, hi],
            'ci95_family_only': [fam_boot[int(0.025 * BOOT)], fam_boot[int(0.975 * BOOT)]],
            'frac_in_band_0.30_0.40': sum(0.30 <= x <= 0.40 for x in vals) / len(vals),
            'implied_r_L_lower_bound': 1 - statistics.median(vals),
            'implied_r_L_if_half_structure_removed': 1 - statistics.median(vals) / 2,
            'per_family': {f: {'share': x[0], 'struct_bits': x[1], 'content_bits': x[2], 'data_bits_per_msg': x[3]} for f, x in per.items()},
        }
    json.dump(result, open(a.out, 'w'), indent=1, sort_keys=True)
    p = result['variants']['primary']
    print('families', len(fams), 'primary median share', round(p['median_share'], 3), 'CI', [round(x, 3) for x in p['ci95_two_stage']])

if __name__ == '__main__':
    main()
