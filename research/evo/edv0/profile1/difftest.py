#!/usr/bin/env python3
"""Seeded Go-vs-reference differential for the profile/1 compiler (KH recommendation before the freeze). Dev-only.

  python3 difftest.py --tree TREE --work NEW_DIR [--seed 20261214] [--profiles 120] [--inputs 40]

Generates random profiles over EVERY atom kind (len_ge/len_le/eq/in/mask/range/bytes/lenfield incl. negative c/text/json/tv,
start and end anchored, UDP clauses, TCP lenfield-framed and fixed-frame clauses, UDP and TCP lookup entries, exact and NEAR),
each derived from a random template message so atoms often hold, and inputs that are the template, single-byte mutations,
truncations, extensions and random bytes. All profiles are compiled into one copy of TREE; a generated Go test evaluates each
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


def template(rnd):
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


def rand_atom(rnd, d, tcp):
    n = len(d)
    kinds = ["len_ge", "eq", "in", "mask", "range", "bytes", "lenfield"] + ([] if tcp else ["len_le", "text", "json", "tv"])
    k = rnd.choice(kinds)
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


def rand_profile(rnd, i):
    d = template(rnd)
    clauses, lookup = [], []
    for _ in range(rnd.randrange(1, 4)):
        tcp = rnd.random() < .35
        atoms = [rand_atom(rnd, d, tcp) for _ in range(rnd.randrange(1, 6))]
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
        return C.canonical(prof), d
    except C.ProfileError:
        return None, d


def inputs(rnd, d, n):
    out = [d]
    while len(out) < n:
        x = bytearray(d)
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


def lit(b):
    return '"' + "".join("\\x%02x" % x for x in b) + '"'


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--seed", type=int, default=20261214)
    ap.add_argument("--profiles", type=int, default=120)
    ap.add_argument("--inputs", type=int, default=40)
    a = ap.parse_args(argv)
    if os.path.exists(a.work):
        raise SystemExit("--work exists; use a fresh directory")
    os.makedirs(a.work)
    rnd = random.Random(a.seed)
    profs, cases, refused = [], [], 0
    i = 0
    while len(profs) < a.profiles:
        p, d = rand_profile(rnd, i)
        i += 1
        if p is None or C.is_empty(p):
            refused += 1
            continue
        profs.append(p)
        for x in inputs(rnd, d, a.inputs):
            for tr in ("udp", "tcp"):
                cases.append((p["label"], tr, x, C.matches(p, tr, x)))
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
    res = {"ok": r.returncode == 0, "seed": a.seed, "profiles": len(profs), "refused_profiles": refused, "cases": len(cases),
           "cases_true": sum(w for *_, w in cases), "atom_kinds": kinds, "tcp_stream_labels": len(streams),
           "compiler_sha256": report["compiler_sha256"], "go_test_tail": (r.stdout + r.stderr)[-3000:]}
    with open(os.path.join(a.work, "difftest.json"), "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    print(json.dumps({k: v for k, v in res.items() if k != "go_test_tail"}, indent=1, sort_keys=True))
    if not res["ok"]:
        print(res["go_test_tail"])
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
