#!/usr/bin/env python3
"""Falsifier: build the fresh hidden DATAGRAM companion (v5, option b).  Python 3.9, standard library only.
Deterministic from SEED+SALT in the private dir, which are created only AFTER the oracle freeze (ORACLE_V1_FREEZE.md) is merged.
The generator (this file) is public and hash-committed; the seed, the salt and the output stay private.
NTP-origin cases are built from the public NTP datagram originals with oracle-guided edits (the oracle labels every result):
  mask edits   random bytes or ASCII written only into the oracle's FREE fields and MAC bytes           -> valid_client / valid_other as the original
  struct edits a constrained byte (version, mode, stratum, poll, precision), a length change, a truncation -> usually invalid
  anywhere     bit flips and alphanumeric overwrites at any position (the old transform classes)         -> whatever the oracle says
Non-NTP originals: the old transform classes (alnum, flip, splice, trunc) with an expected result from the anchor; never targets.
Capability block: the same NTP edits with hint = None.  Expected answers: the anchor's own replay.
usage: build_dg_companion_v5.py PRIVATE_DIR PUBLIC_CASES ANCHOR_BIN OUT_DIR"""
import collections, copy, hashlib, hmac, json, os, random, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'option_b_draft'))
import ntp_structural_oracle_v1 as O

ALNUM = b'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
K_NTP, K_OTHER, K_CAP = 80, 30, 80


def rng(seed, tag):
    return random.Random(int.from_bytes(hmac.new(seed, tag.encode(), hashlib.sha256).digest()[:8], 'big'))


def free_positions(n):
    return [i for i, f in enumerate(O.free_mask(n)) if f]


def edit_mask(p, r):
    b = bytearray(p); pos = free_positions(len(b))
    for _ in range(r.randrange(1, 9)):
        i = r.choice(pos)
        b[i] = ALNUM[r.randrange(len(ALNUM))] if r.random() < 0.4 else r.randrange(256)
    return bytes(b)


def edit_struct(p, r):
    b = bytearray(p); t = r.randrange(7)
    if t == 0: b[0] = (b[0] & 0xC7) | (r.randrange(8) << 3)           # version
    elif t == 1: b[0] = (b[0] & 0xF8) | r.randrange(8)                 # mode
    elif t == 2: b[1] = r.randrange(256)                               # stratum
    elif t == 3: b[2] = r.randrange(256)                               # poll
    elif t == 4: b[3] = r.randrange(256)                               # precision
    elif t == 5: b = b[:r.randrange(1, len(b))]                        # truncation
    else: b += bytes(r.randrange(256) for _ in range(r.randrange(1, 17)))   # appended bytes
    return bytes(b)


def edit_any(p, r):
    b = bytearray(p)
    if r.random() < 0.5:
        for _ in range(r.randrange(1, 4)):
            i = r.randrange(len(b)); b[i] ^= 1 << r.randrange(8)
    else:
        i = r.randrange(len(b)); n = r.randrange(1, min(16, len(b) - i) + 1)
        for q in range(n): b[i + q] = ALNUM[r.randrange(len(ALNUM))]
    return bytes(b)


def edit_other(p, r, t):
    b = bytearray(p)
    if t == 'trunc' and len(b) > 1: b = b[:r.randrange(1, len(b))]
    elif t == 'flip' and b:
        for _ in range(r.randrange(1, 4)):
            i = r.randrange(len(b)); b[i] ^= 1 << r.randrange(8)
    elif t == 'splice' and len(b) > 4:
        i, j = sorted(r.sample(range(1, len(b)), 2)); b = b[:i] + b[j:] + b[i:j]
    elif t == 'alnum' and b:
        i = r.randrange(len(b)); n = r.randrange(1, min(16, len(b) - i) + 1)
        for q in range(n): b[i + q] = ALNUM[r.randrange(len(ALNUM))]
    return bytes(b)


def build(seed, doc):
    base = [c for c in doc['cases'] if c['kind'] == 'datagram' and c['id'].endswith('/whole')]
    cases = []
    def add(c, k, tag, payload, t, hint):
        n = copy.deepcopy(c); n['hint'] = hint
        n['id'] = 'hrd5/%s/%s/%03d' % (tag, hashlib.sha256(c['id'].encode() + seed).hexdigest()[:10], k)
        n['payload'] = payload.hex(); n['origin_label'] = c['label']; n['transform'] = t
        n['oracle'] = O.classify(payload) if c['label'].lower().split('/')[0] == 'ntp' else 'not_ntp'
        cases.append(n)
    for c in base:
        p = bytes.fromhex(c['payload'])
        if c['label'].lower().split('/')[0] == 'ntp':
            for tag, hint in (('n', c['hint']), ('cap', None)):
                for k in range(K_NTP if tag == 'n' else K_CAP):
                    r = rng(seed, '%s|%s|%d' % (tag, c['id'], k))
                    if k == 0: q, t = p, 'identity'
                    elif k % 3 == 1: q, t = edit_mask(p, r), 'mask'
                    elif k % 3 == 2: q, t = edit_struct(p, r), 'struct'
                    else: q, t = edit_any(p, r), 'any'
                    add(c, k, tag, q, t, hint)
        else:
            for k in range(K_OTHER):
                r = rng(seed, 'o|%s|%d' % (c['id'], k)); t = ['alnum', 'flip', 'splice', 'trunc'][k % 4]
                add(c, k, 'o', edit_other(p, r, t), t, c['hint'])
    d = dict(doc); d['cases'] = cases
    return d


def main():
    priv, pub, anchor, out = sys.argv[1:5]
    seed = open(priv + '/SEED5', 'rb').read() + b'|dg-v5|' + open(priv + '/SALT5', 'rb').read()
    d = build(seed, json.load(open(pub)))
    for c in d['cases']: c.pop('oracle_hidden', None)
    json.dump(d, open(out + '/dg5_cases.json', 'w'))
    subprocess.check_call([anchor, 'replay', '--cases', out + '/dg5_cases.json', '--out', out + '/dg5_anchor_out.json'], stdout=subprocess.DEVNULL)
    res = json.load(open(out + '/dg5_anchor_out.json'))['results']; json.dump(res, open(out + '/dg5_expected.json', 'w'))
    print(len(d['cases']), dict(collections.Counter(r['observation']['status'] for r in res.values())),
          dict(collections.Counter(c['oracle'] for c in d['cases'])))


if __name__ == '__main__': main()
