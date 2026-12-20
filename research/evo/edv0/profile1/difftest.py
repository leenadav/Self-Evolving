#!/usr/bin/env python3
"""Seeded Go-vs-reference differential for the profile/1 compiler (KH recommendation before the freeze). Dev-only.

  python3 difftest.py --tree TREE --work NEW_DIR [--seed 20261214] [--profiles 120] [--inputs 40]
                     [--ft N] [--kif N] [--payload N] [--tlv N] [--js]

Generates random profiles over EVERY atom kind (len_ge/len_le/eq/in/mask/range/bytes/lenfield incl. negative c/text/json/tv,
start and end anchored, UDP clauses, TCP lenfield-framed and fixed-frame clauses, UDP and TCP lookup entries, exact and NEAR),
each derived from a random template message so atoms often hold, and inputs that are the template, single-byte mutations,
truncations, extensions and random bytes. --js (menu rev 3) adds js atoms (strict or lenient; fit_js on the template, then
loosened or tightened) and JSON-heavy templates; without it a seed gives the same profiles and cases as before js existed. All profiles are compiled into one copy of TREE; a generated Go test evaluates each
input against its own label's compiled rules (UDP: the rule functions; TCP: the label's stream parser fed the whole payload)
and requires the answer to equal compile.matches on every case. Writes WORK/difftest.json."""
import argparse
import base64
import json
import os
import random
import shutil
import subprocess
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import compile as C  # noqa: E402
from adapter.protocol import build as B  # noqa: E402


def js_doc(rnd, depth=0):
    """A random strict JSON value (menu rev 3 --js mode): objects, arrays, escaped keys, long numbers, bools, null."""
    r = rnd.randrange(8 if depth < 3 else 4)
    if r == 0:
        return rnd.choice(["true", "false", "null"])
    if r == 1:
        return rnd.choice(["0", "-1", "3.5e2", "1" * rnd.randrange(1, 12), "12345678901234567890", "NaN", "-Infinity"])
    if r in (2, 3):
        return json.dumps(rnd.choice(["", "a", "x\\y", "q\"z", "\u00e9t\u00e9", "kk"]))
    if r in (4, 5):
        keys = [rnd.choice(["id", "op", "a\\b", "\u00e9", "k%d" % rnd.randrange(4), "x" * 70]) for _ in range(rnd.randrange(0, 5))]
        sep = rnd.choice([",", ", ", " ,\n"])
        return "{" + sep.join('%s:%s' % (json.dumps(k), js_doc(rnd, depth + 1)) for k in keys) + "}"
    return "[" + ",".join(js_doc(rnd, depth + 1) for _ in range(rnd.randrange(0, 4))) + "]"


def js_encode(doc, t):
    if t == "xor":
        return bytes(b ^ 0x5A for b in doc)
    if t == "base64":
        return base64.b64encode(doc)
    if t == "zlib":
        return zlib.compress(doc)
    return doc


def js_template(rnd):
    t = rnd.choice(["id", "id", "xor", "base64", "zlib"])
    return js_encode(js_doc(rnd).encode(), t), t


def js_sibling(rnd, d, t):
    """A structural variant of a --js template: decode, change one thing (add/drop a key, nest, long number, retype), re-encode
    with the same transform, so js limits are tested on valid documents near the fitted one, not only on broken bytes."""
    x = C.tv_decode(t, 0x5A, d)
    try:
        v = json.loads(x)
    except (TypeError, ValueError):
        return d
    r = rnd.randrange(6)
    if isinstance(v, dict) and v and r < 3:
        k = rnd.choice(sorted(v))
        if r == 0:
            del v[k]
        elif r == 1:
            v[k] = [v[k]]
        else:
            v[k] = rnd.choice([None, True, "s", 1234567, {"z": 1}])
    elif isinstance(v, dict) and r < 5:
        v[rnd.choice(["id", "op", "new", "k1", "", "i", "idx", "zz", "a", "\u00e9t"])] = rnd.choice([0, "v", [1], 12345678901])
    elif isinstance(v, dict) and r == 5:
        v = rnd.choice([list(v.values()), 0, "s"])  # not an object, no deeper: only top / keys_hex can refuse it
    else:
        v = rnd.choice([[v], {"id": v}, v])
    return js_encode(json.dumps(v, separators=rnd.choice([(",", ":"), (", ", ": ")])).encode(), t)


def js_atom(rnd, d):
    """A js atom fitted (compile.fit_js) on the template's decoded document, then randomly loosened or tightened."""
    order = list(C.TV_TRANSFORMS)
    rnd.shuffle(order)
    fit = None
    for t in order if rnd.random() < .8 else order[:1]:  # usually the transform that decodes the template
        k = 0x5A if t in ("xor", "autokey") else 0
        x = C.tv_decode(t, k, bytes(d))
        try:
            if x is not None and x.decode("utf-8") is not None and C.is_json(x):
                fit = C.fit_js([x])
                break
        except UnicodeDecodeError:
            pass
    a = {"a": "js", "t": t, "k": k, "s": 0}
    if rnd.random() < .4:
        a["mode"] = "lenient"
    if fit is None:
        a.update(depth=rnd.randrange(0, 4), num=rnd.randrange(1, 9))
        return a
    a.update(fit)
    if rnd.random() < .4 and a["depth"]:
        a["depth"] -= 1
    if "num" in a and rnd.random() < .3:
        a["num"] = max(1, a["num"] - rnd.randrange(1, 3))
    if "top" in a and len(a["top"]) > 1 and rnd.random() < .3:
        a["top"] = a["top"][1:]
    if "keys_hex" in a and len(a["keys_hex"]) > 1 and rnd.random() < .3:
        a["keys_hex"] = a["keys_hex"][1:]
    if rnd.random() < .3:
        a.pop(rnd.choice([f for f in ("depth", "num", "top", "keys_hex") if f in a]))
    if not any(f in a for f in ("depth", "num", "top", "keys_hex")):
        a["depth"] = 64
    return a


def template(rnd, js=False):
    """A random message; with js, also its --js transform (None for non-JSON templates)."""
    if js and rnd.random() < .6:
        return js_template(rnd)
    return template0(rnd), None


def template0(rnd):
    kind = rnd.randrange(5)
    if kind == 0:  # binary with a length field
        body = bytes(rnd.randrange(256) for _ in range(rnd.randrange(4, 40)))
        return (len(body) + 4).to_bytes(2, "big") + bytes([rnd.randrange(256), rnd.randrange(256)]) + body
    if kind == 1:  # JSON text, maybe obfuscated
        doc = json.dumps({"k%d" % rnd.randrange(9): [rnd.randrange(99), "v" * rnd.randrange(5)]}).encode()
        t = rnd.choice(["id", "xor", "autokey", "base64", "zlib"])
        if t == "xor":
            k = rnd.randrange(256)
            return bytes(b ^ k for b in doc)
        if t == "autokey":
            key, out = rnd.randrange(256), bytearray()
            for b in doc:
                key ^= b
                out.append(key)
            return bytes(out)
        if t == "base64":
            return base64.b64encode(doc)
        if t == "zlib":
            return zlib.compress(doc)
        return doc
    if kind == 2:
        return b"(%d [x] {y})" % rnd.randrange(999)
    return bytes(rnd.randrange(256) for _ in range(rnd.randrange(1, 48)))


def field(d, at, o, w, e):
    v = C._field(d, at, o, w, e)
    return 0 if v is None else v


def rand_atom(rnd, d, tcp, js=False):
    n = len(d)
    kinds = ["len_ge", "eq", "in", "mask", "range", "bytes", "lenfield"] + ([] if tcp else ["len_le", "text", "json", "tv"])
    if js and not tcp:
        kinds += ["js"] * 4
    k = rnd.choice(kinds)
    if k == "js":
        return js_atom(rnd, d)
    at = "start" if tcp else rnd.choice(["start", "end"])
    o, w, e = rnd.randrange(0, min(8, max(1, n))), rnd.choice([1, 2, 4]), rnd.choice(["be", "le"])
    v = field(d, at, o, w, e)
    top = (1 << (8 * w)) - 1
    if k == "len_ge":
        return {"a": k, "n": max(0, n - rnd.randrange(3))}
    if k == "len_le":
        return {"a": k, "n": n + rnd.randrange(3)}
    if k == "eq":
        return {"a": k, "at": at, "o": o, "w": w, "e": e, "v": v if rnd.random() < .8 else rnd.randrange(top + 1)}
    if k == "in":
        return {"a": k, "at": at, "o": o, "w": w, "e": e, "vs": [v] + [rnd.randrange(top + 1) for _ in range(rnd.randrange(3))]}
    if k == "mask":
        m = rnd.randrange(1, top + 1)
        return {"a": k, "at": at, "o": o, "w": w, "e": e, "m": m, "v": v & m}
    if k == "range":
        return {"a": k, "at": at, "o": o, "w": w, "e": e, "lo": max(0, v - rnd.randrange(3)), "hi": min(top, v + rnd.randrange(3))}
    if k == "bytes":
        ln = rnd.randrange(1, 5)
        if at == "start":
            h = d[o:o + ln]
        else:
            h = d[max(0, n - o - ln):n - o] if n - o > 0 else b""
        return {"a": k, "at": at, "o": o, "hex": (h or b"\x00").hex()}
    if k == "lenfield":
        o2, w2 = rnd.randrange(0, 3), rnd.choice([1, 2])
        c = n - field(d, "start", o2, w2, "be")
        if not C.LENFIELD_C_MIN <= c <= 65535:
            c = rnd.randrange(C.LENFIELD_C_MIN, 8)
        return {"a": k, "o": o2, "w": w2, "e": "be", "c": c}
    if k in ("text", "json"):
        return {"a": k, "t": rnd.choice(["id", "xor", "autokey"]), "k": rnd.randrange(256)}
    t = rnd.choice(C.TV_TRANSFORMS)
    vv = rnd.choice(C.TV_VALIDATORS)
    a = {"a": "tv", "t": t, "k": rnd.randrange(256), "s": rnd.choice([0, 0, 2]), "v": vv}
    if vv == "const_run":
        a.update(hex=(d[:rnd.randrange(1, 4)] or b"\x00").hex(), o=0)
    return a


def rand_profile(rnd, i, js=False):
    d, enc = template(rnd, js)
    clauses, lookup = [], []
    for _ in range(rnd.randrange(1, 4)):
        tcp = rnd.random() < .35
        if js and not tcp and rnd.random() < .5:  # a clause of js atoms only, so each js limit decides the answer
            clauses.append({"transport": "udp", "atoms": [js_atom(rnd, d) for _ in range(rnd.randrange(1, 3))]})
            continue
        atoms = [rand_atom(rnd, d, tcp, js) for _ in range(rnd.randrange(1, 6))]
        if tcp and rnd.random() < .5:  # a lenfield frame, so text/json/tv/end atoms become legal
            c = len(d) - field(d, "start", 0, 2, "be")
            atoms.append({"a": "lenfield", "o": 0, "w": 2, "e": "be", "c": c if C.LENFIELD_C_MIN <= c <= 65535 else 0})
            atoms.append({"a": rnd.choice(["text", "json"]), "t": "id", "k": 0})
        clauses.append({"transport": "tcp" if tcp else "udp", "atoms": atoms})
    for _ in range(rnd.randrange(0, 3)):
        e = bytearray(d)
        if e and rnd.random() < .5:
            e[rnd.randrange(len(e))] ^= 1
        lookup.append({"transport": rnd.choice(["udp", "tcp"]), "hex": (bytes(e) or b"\x00").hex(), "near": rnd.choice([0, 2])})
    prof = {"schema": C.SCHEMA, "label": "dt-%03d" % i, "clauses": clauses, "lookup": lookup}
    try:
        return C.canonical(prof), d, enc
    except C.ProfileError:
        return None, d, enc


def inputs(rnd, d, n, enc=None):
    out = [d]
    while len(out) < n:
        x = bytearray(d)
        if enc is not None and rnd.random() < .5:
            out.append(js_sibling(rnd, d, enc))
            continue
        r = rnd.randrange(5)
        if r == 0 and x:
            x[rnd.randrange(len(x))] = rnd.randrange(256)
        elif r == 1 and x:
            del x[rnd.randrange(len(x)):]
        elif r == 2:
            x += bytes(rnd.randrange(256) for _ in range(rnd.randrange(1, 5)))
        elif r == 3 and len(x) > 1:
            del x[rnd.randrange(len(x))]
        else:
            x = bytearray(rnd.randrange(256) for _ in range(rnd.randrange(0, 50)))
        out.append(bytes(x))
    return out


GO = r'''// Seeded Go-vs-reference differential (research/evo/edv0/profile1/difftest.py). Dev-only scratch test.

package framed

import "testing"

var p1DiffStreams = map[string]func(int) *P1Stream{
@STREAMS@
}

var p1DiffCases = []struct {
	label, transport, data string
	want                   bool
}{
@CASES@
}

func p1DiffEval(label, transport string, d []byte) bool {
	if transport == "udp" {
		for _, r := range p1Rules {
			if r.Label == label && r.Transport == "udp" && r.Match(d) {
				return true
			}
		}
		return false
	}
	mk, ok := p1DiffStreams[label]
	if !ok {
		return false
	}
	p := mk(1 << 20)
	_, _ = p.Feed(d)
	if !p.Done() { // FRAME-1: a payload clause is decided at the end of the direction (the whole of d arrived, nothing cut)
		if e, ok := interface{}(p).(interface{ EndInput() bool }); ok {
			return e.EndInput()
		}
	}
	return p.Done()
}

func TestP1Differential(t *testing.T) {
	bad := 0
	for i, c := range p1DiffCases {
		if got := p1DiffEval(c.label, c.transport, []byte(c.data)); got != c.want {
			bad++
			if bad <= 10 {
				t.Errorf("case %d %s/%s (%d bytes): engine %v, reference %v", i, c.label, c.transport, len(c.data), got, c.want)
			}
		}
	}
	if bad > 0 {
		t.Fatalf("%d of %d cases disagree", bad, len(p1DiffCases))
	}
}
'''


def ft_profiles(seed, n, n_inputs):
    """menu rev 4: n profiles of 1..4 ft atoms (fable_dev text atoms fitted on a text-like template, converted with
    ft_convert.to_ft), UDP, or TCP behind a 1-byte lenfield frame; inputs near the template and fresh text."""
    sys.path.insert(0, os.path.join(HERE, "tests"))
    import test_ft as T
    from ft_convert import to_ft
    rnd = random.Random(seed * 7 + 4)
    profs, cases = [], []
    while len(profs) < n:
        d = T.nested(rnd, deep=rnd.random() < .4) if rnd.random() < .8 else T.texty(rnd, rnd.randrange(0, 20))
        atoms = [to_ft(T.rand_atom(rnd, d)) for _ in range(rnd.randrange(1, 5))]
        tcp = rnd.random() < .3
        msg = d
        if tcp:
            d = d[:200]
            msg = bytes([len(d) + 1]) + d
            atoms.append({"a": "lenfield", "o": 0, "w": 1, "c": 0})
        p = {"schema": "profile/1", "label": "ft-%d" % len(profs), "clauses": [{"transport": "tcp" if tcp else "udp", "atoms": atoms}]}
        try:
            p = C.canonical(p)
        except C.ProfileError:
            continue
        profs.append(p)
        xs = [msg, msg[:-1], msg + b"}", msg[:len(msg) // 2]]
        for _ in range(n_inputs):
            x = bytearray(msg)
            if x and rnd.random() < .5:
                x[rnd.randrange(len(x))] = rnd.choice(T.PUNCT + b"aZ9\x00")
            else:
                x = bytearray(T.nested(rnd, deep=rnd.random() < .5))
            xs.append(bytes(x))
        for x in xs:
            for tr in ("udp", "tcp"):
                cases.append((p["label"], tr, x, C.matches(p, tr, x)))
    return profs, cases


def tlv_profiles(seed, n, n_inputs):
    """menu rev 6: n profiles of 1..4 tlv atoms (fable_dev tlv atoms drawn on records built under a random grammar, converted with
    tlv_convert.to_tlv), UDP, or TCP behind a 1-byte lenfield frame at offset 0 (the grammar then starts at 1..5); inputs are the
    templates, mutations of them and random bytes."""
    sys.path.insert(0, os.path.join(HERE, "tests"))
    import test_tlv as T
    from tlv_convert import to_tlv
    rnd = random.Random(seed * 7 + 5)
    profs, cases = [], []
    while len(profs) < n:
        tcp = rnd.random() < .3
        codec = T.rand_codec(rnd)
        starts = tuple(sorted(rnd.sample(range(1 if tcp else 0, 6), rnd.randrange(1, 4))))
        tags = [bytes(rnd.randrange(3) for _ in range(codec[0])) for _ in range(3)]
        maxd = 10 if rnd.random() < .3 else 4
        msgs = [T.rand_message(rnd, codec, rnd.choice(starts), tags, maxd) for _ in range(3)]
        if tcp:
            msgs = [bytes([len(m)]) + m[1:] for m in msgs if len(m) <= 255]
            if not msgs:
                continue
        gs = ((starts,) + codec,)
        if rnd.random() < .3:
            gs += ((starts, codec[0], rnd.choice(C.TLV_LES), rnd.choice((0, 1)), rnd.choice((1, 2, 4))),)
        atoms = [to_tlv(T.rand_atom(rnd, gs, msgs)) for _ in range(rnd.randrange(1, 5))]
        if tcp:
            atoms.append({"a": "lenfield", "o": 0, "w": 1, "c": 0})
        p = {"schema": "profile/1", "label": "tlv-%d" % len(profs), "clauses": [{"transport": "tcp" if tcp else "udp", "atoms": atoms}]}
        try:
            p = C.canonical(p)
        except C.ProfileError:
            continue
        profs.append(p)
        xs = msgs + [m[:-1] for m in msgs]
        for _ in range(n_inputs):
            x = T.mutate(rnd, rnd.choice(msgs)) if rnd.random() < .8 else bytes(rnd.randrange(256) for _ in range(rnd.randrange(0, 24)))
            if tcp and x and rnd.random() < .5:
                x = bytes([len(x)]) + x[1:] if len(x) <= 255 else x
            xs.append(x)
        for x in xs:
            for tr in ("udp", "tcp"):
                cases.append((p["label"], tr, x, C.matches(p, tr, x)))
    return profs, cases


def kif_profiles(seed, n, n_inputs):
    """menu rev 5: n profiles of 1..3 kif atoms (key offset and value read off a random template, so the key often matches;
    1..3 consequents of every kind fitted on the template, sometimes perturbed), UDP, or TCP behind a 2-byte lenfield frame;
    inputs: the template, truncations, extensions, key-byte flips, single-byte mutations and fresh templates."""
    rnd = random.Random(seed * 7 + 5)
    profs, cases = [], []

    def tmpl():
        k = rnd.random()
        size = rnd.choice([0, 1, 2, 4, 8, 16, 24, 40, 64, 90])
        return bytes((0 if k < .5 and rnd.random() < .6 else rnd.randrange(256)) for _ in range(size))

    def cons(d):
        c = rnd.choice(C.KIF_THEN)
        jitter = rnd.choice([0, 0, 0, 1, -1])
        if c == "len":
            return {"c": c, "ns": sorted({max(0, len(d) + jitter), rnd.randrange(0, 100)} if rnd.random() < .3 else {max(0, len(d) + jitter)})}
        if c == "b":
            j = rnd.randrange(0, 48)
            v = d[j] if j < len(d) else rnd.randrange(256)
            return {"c": c, "o": j, "vs": sorted({v, rnd.randrange(256)} if rnd.random() < .3 else {(v + jitter) % 256})}
        if c == "lf":
            w, e = rnd.choice([(1, "be"), (2, "be"), (2, "le"), (4, "be"), (4, "le")])
            o = rnd.randrange(0, 24)
            if o + w <= len(d) and rnd.random() < .6:  # write a holding field into the template (else it rarely holds)
                d[o:o + w] = max(0, len(d) - rnd.randrange(-8, 65)).to_bytes(w, "big" if e == "be" else "little")
            f = C._field(bytes(d), "start", o, w, e)
            adj = len(d) - f + jitter if f is not None else rnd.randrange(-8, 65)
            return {"c": c, "o": o, "w": w, "e": e, "adj": adj if -8 <= adj <= 64 else rnd.randrange(-8, 65)}
        if c == "z":
            lo = rnd.randrange(0, 48)
            return {"c": c, "lo": lo, "hi": rnd.randrange(lo + 1, min(lo + 24, 64) + 1)}
        o, r = rnd.randrange(0, 32), rnd.choice([2, 3, 4])
        if o + r <= len(d) and rnd.random() < .6:  # write bytes whose sum holds (random bytes rarely do)
            t = max(0, len(d) - rnd.randrange(-8, 65))
            for i in range(o, o + r):
                d[i] = rnd.randrange(min(t, 255) + 1) if i < o + r - 1 else min(t, 255)
                t -= d[i]
        adj = len(d) - sum(d[o:o + r]) + jitter if len(d) >= o + r else rnd.randrange(-8, 65)
        return {"c": c, "o": o, "r": r, "adj": adj if -8 <= adj <= 64 else rnd.randrange(-8, 65)}

    while len(profs) < n:
        d = bytearray(tmpl())
        atoms = []
        for _ in range(rnd.randrange(1, 4)):
            o = rnd.randrange(0, min(len(d) + 2, 48))
            then = [cons(d) for _ in range(rnd.choice([1, 1, 2, 3]))]
            v = d[o] if o < len(d) and rnd.random() < .85 else rnd.randrange(256)
            atoms.append({"a": "kif", "o": o, "v": v, "then": then})
        d = bytes(d)
        tcp = rnd.random() < .3
        msg = d
        if tcp:
            msg = (len(d) + 2).to_bytes(2, "big") + d
            atoms.append({"a": "lenfield", "o": 0, "w": 2, "e": "be", "c": 0})
        p = {"schema": "profile/1", "label": "kif-%d" % len(profs), "clauses": [{"transport": "tcp" if tcp else "udp", "atoms": atoms}]}
        try:
            p = C.canonical(p)
        except C.ProfileError:
            continue
        profs.append(p)
        xs = [msg, msg[:-1], msg + b"\x00", msg[:len(msg) // 2], b""]
        for _ in range(n_inputs):
            x = bytearray(msg)
            r = rnd.random()
            if x and r < .5:
                x[rnd.randrange(len(x))] = rnd.choice([0, 1, 255, rnd.randrange(256)])
            elif x and r < .65:
                a0 = rnd.choice(atoms)
                if a0["a"] == "kif" and a0["o"] < len(x):
                    x[a0["o"]] = a0["v"]  # force the key on a mutated message
                    if len(x) > 2:
                        x[rnd.randrange(len(x))] ^= 1
            elif r < .8:
                x = x + bytes(rnd.randrange(3) for _ in range(rnd.randrange(1, 6)))
            else:
                x = bytearray(tmpl())
            xs.append(bytes(x))
        for x in xs:
            for tr in ("udp", "tcp"):
                cases.append((p["label"], tr, x, C.matches(p, tr, x)))
    return profs, cases


def payload_profiles(seed, n, n_inputs, js=False):
    """FRAME-1: n profiles drawn like the others from their own random stream (seed*7+5), with every UDP clause turned into
    a TCP "payload" clause (so len_le, end atoms, decode atoms and the rest are judged on the whole turn) and the TCP clauses
    kept; inputs near the template, plus turns of exactly PAYLOAD_MAX and PAYLOAD_MAX + 1 bytes that keep the template's head
    and tail. Only the TCP answer is compared (no UDP clause is left)."""
    rnd = random.Random(seed * 7 + 5)
    profs, cases, i = [], [], 0
    while len(profs) < n:
        p, d, enc = rand_profile(rnd, 9000 + i, js)
        i += 1
        if p is None:
            continue
        # FRAME_DESIGN rev 1: a payload clause needs 2 fixed start bytes; the converted clauses take the template's first two
        head = [{"a": "bytes", "at": "start", "o": 0, "hex": d[:2].hex()}] if len(d) >= 2 else []
        raw = {"schema": C.SCHEMA, "label": "pf-%03d" % len(profs), "lookup": [e for e in p["lookup"] if e["transport"] == "tcp"],
               "clauses": [dict(c, transport="tcp", frame="payload", atoms=head + c["atoms"]) if c["transport"] == "udp" else c
                           for c in p["clauses"]]}
        try:
            q = C.canonical(raw)
        except C.ProfileError:
            continue
        if not any(c.get("frame") == "payload" for c in q["clauses"]):
            continue
        profs.append(q)
        xs = inputs(rnd, d, n_inputs, enc)
        if d:
            h, t = d[:len(d) // 2], d[len(d) // 2:]
            for size in (C.PAYLOAD_MAX, C.PAYLOAD_MAX + 1):
                xs.append(h + b"\x00" * max(0, size - len(d)) + t)
        for x in xs:
            cases.append((q["label"], "tcp", x, C.matches(q, "tcp", x)))
    return profs, cases


def lit(b):
    return '"' + "".join("\\x%02x" % x for x in b) + '"'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--seed", type=int, default=20261214)
    ap.add_argument("--profiles", type=int, default=120)
    ap.add_argument("--inputs", type=int, default=40)
    ap.add_argument("--ft", type=int, default=0, help="menu rev 4: also N profiles of ft atoms on text-like templates, drawn from "
                    "their own random stream after the others (0: the profiles and cases of the pre-ft difftest)")
    ap.add_argument("--tlv", type=int, default=0, help="menu rev 6: also N profiles of tlv atoms on records built under random "
                    "grammars, drawn from their own random stream after the others (0: the profiles and cases of the pre-tlv difftest)")
    ap.add_argument("--kif", type=int, default=0, help="menu rev 5: also N profiles of kif atoms, drawn from their own random "
                    "stream after the others (0: the profiles and cases of the pre-kif difftest)")
    ap.add_argument("--js", action="store_true", help="menu rev 3: also draw js atoms and JSON-heavy templates (off: the "
                    "random stream, profiles and cases are those of the pre-js difftest for the same seed)")
    ap.add_argument("--payload", type=int, default=0, help="FRAME-1: also N profiles whose UDP clauses become TCP payload clauses, "
                    "drawn from their own random stream after the others (0: the profiles and cases of the pre-FRAME-1 difftest)")
    a = ap.parse_args(argv)
    if os.path.exists(a.work):
        raise SystemExit("--work exists; use a fresh directory")
    os.makedirs(a.work)
    rnd = random.Random(a.seed)
    profs, cases, refused = [], [], 0
    i = 0
    while len(profs) < a.profiles:
        p, d, enc = rand_profile(rnd, i, a.js)
        i += 1
        if p is None or C.is_empty(p):
            refused += 1
            continue
        profs.append(p)
        for x in inputs(rnd, d, a.inputs, enc):
            for tr in ("udp", "tcp"):
                cases.append((p["label"], tr, x, C.matches(p, tr, x)))
    if a.ft:
        fp, fc = ft_profiles(a.seed, a.ft, a.inputs)
        profs += fp
        cases += fc
    if a.kif:
        kp, kc = kif_profiles(a.seed, a.kif, a.inputs)
        profs += kp
        cases += kc
    if a.payload:
        pp, pc = payload_profiles(a.seed, a.payload, a.inputs, a.js)
        profs += pp
        cases += pc
    if a.tlv:
        tp, tc = tlv_profiles(a.seed, a.tlv, a.inputs)
        profs += tp
        cases += tc
    tree = os.path.join(a.work, "tree")
    shutil.copytree(a.tree, tree, symlinks=True)
    report = C.apply(tree, profs)
    streams = sorted({p["label"] for p in profs if any(c["transport"] == "tcp" for c in p["clauses"])
                      or any(e["transport"] == "tcp" for e in p["lookup"])})
    go = GO.replace("@STREAMS@", "\n".join('\t"%s": func(n int) *P1Stream { return NewP1%s(n).(*P1Stream) },' % (s, C.gid(s))
                                            for s in streams))
    go = go.replace("@CASES@", "\n".join('\t{"%s", "%s", %s, %s},' % (lab, tr, lit(x), "true" if w else "false")
                                          for lab, tr, x, w in cases))
    with open(os.path.join(tree, "go/internal/protocols/framed/profile1_diff_test.go"), "w") as f:
        f.write(go)
    gr, cache = B.goroot(), os.path.join(a.work, "cache")
    cmd = ["go", "test", "-count=1", "-run", "TestP1Differential", "./internal/protocols/framed"]
    r = subprocess.run(B._jail(cmd), cwd=os.path.join(tree, "go"), env=B._env(gr, cache), capture_output=True, text=True)
    kinds = {}
    for p in profs:
        for c in p["clauses"]:
            for at in c["atoms"]:
                kinds[at["a"]] = kinds.get(at["a"], 0) + 1
    res = {"ok": r.returncode == 0, "seed": a.seed, "js": a.js, "ft": a.ft, "tlv": a.tlv, "profiles": len(profs), "refused_profiles": refused, "cases": len(cases),
           "cases_true": sum(w for *_, w in cases), "atom_kinds": kinds, "tcp_stream_labels": len(streams),
           "compiler_sha256": report["compiler_sha256"], "go_test_tail": (r.stdout + r.stderr)[-3000:]}
    if a.kif:  # menu rev 5 only: a run without --kif writes the same report keys as before
        res["kif"] = a.kif
    if a.payload:  # FRAME-1 only (the report keys of a run without it are unchanged)
        res.update(payload=a.payload, payload_cases=len(pc), payload_cases_true=sum(w for *_, w in pc))
    with open(os.path.join(a.work, "difftest.json"), "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    print(json.dumps({k: v for k, v in res.items() if k != "go_test_tail"}, indent=1, sort_keys=True))
    if not res["ok"]:
        print(res["go_test_tail"])
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
