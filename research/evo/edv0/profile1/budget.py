#!/usr/bin/env python3
"""Worst-case cost check of the profile/1 compiler's Go output (CF condition 3). Dev-only.

  python3 budget.py --tree TREE --work NEW_DIR [--benchtime 20x]

Builds synthetic profiles at the schema's caps into a copy of TREE, adds a Go test file (budget_test.go.tmpl) to the
framed package, and runs it with `go test -run TestP1Budget -bench BenchmarkP1` on the pinned Go, offline:
  p1-worst-a  UDP, 65,536-byte datagram (the engine's default byte budget), 8 clauses x 64 atoms whose atoms all hold
              until the last (a failing text atom), 16 text/json decode atoms, and 3 NEAR lookup entries of
              65,534..65,536 bytes (each 3+ edits away), so every entry runs its whole banded edit-distance DP
  p1-worst-b  UDP, 64-byte datagram, 4,096 NEAR lookup entries of 64 bytes (the lookup byte cap, all within 2 of the
              datagram's length)
  p1-worst-c  TCP, 4,096 NEAR lookup entries (cut to 24 bytes) and 8 lenfield clauses x 64 atoms, fed in 1-byte segments
              up to the 65,536-byte stream budget
  p1-worst-d  (menu rev 3) UDP, 65,536-byte JSON object of ~950 64-byte keys, 16 clauses of one js atom each with every limit
              set (keys_hex 63 keys of 64 bytes); every atom fails only at the last key, so all 16 scan the whole document
  p1-worst-f  (menu rev 4) UDP, 65,536-byte text datagram at bracket depth 60 with quotes and escapes, 16 clauses x 4 ft atoms
              (the ft cap); in each clause three atoms hold on the whole datagram and the fourth fails only at its end
  p1-worst-g  (menu rev 5) UDP, 65,536-byte zero datagram, 16 clauses x 64 kif atoms (all keys match) x 16 consequents (the
              kif caps) of 49..64-byte zero runs; each clause fails only in its last atom
  p1-worst-t  (menu rev 6) UDP, 65,535 zero bytes and 0xff, 16 clauses x 4 tlv atoms (the tlv cap) of 4 grammars x 3 starts (the
              caps): no grammar tiles at any start, and each start reads up to the last byte before it fails
  p1-worst-u  (menu rev 6) UDP, 65,536 zero bytes, 16 clauses x 4 tlv atoms of 4 grammars that all tile with one node a record
              (65,536 nodes under the 1-byte code): each clause builds the 4 trees, three atoms visit every node, the fourth fails
  p1-worst-e  (menu rev 3) UDP, a ~61.5 KiB zlib datagram inflating to depth-63 JSON of 4,096-byte numbers, 16 clauses of one
              js zlib atom each (depth 63/64, num 4096..4089); every atom inflates and scans it all, then fails
  p1-worst-p  (FRAME-1) TCP, a PAYLOAD_MAX-byte (16,384) text turn at bracket depth 60 fed in 1,024-byte segments, 16 payload
              clauses x 4 ft atoms like worst-f, all tested once by EndInput at the end of the direction; one byte more
              and EndInput must refuse (the unit died past PAYLOAD_MAX)
TestP1JSAgreement runs the js atom, strict and lenient, on the CF edge-case corpus (NaN/Infinity, duplicate and escaped keys, depth 0..65, 4,096/4,097-byte
numbers, 64/65 keys of 64 bytes, every transform, broken encodings, a zlib bomb) and requires Go == compile.js_holds.
TestP1TVAgreement runs the tv (transform-validator) atom on generated cases (every menu transform x validator, broken and
truncated encodings, trailing bytes, a 10 MiB decompression bomb, the 64 KiB output cap edge, random bytes) and requires Go to
equal compile.atom_holds on every one.
The worst-case test asserts: no panic; the answers equal compile.matches on the same inputs (passed in as constants); a datagram over
Limits.MaxBytes gets parsing.Budget; a stream past its byte budget gets parsing.Budget. The benchmarks give ns/op, next to
compile.cost_bound's byte-visit bound in WORK/budget.json."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import compile as C  # noqa: E402
from adapter.protocol import build as B  # noqa: E402

MAXB = 65536


def payload_a():
    body = b'{"k":"' + b"v" * (MAXB - 8) + b'"}'
    assert len(body) == MAXB
    return body


def profile_a(d):
    clauses = []
    for c in range(8):
        atoms = [{"a": "bytes", "at": "start", "o": o, "hex": d[o:o + 32].hex()} for o in range(c, c + 20)]
        atoms += [{"a": "bytes", "at": "end", "o": o, "hex": d[len(d) - o - 32:len(d) - o].hex()} for o in range(c, c + 20)]
        atoms += [{"a": "eq", "at": "start", "o": o, "w": 2, "e": "be", "v": int.from_bytes(d[o:o + 2], "big")} for o in range(20)]
        atoms += [{"a": "len_ge", "n": len(d) - c}]
        atoms += [{"a": "json", "t": "id"}, {"a": "text", "t": "xor", "k": 0x80 + c}]  # json holds; the xor text atom fails
        clauses.append({"transport": "udp", "atoms": atoms})
    # 65,536 / 65,535 / 65,534 bytes, the last 3 bytes replaced: never within 2 edits, and the DP has no early exit
    look = [{"transport": "udp", "hex": ((d[:-k] if k else d)[:-3] + b"000").hex(), "near": 2} for k in (0, 1, 2)]
    return {"schema": C.SCHEMA, "label": "p1-worst-a", "clauses": clauses, "lookup": look}


def payload_b():
    return bytes(range(64))


def profile_b():
    look = []
    for i in range(4096):
        e = bytearray(range(64))
        e[10], e[40] = 0x80 | (i >> 7), 0x80 | (i & 0x7F)  # 2 substitutions + 1 more = 3 edits: just outside NEAR
        e[63] = 0xFF
        look.append({"transport": "udp", "hex": bytes(e).hex(), "near": 2})
    return {"schema": C.SCHEMA, "label": "p1-worst-b", "lookup": look}


def payload_c():
    d = bytearray(MAXB)
    d[0:4] = (MAXB + 8).to_bytes(4, "big")  # the frame never arrives within the budget
    d[4:24] = b"\x55" * 20  # 3+ edits from every lookup entry, so the stream stays undecided up to its byte budget
    return bytes(d)


def profile_c():
    look = [{"transport": "tcp", "hex": (bytes([0xEE, i >> 8, i & 0xFF]) + bytes(21)).hex(), "near": 2} for i in range(4096)]
    clauses = []
    for c in range(8):
        atoms = [{"a": "lenfield", "o": 0, "w": 4, "e": "be", "c": 0}, {"a": "len_ge", "n": 64 + c}]
        atoms += [{"a": "eq", "at": "start", "o": o, "w": 1, "v": 0} for o in range(4, 64)]
        clauses.append({"transport": "tcp", "atoms": atoms[:64]})
    return {"schema": C.SCHEMA, "label": "p1-worst-c", "clauses": clauses, "lookup": look}


def payload_d():
    """A 65,536-byte strict JSON object: ~950 top-level keys of 64 bytes (cycling over 63 of 64 key names, each a number), then
    the 64th key with a long string value at the very end. Mirrored by p1PayloadD in budget_test.go.tmpl."""
    keys = [b"K%02d" % i + b"x" * 61 for i in range(64)]
    tail = b'"' + keys[63] + b'":"'
    body, j = b"{", 0
    while True:
        item = b'"' + keys[j % 63] + b'":0,'
        if len(body) + len(item) + len(tail) + 2 > MAXB:
            break
        body += item
        j += 1
    body += tail + b"v" * (MAXB - len(body) - len(tail) - 2) + b'"}'
    assert len(body) == MAXB
    return body, keys


def profile_d(keys):
    """16 clauses (the clause cap), each ONE js atom (16 = the decode-atom cap) with every limit set: depth, num, top and
    keys_hex at 63 keys of 64 bytes (the key that is left out comes last in the payload), so every atom scans, checks and
    binary-searches the whole document before it fails, and the rule evaluates all 16."""
    allowed = sorted(k.hex() for k in keys[:63])
    clauses = [{"transport": "udp", "atoms": [{"a": "js", "t": "id", "s": 0, "depth": 1 + c, "num": 1, "top": ["number", "string"],
                                               "keys_hex": allowed}]} for c in range(16)]
    return {"schema": C.SCHEMA, "label": "p1-worst-d", "clauses": clauses, "lookup": []}


def payload_e():
    """(menu rev 3) A zlib datagram (stored blocks, ~61.5 KiB, under the 65,536-byte budget) whose output is JSON at depth 63
    holding 4,096-byte numbers, the last one 4,097 bytes: every limit is checked only after inflating and scanning it all."""
    import zlib
    doc = b"[" * 63 + b",".join([b"1" * 4096] * 14 + [b"1" * 4097]) + b"]" * 63
    z = zlib.compress(doc, 0)
    assert len(doc) <= C.TV_CAP and len(z) <= MAXB
    return z


def profile_e():
    """16 clauses (the cap) of one js atom each (the decode-atom cap) under zlib, depth 63/64 and num 4096..4089: all 16 inflate,
    validate and scan the whole output, then fail on the 4,097-byte number (half of them in lenient mode)."""
    return {"schema": C.SCHEMA, "label": "p1-worst-e", "lookup": [],
            "clauses": [{"transport": "udp", "atoms": [dict({"a": "js", "t": "zlib", "s": 0, "depth": 63 + c % 2, "num": 4096 - c // 2},
                                                            **({"mode": "lenient"} if c % 4 >= 2 else {}))]}
                        for c in range(16)]}


def js_cases():
    """CF edge-case corpus for the js atom (Go p1JS vs compile.js_holds): NaN, duplicate keys, escaped keys (raw bytes, escapes
    not decoded), depth 0/1/63/64/65, 4,096- and 4,097-byte numbers (sign, fraction and exponent count), 64 keys of 64 bytes and
    65 keys, a 65-byte key, scalars and empty containers, whitespace, every menu transform, broken encodings and a zlib bomb."""
    import base64
    import zlib
    k64 = [b"K%02d" % i + b"y" * 61 for i in range(65)]
    docs = [b'{"x": NaN}', b'{"a": 1, "a": 2}', b'{"\\u0061": 1}', b'{"a": 1}', b'{"a\\"b": 1}', b'{"a\\\\": 1}',
            b"0", b'"s"', b"true", b"null", b"{}", b"[]", b" { } ", b"[" * 63 + b"]" * 63, b"[" * 64 + b"]" * 64,
            b"[" * 65 + b"]" * 65, b'{"n": %s}' % (b"1" * 4096), b'{"n": %s}' % (b"1" * 4097), b'{"n": -%s}' % (b"1" * 4095),
            b'{"n": -1.5e+%s}' % (b"1" * 4089), b'{"n": 1.5e+%s}' % (b"1" * 4091),
            b"{" + b",".join(b'"%s": 0' % k for k in k64[:64]) + b"}", b"{" + b",".join(b'"%s": 0' % k for k in k64) + b"}",
            b'{"%s": 0}' % (b"z" * 65), b'{"a": [1, {"b": "c"}], "d": {"e": null}, "f": true, "g": "h"}',
            b'[{"a": 1}]', b'{"a":1} x', b'{"a":1}\n', b'{"a": 1,}', b"\xff{}", b'{"k": "\xc3\xa9"}',
            b'{"a": Infinity, "b": -Infinity}', b"NaN", b"[NaN, 1]", b'{"a": -NaN}', b'{"a": Infinityx}', b'{"a": nan}',
            b'{"a": %s, "b": NaN}' % (b"1" * 4096)]
    datas = []
    for d in docs:
        datas += [("id", 0, d), ("xor", 0x5A, bytes(b ^ 0x5A for b in d)), ("base64", 0, base64.b64encode(d)),
                  ("zlib", 0, zlib.compress(d)), ("base64", 0, base64.b64encode(d)[1:])]
    datas.append(("zlib", 0, zlib.compress(bytes(10 << 20), 9)))  # bomb: refused at the output cap
    datas.append(("zlib", 0, zlib.compress(b"[" + b"0," * 32767 + b"0]")))  # just over the 64 KiB cap
    allk = sorted(k.hex() for k in k64[:64])
    limits = [{"depth": 0}, {"depth": 1}, {"depth": 63}, {"depth": 64}, {"num": 1}, {"num": 4095}, {"num": 4096},
              {"top": ["number"]}, {"top": ["array", "bool", "null", "number", "object", "string"]}, {"top": ["string"]},
              {"keys_hex": ["61"]}, {"keys_hex": [b"\\u0061".hex()]}, {"keys_hex": [b'a\\"b'.hex(), b"a\\\\".hex()]},
              {"keys_hex": allk}, {"keys_hex": allk[:63]}, {"keys_hex": ["6e"]}, {"keys_hex": ["7a" * 64]},
              {"depth": 2, "num": 1, "top": ["array", "bool", "number", "object", "string"],
               "keys_hex": ["61", "64", "66", "67"]}]
    cases = []
    for t, k, d in datas:
        for lim in limits:
            for mode in ("strict", "lenient"):
                a = C._atom(dict({"a": "js", "t": t, "k": k, "s": 0, "mode": mode}, **lim))
                cases.append((a, d, C.js_holds(a, d)))
    return cases


def go_js_cases(cases):
    def lit(b):
        return '"' + "".join("\\x%02x" % x for x in b) + '"'
    out = []
    for a, d, want in cases:
        top = -1 if "top" not in a else sum(1 << C.JS_TYPES.index(x) for x in a["top"])
        keys = "nil" if "keys_hex" not in a else "[]string{%s}" % ", ".join(lit(bytes.fromhex(h)) for h in a["keys_hex"])
        out.append('\t{%s, "%s", %d, %d, %d, %d, %s, %s, %s},' % (lit(d), a["t"], a["k"], a.get("depth", -1), a.get("num", -1),
                                                                top, keys, "true" if a.get("mode") == "lenient" else "false",
                                                                "true" if want else "false"))
    return "\n".join(out)


def tv_cases():
    """Go-vs-reference agreement cases for the tv atom: every transform x validator, valid and broken encodings, trailing bytes,
    a truncated stream, a decompression bomb (10 MiB of zeros), the output cap edge, offsets and random bytes."""
    import base64
    import random
    import zlib
    rnd = random.Random(20261214)
    docs = [b'{"a":[1,2,{"b":"c"}]}', b"[1, 2.5e3, true, null]", b'{"x": NaN}', b"(a[b]{c})", b"(a[b)]", b'say "hi"',
            b'say "hi', b"\xff\xfe{}", b"", b"\x00" * 20, b'{"k":"\xc3\xa9"}', b'{"k":"\xed\xa0\x80"}', b"MAGIC-1 body"]
    raws = []
    for doc in docs:
        raws += [doc, b"\x01\x02" + doc]  # s = 0 and s = 2
    datas = []
    for r in raws:
        datas += [("id", 0, r), ("xor", 0x5A, bytes(b ^ 0x5A for b in r))]
        key, enc = 0x2B, bytearray()
        for b in r:
            key = b ^ key
            enc.append(key)
        datas.append(("autokey", 0x2B, bytes(enc)))
        b64 = base64.b64encode(r)
        datas += [("base64", 0, b64), ("base64", 0, b64.rstrip(b"=")), ("base64", 0, b64 + b"\n"), ("base64", 0, b"=" + b64)]
        z = zlib.compress(r)
        datas += [("zlib", 0, z), ("zlib", 0, z + b"\x00"), ("zlib", 0, z[:-1]), ("zlib", 0, z[:-4] + b"\x00\x00\x00\x00")]
        co = zlib.compressobj(wbits=-15)
        f = co.compress(r) + co.flush()
        datas += [("deflate", 0, f), ("deflate", 0, f + b"!"), ("deflate", 0, f[:-1])]
    bomb = zlib.compress(bytes(10 << 20), 9)
    edge = zlib.compress(b"(" * 32768 + b")" * 32768)  # exactly the cap, printable_balanced
    over = zlib.compress(b"(" * 32768 + b")" * 32769)
    datas += [("zlib", 0, bomb), ("zlib", 0, edge), ("zlib", 0, over), ("deflate", 0, b""), ("zlib", 0, b"")]
    datas += [(t, rnd.randrange(256), bytes(rnd.randrange(256) for _ in range(rnd.randrange(0, 40))))
              for _ in range(60) for t in ("id", "xor", "autokey", "base64", "zlib", "deflate")]
    cases = []
    for t, k, d in datas:
        for s0 in (0, 2):
            for v in ("json", "printable_balanced", "const_run"):
                a = {"a": "tv", "t": t, "k": k, "s": s0, "v": v}
                if v == "const_run":
                    a.update({"hex": b"MAGIC".hex(), "o": 0})
                a = C._atom(a)
                cases.append((a, d, C.atom_holds(a, d)))
    return cases


def go_cases(cases):
    def lit(b):
        return '"' + "".join("\\x%02x" % x for x in b) + '"'
    out = []
    for a, d, want in cases:
        out.append('\t{%s, %d, "%s", %d, "%s", %d, %s, %s},' % (lit(d), a["s"], a["t"], a["k"], a["v"], a.get("o", 0),
                                                            lit(bytes.fromhex(a.get("hex", ""))), "true" if want else "false"))
    return "\n".join(out)


def payload_f():
    """(menu rev 4) A 65,536-byte text datagram: 30 nested objects and 30 nested arrays (depth 60), then quoted tokens with
    escaped quotes and numbers, and one shape ("0a0a0a") that occurs only just before the closing brackets."""
    head = b'{"k":' * 30 + b"[" * 30
    tail = b'"z",1a1a1a' + b"]" * 30 + b"}" * 30
    unit = b'"a\\"b",12,'
    body = head
    while len(body) + len(unit) + len(tail) <= MAXB:
        body += unit
    body += b" " * (MAXB - len(body) - len(tail)) + tail
    assert len(body) == MAXB
    return body


def profile_f(d):
    """16 clauses x 4 ft atoms (64 = the ft cap): bigram (holds), bal (holds), keys (holds), ushape (fails on the shape at the
    end). Canonical order puts ushape last in each clause, so every clause evaluates all four on the whole datagram."""
    s = C._ft_skel(d, 34, 92)
    t = C._ft_symbols(s)
    grams = sorted({(a, b) for a, b in zip([258] + [ord(c) for c in t], [ord(c) for c in t] + [259])})
    shapes = sorted({x[:C.FT_SHAPE_RUNS] for x in C._FT_TOK_S.findall(t)} - {"0a0a0a"})
    cfg = {"pairs": "7b7d5b5d", "q": 34, "e": 92}
    clauses = [{"transport": "udp", "atoms": [
        dict(cfg, a="ft", k="bigram", grams=[list(g) for g in grams]), dict(cfg, a="ft", k="bal"),
        dict(cfg, a="ft", k="keys", sep=58, lvl=1, toks=sorted({"6b", ("d%d" % c).encode().hex()})),
        dict(cfg, a="ft", k="ushape", toks=[x.encode().hex() for x in shapes])]} for c in range(16)]
    return {"schema": C.SCHEMA, "label": "p1-worst-f", "clauses": clauses, "lookup": []}


def payload_g():
    """(menu rev 5) A 65,536-byte datagram of zero bytes: every kif key (offset o, value 0) matches."""
    return bytes(MAXB)


def profile_g():
    """16 clauses x 64 kif atoms (keys at offsets 0..63, all matching) x 16 consequents (the kif cap), each consequent a zero
    run of 49..64 bytes that holds, the longest consequent kind. The last atom of each clause (in canonical order) also
    requires byte 1 to be the clause number + 1, so every clause runs all 64 x 16 zero runs and then fails."""
    zs = [{"c": "z", "lo": lo, "hi": 64} for lo in range(16)]
    clauses = []
    for c in range(16):
        atoms = [{"a": "kif", "o": o, "v": 0, "then": list(zs)} for o in range(64)]
        atoms = C.canonical({"schema": C.SCHEMA, "label": "x", "clauses": [{"transport": "udp", "atoms": atoms}]})["clauses"][0]["atoms"]
        atoms[-1] = dict(atoms[-1], then=zs[1:] + [{"c": "b", "o": 1, "vs": [c + 1]}])
        clauses.append({"transport": "udp", "atoms": atoms})
    return {"schema": C.SCHEMA, "label": "p1-worst-g", "clauses": clauses, "lookup": []}


def payload_p():
    """(FRAME-1) payload_f's shape at PAYLOAD_MAX bytes: the largest turn a payload clause judges."""
    head = b'{"k":' * 30 + b"[" * 30
    tail = b'"z",1a1a1a' + b"]" * 30 + b"}" * 30
    unit = b'"a\\"b",12,'
    body = head
    while len(body) + len(unit) + len(tail) <= C.PAYLOAD_MAX:
        body += unit
    body += b" " * (C.PAYLOAD_MAX - len(body) - len(tail)) + tail
    assert len(body) == C.PAYLOAD_MAX
    return body


def profile_p(d):
    """profile_f on d, every clause a TCP payload clause with d's first 2 bytes as a start atom (the FRAME_DESIGN rev 1 hold
    rule refuses a payload clause with fewer than 2 fixed bytes)."""
    p = profile_f(d)
    head = {"a": "bytes", "at": "start", "o": 0, "hex": d[:C.HOLD_K].hex()}
    return dict(p, label="p1-worst-p", clauses=[dict(c, transport="tcp", frame="payload", atoms=[head] + c["atoms"])
                                                for c in p["clauses"]])


TLV_GS = [{"s": [0, 1, 2], "tw": 0, "le": le, "incl": 0, "pad": 1} for le in ("1", "2b", "2l", "4b")]  # 4 grammars x 3 starts: the caps


def payload_t():
    """(menu rev 6) 65,535 zero bytes and one 0xff: under 1-, 2- and 4-byte length codes every start reads zero-length records
    up to the last byte, whose record then overruns the datagram (or lacks its length field), so no grammar tiles at any start."""
    return bytes(MAXB - 1) + b"\xff"


def profile_t():
    """16 clauses x 4 tlv atoms (64 = the tlv cap) of the same 4 grammars (the profile and atom caps) of 3 starts: L, M and N
    hold vacuously because nothing tiles and the tlv atom fails, after each grammar read all its starts to the last byte."""
    clauses = [{"transport": "udp", "atoms": [
        {"a": "tlv", "k": "L", "gs": TLV_GS, "path": [-1], "ns": [c]}, {"a": "tlv", "k": "M", "gs": TLV_GS, "path": [], "n": c},
        {"a": "tlv", "k": "N", "gs": TLV_GS, "path": [], "ns": [c]}, {"a": "tlv", "k": "tlv", "gs": TLV_GS}]} for c in range(16)]
    return {"schema": C.SCHEMA, "label": "p1-worst-t", "clauses": clauses, "lookup": []}


def payload_u():
    """(menu rev 6) 65,536 zero bytes: every grammar of profile_u tiles at its first start, one node per record (65,536
    zero-length records under the 1-byte code, 32,768 and 16,384 under the 2- and 4-byte codes)."""
    return bytes(MAXB)


def profile_u():
    """16 clauses x 4 tlv atoms of the same 4 grammars: B, K and L hold after the clause built the 4 trees and each atom visited
    every node of all 4; N fails on the record count, so every clause is evaluated."""
    clauses = [{"transport": "udp", "atoms": [
        {"a": "tlv", "k": "B", "gs": TLV_GS, "path": [""], "j": 0, "vs": [c]},
        {"a": "tlv", "k": "K", "gs": TLV_GS, "path": [], "tags": ["", "%02x" % c]},
        {"a": "tlv", "k": "L", "gs": TLV_GS, "path": [""], "ns": [0, c + 1]},
        {"a": "tlv", "k": "N", "gs": TLV_GS, "path": [], "ns": [c + 1]}]} for c in range(16)]
    return {"schema": C.SCHEMA, "label": "p1-worst-u", "clauses": clauses, "lookup": []}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--benchtime", default="20x")
    a = ap.parse_args(argv)
    if os.path.exists(a.work):
        raise SystemExit("--work exists; use a fresh directory")
    os.makedirs(a.work)
    da, db, dc = payload_a(), payload_b(), payload_c()
    dd, keys = payload_d()
    de = payload_e()
    df = payload_f()
    dg = payload_g()
    dp = payload_p()
    profs = [C.canonical(profile_a(da)), C.canonical(profile_b()), C.canonical(profile_c()), C.canonical(profile_d(keys)),
             C.canonical(profile_e()), C.canonical(profile_f(df)), C.canonical(profile_g()), C.canonical(profile_p(dp)),
             C.canonical(profile_t()), C.canonical(profile_u())]
    dt, du = payload_t(), payload_u()
    want = {"a": C.matches(profs[0], "udp", da), "b": C.matches(profs[1], "udp", db),
            "c": C.matches(profs[2], "tcp", dc), "cprefix": C.matches(profs[2], "tcp", dc[:24]),
            "d": C.matches(profs[3], "udp", dd),
            "dfull": C.matches(dict(profs[3], clauses=[{"transport": "udp", "atoms": [dict(profs[3]["clauses"][0]["atoms"][0],
                                                                                         keys_hex=sorted(k.hex() for k in keys))]}]),
                               "udp", dd)}
    want["e"] = C.matches(profs[4], "udp", de)
    want["f"] = C.matches(profs[5], "udp", df)
    want["g"] = C.matches(profs[6], "udp", dg)
    assert not want["g"] and all(C.kif_holds(x, dg) for c in profs[6]["clauses"] for x in c["atoms"][:-1])
    assert all(len(c["atoms"]) == 64 and not C.kif_holds(c["atoms"][-1], dg) for c in profs[6]["clauses"])
    want["p"] = C.matches(profs[7], "tcp", dp)
    pft = [x for x in profs[7]["clauses"][0]["atoms"] if x["a"] == "ft"]
    assert [x["k"] for x in pft] == ["bigram", "bal", "keys", "ushape"] and profs[7]["clauses"][0]["atoms"][-1] == pft[-1]
    assert not want["p"] and all(C.ft_holds(x, dp) for x in pft[:3])
    want["t"], want["u"] = C.matches(profs[8], "udp", dt), C.matches(profs[9], "udp", du)
    for i, d, last in ((8, dt, "tlv"), (9, du, "N")):  # the failing atom is evaluated last; the others hold on the whole datagram
        ac = profs[i]["clauses"][0]["atoms"]
        assert ac[-1]["k"] == last and all(C.tlv_holds(x, d) for x in ac[:-1]) and not C.tlv_holds(ac[-1], d)
    assert not want["t"] and not want["u"]
    fc = profs[5]["clauses"][0]["atoms"]
    assert [x["k"] for x in fc] == ["bigram", "bal", "keys", "ushape"]  # the failing atom is evaluated last
    assert not want["f"] and all(C.ft_holds(x, df) for x in fc[:3])
    assert not want["d"] and want["dfull"]  # the worst case must fail only on the left-out key
    assert not want["e"] and C.js_holds(dict(profs[4]["clauses"][0]["atoms"][0], num=4097), de)  # fails only on the last number
    jcases = js_cases()
    cases = tv_cases()
    tree = os.path.join(a.work, "tree")
    shutil.copytree(a.tree, tree, symlinks=True)
    report = C.apply(tree, profs)
    with open(os.path.join(HERE, "budget_test.go.tmpl")) as f:
        t = f.read()
    for k, v in {"GA": C.gid("p1-worst-a"), "GB": C.gid("p1-worst-b"), "GC": C.gid("p1-worst-c"), "GD": C.gid("p1-worst-d"), "GE": C.gid("p1-worst-e"), "GF": C.gid("p1-worst-f"), "GG": C.gid("p1-worst-g"), "WANTG": str(want["g"]).lower(),
                 "GP": C.gid("p1-worst-p"), "PHEX": "".join("\\x%02x" % b for b in dp), "WANTP": str(want["p"]).lower(),
                 "GT": C.gid("p1-worst-t"), "GU": C.gid("p1-worst-u"), "WANTT": str(want["t"]).lower(), "WANTU": str(want["u"]).lower(),
                 "FHEX": "".join("\\x%02x" % b for b in df), "WANTF": str(want["f"]).lower(),
                 "EHEX": "".join("\\x%02x" % b for b in de), "WANTE": str(want["e"]).lower(), "JSCASES": go_js_cases(jcases),
                 "MAXB": str(MAXB), "WANTD": str(want["d"]).lower(),
                 "WANTA": str(want["a"]).lower(), "WANTB": str(want["b"]).lower(), "WANTC": str(want["c"]).lower(),
                 "WANTCP": str(want["cprefix"]).lower(), "TVCASES": go_cases(cases)}.items():
        t = t.replace("@" + k + "@", v)
    if re.search(r"@[A-Z]+@", t):
        raise SystemExit("unfilled template placeholder")
    with open(os.path.join(tree, "go/internal/protocols/framed/profile1_budget_test.go"), "w") as f:
        f.write(t)
    gr, cache = B.goroot(), os.path.join(a.work, "cache")
    cmd = ["go", "test", "-count=1", "-run", "TestP1", "-bench", "BenchmarkP1", "-benchtime", a.benchtime, "-benchmem",
           "./internal/protocols/framed"]
    r = subprocess.run(B._jail(cmd), cwd=os.path.join(tree, "go"), env=B._env(gr, cache), capture_output=True, text=True)
    bench = {m.group(1): {"ns_per_op": float(m.group(2)), "bytes_per_op": int(m.group(3)), "allocs_per_op": int(m.group(4))}
             for m in re.finditer(r"^(BenchmarkP1\w+)-?\d*\s+\d+\s+([\d.]+) ns/op\s+(\d+) B/op\s+(\d+) allocs/op", r.stdout, re.M)}
    res = {"ok": r.returncode == 0, "tv_cases": len(cases), "tv_cases_true": sum(w for _, _, w in cases),
           "js_cases": len(jcases), "js_cases_true": sum(w for _, _, w in jcases), "go_test_tail": (r.stdout + r.stderr)[-3000:], "reference": want, "bench": bench,
           "cost_bound": {e["label"]: e["cost"] for e in report["labels"]}, "compiler_sha256": report["compiler_sha256"]}
    with open(os.path.join(a.work, "budget.json"), "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    print(json.dumps({k: res[k] for k in ("ok", "bench", "cost_bound", "reference", "tv_cases", "tv_cases_true", "js_cases",
                                          "js_cases_true")},
                     indent=1, sort_keys=True))
    return 0 if res["ok"] and len(bench) == 12 else 1


if __name__ == "__main__":
    sys.exit(main())
