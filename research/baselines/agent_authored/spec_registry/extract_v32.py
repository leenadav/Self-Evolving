#!/usr/bin/env python3
"""Registry v3.2 source scan (REGISTRY_METHOD_V3_2.md). Usage: extract_v32.py SRC_DIR OUT.json | --self-test. stdlib only; reads text, never executes it."""
import glob, json, os, re, sys
TAB = re.compile(r'register_(?:custom_)?dissector_table(?:_with_description)?\s*\(\s*"([^"]+)"')
ADD = re.compile(r'dissector_add_(\w+?)\s*\(\s*"([^"]+)"')
FIND = re.compile(r'find_dissector(?:_add_dependency)?\s*\(\s*"([^"]+)"')
REG = re.compile(r'register_dissector\s*\(\s*"([^"]+)"')
DA = re.compile(r'decode_as_t\s+\w+\s*=\s*\{\s*"[^"]+"\s*,\s*"([A-Za-z0-9_.]+)"')
DCE = re.compile(r'dcerpc_init_uuid(?:_with_\w+)?\s*\(')
def scan(text):
    return dict(tables=sorted(set(TAB.findall(text))), adds=sorted({(f, t) for f, t in ADD.findall(text)}), finds=sorted(set(FIND.findall(text))),
                registers=sorted(set(REG.findall(text))), decode_as=sorted(set(DA.findall(text))), dcerpc_uuid=bool(DCE.search(text)))
def main(src, out):
    res = {}
    for p in sorted(glob.glob(os.path.join(src, 'packet-*.c'))):
        n = os.path.basename(p)[7:-2]; r = scan(open(p, errors='replace').read()); r['adds'] = [list(x) for x in r['adds']]; res[n] = r
    json.dump(res, open(out, 'w'), separators=(',', ':')); print('files', len(res))
if __name__ == '__main__':
    if '--self-test' in sys.argv:
        t = 'x = register_dissector_table("rx.svc", "d", p, FT_UINT16, BASE_DEC);\ndissector_add_uint("rx.svc", 1, h);\nf = find_dissector_add_dependency("png", proto_x);\ndissector_add_for_decode_as("udp.port", h);\nstatic decode_as_t d = {"dtls", "dtls.port", 3};\ndcerpc_init_uuid(a);register_dissector("afs", f, p);'
        r = scan(t); assert r['tables'] == ['rx.svc'] and ['uint', 'rx.svc'] in [list(x) for x in r['adds']] and r['finds'] == ['png'] and r['decode_as'] == ['dtls.port'] and r['dcerpc_uuid'] and r['registers'] == ['afs']; print('self-test ok')
    else: main(sys.argv[1], sys.argv[2])
