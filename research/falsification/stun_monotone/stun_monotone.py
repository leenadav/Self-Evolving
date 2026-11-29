#!/usr/bin/env python3
"""Falsifier-side generator and checker for the monotone clause  new = old || added  on the stunDatagram header predicate.
Python 3.9 stdlib only. Subcommands:
  gen   --seed N --out CASES_PREFIX (writes shards PREFIX.N.json) [--lab-datagrams FILE.json] [--types 0x0001,0x0101,0x0111]
  check --cases SHARDS... --d0 D0_RESULTS(per shard)... --d1 CANDIDATE_RESULTS(per shard)... [--types ...]   (counts only)
  selftest
The case file is in the engine's `replay --cases` format (kind datagram, hint stun). Results files are `replay --out` outputs.
--lab-datagrams is a PRIVATE input (a JSON list of [family, payload-hex] from the open lab pool); it is never committed.
Oracles are written from the engine's published header condition, independently of the candidate:
  old(b)   = len>=20 and b[0]&0xc0==0 and b[4:8]==21 12 a4 42
  added(b) = len>=20 and msgtype in TYPES and be16(b[2:4])+20==len(b)         (classic RFC 3489 header; TYPES are the candidate's declared set)
Monotone clause M: for every case, if D0 identifies it, D1 output equals D0 output; if D0 does not identify it and D1 differs from D0,
  then D1 identifies it as stun AND added(b) AND NOT old(b); and in every other case D1 equals D0 (including the reason).
  Exception (S5 ledger, counted, not a violation): D0 fails at the header, added(b) and not old(b), and D1 fails at a later site.
Converse C: a case with added(b) and not old(b) whose body passes the later stunDatagram checks (empty or MAPPED-ADDRESS-only body) is identified by D1.
"""
import argparse, hashlib, json, random, struct, sys

def be16(b, o): return (b[o] << 8) | b[o + 1]
def old(b): return len(b) >= 20 and b[0] & 0xc0 == 0 and b[4:8] == b'\x21\x12\xa4\x42'
def added(b, types): return len(b) >= 20 and be16(b, 0) in types and be16(b, 2) + 20 == len(b)
def mapped(rng):  # MAPPED-ADDRESS family 1, 8 bytes
    return struct.pack('>HHBBH4s', 0x0001, 8, 0, 1, rng.randrange(1024, 65535), bytes(rng.randrange(256) for _ in range(4)))
def case(cid, payload, label):
    return {'config': {}, 'expected': {}, 'hint': 'stun', 'id': cid, 'kind': 'datagram', 'label': label, 'payload': payload.hex()}

def gen(seed, lab, types):
    rng = random.Random(seed); cs = []
    # A. header-exhaustive: every 16-bit type x {cookie, random txid} x {length closure ok, bad}, empty body (20 bytes) and one MAPPED-ADDRESS body (28 bytes)
    for body_len, body in ((0, lambda: b''), (8, lambda: mapped(rng))):
        for t in range(65536):
            for ck in (0, 1):
                for ok in (1, 0):
                    tx = b'\x21\x12\xa4\x42' + bytes(rng.randrange(256) for _ in range(12)) if ck else bytes(rng.randrange(256) for _ in range(16))
                    ln = body_len if ok else body_len + 4
                    b = struct.pack('>HH', t, ln) + tx + (body() if ok else body() + b'\0\0\0\0')
                    if ck == 0 and tx[:4] == b'\x21\x12\xa4\x42': continue
                    cs.append(case('hdr/%d/%d/%d/%d' % (body_len, t, ck, ok), b, 'classic-or-rfc5389'))
    # B. mutation of lab datagrams (open pool, supplied as hex payloads with family): bit flips in bytes 0..8 plus truncation
    for i, (fam, hx) in enumerate(lab):
        b = bytes.fromhex(hx)
        for j in range(8):
            m = bytearray(b)
            if len(m) > j: m[j] ^= 1 << rng.randrange(8)
            cs.append(case('lab/%d/f%d' % (i, j), bytes(m), fam))
        cs.append(case('lab/%d/trunc' % i, b[:rng.randrange(0, len(b) + 1)], fam))
    # C. cross-protocol collision probes: TFTP RRQ/WRQ shapes whose bytes 2..3 try to satisfy the closure
    for ln in range(0, 600, 4):
        for t in (0x0001, 0x0002, 0x0101):
            cs.append(case('tftp/%d/%d' % (ln, t), struct.pack('>HH', t, ln) + b'f' * 16 + b'\0octet\0'[:max(0, ln)], 'TFTP'))
    return cs

def classify(r):
    o = r.get('observation') or r.get('final') or {}
    return o.get('status'), (o.get('application_protocol') or ''), o.get('reason')

def check(cases, d0, d1, types):
    res = {k: v for k, v in d0['results'].items()}; r1 = d1['results']
    c = dict(cases=len(cases), d0_identified=0, identical=0, delta=0, delta_ok=0, violations=0, lost_or_changed_identified=0,
             delta_outside_added=0, delta_not_stun=0, converse_expected=0, converse_missed=0, reason_changes_nonidentified=0, reason_ledger=0)
    for x in cases:
        b = bytes.fromhex(x['payload']); a, m = res.get(x['id']), r1.get(x['id'])
        if a is None or m is None: c['violations'] += 1; continue
        s0, s1 = classify(a), classify(m)
        if s0[0] == 'identified':
            c['d0_identified'] += 1
            if a != m: c['lost_or_changed_identified'] += 1; c['violations'] += 1
            else: c['identical'] += 1
            continue
        if a == m: c['identical'] += 1
        elif s1[0] == 'identified':
            c['delta'] += 1
            if s1[1] != 'stun': c['delta_not_stun'] += 1; c['violations'] += 1
            elif not added(b, types) or old(b): c['delta_outside_added'] += 1; c['violations'] += 1
            else: c['delta_ok'] += 1
        elif added(b, types) and not old(b) and s0[2] == 'Invalid STUN header':
            c['reason_ledger'] += 1        # S5: header failure replaced by a later failure; listed, not a violation of the clause
        else:
            c['reason_changes_nonidentified'] += 1; c['violations'] += 1
        if added(b, types) and not old(b) and len(b) in (20, 28) and (len(b) == 20 or be16(b, 20) == 1):
            c['converse_expected'] += 1
            if s1[0] != 'identified': c['converse_missed'] += 1
    return c

def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd')
    g = sp.add_parser('gen'); g.add_argument('--seed', type=int, required=True); g.add_argument('--out', required=True)
    g.add_argument('--lab-datagrams'); g.add_argument('--types', default='0x0001,0x0101,0x0111')
    k = sp.add_parser('check'); k.add_argument('--cases', required=True, nargs='+'); k.add_argument('--d0', required=True, nargs='+'); k.add_argument('--d1', required=True, nargs='+')
    k.add_argument('--types', default='0x0001,0x0101,0x0111'); sp.add_parser('selftest')
    a = ap.parse_args()
    if a.cmd == 'gen':
        lab = json.load(open(a.lab_datagrams)) if a.lab_datagrams else []
        cs = gen(a.seed, lab, {int(t, 16) for t in a.types.split(',')})
        # the engine's replay refuses case files over 64 MiB: write shards of 150,000 cases, OUT.0.json, OUT.1.json, ...
        shas = []
        for n, i in enumerate(range(0, len(cs), 150000)):
            doc = {'schema': 1, 'canonicalization': {}, 'reference': {}, 'cases': cs[i:i + 150000]}
            s = json.dumps(doc, sort_keys=True, separators=(',', ':')); open('%s.%d.json' % (a.out, n), 'w').write(s)
            shas.append(hashlib.sha256(s.encode()).hexdigest())
        print(json.dumps({'cases': len(cs), 'shards': len(shas), 'shard_sha256': shas}))
    elif a.cmd == 'check':
        types = {int(t, 16) for t in a.types.split(',')}
        cs, r0, r1 = [], {'results': {}}, {'results': {}}
        for p0, p1, p in zip(a.d0, a.d1, a.cases):
            cs += json.load(open(p))['cases']; r0['results'].update(json.load(open(p0))['results']); r1['results'].update(json.load(open(p1))['results'])
        c = check(cs, r0, r1, types)
        print(json.dumps(c)); sys.exit(0 if c['violations'] == 0 and c['converse_missed'] == 0 else 1)
    elif a.cmd == 'selftest':
        t = {1, 0x101}
        b = struct.pack('>HH', 1, 0) + bytes(16); assert added(b, t) and not old(b)
        b2 = struct.pack('>HH', 1, 0) + b'\x21\x12\xa4\x42' + bytes(12); assert added(b2, t) and old(b2)
        assert not added(struct.pack('>HH', 3, 0) + bytes(16), t)
        assert len(gen(1, [], t)) > 500000
        print('selftest ok')
if __name__ == '__main__': main()
