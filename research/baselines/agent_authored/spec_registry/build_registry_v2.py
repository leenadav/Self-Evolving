#!/usr/bin/env python3
"""Merges the v1 registry with the dissector-source assessments (REGISTRY_METHOD_V2.md).
Usage: build_registry_v2.py WS_ANALYSIS_JSON PIN_SHA [--upto N] [--self-test]. Python 3.9, stdlib only."""
import hashlib, json, os, re, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__))
RANK = {'echo_resolved': 3, 'echo_unresolved': 2, 'no_match_code': 1}
BATCH = 300
def best(statuses): return max(statuses, key=lambda s: RANK[s])
def key_rec(f, k): return dict(var=k['var'], width=k['width'], offset_expr=k['offset_expr'], offset_literal=k['offset_literal'], source='%s:%d' % (f, k['line']), entropy='unknown_from_source')
def assess(entries, ws, pin):
    wsnames = {}
    for n in ws: wsnames[n] = ws[n]
    portmap = collections.defaultdict(list)
    for n, a in ws.items():
        for tr, p, line in a['ports']: portmap[(tr, p)].append((n, line))
    out = {}
    for e in entries:
        got = []
        for nm in e['names']:
            if 'S2' in e['sources'] and nm in wsnames: got.append((nm, wsnames[nm], 'dissector', None))
        basis = 'dissector'
        if not got and e['ports'] and e['transports']:
            seen = set()
            for pt in e['ports']:
                if not pt.isdigit(): continue
                for tr in e['transports']:
                    for n, line in portmap.get((tr, int(pt)), []):
                        if n not in seen: seen.add(n); got.append((n, wsnames[n], 'port', 'packet-%s.c:%d' % (n, line)))
            basis = 'port'
        if not got: continue
        st = best([a['status'] for _, a, _, _ in got])
        rec = dict(basis=basis, status=st, files=['packet-%s.c' % n for n, _, _, _ in got], pin=pin)
        if basis == 'port': rec['registration'] = [r for _, _, _, r in got]
        rec['keys'] = [key_rec('packet-%s.c' % n, k) for n, a, _, _ in got for k in a['keys']][:8]
        rec['evidence_lines'] = {'packet-%s.c' % n: dict(pair=a['pair_lines'], match=a['match_lines']) for n, a, _, _ in got if a['status'] != 'no_match_code'}
        out[e['id']] = rec
    return out
def main():
    ws = json.load(open(sys.argv[1])); pin = sys.argv[2]
    upto = int(sys.argv[sys.argv.index('--upto') + 1]) if '--upto' in sys.argv else None
    v1 = json.load(open(os.path.join(HERE, 'protocol_registry.json')))
    ents = v1['entries']
    a = assess(ents, ws, pin)
    ids = sorted(a)
    if upto is not None: ids = ids[:upto]
    keep = set(ids)
    for i, k in enumerate(ids): a[k]['batch'] = i // BATCH + 1
    for e in ents:
        if e['id'] in keep: e['source_assessment'] = a[e['id']]
    out = dict(label=v1['label'] + '; v2 adds source_assessment from Wireshark dissector sources, see REGISTRY_METHOD_V2.md', pin_wireshark_commit=pin, sources=v1['sources'], entries=ents)
    p = os.path.join(HERE, 'protocol_registry_v2.json')
    json.dump(out, open(p, 'w'), separators=(',', ':'))
    cnt = collections.Counter((a[k]['basis'], a[k]['status']) for k in ids)
    h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    strict = sum(v for (b, s), v in cnt.items() if s != 'no_match_code')
    print(json.dumps(dict(assessed=len(ids), by=dict((','.join(k), v) for k, v in cnt.items()), strict=strict, sha256=h)))
def selftest():
    e = [dict(id='a', names=['a'], sources=['S2'], ports=[], transports=[]), dict(id='b', names=['b'], sources=['S1'], ports=['53'], transports=['udp'])]
    ws = {'a': dict(status='no_match_code', keys=[], pair_lines=[], match_lines=[], ports=[['udp', 53, 9]])}
    r = assess(e, ws, 'x')
    assert r['a']['basis'] == 'dissector' and r['b']['basis'] == 'port' and r['b']['registration'] == ['packet-a.c:9']
    print('self-test ok')
if __name__ == '__main__':
    selftest() if '--self-test' in sys.argv else main()
