#!/usr/bin/env python3
"""Extractor v2 (supersedes extract_ws.py, sha256 29ef00d1a2e9cbfb9663e5d1d4f66ee5319f8ffeac17470b3c0e57a05f6d50d2; changes listed in REGISTRY_METHOD_V2.md addendum). Mechanical extractor of request/response matching evidence from Wireshark dissector sources (REGISTRY_METHOD_V2.md).
Usage: extract_ws.py SRC_DIR OUT_JSON [--self-test]. Python 3.9, stdlib only. No traffic, no network."""
import json, os, re, sys, hashlib
KEY = re.compile(r'^(?:(?:req|request|resp|response|trans|transaction|msg|message|call|invoke|session|conv|stream|seq|sequence|tx|rx|pkt|packet|dialog|op|operation|cmd|command)_)?(xid|txid|trans_?id|transaction_?id|trans_?num|tid|seq|seqno|seq_?n(?:um|o)|sequence|sequence_?n(?:um|o)|msg_?id|message_?id|request_?id|req_?id|call_?id|invoke_?id|session_?id|cookie|token|nonce|mid|ident|identifier|id|conv_?id|stream_?id|ref|reference)$', re.I)
PAIR = re.compile(r'(?:request|req)_(?:in|frame|num|first_frame|packet)|(?:response|resp|rep|reply)_(?:in|frame|num|packet)|"Request in"|"Response in"|"Reply in"|"Request Frame"|"Response Frame"|"Response To"|"Request To"|"Request Number"|"Response Number"', re.I)
MATCH = re.compile(r'wmem_tree_(?:insert|lookup)32(?:_array)?\s*\(|wmem_map_(?:insert|lookup)\s*\(|g_hash_table_(?:insert|lookup)\s*\(|wmem_tree_(?:insert|lookup)_string\s*\(|_trans_?\w*\s*\(|transaction\w*\s*\(')
GET = re.compile(r'\b(\w+)\s*=\s*tvb_get_(guint8|ntohs|ntohl|ntoh24|ntoh40|ntoh48|ntoh64|letohs|letohl|letoh24|letoh64|gint8|ntohis|ntohil)\s*\(\s*\w+\s*,\s*([^;]*?)\)\s*;')
WID = {'guint8': 1, 'gint8': 1, 'ntohs': 2, 'ntohis': 2, 'letohs': 2, 'ntoh24': 3, 'letoh24': 3, 'ntohl': 4, 'ntohil': 4, 'letohl': 4, 'ntoh40': 5, 'ntoh48': 6, 'ntoh64': 8, 'letoh64': 8}
RET = re.compile(r'proto_tree_add_item_ret_(?:uint|uint64|int|int64|uint_string|boolean)\s*\(\s*\w+\s*,\s*\w+\s*,\s*\w+\s*,\s*([^,]+?)\s*,\s*(\d+)\s*,\s*[^,]+,\s*&(\w+)\s*\)')
RANGE = re.compile(r'dissector_add_uint_range(?:_with_preference)?\s*\(\s*"(udp|tcp|sctp)\.port"\s*,\s*([A-Za-z_0-9"\-, ]+?)\s*,')
SDEF = re.compile(r'^\s*#\s*define\s+(\w+)\s+"([0-9,\- ]+)"', re.M)
PORT = re.compile(r'dissector_add_uint(?:_with_preference|_range_with_preference)?\s*\(\s*"(udp|tcp|sctp)\.port"\s*,\s*([A-Za-z_0-9]+)')
DEF = re.compile(r'^\s*#\s*define\s+(\w+)\s+(\d+)\b', re.M)
def analyse(name, text):
    lines = text.split('\n')
    pair = [i + 1 for i, l in enumerate(lines) if PAIR.search(l)]
    match = [i + 1 for i, l in enumerate(lines) if MATCH.search(l)]
    matched_text = '\n'.join(lines[i - 1] for i in match)
    keys = []
    for i, l in enumerate(lines):
        for m in GET.finditer(l):
            var, fn, args = m.group(1), m.group(2), m.group(3).strip()
            if not KEY.match(var): continue
            used = re.search(r'\b%s\b' % re.escape(var), matched_text) is not None or any(re.search(r'\b%s\b' % re.escape(var), lines[j]) for j in match for _ in [0])
            near = any(abs(i + 1 - j) <= 40 for j in match)
            if used or near:
                lit = re.match(r'^\d+$', args)
                keys.append(dict(var=var, width=WID[fn], offset_expr=args, offset_literal=bool(lit), line=i + 1, used_in_match_line=bool(used)))
    for i, l in enumerate(lines):
        for m in RET.finditer(l):
            off, w, var = m.group(1).strip(), int(m.group(2)), m.group(3)
            if not KEY.match(var): continue
            used = any(re.search(r'\b%s\b' % re.escape(var), lines[j - 1]) for j in match)
            if used or any(abs(i + 1 - j) <= 40 for j in match):
                keys.append(dict(var=var, width=w, offset_expr=off, offset_literal=bool(re.match(r'^\d+$', off)), line=i + 1, used_in_match_line=bool(used)))
    defs = {m.group(1): int(m.group(2)) for m in DEF.finditer(text)}
    sdefs = {m.group(1): m.group(2) for m in SDEF.finditer(text)}
    ports = []
    for m in PORT.finditer(text):
        p = m.group(2); v = int(p) if p.isdigit() else defs.get(p)
        if v is not None: ports.append([m.group(1), v, text[:m.start()].count('\n') + 1])
    for m in RANGE.finditer(text):
        a = m.group(2).strip(); a = sdefs.get(a, a).strip('"')
        for part in a.split(','):
            part = part.strip()
            mm = re.match(r'^(\d+)(?:-(\d+))?$', part)
            if not mm: continue
            lo = int(mm.group(1)); hi = int(mm.group(2) or lo)
            if hi - lo <= 16:
                for v in range(lo, hi + 1): ports.append([m.group(1), v, text[:m.start()].count('\n') + 1])
    if pair and match and keys: st = 'echo_resolved'
    elif pair and match: st = 'echo_unresolved'
    else: st = 'no_match_code'
    return dict(name=name, status=st, pair_lines=pair[:5], match_lines=match[:5], keys=keys[:6], n_pair=len(pair), n_match=len(match), ports=ports[:20])
def main():
    src, out = sys.argv[1], sys.argv[2]
    res = {}
    for f in sorted(os.listdir(src)):
        if not f.startswith('packet-') or not f.endswith('.c'): continue
        res[f[7:-2]] = analyse(f, open(os.path.join(src, f), encoding='utf-8', errors='replace').read())
    json.dump(res, open(out, 'w'), separators=(',', ':'))
    from collections import Counter
    print(len(res), dict(Counter(v['status'] for v in res.values())))
def selftest():
    t = 'x = 1;\nguint32 xid = tvb_get_ntohl(tvb, offset+4);\nwmem_tree_lookup32(tree, xid);\nproto_tree_add_uint(t, hf_request_in, tvb, 0, 0, req_frame);\n#define FOO_PORT 1234\ndissector_add_uint("udp.port", FOO_PORT, h);\n'
    r = analyse('x', t)
    assert r['status'] == 'echo_resolved' and r['keys'][0]['width'] == 4 and r['ports'] == [['udp', 1234, 6]], r
    assert analyse('y', 'int a = 3;')['status'] == 'no_match_code'
    print('self-test ok')
if __name__ == '__main__':
    selftest() if '--self-test' in sys.argv else main()
