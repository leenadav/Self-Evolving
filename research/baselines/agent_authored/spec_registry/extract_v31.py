#!/usr/bin/env python3
"""Registry v3.1 extractors (REGISTRY_METHOD_V3_1.md). Usage: extract_v31.py wsconst|suricata|zeekrec|scapy2 SRC OUT | --self-test. stdlib only; reads text, never executes it."""
import ast, json, os, re, sys

def _int(v):
    try: return int(v, 0)
    except ValueError:
        try: return int(v, 10)
        except ValueError: return None
KEY = re.compile(r'^(?:(?:req|request|resp|response|trans|transaction|msg|message|call|invoke|session|conv|stream|seq|sequence|tx|rx|pkt|packet|dialog|op|operation|cmd|command)_)?(xid|txid|trans_?id|transaction_?id|trans_?num|tid|seq|seqno|seq_?n(?:um|o)|sequence|sequence_?n(?:um|o)|msg_?id|message_?id|request_?id|req_?id|call_?id|invoke_?id|session_?id|cookie|token|nonce|mid|ident|identifier|id|conv_?id|stream_?id|ref|reference)$', re.I)
# ---------------- Wireshark: constants, member-assignment keys, inline lookup keys, heuristic tables ----------------
W = {'guint8': 1, 'ntohs': 2, 'ntohl': 4, 'ntoh24': 3, 'ntoh64': 8, 'letohs': 2, 'letohl': 4, 'letoh24': 3, 'letoh64': 8}
MEMEQL = re.compile(r'tvb_(?:memeql|strneql|strncaseeql)\s*\(\s*\w+\s*,\s*([^,]+?)\s*,\s*(?:\(const (?:guint8|char)\s*\*\)\s*)?"((?:[^"\\]|\\.)*)"\s*,\s*(\d+)\s*\)')
CMP = re.compile(r'tvb_get_(guint8|ntohs|ntohl|ntoh24|ntoh64|letohs|letohl|letoh24|letoh64)\s*\(\s*\w+\s*,\s*(\d+)\s*\)\s*(==|!=)\s*(0x[0-9a-fA-F]+|\d+|[A-Z_][A-Z0-9_]+)')
DEFM = re.compile(r'^\s*#\s*define\s+(\w*(?:MAGIC|SIGNATURE|COOKIE|PREAMBLE|SYNC|HEADER_ID|_SIG)\w*)\s+(0x[0-9a-fA-F]+|"[^"]*"|\d+)', re.M)
DEFV = re.compile(r'^\s*#\s*define\s+(\w+)\s+(0x[0-9a-fA-F]+|\d+)\b', re.M)
MEMBER = re.compile(r'\b((?:\w+(?:->|\.))+)(\w+)\s*=\s*tvb_get_(guint8|ntohs|ntohl|ntoh24|ntoh64|letohs|letohl|letoh24|letoh64)\s*\(\s*\w+\s*,\s*([^;]*?)\)\s*;')
INLINE = re.compile(r'(?:wmem_tree_(?:insert|lookup)32(?:_array)?|wmem_map_(?:insert|lookup)|g_hash_table_(?:insert|lookup))\s*\([^;]*?tvb_get_(guint8|ntohs|ntohl|ntoh24|ntoh64|letohs|letohl|letoh24|letoh64)\s*\(\s*\w+\s*,\s*(\d+)\s*\)')
HEUR = re.compile(r'heur_dissector_add\s*\(\s*"(\w+)"')
def esc(s):
    try: return s.encode('latin-1', 'backslashreplace').decode('unicode_escape', 'ignore').encode('latin-1', 'ignore').hex()
    except Exception: return ''
def analyse_wsconst(name, text):
    lines = text.split('\n'); defs = {m.group(1): _int(m.group(2)) for m in DEFV.finditer(text)}
    cons = []; keys = []; heur = []
    for i, l in enumerate(lines):
        for m in MEMEQL.finditer(l): cons.append(dict(kind='bytes', offset_expr=m.group(1).strip(), hex=esc(m.group(2)), len=int(m.group(3)), line=i + 1))
        for m in CMP.finditer(l):
            v = m.group(4); v = _int(v) if re.match(r'^(0x[0-9a-fA-F]+|\d+)$', v) else defs.get(v)
            if v is None: continue
            w = W[m.group(1)]
            cons.append(dict(kind='word' if w > 1 else 'byte', op=m.group(3), offset_expr=m.group(2), len=w, hex=('%0' + str(2 * w) + 'x') % v, line=i + 1))
        for m in MEMBER.finditer(l):
            if KEY.match(m.group(2)):
                a = m.group(4).strip(); keys.append(dict(var=m.group(1) + m.group(2), width=W[m.group(3)], offset_expr=a, offset_literal=bool(re.match(r'^\d+$', a)), line=i + 1, via='member'))
        for m in INLINE.finditer(l): keys.append(dict(var='<inline>', width=W[m.group(1)], offset_expr=m.group(2), offset_literal=True, line=i + 1, via='inline_lookup'))
        for m in HEUR.finditer(l): heur.append([m.group(1), i + 1])
    for m in DEFM.finditer(text): cons.append(dict(kind='define', macro=m.group(1), value=m.group(2), line=text[:m.start()].count('\n') + 1))
    return dict(name=name, constants=cons[:30], n_constants=len(cons), extra_keys=keys[:6], heuristic_tables=heur[:5])
# ---------------- Suricata: app-layer parsers, constants, header-field relations ----------------
SU_FLOW = re.compile(r'IPPROTO_(TCP|UDP|SCTP)|AppLayerParserRegisterParser|AppLayerProtoDetect\w*Register|register_\w*_parser|\bipproto\b')
SU_PORT = re.compile(r'(?:default_port|DEFAULT_PORT|_PORT)\w*\s*[:=][^"\n]*"([^"]*)"')
SU_TAG = re.compile(r'(?:starts_with|tag|tag_no_case|contains)\s*\(\s*b?"((?:[^"\\]|\\.)*)"')
SU_BSTR = re.compile(r'\bconst\s+(\w+)\s*:\s*&(?:\[u8\]|\[u8;\s*\d+\])\s*=\s*b"((?:[^"\\]|\\.)*)"')
SU_MAGIC = re.compile(r'\bconst\s+(\w*(?:MAGIC|SIGNATURE|COOKIE|PREAMBLE)\w*)\s*:\s*u(\d+)\s*=\s*(0x[0-9a-fA-F_]+)')
SU_FN = re.compile(r'^\s*(?:pub(?:\([a-z]+\))?\s+)?(?:unsafe\s+)?fn\s+(\w+)')
SU_LET = re.compile(r'let\s*\(\s*\w+\s*,\s*(\w+)\s*\)\s*=\s*(be_u8|be_u16|be_u32|be_u64|le_u8|le_u16|le_u32|le_u64|be_i8|be_i16|be_i32|be_i64|le_i16|le_i32|take)\s*(?:\(\s*(\d+)\s*\))?\s*\(\s*\w+\s*\)')
SU_DO = re.compile(r'\b(\w+)\s*:\s*(be_u8|be_u16|be_u32|be_u64|le_u8|le_u16|le_u32|le_u64|be_i16|be_i32|le_i16|le_i32)\s*>>')
SU_W = {'u8': 1, 'u16': 2, 'u32': 4, 'u64': 8, 'i8': 1, 'i16': 2, 'i32': 4, 'i64': 8}
SU_PAIR = re.compile(r'\b(\w*(?:req|request|resp|response|reply|query|answer)\w*)\.(\w*(?:id|xid|seq|tid)\w*)\s*==\s*(\w+)\.(\w+)', re.I)
def seq_fields(lines):
    out = []; off = 0; known = True; fn = None
    for i, l in enumerate(lines):
        m = SU_FN.match(l)
        if m: fn = m.group(1); off = 0; known = True
        for mm in SU_LET.finditer(l):
            var, kind, n = mm.group(1), mm.group(2), mm.group(3)
            w = int(n) if kind == 'take' and n else SU_W.get(kind[3:]) if kind != 'take' else None
            out.append(dict(fn=fn, var=var, width=w, offset=off if known else None, line=i + 1, order='be' if kind.startswith('be') else ('le' if kind.startswith('le') else 'raw')))
            if w is None: known = False
            else: off += w
        pos = 0; off2 = 0
        for mm in SU_DO.finditer(l):
            var, kind = mm.group(1), mm.group(2); w = SU_W[kind[3:]]
            out.append(dict(fn=fn, var=var, width=w, offset=None, line=i + 1, order='be' if kind.startswith('be') else 'le'))
    return out
def analyse_suricata(name, files):
    flow = []; ports = []; consts = []; keys = []; pairs = []; txt = 0
    for fn, text in files:
        lines = text.split('\n')
        for i, l in enumerate(lines):
            m = SU_FLOW.search(l)
            if m and len(flow) < 6: flow.append([fn, i + 1, m.group(0)])
            for p in SU_PORT.finditer(l): ports.append([fn, i + 1, p.group(1)])
            for t in SU_TAG.finditer(l):
                if len(t.group(1)) >= 2: consts.append(dict(kind='tag', hex=esc(t.group(1)), source='%s:%d' % (fn, i + 1)))
            for b in SU_BSTR.finditer(l): consts.append(dict(kind='const_bytes', name=b.group(1), hex=esc(b.group(2)), source='%s:%d' % (fn, i + 1)))
            for b in SU_MAGIC.finditer(l): consts.append(dict(kind='magic', name=b.group(1), width=int(b.group(2)) // 8, value=b.group(3).replace('_', ''), source='%s:%d' % (fn, i + 1)))
            for b in SU_PAIR.finditer(l): pairs.append(dict(expr=b.group(0)[:80], source='%s:%d' % (fn, i + 1)))
        if fn.endswith('.rs'):
            for f in seq_fields(lines):
                if KEY.match(f['var']) and f['width']: keys.append(dict(var=f['var'], width=f['width'], offset=f['offset'], order=f['order'], fn=f['fn'], source='%s:%d' % (fn, f['line'])))
    return dict(name=name, flow_capable=bool(flow), flow_evidence=flow[:3], default_ports=ports[:4], constants=consts[:20], n_constants=len(consts), keys=keys[:8], pair_exprs=pairs[:5], files=[f for f, _ in files][:6])
# ---------------- Zeek binpac records and Spicy units ----------------
ZB_TYPE = re.compile(r'type\s+(\w+)\s*(?:\([^)]*\))?\s*=\s*(?:record|unit)\s*\{')
ZB_FIELD = re.compile(r'^\s*(\w+)\s*:\s*(uint8|uint16|uint32|uint64|int8|int16|int32|int64|bytestring\s*&length\s*=\s*(\d+)|bytes\s*&size\s*=\s*(\d+))\s*(?:&|;|\[)')
def zeek_records(fn, text):
    out = []; cur = None; off = 0; known = True
    for i, l in enumerate(text.split('\n')):
        m = ZB_TYPE.search(l)
        if m: cur = m.group(1); off = 0; known = True; continue
        if cur is None: continue
        if re.match(r'^\s*\}', l): cur = None; continue
        f = ZB_FIELD.match(l)
        if not f: known = False if re.match(r'^\s*\w+\s*:', l) else known; continue
        kind = f.group(2); w = int(re.sub(r'\D', '', kind)) // 8 if kind[:3] in ('uin', 'int') else int(f.group(3) or f.group(4))
        if KEY.match(f.group(1)): out.append(dict(rec=cur, var=f.group(1), width=w, offset=off if known else None, source='%s:%d' % (fn, i + 1)))
        off += w
    return out
# ---------------- Scapy: hashret and answers resolved to widths and offsets ----------------
SW = {'ByteField': 1, 'XByteField': 1, 'ShortField': 2, 'XShortField': 2, 'LEShortField': 2, 'XLEShortField': 2, 'IntField': 4, 'XIntField': 4, 'LEIntField': 4, 'XLEIntField': 4, 'LongField': 8, 'XLongField': 8, 'LELongField': 8, 'MACField': 6, 'ByteEnumField': 1, 'ShortEnumField': 2, 'IntEnumField': 4, 'XByteEnumField': 1, 'XShortEnumField': 2, 'ThreeBytesField': 3, 'X3BytesField': 3, 'IPField': 4, 'UUIDField': 16, 'SignedIntField': 4, 'SignedShortField': 2, 'SignedByteField': 1}
def nm(n): return n.id if isinstance(n, ast.Name) else (n.attr if isinstance(n, ast.Attribute) else None)
def scapy_classes(path, text):
    try: tree = ast.parse(text)
    except SyntaxError: return []
    res = []
    for cls in [n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)]:
        fd = None
        for st in cls.body:
            if isinstance(st, ast.Assign) and any(nm(t) == 'fields_desc' for t in st.targets) and isinstance(st.value, ast.List): fd = st.value
        fmap = {}; off = 0; ok = True
        for el in (fd.elts if fd else []):
            if isinstance(el, ast.Call) and el.args and isinstance(el.args[0], ast.Constant):
                w = SW.get(nm(el.func)); fmap[el.args[0].value] = dict(w=w, off=off if ok else None)
                if w is None: ok = False
                else: off += w
            else: ok = False
        meth = {st.name: st for st in cls.body if isinstance(st, ast.FunctionDef)}
        hr = []
        if 'hashret' in meth:
            for n in ast.walk(meth['hashret']):
                if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == 'self':
                    f = fmap.get(n.attr)
                    hr.append(dict(field=n.attr, width=(f or {}).get('w'), offset=(f or {}).get('off'), line=n.lineno))
        ans = []
        if 'answers' in meth:
            for n in ast.walk(meth['answers']):
                if isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.ops[0], ast.Eq):
                    a, b = n.left, n.comparators[0]
                    if isinstance(a, ast.Attribute) and isinstance(b, ast.Attribute) and isinstance(a.value, ast.Name) and isinstance(b.value, ast.Name) and {a.value.id, b.value.id} == {'self', 'other'}:
                        r, q = (a, b) if a.value.id == 'self' else (b, a); fr = fmap.get(r.attr); fq = fmap.get(q.attr)
                        ans.append(dict(resp_field=r.attr, req_field=q.attr, width=(fr or fq or {}).get('w'), resp_offset=(fr or {}).get('off'), req_offset=(fq or {}).get('off'), line=n.lineno))
        if hr or ans: res.append(dict(cls=cls.name, source='%s:%d' % (os.path.relpath(path), cls.lineno), hashret=sorted({json.dumps(h, sort_keys=True) for h in hr}), answers=ans))
    return res
def main():
    mode, src, out = sys.argv[1:4]; res = {}
    if mode == 'wsconst':
        for f in sorted(os.listdir(src)):
            if f.startswith('packet-') and f.endswith('.c'): res[f[7:-2]] = analyse_wsconst(f[7:-2], open(os.path.join(src, f), encoding='utf-8', errors='replace').read())
    elif mode == 'suricata':
        groups = {}
        rd = os.path.join(src, 'rust', 'src')
        for n in sorted(os.listdir(rd)) if os.path.isdir(rd) else []:
            dd = os.path.join(rd, n)
            if os.path.isdir(dd):
                for root, _, fs in os.walk(dd):
                    for f in sorted(fs):
                        if f.endswith('.rs'): groups.setdefault(n, []).append((os.path.relpath(os.path.join(root, f), src), open(os.path.join(root, f), encoding='utf-8', errors='replace').read()))
        cd = os.path.join(src, 'src')
        for f in sorted(os.listdir(cd)) if os.path.isdir(cd) else []:
            m = re.match(r'^app-layer-(.+)\.c$', f)
            if m and m.group(1) not in ('detect-proto', 'events', 'expectation', 'frames', 'parser', 'register', 'protos', 'template', 'template-rust'):
                groups.setdefault(m.group(1), []).append((os.path.join('src', f), open(os.path.join(cd, f), encoding='utf-8', errors='replace').read()))
        for n, files in groups.items(): res[n] = analyse_suricata(n, files)
    elif mode == 'zeekrec':
        for base in ('src/analyzer/protocol', 'src/packet_analysis/protocol', 'scripts/base/protocols'):
            bd = os.path.join(src, base)
            if not os.path.isdir(bd): continue
            for n in sorted(os.listdir(bd)):
                dd = os.path.join(bd, n)
                if not os.path.isdir(dd): continue
                recs = []
                for root, _, fs in os.walk(dd):
                    for f in sorted(fs):
                        if f.endswith(('.pac', '.spicy')): recs += zeek_records(os.path.relpath(os.path.join(root, f), src), open(os.path.join(root, f), encoding='utf-8', errors='replace').read())
                if recs: res.setdefault(n, []).extend(recs)
    elif mode == 'scapy2':
        for root, _, fs in os.walk(os.path.join(src, 'scapy', 'layers')):
            for f in sorted(fs):
                if f.endswith('.py') and f != '__init__.py':
                    p = os.path.join(root, f); cl = scapy_classes(os.path.relpath(p, src), open(p, encoding='utf-8', errors='replace').read())
                    if cl: res[os.path.relpath(p, src)] = cl
    json.dump(res, open(out, 'w'), separators=(',', ':')); print(mode, len(res))
def selftest():
    t = '#define FOO_MAGIC 0xCAFEBABE\nif (tvb_get_ntohl(tvb, 0) == FOO_MAGIC) {}\nif (tvb_memeql(tvb, 4, "HELO", 4) == 0) {}\ninfo->xid = tvb_get_ntohs(tvb, offset+2);\nwmem_tree_lookup32(t, tvb_get_ntohl(tvb, 8));\nheur_dissector_add("udp", d, "n", "n", p, 1);\n'
    r = analyse_wsconst('x', t)
    assert any(c.get('hex') == 'cafebabe' for c in r['constants']) and any(c.get('hex') == '48454c4f' for c in r['constants']), r
    assert [k['via'] for k in r['extra_keys']] == ['member', 'inline_lookup'] and r['heuristic_tables'] == [['udp', 6]], r
    s = analyse_suricata('x', [('a.rs', 'fn parse(i: &[u8]) {\n let (i, tx_id) = be_u16(i)?;\n let (i, flags) = be_u16(i)?;\n let (i, seq) = be_u32(i)?;\n}\nconst DEFAULT_PORT: &str = "[53]";\nif r.starts_with(b"HELLO") {}\n')])
    assert [(k['var'], k['width'], k['offset']) for k in s['keys']] == [('tx_id', 2, 0), ('seq', 4, 4)] and s['default_ports'][0][2] == '[53]' and s['n_constants'] == 1, s
    z = zeek_records('a.pac', 'type DNS_Header = record {\n  id: uint16;\n  flags: uint16;\n  qd: uint16;\n};\n')
    assert z == [dict(rec='DNS_Header', var='id', width=2, offset=0, source='a.pac:2')], z
    c = scapy_classes('b.py', 'class A(Packet):\n  fields_desc=[ShortField("id",0),ByteField("op",1)]\n  def hashret(self):\n    return struct.pack("H", self.id)\n')[0]
    assert json.loads(c['hashret'][0])['offset'] == 0 and json.loads(c['hashret'][0])['width'] == 2, c
    print('self-test ok')
if __name__ == '__main__':
    selftest() if '--self-test' in sys.argv else main()
