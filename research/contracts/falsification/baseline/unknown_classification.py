#!/usr/bin/env python3
"""Falsifier's proposed essential/incidental classification of the 489 frozen `unknown` stream answers.
Reads migration/fixtures/cases.json from a checkout (read-only), prints counts and writes JSON.
Principle: a frozen `unknown` is ESSENTIAL (N) when identifying the input as a family would be a false positive or an
arbitrary pick (ambiguous, invalid framing/magic, insufficient evidence, mutated garbage). It is INCIDENTAL (I) when the input is a
valid variant the engine documents as unsupported, so a better engine may lawfully identify it. U = not confident: treated as N
(protected) until Lee decides. Standard library only. usage: unknown_classification.py CASES_JSON [OUT_JSON]
"""
import collections, hashlib, json, re, sys

# (regex on reason sentence, class, confidence, note)   first match wins
RULES = [
 (r'ambiguous|Command shared by|USER with four parameters|server greeting alone', 'N', 'high', 'ambiguity is not guessed (EG-3)'),
 (r'does not identify RDP|alone does not identify', 'N', 'high', 'insufficient evidence; an identification would be a guess'),
 (r'magic expected|signature expected|Bolt magic|byte-order byte|protocol id must be|status must be 0|pvno outside|requires protocol major 11|Only X11 protocol 11\.0|version 1 and zero reserved|requires protocol version 1\b|continuation frame cannot', 'N', 'high', 'invalid framing, magic or fixed version: identification would be a false positive'),
 (r'Duplicate Git extra|Control characters in Git|Duplicate rsync digest|Unknown required MongoDB', 'N', 'medium', 'spec-violating input'),
 (r'RESP first bulk string|Memcached response status|STUN method|opc\.tcp scheme|routing token or negotiation type|Retry group|abstract syntax|Unsupported X\.224 confirm|bind_nak lists|profile requires version 5\.0|X\.224 request without TSAP|X\.224 confirm without parameters', 'U', 'low', 'could be a valid variant or an invalid one; Lee decides'),
 (r'.', 'I', 'medium', 'documented profile exclusion of a valid variant (PROTOCOLS.md)'),
]
NO_DISPATCH_N = re.compile(r'not-handshake|bad-version|setup-version|connect-version|start-method|onc-fragment|diameter-command|bgp-marker|fastcgi-version|tacacs-version|unknown-tag|kerberos-36-trailing|tpkt-version|tns-checksum')
NO_DISPATCH_I = re.compile(r'zmtp-v2')
NO_DISPATCH_U = re.compile(r'openvpn')

def classify(reason, label, variant):
    if 'mutated' in variant:
        return 'N', 'high', 'mutated garbage must not be identified'
    if reason.startswith('Prefix outside supported'):
        short = label.split('/')[0]
        if NO_DISPATCH_N.search(short): return 'N', 'medium', 'label names an invalid header field'
        if NO_DISPATCH_I.search(short): return 'I', 'medium', 'older valid protocol version'
        if NO_DISPATCH_U.search(short): return 'U', 'low', 'valid data-channel traffic or invalid key id; Lee decides'
        return 'U', 'low', 'bare family label, purpose not stated'
    for rx, cls, conf, note in RULES:
        if re.search(rx, reason): return cls, conf, note

def main():
    d = json.load(open(sys.argv[1])); rows = []
    for c in d['cases']:
        if c['kind'] != 'stream' or c['expected']['final']['status'] != 'unknown': continue
        reason = c['expected']['final']['reason']; parts = c['id'].split('/'); label = parts[1]; variant = parts[-1]
        cls, conf, note = classify(reason, label, variant)
        payload = hashlib.sha256(b''.join(bytes.fromhex(h) for h in c['chunks'])).hexdigest()
        rows.append(dict(id=c['id'], cls=cls, conf=conf, reason=reason, payload=payload[:16], hinted=bool(c.get('hint'))))
    # The same bytes can appear under several labels. A payload takes the most protective class among its cases (N over U over I).
    rank = {'N': 0, 'U': 1, 'I': 2}; best = {}
    for r in rows:
        if r['payload'] not in best or rank[r['cls']] < rank[best[r['payload']]]: best[r['payload']] = r['cls']
    conflicts = sum(len({x['cls'] for x in rows if x['payload'] == p}) > 1 for p in best)
    for r in rows: r['cls'] = best[r['payload']]
    cases = collections.Counter(r['cls'] for r in rows)
    pay = {k: len({r['payload'] for r in rows if r['cls'] == k}) for k in cases}
    print('unknown stream cases', len(rows), 'by class (cases)', dict(cases), 'by class (distinct payloads)', pay, 'payloads that spanned classes and took the most protective', conflicts)
    ureasons = collections.Counter((r['reason']) for r in rows if r['cls'] == 'U')
    print('U reasons:', len(ureasons)); [print('  ', n, x) for x, n in ureasons.most_common()]
    if len(sys.argv) > 2: json.dump(dict(rows=rows, cases=dict(cases), payloads=pay, conflicts=conflicts), open(sys.argv[2], 'w'), indent=1)
if __name__ == '__main__': main()
