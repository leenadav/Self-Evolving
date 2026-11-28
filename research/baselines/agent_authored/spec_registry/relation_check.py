#!/usr/bin/env python3
"""Relation check for registry v3.1 relations (independently agent-authored, not human-authored).
For the FALSIFIER to run on lab captures; the author never receives captures. stdlib only, Python 3.9 syntax, reads captures as untrusted data.

Usage: relation_check.py --relations relations_v31.json --map map.json --pcaps DIR --out result.json
  map.json: {"<pcap file name glob>": ["<relation proto name>", ...], ...}   (which registry relations apply to which capture files)
  Offsets are relative to the application payload start. Only the FIRST payload of each direction of each bidirectional flow
  (initial-message inspection) is used; UDP datagram or first TCP segment with payload.
Per relation it reports counts only (no payload bytes, no values):
  flows_both_dirs, long_enough, equal, distinct_req_values, constant_field (distinct<=1),
  shuffled_equal / shuffled_pairs (the chance rate when each request is paired with a different flow's response).
A relation "holds" only if equal == long_enough >= MIN_FLOWS, not constant_field, and shuffled_equal is far below equal.
Reads classic pcap (LE/BE, us/ns) and pcapng (SHB/IDB/EPB), Ethernet, Linux SLL, raw IP. IPv4 only; IPv6 packets are skipped and counted.
"""
import argparse, fnmatch, json, os, struct, sys
MIN_FLOWS = 20
def read_packets(data):
    out = []
    if len(data) < 12: return out
    m = data[:4]
    if m in (b'\xd4\xc3\xb2\xa1', b'\xa1\xb2\xc3\xd4', b'\x4d\x3c\xb2\xa1', b'\xa1\xb2\x3c\x4d'):
        le = m in (b'\xd4\xc3\xb2\xa1', b'\x4d\x3c\xb2\xa1'); e = '<' if le else '>'
        link = struct.unpack(e + 'I', data[20:24])[0]; p = 24
        while p + 16 <= len(data):
            incl = struct.unpack(e + 'I', data[p + 8:p + 12])[0]; p += 16
            if incl > 262144 or p + incl > len(data): break
            out.append((link, data[p:p + incl])); p += incl
    elif m == b'\x0a\x0d\x0d\x0a':
        p = 0; links = []; e = '<'
        while p + 12 <= len(data):
            t = struct.unpack('<I', data[p:p + 4])[0] if data[p:p + 4] != b'\x0a\x0d\x0d\x0a' else 0x0A0D0D0A
            if t == 0x0A0D0D0A: e = '<' if data[p + 8:p + 12] == b'\x4d\x3c\x2b\x1a' else '>'
            t = struct.unpack(e + 'I', data[p:p + 4])[0]; ln = struct.unpack(e + 'I', data[p + 4:p + 8])[0]
            if ln < 12 or p + ln > len(data): break
            body = data[p + 8:p + ln - 4]
            if t == 1: links.append(struct.unpack(e + 'H', body[:2])[0])
            elif t == 6 and len(body) >= 20:
                iid = struct.unpack(e + 'I', body[:4])[0]; cap = struct.unpack(e + 'I', body[12:16])[0]
                if iid < len(links) and 20 + cap <= len(body): out.append((links[iid], body[20:20 + cap]))
            p += ln
    return out
def l4(link, pkt, stats):
    try:
        if link == 1:
            if len(pkt) < 14: return None
            et = struct.unpack('>H', pkt[12:14])[0]; off = 14
            while et in (0x8100, 0x88a8) and len(pkt) >= off + 4: et = struct.unpack('>H', pkt[off + 2:off + 4])[0]; off += 4
            if et == 0x86dd: stats['ipv6_skipped'] += 1; return None
            if et != 0x0800: return None
            ip = pkt[off:]
        elif link == 113:
            if len(pkt) < 16: return None
            if struct.unpack('>H', pkt[14:16])[0] != 0x0800: return None
            ip = pkt[16:]
        elif link in (101, 12): ip = pkt
        else: return None
        if len(ip) < 20 or ip[0] >> 4 != 4: return None
        ihl = (ip[0] & 15) * 4; proto = ip[9]; tl = struct.unpack('>H', ip[2:4])[0]
        if struct.unpack('>H', ip[6:8])[0] & 0x1fff: return None          # fragment (not first): skip
        seg = ip[ihl:tl if 0 < tl <= len(ip) else len(ip)]
        if proto == 17 and len(seg) >= 8: return ('udp', ip[12:16], struct.unpack('>H', seg[0:2])[0], ip[16:20], struct.unpack('>H', seg[2:4])[0], seg[8:])
        if proto == 6 and len(seg) >= 20:
            do = (seg[12] >> 4) * 4; return ('tcp', ip[12:16], struct.unpack('>H', seg[0:2])[0], ip[16:20], struct.unpack('>H', seg[2:4])[0], seg[do:])
    except (struct.error, IndexError): return None
    return None
def flows_of(path, stats):
    fl = {}
    for link, pkt in read_packets(open(path, 'rb').read()):
        r = l4(link, pkt, stats)
        if not r or not r[5]: continue
        tr, s, sp, d, dp, pay = r; a = (s, sp); b = (d, dp); key = (tr,) + (tuple(sorted([a, b])))
        ent = fl.setdefault(key, {'first': a, 'req': None, 'resp': None})
        if a == ent['first']:
            if ent['req'] is None: ent['req'] = pay
        elif ent['resp'] is None: ent['resp'] = pay
    return [(v['req'], v['resp']) for v in fl.values() if v['req'] is not None and v['resp'] is not None]
def check(rel, pairs):
    w, ro, so = rel['width'], rel['req_offset'], rel['resp_offset']; ok = []
    for q, r in pairs:
        if len(q) >= ro + w and len(r) >= so + w: ok.append((q[ro:ro + w], r[so:so + w]))
    eq = sum(1 for a, b in ok if a == b); distinct = len({a for a, _ in ok})
    sh = [(ok[i][0], ok[(i + 1) % len(ok)][1]) for i in range(len(ok))] if len(ok) > 1 else []
    return dict(flows_both_dirs=len(pairs), long_enough=len(ok), equal=eq, distinct_req_values=distinct, constant_field=distinct <= 1,
                shuffled_pairs=len(sh), shuffled_equal=sum(1 for a, b in sh if a == b),
                holds=bool(len(ok) >= MIN_FLOWS and eq == len(ok) and distinct > 1 and sum(1 for a, b in sh if a == b) * 4 < max(eq, 1)))
def run(relations, mapping, pcaps):
    stats = {'ipv6_skipped': 0, 'files': 0, 'files_unreadable': 0}; res = {}
    names = sorted(os.listdir(pcaps))
    for pat, protos in mapping.items():
        pairs = []
        for f in names:
            if fnmatch.fnmatch(f, pat):
                stats['files'] += 1
                try: pairs += flows_of(os.path.join(pcaps, f), stats)
                except Exception: stats['files_unreadable'] += 1
        for rel in relations:
            if rel['proto'] in protos: res['%s|%s|%s|%s|%d+%d' % (pat, rel['proto'], rel['field'], rel['ref'], rel['req_offset'], rel['width'])] = dict(source=rel['source'], width=rel['width'], req_offset=rel['req_offset'], resp_offset=rel['resp_offset'], **check(rel, pairs))
    return dict(stats=stats, results=res, summary=dict(relations_checked=len(res), holds=sum(1 for v in res.values() if v['holds']), constant=sum(1 for v in res.values() if v['constant_field']), no_data=sum(1 for v in res.values() if v['long_enough'] < MIN_FLOWS)))
def _pcap(pkts):
    b = struct.pack('<IHHiIII', 0xa1b2c3d4, 2, 4, 0, 0, 65535, 101)
    for p in pkts: b += struct.pack('<IIII', 0, 0, len(p), len(p)) + p
    return b
def _udp(sp, dp, pay, src=b'\x0a\x00\x00\x01', dst=b'\x0a\x00\x00\x02'):
    u = struct.pack('>HHHH', sp, dp, 8 + len(pay), 0) + pay
    return b'\x45\x00' + struct.pack('>H', 20 + len(u)) + b'\x00\x00\x00\x00\x40\x11\x00\x00' + src + dst + u
def self_test():
    import tempfile, random
    d = tempfile.mkdtemp(); random.seed(1); pk = []
    for i in range(40):
        x = bytes(random.randrange(256) for _ in range(4)); sp = 20000 + i
        pk.append(_udp(sp, 53, b'\x00\x01' + x + b'abcd')); pk.append(_udp(53, sp, b'\x80\x00' + x + b'zzzz', b'\x0a\x00\x00\x02', b'\x0a\x00\x00\x01'))
    open(os.path.join(d, 'a.pcap'), 'wb').write(_pcap(pk))
    rel = lambda off, w: dict(proto='t', field='f', width=w, req_offset=off, resp_offset=off, ref='x', source='test')
    r = run([rel(2, 4), rel(0, 2), rel(8, 4)], {'a.pcap': ['t']}, d)['results']; v = list(r.values())
    assert v[0]['holds'] and v[0]['equal'] == 40 and v[0]['distinct_req_values'] == 40, v[0]
    assert not v[1]['holds'] and v[1]['equal'] == 0, v[1]          # request 00 01 vs response 80 00: no echo
    assert v[2]['long_enough'] == 0, v[2]                          # offset beyond payload
    open(os.path.join(d, 'junk.pcap'), 'wb').write(b'\xd4\xc3\xb2\xa1' + b'\xff' * 50)
    run([rel(0, 1)], {'junk.pcap': ['t']}, d); print('self-test ok')
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--relations'); ap.add_argument('--map'); ap.add_argument('--pcaps'); ap.add_argument('--out'); ap.add_argument('--self-test', action='store_true')
    a = ap.parse_args()
    if a.self_test: self_test(); sys.exit(0)
    out = run(json.load(open(a.relations))['relations'], json.load(open(a.map)), a.pcaps)
    json.dump(out, open(a.out, 'w'), indent=1); print(json.dumps(out['summary']))
