#!/usr/bin/env python3
"""Flow-capability evidence for Wireshark dissector sources (REGISTRY_METHOD_V3.md). Usage: extract_flow.py SRC_DIR OUT_JSON | --self-test. stdlib only."""
import json, os, re, sys
FLOW = re.compile(r'"(tcp|udp|sctp)\.port"|heur_dissector_add\s*\(\s*"(tcp|udp|sctp)"|dissector_add_for_decode_as(?:_with_preference)?\s*\(\s*"(tcp|udp|sctp)\.port"')
def analyse(text):
    ev = []
    for i, l in enumerate(text.split('\n')):
        m = FLOW.search(l)
        if m: ev.append([next(g for g in m.groups() if g), i + 1])
    return dict(flow_capable=bool(ev), transports=sorted(set(t for t, _ in ev)), lines=ev[:6])
def main():
    src, out = sys.argv[1:3]; res = {}
    for f in sorted(os.listdir(src)):
        if f.startswith('packet-') and f.endswith('.c'): res[f[7:-2]] = analyse(open(os.path.join(src, f), encoding='utf-8', errors='replace').read())
    json.dump(res, open(out, 'w'), separators=(',', ':')); print(len(res), sum(1 for v in res.values() if v['flow_capable']))
if __name__ == '__main__':
    if '--self-test' in sys.argv:
        r = analyse('x\ndissector_add_uint("udp.port", 53, h);\nheur_dissector_add("tcp", f, "n", "n", p, 1);')
        assert r['flow_capable'] and r['transports'] == ['tcp', 'udp'] and r['lines'][0] == ['udp', 2]; print('self-test ok')
    else: main()
