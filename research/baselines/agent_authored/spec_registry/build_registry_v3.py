#!/usr/bin/env python3
"""Builds protocol_registry_v3.json (REGISTRY_METHOD_V3.md). Usage: build_registry_v3.py V3DIR PIN_WS (V3DIR holds ws_flow.json ndpi.json scapy.json zeek.json; ws_analysis_v2.json and protocol_registry.json are read from this directory). stdlib only."""
import collections, hashlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
norm = lambda s: re.sub('[^a-z0-9]', '', s.lower())
CARRIER = {norm(x) for x in 'http http2 http3 tls ssl dtls tcp udp sctp ip ipv6 rtp rtcp sip websocket xml json media data'.split()}
def port_inherit(entries, ws, flow):
    portmap = collections.defaultdict(set); nports = collections.defaultdict(set)
    for n, a in ws.items():
        for tr, p, line in a['ports']: portmap[(tr, p)].add((n, line)); nports[n].add((tr, p))
    out = {}; skipped = collections.Counter(); sk_examples = collections.defaultdict(list)
    for e in entries:
        if 'S2' in e['sources'] or not e['ports'] or not e['transports']: continue
        cand = {}
        for pt in e['ports']:
            if not pt.isdigit(): continue
            for tr in e['transports']:
                for n, line in portmap.get((tr, int(pt)), []): cand.setdefault(n, 'packet-%s.c:%d' % (n, line))
        if not cand: continue
        text = norm(' '.join(e['names'] + [e['description']]))
        ok = {}
        for n, reg in cand.items():
            if norm(n) in CARRIER: skipped['carrier'] += 1; sk_examples['carrier'].append((e['id'], n)); continue
            if len(nports[n]) > 4: skipped['too_many_ports'] += 1; sk_examples['too_many_ports'].append((e['id'], n)); continue
            ok[n] = reg
        if len(ok) > 1:
            named = {n: r for n, r in ok.items() if norm(n) in text}
            if not named: skipped['ambiguous_no_name_match'] += 1; sk_examples['ambiguous'].append((e['id'], sorted(ok))); continue
            ok = named
        if ok: out[e['id']] = dict(basis='port', files=['packet-%s.c' % n for n in ok], registration=list(ok.values()), dissectors=sorted(ok))
    return out, skipped, sk_examples
def main():
    v3dir, pin = sys.argv[1], sys.argv[2]
    v1 = json.load(open(os.path.join(HERE, 'protocol_registry.json')))
    ws = json.load(open(os.path.join(HERE, 'ws_analysis_v2.json')))
    flow = json.load(open(os.path.join(v3dir, 'ws_flow.json')))
    nd = json.load(open(os.path.join(v3dir, 'ndpi.json'))); sc = json.load(open(os.path.join(v3dir, 'scapy.json'))); zk = json.load(open(os.path.join(v3dir, 'zeek.json')))
    inh, skipped, skex = port_inherit(v1['entries'], ws, flow)
    # per-source dissector rows
    rows = []   # (source, name, flow, has_relation, relation_placement_resolved, has_constants, detail)
    for n, a in ws.items():
        f = flow.get(n, {}).get('flow_capable', False)
        keys = a['keys']
        rows.append(dict(source='wireshark', name=n, flow=f, relation=bool(keys), placed=any(k['offset_literal'] for k in keys), constants=None, status=a['status'], detail=dict(file='packet-%s.c' % n, keys=[dict(var=k['var'], width=k['width'], offset_expr=k['offset_expr'], source='packet-%s.c:%d' % (n, k['line'])) for k in keys[:4]], flow_lines=flow.get(n, {}).get('lines', [])[:3])))
    for n, a in nd.items():
        rows.append(dict(source='ndpi', name=n, flow=a['flow_capable'], relation=False, placed=False, constants=a['n_constants'] > 0, status='constants_only', detail=dict(file='src/lib/protocols/%s.c' % n, constants=[dict(k=c['kind'], off=c['offset'], hex=c['hex'], source='src/lib/protocols/%s.c:%d' % (n, c['line'])) for c in a['constants'][:6]], flow_evidence=a['flow_evidence'])))
    for m, v in sc.items():
        cl = v.get('classes', [])
        names = {c['cls'] for c in cl}
        for c in cl:
            rel = bool(c['relations'] or c['hashret_fields'])
            placed = any(r['resp_offset'] is not None and r['req_offset'] is not None for r in c['relations'])
            parent = None
            for o in names:
                if o != c['cls'] and len(norm(o)) >= 3 and norm(c['cls']).startswith(norm(o)) and len(norm(o)) < len(norm(c['cls'])): parent = o if parent is None or len(norm(o)) > len(norm(parent)) else parent
            rows.append(dict(source='scapy', name=c['cls'], module=m, flow=bool(c['bound_to']), relation=rel, placed=placed, constants=bool(c['defaults']), parent=parent, status='scapy_class', detail=dict(source='%s:%d' % (m, c['line']), bound_to=c['bound_to'], relations=[dict(resp_field=r['resp_field'], req_field=r['req_field'], width=r['width'], resp_offset=r['resp_offset'], req_offset=r['req_offset'], source='%s:%d' % (m, r['line'])) for r in c['relations']], hashret_fields=c['hashret_fields'], defaults=c['defaults'][:4])))
    for k, a in zk.items():
        kind, n = k.split(':', 1)
        loose = kind.startswith('protocol/analyzer') or kind.startswith('protocols/')
        rows.append(dict(source='zeek', name=n, flow=loose, flow_strict=a['flow_strict'], relation=bool(a['pairing_words']), placed=False, constants=(a['n_checks'] > 0 or a['const_table_rows'] > 0), status='zeek', kind=kind, detail=dict(files=a['files'][:4], binpac_checks=a['binpac_checks'][:4], pairing_words=a['pairing_words'])))
    def dist(pred):
        return len({norm(r['parent'] if r.get('parent') else r['name']) for r in rows if pred(r)})
    S = {}
    for src in ('wireshark', 'ndpi', 'scapy', 'zeek'):
        rs = [r for r in rows if r['source'] == src]
        S[src] = dict(rows=len(rs), flow_dissectors=sum(1 for r in rs if r['flow']), with_relation=sum(1 for r in rs if r['flow'] and r['relation']), with_placed_relation=sum(1 for r in rs if r['flow'] and r['placed']), with_constants=sum(1 for r in rs if r['flow'] and r['constants']))
    S['zeek']['flow_strict'] = sum(1 for r in rs if False) or sum(1 for r in rows if r['source'] == 'zeek' and r.get('flow_strict'))
    S['distinct_flow_protocols'] = dist(lambda r: r['flow'])
    S['distinct_flow_protocols_with_relation'] = dist(lambda r: r['flow'] and r['relation'])
    S['distinct_flow_protocols_with_placed_relation'] = dist(lambda r: r['flow'] and r['placed'])
    S['distinct_flow_protocols_with_source_constants'] = dist(lambda r: r['flow'] and r['constants'])
    S['distinct_flow_protocols_without_wireshark'] = len({norm(r['parent'] if r.get('parent') else r['name']) for r in rows if r['flow'] and r['source'] != 'wireshark'} - {norm(r['name']) for r in rows if r['source'] == 'wireshark' and r['flow']})
    S['distinct_all_source_entries'] = len({norm(r['parent'] if r.get('parent') else r['name']) for r in rows})
    S['port_inheritance'] = dict(v2_inherited=287, v3_inherited=len(inh), skipped=dict(skipped), examples={k: v[:8] for k, v in skex.items()})
    out = dict(label=v1['label'] + '; v3 rows and corrected port inheritance, see REGISTRY_METHOD_V3.md', pin_wireshark=pin, rows=rows, port_inherited=inh, summary=S)
    p = os.path.join(HERE, 'protocol_registry_v3.json'); json.dump(out, open(p, 'w'), separators=(',', ':'))
    S['sha256_protocol_registry_v3'] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    json.dump(S, open(os.path.join(HERE, 'registry_v3_counts.json'), 'w'), indent=1); print(json.dumps(S, indent=1))
if __name__ == '__main__':
    if '--self-test' in sys.argv: assert norm('A-b') == 'ab'; print('self-test ok')
    else: main()
