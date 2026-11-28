#!/usr/bin/env python3
"""Registry v3.2 rows, collapse and per-stratum lists (REGISTRY_METHOD_V3_2.md). Reads protocol_registry_v31.json, v3_sources/, v31_sources/, v32_sources/. stdlib only."""
import collections, hashlib, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
norm = lambda s: re.sub('[^a-z0-9]', '', s.lower())
J = lambda f: json.load(open(os.path.join(HERE, f)))
OLD_CARRIER = {norm(x) for x in 'http http2 http3 tls ssl dtls tcp udp sctp ip ipv6 rtp rtcp sip websocket xml json media data'.split()}
NONDESIGN = {norm(x) for x in 'xml json media data tcp udp sctp ip ipv6'.split()}
ABSORB_EXCL = {norm(x) for x in 'tcp udp sctp ip http tls ssl'.split()}
SUF = {'ng', 'lite', 'ext', 'prime', 'sub', 'over', 'ip', 'udp', 'tcp', 'sctp', 'data', 'ctrl', 'control', 'cp', 'up', 'base'}
TRANSPORT_TABLES = {'udp.port', 'tcp.port', 'sctp.port', 'dccp.port', 'ip.proto', 'ethertype', 'eth.type', 'ppp.protocol', 'tls.port', 'dtls.port'}
DA_STRATUM = {'udp.port': 'udp', 'tcp.port': 'tcp', 'sctp.port': 'sctp', 'dtls.port': 'udp'}
def toks(name):
    t = [x for x in re.split(r'[-_. ]+', name.lower()) if x]
    while len(t) > 1 and (re.match(r'^v?\d+(\.\d+)?$', t[-1]) or t[-1] in SUF): t.pop()
    if t and len(t[-1]) > 3 and re.search(r'[a-z]v\d+$', t[-1]): t[-1] = re.sub(r'v\d+$', '', t[-1])
    return tuple(t)
def strata_of(r, wf, nd):
    s = set(); d = r.get('detail', {}); src = r['source']
    up = lambda t: ({'tcp'} if 'TCP' in t.upper() else set()) | ({'udp'} if 'UDP' in t.upper() else set()) | ({'sctp'} if 'SCTP' in t.upper() else set())
    if src == 'wireshark': s |= set(wf.get(r['name'], {}).get('transports', []))
    elif src == 'ndpi':
        for e in nd.get(r['name'], {}).get('flow_evidence', []): s |= up(e)
    elif src == 'suricata':
        for e in d.get('flow_evidence', []): s |= up(str(e[-1]))
    elif src == 'scapy':
        for b in d.get('bound_to', []): s |= up(str(b))
    return s & {'tcp', 'udp', 'sctp'}
def main():
    reg = J('protocol_registry_v31.json'); wf = J('v3_sources/ws_flow.json'); nd = J('v3_sources/ndpi.json'); ws = J('v32_sources/ws_v32.json')
    rows = reg['rows']; st = collections.defaultdict(set); flow = {}; cls = {}; mech = collections.Counter()
    wsrow = {r['name']: r for r in rows if r['source'] == 'wireshark'}
    # ---- C2 decode_as flow evidence
    for n, a in ws.items():
        r = wsrow.get(n)
        if not r: continue
        das = [t for t in a['decode_as'] if t in DA_STRATUM]
        das += [t for f, t in a['adds'] if f.startswith('for_decode_as') and t in DA_STRATUM]
        if das and not r['flow']: r['flow'] = True; r['flow_class'] = 'decode_as'; mech['decode_as_added'] += 1
        if das: st[n] |= {DA_STRATUM[t] for t in das}
    # ---- C3 parent edges
    owner = {}; regname = {}
    for n, a in ws.items():
        for t in a['tables']: owner.setdefault(t, n)
        for x in a['registers']: regname[x] = n
    parent = {}; how = {}
    def setp(c, p, m):
        if c != p and c not in parent: parent[c] = p; how[c] = m
    for n, a in ws.items():
        if a['dcerpc_uuid'] and n != 'dcerpc' and 'dcerpc' in ws: setp(n, 'dcerpc', 'dcerpc_uuid')
    for n, a in ws.items():
        for f, t in a['adds']:
            if t not in TRANSPORT_TABLES and t in owner and owner[t] != n: setp(n, owner[t], 'table_owner')
    refs = collections.defaultdict(set)
    for n, a in ws.items():
        for x in a['finds']:
            tgt = regname.get(x) or (x if x in ws else None)
            if tgt and tgt != n: refs[tgt].add(n)
    direct = {n for n, r in wsrow.items() if r['flow'] and r.get('flow_class') != 'rides' and (wf.get(n, {}).get('lines') or r.get('flow_class') == 'decode_as' or wf.get(n, {}).get('flow_capable'))}
    for x, ps in refs.items():
        if len(ps) == 1 and x not in direct: setp(x, next(iter(ps)), 'sole_referrer')
    def root(n):
        c = n; seen = 0
        while c in parent and seen < 4:
            c = parent[c]; seen += 1
            if wsrow.get(c) and wsrow[c]['flow']: break
        return c, seen
    for n in list(parent):
        r = wsrow.get(n); rt, d = root(n); rr = wsrow.get(rt)
        if not r or not rr or not rr['flow'] or d > 4: continue
        if r['flow'] and n in direct: mech['direct_not_collapsed'] += 1; continue
        r['ride_root'] = rt; r['ride_how'] = how[n]
        if not r['flow']: r['flow'] = True; r['flow_class'] = 'rides'; mech['rides_added_' + how[n]] += 1
        else: mech['rides_already_flow_' + how[n]] += 1
        st[n] |= strata_of(rr, wf, nd) | st.get(rt, set())
    # ---- strata for all flow rows
    for r in rows:
        n = r['parent'] if r.get('parent') else r['name']
        if r['flow']: st[n] |= strata_of(r, wf, nd)
    # ---- family keys
    flowrows = [r for r in rows if r['flow']]
    allnames = sorted({(r['parent'] if r.get('parent') else r['name']) for r in rows})
    tk = {n: toks(n) for n in allnames}
    cands = {tuple(t): n for n, t in tk.items() if len(norm(''.join(t))) >= 3 and norm(''.join(t)) not in OLD_CARRIER and n in {(r['parent'] if r.get('parent') else r['name']) for r in flowrows}}
    def fam1(n):
        t = tk[n]; best = None
        for q in cands:
            if len(q) < len(t) and t[:len(q)] == q and (best is None or len(q) > len(best)): best = q
        return best if best else t
    f1 = {n: fam1(n) for n in allnames}
    # ride collapse: row -> root name
    rootof = {}
    for r in rows:
        if r.get('ride_root'): rootof[r['name']] = r['ride_root']
    stems = sorted({norm(f1[n][0]) for n in allnames})
    absorb = {}
    for s2 in stems:
        best = None
        for s1 in stems:
            if s1 != s2 and len(s1) >= 3 and s1 not in ABSORB_EXCL and s2.startswith(s1) and (best is None or len(s1) < len(best)): best = s1
        if best: absorb[s2] = best
    def stem_root(n, tight):
        s = norm(f1[n][0])
        if not tight and s in absorb: s = absorb[s]
        return s
    def fam(n, tight):
        n0 = rootof.get(n, n)
        if n0 not in f1: return norm(n0)
        k = norm(''.join(f1[n0]))
        s = stem_root(n0, tight)
        return s if (len(f1[n0]) > 1 and (s != norm(f1[n0][0]))) or True and norm(f1[n0][0]) != k and not tight else k
    # simpler explicit: family = absorbing stem (headline) or v3.1 family key (tight, plus equal stems merge)
    def famkey(n, mode):
        n0 = rootof.get(n, n)
        if n0 not in f1: return norm(n0)
        if mode == 'v31': return norm(''.join(f1[n0]))
        return stem_root(n0, mode == 'tight')
    flowname = {}
    for r in flowrows: flowname[r['parent'] if r.get('parent') else r['name']] = True
    members = {m: collections.defaultdict(set) for m in ('v31', 'tight', 'full')}
    # a name is in a stratum set via its own strata or its ride root's
    nm_st = collections.defaultdict(set)
    for n in allnames:
        nm_st[n] |= st.get(n, set())
    for n in flowname:
        for m in members: members[m][famkey(n, m)].add(n)
    # strata of a family = union of members
    out = {}; lists = {}
    for mode in ('v31', 'tight', 'full'):
        for excl_label, excl in (('all', set()), ('excluding_old_carriers', OLD_CARRIER), ('excluding_nondesigns', NONDESIGN)):
            res = {}
            for sname in ('udp', 'tcp', 'sctp', 'unknown', 'union'):
                fk = set()
                for k, ms in members[mode].items():
                    if k in excl: continue
                    mss = set().union(*[nm_st[x] for x in ms])
                    if sname == 'union' or (sname == 'unknown' and not mss) or sname in mss: fk.add(k)
                res[sname] = len(fk)
            out['%s|%s' % (mode, excl_label)] = res
    for sname in ('udp', 'tcp', 'sctp', 'unknown', 'union'):
        L = {}
        for k, ms in sorted(members['full'].items()):
            if k in NONDESIGN: continue
            mss = set().union(*[nm_st[x] for x in ms])
            if sname == 'union' or (sname == 'unknown' and not mss) or sname in mss: L[k] = sorted(ms)
        lists[sname] = L
    idx = {}
    for r in rows:
        n = r['parent'] if r.get('parent') else r['name']
        idx[norm(r['name'])] = famkey(n, 'full') if n in flowname or r.get('ride_root') else None
        idx[norm(n)] = idx[norm(r['name'])]
    for k, ms in members['full'].items():
        for x in ms: idx[norm(x)] = k
    json.dump(dict(label='independently agent-authored, not human-authored; v3.2 designs after collapse, non-designs {xml,json,media,data,tcp,udp,sctp,ip,ipv6} excluded; key = family, value = member names', rule='REGISTRY_METHOD_V3_2.md', counts={k: len(v) for k, v in lists.items()}, strata=lists), open(os.path.join(HERE, 'strata_v32_designs.json'), 'w'), indent=1, sort_keys=True)
    json.dump(dict(label='normalized row name -> v3.2 family key (null = row is not flow-capable in v3.2)', index=idx), open(os.path.join(HERE, 'name_index_v32.json'), 'w'), indent=0, sort_keys=True)
    absorbed = collections.defaultdict(list)
    for s2, s1 in absorb.items(): absorbed[s1].append(s2)
    big = sorted(((len(v), k, sorted(v)[:6]) for k, v in members['full'].items() if len(v) > 1), reverse=True)[:30]
    S = dict(counts=out, mechanisms=dict(mech), rows_flow_v31=sum(1 for r in reg['rows'] if r.get('flow_v3', r['flow']) and not r.get('flow_class')), rows_flow_v32=len(flowrows), absorbed_stems=len(absorb), absorb_examples={k: sorted(v)[:5] for k, v in sorted(absorbed.items(), key=lambda x: -len(x[1]))[:25]}, top30=[dict(n=c, family=k, members=m) for c, k, m in big])
    json.dump(S, open(os.path.join(HERE, 'strata_v32_counts.json'), 'w'), indent=1); print(json.dumps({k: S[k] for k in ('counts', 'mechanisms', 'rows_flow_v31', 'rows_flow_v32', 'absorbed_stems')}, indent=1))
if __name__ == '__main__':
    if '--self-test' in sys.argv: assert toks('gtpv2') == ('gtp',); print('self-test ok')
    else: main()
