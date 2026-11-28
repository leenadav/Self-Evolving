#!/usr/bin/env python3
"""Builds protocol_registry_v31.json (REGISTRY_METHOD_V3_1.md + addendum A). Reads protocol_registry_v3.json, protocol_registry.json,
ws_analysis_v2.json and v31_sources/*.json from this directory. stdlib only."""
import collections, hashlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
norm = lambda s: re.sub('[^a-z0-9]', '', s.lower())
CARRIER = {norm(x) for x in 'http http2 http3 tls ssl dtls tcp udp sctp ip ipv6 rtp rtcp sip websocket xml json media data'.split()}
ALIAS = dict(x.split(':') for x in 'domain:dns bootps:dhcp bootpc:dhcp snmp-trap:snmp kerberos-sec:kerberos ms-sql-s:mssql ms-sql-m:mssql microsoft-ds:smb netbios-ns:nbns netbios-dgm:nbdgm netbios-ssn:nbss ldaps:ldap sunrpc:rpc radius-acct:radius ipsec-nat-t:isakmp mdns:mdns ssdp:ssdp nfs:nfs'.split())
ALIAS = {norm(k): norm(v) for k, v in ALIAS.items()}
J = lambda f: json.load(open(os.path.join(HERE, f)))
def port_inherit(entries, ws):
    portmap = collections.defaultdict(set); nports = collections.defaultdict(set)
    for n, a in ws.items():
        for tr, p, line in a['ports']: portmap[(tr, p)].add((n, line)); nports[n].add((tr, p))
    out = {}; skipped = collections.Counter(); ex = collections.defaultdict(list); by_alias = 0; by_name = 0
    for e in entries:
        if 'S2' in e['sources'] or not e['ports'] or not e['transports']: continue
        cand = {}
        for pt in e['ports']:
            if not pt.isdigit(): continue
            for tr in e['transports']:
                for n, line in portmap.get((tr, int(pt)), []): cand.setdefault(n, 'packet-%s.c:%d' % (n, line))
        if not cand: continue
        names = [norm(x) for x in e['names']]; text = norm(' '.join(e['names'] + [e['description']]))
        ok = {}
        for n, reg in cand.items():
            if norm(n) in CARRIER: skipped['carrier'] += 1; ex['carrier'].append((e['id'], n)); continue
            nm = norm(n) in text; al = any(ALIAS.get(x) == norm(n) for x in names)
            if nm or al: ok[n] = (reg, 'alias' if al and not nm else 'name'); continue      # name/alias guard, no port cap
            if len(nports[n]) > 4: skipped['too_many_ports'] += 1; ex['too_many_ports'].append((e['id'], n)); continue
            ok[n] = (reg, 'v3')
        if len(ok) > 1:
            named = {n: r for n, r in ok.items() if r[1] != 'v3'}
            if not named and not all(r[1] != 'v3' for r in ok.values()):
                skipped['ambiguous_no_name_match'] += 1; ex['ambiguous'].append((e['id'], sorted(ok))); continue
            if named: ok = named
        if ok:
            out[e['id']] = dict(basis='port', files=['packet-%s.c' % n for n in ok], registration=[r[0] for r in ok.values()], dissectors=sorted(ok), rule=sorted({r[1] for r in ok.values()}))
    return out, skipped, ex
def wire_strict(src, c):
    if src == 'wireshark': return c['kind'] in ('bytes', 'word') and c.get('len', 0) >= 2
    if src == 'suricata':
        if c['kind'] == 'tag': return len(c['hex']) // 2 >= 2
        if c['kind'] == 'const_bytes': return c.get('name') not in ('PARSER_NAME', 'PARSER_ALIAS', 'LABEL_PREFIX') and len(c['hex']) // 2 >= 2
    return False
def main():
    v3 = J('protocol_registry_v3.json'); v1 = J('protocol_registry.json'); ws = J('ws_analysis_v2.json')
    wc = J('v31_sources/wsconst.json'); su = J('v31_sources/suricata.json'); zr = J('v31_sources/zeekrec.json'); s2 = J('v31_sources/scapy2.json')
    inh, skipped, ex = port_inherit(v1['entries'], ws)
    rows = [dict(r) for r in v3['rows']]
    for r in rows:
        r.setdefault('const_strict', None); r.setdefault('const_loose', None)
        if r['source'] == 'wireshark':
            a = wc.get(r['name'], {})
            heur = any(t[0] in ('udp', 'tcp', 'sctp') for t in a.get('heuristic_tables', []))
            r['flow_v3'] = r['flow']; r['flow'] = r['flow'] or heur; r['flow_via_heuristic_only'] = (not r['flow_v3']) and heur
            ek = a.get('extra_keys', [])
            if ek: r['relation'] = True
            if any(k.get('offset_literal') for k in ek): r['placed'] = True
            cs = a.get('constants', [])
            r['const_strict'] = any(wire_strict('wireshark', c) for c in cs); r['const_loose'] = bool(cs)
        elif r['source'] == 'zeek':
            recs = zr.get(r['name']) or zr.get(r['name'].replace('_', '-')) or []
            if recs: r['relation'] = True
            if any(x['offset'] is not None for x in recs): r['placed'] = True
        elif r['source'] == 'scapy':
            for m, cl in s2.items():
                for c in cl:
                    if c['cls'] == r['name'] and r.get('module') == m:
                        rs = [a for a in c['answers'] if a['width'] and a['resp_offset'] is not None and a['req_offset'] is not None]
                        hs = []
                        for h in c['hashret']:
                            h = json.loads(h) if isinstance(h, str) else h
                            if h.get('width') and h.get('offset') is not None: hs.append(h)
                        if c['answers'] or c['hashret']: r['relation'] = True
                        if rs or hs: r['placed'] = True
    have = {(r['source'], r['name']) for r in rows}
    for n, a in su.items():
        cs = a['constants']
        keys = a.get('keys', [])
        rows.append(dict(source='suricata', name=n, flow=a['flow_capable'], relation=bool(keys or a.get('pair_exprs')), placed=any(k.get('offset') is not None for k in keys),
                         const_strict=any(wire_strict('suricata', c) for c in cs), const_loose=bool(cs), constants=bool(cs), status='suricata',
                         detail=dict(files=a['files'][:6], flow_evidence=a['flow_evidence'][:3], default_ports=a['default_ports'][:2], keys=keys[:4])))
    # parent merge for suricata sub-dirs (nfs-tcp, htp-body, dnp3-objects ...)
    sunames = {norm(r['name']) for r in rows if r['source'] == 'suricata'}
    for r in rows:
        if r['source'] == 'suricata':
            for o in sunames:
                if o != norm(r['name']) and norm(r['name']).startswith(o) and len(o) >= 3: r['parent'] = next(x['name'] for x in rows if x['source'] == 'suricata' and norm(x['name']) == o)
    key = lambda r: norm(r['parent'] if r.get('parent') else r['name'])
    dist = lambda p: len({key(r) for r in rows if p(r)})
    # headline is the union with v3: Wireshark heuristic additions included
    S = {}
    for src in ('wireshark', 'ndpi', 'scapy', 'zeek', 'suricata'):
        rs = [r for r in rows if r['source'] == src]
        S[src] = dict(rows=len(rs), flow_dissectors=sum(1 for r in rs if r['flow']), with_relation=sum(1 for r in rs if r['flow'] and r['relation']), with_placed_relation=sum(1 for r in rs if r['flow'] and r['placed']),
                      with_constants_strict=sum(1 for r in rs if r['flow'] and r.get('const_strict')), with_constants_loose=sum(1 for r in rs if r['flow'] and (r.get('const_loose') or r.get('constants'))))
    S['wireshark']['flow_added_by_heuristic_lists'] = sum(1 for r in rows if r.get('flow_via_heuristic_only'))
    S['distinct_flow_protocols'] = dist(lambda r: r['flow'])
    S['distinct_flow_protocols_with_relation'] = dist(lambda r: r['flow'] and r['relation'])
    S['distinct_flow_protocols_with_placed_relation'] = dist(lambda r: r['flow'] and r['placed'])
    S['distinct_flow_protocols_with_wire_constants_strict'] = dist(lambda r: r['flow'] and (r.get('const_strict') or (r['source'] in ('ndpi', 'zeek', 'scapy') and r.get('constants'))))
    S['distinct_flow_protocols_with_constants_loose'] = dist(lambda r: r['flow'] and (r.get('const_loose') or r.get('constants')))
    S['distinct_flow_protocols_with_relation_or_strict_constant'] = dist(lambda r: r['flow'] and (r['relation'] or r.get('const_strict') or (r['source'] in ('ndpi', 'zeek', 'scapy') and r.get('constants'))))
    S['distinct_flow_protocols_non_wireshark_new_vs_wireshark'] = len({key(r) for r in rows if r['flow'] and r['source'] != 'wireshark'} - {key(r) for r in rows if r['source'] == 'wireshark' and r['flow']})
    S['suricata_new_vs_all_others'] = len({key(r) for r in rows if r['flow'] and r['source'] == 'suricata'} - {key(r) for r in rows if r['flow'] and r['source'] != 'suricata'})
    S['v3_reference'] = {k: v3['summary'][k] for k in v3['summary'] if k.startswith('distinct_flow')}
    S['port_inheritance'] = dict(v3_inherited=len(v3['port_inherited']), v31_inherited=len(inh), by_rule=dict(collections.Counter(x for v in inh.values() for x in v['rule'])), skipped=dict(skipped), kept_aliases={k: inh[k]['dissectors'] for k in ('domain', 'snmptrap', 'bootps', 'bootpc') if k in inh},
                                 regression_excluded={k: (inh[k]['dissectors'] if k in inh else None) for k in ('hkp', 'radanhttp')}, examples={k: v[:8] for k, v in ex.items()})
    out = dict(label=v3['label'] + '; v3.1 rows (Suricata, heuristic lists, constants, resolved relations), alias-aware port inheritance', rows=rows, port_inherited=inh, summary=S)
    p = os.path.join(HERE, 'protocol_registry_v31.json'); json.dump(out, open(p, 'w'), separators=(',', ':'))
    S['sha256_protocol_registry_v31'] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    json.dump(S, open(os.path.join(HERE, 'registry_v31_counts.json'), 'w'), indent=1); print(json.dumps(S, indent=1))
if __name__ == '__main__':
    if '--self-test' in sys.argv: assert norm('A-b') == 'ab' and ALIAS[norm('domain')] == 'dns'; print('self-test ok')
    else: main()
