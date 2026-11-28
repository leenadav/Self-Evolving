#!/usr/bin/env python3
"""Per-stratum distinct designs (STRATA_COLLAPSE_METHOD.md). Reads protocol_registry_v31.json and v3_sources/, v31_sources/. stdlib only."""
import collections, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
norm = lambda s: re.sub('[^a-z0-9]', '', s.lower())
CARRIER = {norm(x) for x in 'http http2 http3 tls ssl dtls tcp udp sctp ip ipv6 rtp rtcp sip websocket xml json media data'.split()}
SUF = {'ng', 'lite', 'ext', 'prime', 'sub', 'over', 'ip', 'udp', 'tcp', 'sctp', 'data', 'ctrl', 'control', 'cp', 'up', 'base'}
J = lambda f: json.load(open(os.path.join(HERE, f)))
def toks(name):
    t = [x for x in re.split(r'[-_. ]+', name.lower()) if x]
    while len(t) > 1 and (re.match(r'^v?\d+(\.\d+)?$', t[-1]) or t[-1] in SUF): t.pop()
    if t and len(t[-1]) > 3 and re.search(r'[a-z]v\d+$', t[-1]) and len(t) >= 1: t[-1] = re.sub(r'v\d+$', '', t[-1])
    return tuple(t)
def main():
    reg = J('protocol_registry_v31.json'); wf = J('v3_sources/ws_flow.json'); nd = J('v3_sources/ndpi.json'); sc = J('v3_sources/scapy.json')
    rows = [r for r in reg['rows'] if r['flow']]
    def strata(r):
        s = set(); d = r.get('detail', {}); src = r['source']
        if src == 'wireshark': s |= set(wf.get(r['name'], {}).get('transports', []))
        elif src == 'ndpi':
            for e in nd.get(r['name'], {}).get('flow_evidence', []): s |= ({'tcp'} if 'TCP' in e.upper() else set()) | ({'udp'} if 'UDP' in e.upper() else set()) | ({'sctp'} if 'SCTP' in e.upper() else set())
        elif src == 'suricata':
            for e in r['detail'].get('flow_evidence', []): t = str(e[-1]).upper(); s |= ({'tcp'} if 'TCP' in t else set()) | ({'udp'} if 'UDP' in t else set()) | ({'sctp'} if 'SCTP' in t else set())
        elif src == 'scapy':
            for b in d.get('bound_to', []): t = str(b).upper(); s |= ({'tcp'} if 'TCP' in t else set()) | ({'udp'} if 'UDP' in t else set()) | ({'sctp'} if 'SCTP' in t else set())
        return s & {'tcp', 'udp', 'sctp'}
    names = {}
    for r in rows: names.setdefault(norm(r['parent'] if r.get('parent') else r['name']), set()).add(r['parent'] if r.get('parent') else r['name'])
    tk = {}
    for k, v in names.items():
        for n in v: tk[n] = toks(n)
    cands = {tuple(t): n for n, t in tk.items() if len(norm(''.join(t))) >= 3 and norm(''.join(t)) not in CARRIER}
    def fam(n):
        t = tk[n]; best = None
        for q in cands:
            if len(q) < len(t) and t[:len(q)] == q and (best is None or len(q) > len(best)): best = q
        return '-'.join(best if best else t)
    # strata per name
    st = collections.defaultdict(set); fm = {}
    for r in rows:
        n = r['parent'] if r.get('parent') else r['name']; fm[n] = fam(n); st[n] |= strata(r)
    out = {}; members = collections.defaultdict(set)
    for n, f in fm.items(): members[f].add(n)
    for label, excl in (('all', False), ('excluding_carriers', True)):
        res = {}
        for sname in ('udp', 'tcp', 'sctp', 'unknown', 'union'):
            ns = [n for n in fm if (not st[n] if sname == 'unknown' else sname == 'union' or sname in st[n])]
            if excl: ns = [n for n in ns if norm(n) not in CARRIER and norm(fm[n]) not in CARRIER]
            res[sname] = dict(before_collapse=len({norm(n) for n in ns}), after_collapse=len({norm(fm[n]) for n in ns}))
        out[label] = res
    out['overlap'] = dict(udp_and_tcp=len({norm(fm[n]) for n in fm if {'udp', 'tcp'} <= st[n]}), multi_transport=len({norm(fm[n]) for n in fm if len(st[n]) > 1}))
    big = sorted(((len(v), f, sorted(v)) for f, v in members.items() if len(v) > 1), reverse=True)
    out['collapsed_families'] = len(big); out['top30'] = [dict(family=f, n=c, members=m[:12]) for c, f, m in big[:30]]
    first = collections.defaultdict(set)
    for f in members: first[re.split(r'[-_. ]', f)[0]].add(f)
    sens = sorted(((len(v), k, sorted(v)[:10]) for k, v in first.items() if len(v) >= 3 and len(k) >= 3), reverse=True)
    out['sensitivity_first_token_groups_ge3'] = dict(groups=len(sens), designs_removed_if_collapsed=sum(c - 1 for c, _, _ in sens), top20=[dict(token=k, n=c, members=m) for c, k, m in sens[:20]])
    lists = {}
    for sname in ('udp', 'tcp', 'sctp', 'unknown', 'union'):
        ns = [n for n in fm if (not st[n] if sname == 'unknown' else sname == 'union' or sname in st[n])]
        ns = [n for n in ns if norm(n) not in CARRIER and norm(fm[n]) not in CARRIER]
        byf = collections.defaultdict(set)
        for n in ns: byf[norm(fm[n])].add(n)
        lists[sname] = {k: sorted(v) for k, v in sorted(byf.items())}
    json.dump(dict(label='independently agent-authored, not human-authored; designs after collapse, carriers excluded; key = normalized family, value = member names (rows) of that family', registry='protocol_registry_v31.json sha256 860a646e1ec0cfd6172948f8d55821ada0c3a4dc825611c3149b547c7380573a', rule='STRATA_COLLAPSE_METHOD.md', counts={k: len(v) for k, v in lists.items()}, strata=lists), open(os.path.join(HERE, 'strata_v31_designs.json'), 'w'), indent=1, sort_keys=True)
    json.dump(out, open(os.path.join(HERE, 'strata_v31_counts.json'), 'w'), indent=1); print(json.dumps({k: out[k] for k in ('all', 'excluding_carriers', 'overlap', 'collapsed_families')}, indent=1)); print(json.dumps(out['sensitivity_first_token_groups_ge3'])[:600])
if __name__ == '__main__':
    if '--self-test' in sys.argv: assert toks('gtpv2') == ('gtp',) and toks('gtp-v2') == ('gtp',) and toks('nfs-tcp') == ('nfs',); print('self-test ok')
    else: main()
