#!/usr/bin/env python3
"""Registry v3 extractors (REGISTRY_METHOD_V3.md): nDPI, Scapy, Zeek. Usage: extract_v3.py ndpi|scapy|zeek SRC_DIR OUT_JSON | --self-test.
Python 3.9, stdlib only; reads source text only, never executes it."""
import ast, json, os, re, sys, hashlib
# ---------- nDPI: constants in the detection code of src/lib/protocols/*.c ----------
ND_MEMCMP = re.compile(r'(?:memcmp|strncmp|strncasecmp)\s*\(\s*(?:\(const char\s*\*\)\s*)?(?:&\s*)?packet->payload(?:\s*\[\s*(\d+)\s*\]|\s*\+\s*(\d+))?\s*,\s*"((?:[^"\\]|\\.)*)"\s*,\s*(\d+)\s*\)')
ND_BYTE = re.compile(r'packet->payload\s*\[\s*(\d+)\s*\]\s*==\s*(0x[0-9a-fA-F]+|\d+)')
ND_WORD = re.compile(r'(?:(ntohl|ntohs|htonl|htons)\s*\(\s*)?get_u_int(16|32|64)_t\s*\(\s*packet->payload\s*,\s*(\d+)\s*\)\s*\)?\s*==\s*(?:(ntohl|ntohs|htonl|htons)\s*\(\s*)?(0x[0-9a-fA-F]+|\d+)')
ND_LEN = re.compile(r'packet->payload_packet_len\s*(==|>=|<=|>|<)\s*(\d+)')
ND_FLOW = re.compile(r'NDPI_SELECTION_BITMASK_PROTOCOL_((?:V4_V6_|V4_|V6_)?(?:TCP|UDP|SCTP)\w*)')
ND_PKT = re.compile(r'packet->(tcp|udp)\b')
def nd_unescape(s):
    return s.encode('latin-1', 'backslashreplace').decode('unicode_escape', 'ignore').encode('latin-1', 'ignore')
def analyse_ndpi(name, text):
    cons = []
    for i, l in enumerate(text.split('\n')):
        for m in ND_MEMCMP.finditer(l):
            off = int(m.group(1) or m.group(2) or 0); b = nd_unescape(m.group(3))
            cons.append(dict(kind='bytes', offset=off, hex=b.hex(), len=int(m.group(4)), line=i + 1))
        for m in ND_BYTE.finditer(l): cons.append(dict(kind='byte', offset=int(m.group(1)), hex='%02x' % int(m.group(2), 0), len=1, line=i + 1))
        for m in ND_WORD.finditer(l):
            w = int(m.group(2)) // 8; v = int(m.group(5), 0)
            cons.append(dict(kind='word', offset=int(m.group(3)), hex=('%0' + str(2 * w) + 'x') % v, len=w, line=i + 1, byte_order_fn=(m.group(1) or m.group(4) or '')))
    lens = [dict(op=m.group(1), n=int(m.group(2)), line=i + 1) for i, l in enumerate(text.split('\n')) for m in ND_LEN.finditer(l)][:6]
    flow = sorted(set(m.group(1) for m in ND_FLOW.finditer(text))) + sorted(set('packet->' + m.group(1) for m in ND_PKT.finditer(text)))
    return dict(name=name, constants=cons[:40], n_constants=len(cons), length_checks=lens, echo='not_extracted', flow_evidence=flow[:8], flow_capable=bool(flow))
# ---------- Scapy: fields_desc, answers(), hashret() via ast ----------
SW = {'ByteField': 1, 'XByteField': 1, 'SignedByteField': 1, 'ShortField': 2, 'XShortField': 2, 'SignedShortField': 2, 'LEShortField': 2, 'XLEShortField': 2, 'IntField': 4, 'XIntField': 4, 'SignedIntField': 4, 'LEIntField': 4, 'XLEIntField': 4, 'IPField': 4, 'LongField': 8, 'XLongField': 8, 'LELongField': 8, 'MACField': 6, 'ByteEnumField': 1, 'ShortEnumField': 2, 'IntEnumField': 4, 'XByteEnumField': 1, 'XShortEnumField': 2, 'LEShortEnumField': 2, 'ThreeBytesField': 3, 'X3BytesField': 3, 'BitField': None, 'FlagsField': None, 'IP6Field': 16, 'UUIDField': 16}
def _name(n):
    return n.id if isinstance(n, ast.Name) else (n.attr if isinstance(n, ast.Attribute) else None)
def fields_of(cls):
    fd = None
    for st in cls.body:
        if isinstance(st, ast.Assign) and any(_name(t) == 'fields_desc' for t in st.targets) and isinstance(st.value, ast.List): fd = st.value
    out = []; off = 0; ok = True
    if fd is None: return out
    for el in fd.elts:
        if not (isinstance(el, ast.Call) and el.args): out.append(dict(name=None, w=None)); ok = False; continue
        fc = _name(el.func); fn = el.args[0].value if isinstance(el.args[0], ast.Constant) else None
        w = SW.get(fc)
        d = dict(name=fn, cls=fc, w=w, off=off if ok else None)
        if len(el.args) > 1 and isinstance(el.args[1], ast.Constant) and isinstance(el.args[1].value, (int, bytes)) and el.args[1].value not in (0, b'', None): d['default'] = el.args[1].value if isinstance(el.args[1].value, int) else el.args[1].value.hex()
        out.append(d)
        if w is None: ok = False
        else: off += w
    return out
def attrs(node, who):
    r = []
    for n in ast.walk(node):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == who: r.append(n.attr)
    return r
def bindings(tree):
    b = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and _name(n.func) in ('bind_layers', 'bind_bottom_up', 'bind_top_down') and len(n.args) >= 2:
            a, c = _name(n.args[0]), _name(n.args[1])
            if _name(n.func) == 'bind_top_down': a, c = c, a
            if a in ('UDP', 'TCP', 'SCTP') and c: b.setdefault(c, set()).add(a.lower())
    return b
def analyse_scapy(path, text):
    try: tree = ast.parse(text)
    except SyntaxError: return dict(module=os.path.basename(path), error='syntax', classes=[])
    out = []; bnd = bindings(tree)
    for cls in [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]:
        fl = fields_of(cls)
        meth = {st.name: st for st in cls.body if isinstance(st, ast.FunctionDef)}
        if not fl and 'answers' not in meth and 'hashret' not in meth and cls.name not in bnd: continue
        fmap = {f['name']: f for f in fl if f.get('name')}
        rel = []
        if 'answers' in meth:
            for cmp_ in [n for n in ast.walk(meth['answers']) if isinstance(n, ast.Compare)]:
                if len(cmp_.ops) == 1 and isinstance(cmp_.ops[0], ast.Eq):
                    a, b = cmp_.left, cmp_.comparators[0]
                    if isinstance(a, ast.Attribute) and isinstance(b, ast.Attribute) and isinstance(a.value, ast.Name) and isinstance(b.value, ast.Name) and {a.value.id, b.value.id} == {'self', 'other'}:
                        resp, req = (a, b) if a.value.id == 'self' else (b, a)
                        fr = fmap.get(resp.attr); fq = fmap.get(req.attr)
                        rel.append(dict(resp_field=resp.attr, req_field=req.attr, width=(fr or fq or {}).get('w'), resp_offset=(fr or {}).get('off'), req_offset=(fq or {}).get('off'), line=cmp_.lineno))
        hr = sorted(set(attrs(meth['hashret'], 'self'))) if 'hashret' in meth else []
        consts = [dict(field=f['name'], default=f['default'], offset=f.get('off'), width=f.get('w')) for f in fl if 'default' in f][:12]
        out.append(dict(cls=cls.name, line=cls.lineno, bound_to=sorted(bnd.get(cls.name, [])), n_fields=len(fl), has_answers='answers' in meth, hashret_fields=hr, relations=rel, defaults=consts))
    return dict(module=os.path.basename(path), classes=out)
# ---------- Zeek: analyzers and their binpac/scripts ----------
ZK_CHECK = re.compile(r'&check\s*\(([^)]*)\)')
ZK_FLOW = re.compile(r'TCP_ApplicationAnalyzer|analyzer::tcp::|tcp::TCP_|\bUDP_\w+|analyzer::udp::|ANALYZER_\w*UDP|\bover\s+(?:TCP|UDP)\b')
ZK_PAIR = re.compile(r'\b(pending|trans_id|transaction_id|req_id|request_id|seq|reply|request|response|orig_h|resp_h)\b')
def analyse_zeek(name, files):
    checks = []; pair = {}; consts = 0; strict = 0
    for fn, text in files:
        strict += len(ZK_FLOW.findall(text))
        for i, l in enumerate(text.split('\n')):
            for m in ZK_CHECK.finditer(l): checks.append(dict(file=fn, line=i + 1, expr=m.group(1).strip()[:100]))
            if fn.endswith('.zeek') and ('pending' in l or 'trans_id' in l):
                for w in ZK_PAIR.findall(l): pair[w] = pair.get(w, 0) + 1
            if fn.endswith('consts.zeek') and re.match(r'^\s*\[', l): consts += 1
    return dict(name=name, files=[f for f, _ in files][:12], binpac_checks=checks[:20], n_checks=len(checks), const_table_rows=consts, pairing_words=pair, flow_strict_hits=strict, flow_strict=strict > 0)
def main():
    mode, src, out = sys.argv[1:4]; res = {}
    if mode == 'ndpi':
        d = os.path.join(src, 'src', 'lib', 'protocols')
        for f in sorted(os.listdir(d)):
            if f.endswith('.c'): res[f[:-2]] = analyse_ndpi(f[:-2], open(os.path.join(d, f), encoding='utf-8', errors='replace').read())
    elif mode == 'scapy':
        d = os.path.join(src, 'scapy', 'layers')
        for root, _, fs in os.walk(d):
            for f in sorted(fs):
                if f.endswith('.py') and f != '__init__.py':
                    p = os.path.join(root, f); rel = os.path.relpath(p, src)
                    res[rel] = analyse_scapy(p, open(p, encoding='utf-8', errors='replace').read())
    elif mode == 'zeek':
        for base in (os.path.join(src, 'src', 'analyzer', 'protocol'), os.path.join(src, 'src', 'packet_analysis', 'protocol'), os.path.join(src, 'scripts', 'base', 'protocols')):
            if not os.path.isdir(base): continue
            for n in sorted(os.listdir(base)):
                dd = os.path.join(base, n)
                if not os.path.isdir(dd): continue
                files = []
                for root, _, fs in os.walk(dd):
                    for f in sorted(fs):
                        if f.endswith(('.pac', '.zeek', '.cc', '.h', '.spicy', '.evt')): files.append((os.path.relpath(os.path.join(root, f), src), open(os.path.join(root, f), encoding='utf-8', errors='replace').read()))
                res['%s:%s' % (os.path.basename(os.path.dirname(dd)) + '/' + os.path.basename(os.path.dirname(os.path.dirname(dd))), n)] = analyse_zeek(n, files)
    json.dump(res, open(out, 'w'), separators=(',', ':'))
    print(mode, len(res))
def selftest():
    t = 'if (memcmp(packet->payload, "HELLO\\x01", 6) == 0 && packet->payload[4] == 0x02 && get_u_int32_t(packet->payload, 8) == htonl(0x12345678))'
    r = analyse_ndpi('x', t)
    assert r['n_constants'] == 3 and r['constants'][0]['hex'] == '48454c4c4f01', r
    s = 'class A(Packet):\n  fields_desc=[ShortField("id",0),ByteField("op",1),StrField("q","")]\n  def answers(self, other):\n    return self.id == other.id\n  def hashret(self):\n    return struct.pack("H", self.id)\n'
    c = analyse_scapy('a.py', s)['classes'][0]
    assert c['relations'][0]['width'] == 2 and c['relations'][0]['resp_offset'] == 0 and c['hashret_fields'] == ['id'] and c['defaults'][0]['default'] == 1, c
    assert analyse_scapy('b.py', 'bind_layers(UDP, A, dport=53)\nclass A(Packet):\n  fields_desc=[ShortField("id",0)]\n')['classes'][0]['bound_to'] == ['udp']
    assert analyse_ndpi('x', 'NDPI_SELECTION_BITMASK_PROTOCOL_V4_V6_TCP_OR_UDP')['flow_capable']
    z = analyse_zeek('x', [('a.pac', 'type X = record { a: uint8 &check(a == 1); };')])
    assert z['n_checks'] == 1
    print('self-test ok')
if __name__ == '__main__':
    selftest() if '--self-test' in sys.argv else main()
