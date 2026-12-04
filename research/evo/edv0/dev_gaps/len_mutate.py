#!/usr/bin/env python3
"""Length-field mutation: widen dev input coverage past the lengths the parity cases happen to hold (dev data only).

The parity cases of a family often carry one length per variable field (ONC RPC credentials are all short), so a
knockout that only changes a bound beyond those lengths is invisible to observation (dev_knockouts_2 ko-rpc-opaque-bound:
0 dev inputs change; in the fixtures it only changes a malformed REASON). This generator takes the family's labelled dev
inputs and grows one length-prefixed field at a time, with no protocol layout:
  a field   a 4-byte big-endian (or 2-byte) integer L at offset o with o + w + L <= len(input) (low 31 bits for a 4-byte
            value, so a TCP RPC record mark 0x80000000|n counts);
  grow by d the field's body gets d filler bytes at its end, L += d, and every other field whose span covers that end
            (an enclosing length) also gets += d.
Every mutant is replayed through the UNMODIFIED base detector and kept only if the base identifies it as the family
(the same keep rule as spec_gen.py; the base detector is the reference for a knockout). Rows are appended in
make_traffic.py's shape with provenance "supplied" (the base detector's answer) and a deterministic dev/holdout split.

  python3 len_mutate.py cases TRAFFIC_JSONL FAMILIES TEMPLATE_CASES_JSON OUT_CASES_JSON   mutants as replay cases
  python3 len_mutate.py keep OUT_CASES_JSON RESULTS_JSON OUT_DIR                          base-identified ones -> rows
  python3 len_mutate.py --self-test"""
import hashlib
import json
import os
import sys

DELTAS = (4, 16, 40, 64, 128, 256)
MAX_PER_INPUT = 48


def fields(b):
    out = []
    for w in (4, 2):
        for o in range(0, len(b) - w + 1):
            v = int.from_bytes(b[o:o + w], "big")
            if w == 4:
                v &= 0x7fffffff
            if 0 < v and o + w + v <= len(b):
                out.append((o, w, v))
    return out


def grow(b, f, d, fs):
    """Grow field f's body by d filler bytes; enclosing fields (their span covers f's end) grow by d too."""
    o, w, v = f
    end = o + w + v
    out = bytearray(b[:end] + bytes([0x41]) * d + b[end:])
    for (o2, w2, v2) in fs:
        if (o2, w2) == (o, w) or (o2 + w2 <= o and o2 + w2 + v2 >= end):
            if o2 + w2 > o and (o2, w2) != (o, w):
                continue
            hi = int.from_bytes(b[o2:o2 + w2], "big") & (0x80000000 if w2 == 4 else 0)
            nv = v2 + d
            if nv >= (1 << (8 * w2 - (1 if w2 == 4 else 0))):
                return None
            out[o2:o2 + w2] = (hi | nv).to_bytes(w2, "big")
    return bytes(out)


def mutants(b):
    fs = fields(b)
    out, seen = [], {b}
    for f in fs:
        for d in DELTAS:
            m = grow(b, f, d, fs)
            if m and m not in seen:
                seen.add(m)
                out.append((f, d, m))
            if len(out) >= MAX_PER_INPUT:
                return out
    return out


def cases(traffic, families, template_path, out_path):
    fams = set(families.split(","))
    with open(template_path) as f:
        tcases = json.load(f)["cases"]
    tmpl = {k: next(c for c in tcases if c["kind"] == k and not c.get("config") and not c.get("hint")) for k in ("stream", "datagram")}
    out = []
    with open(traffic) as f:
        rows = [json.loads(x) for x in f if x.strip()]
    for r in rows:
        if r["label"].split("/")[0] not in fams:   # labels carry a version ("onc-rpc/2")
            continue
        b = bytes.fromhex(r["hex"])
        for (o, w, v), d, m in mutants(b):
            kind = "datagram" if r["transport"] == "udp" else "stream"
            c = json.loads(json.dumps(tmpl[kind]))
            c["id"] = "lenmut/%s/%s/o%d.w%d+%d" % (kind, r["input_id"], o, w, d)
            if kind == "datagram":
                c["payload"] = m.hex()
            else:
                c["chunks"] = [m.hex()]
            c["_family"] = r["label"]
            out.append(c)
    with open(out_path, "w") as f:
        json.dump({"schema": 1, "canonicalization": {}, "reference": {}, "cases": out}, f)
    print(json.dumps({"mutants": len(out)}))


def label_of(fin):
    """The traffic label make_traffic.py writes for an identified answer: application_protocol (with its version)."""
    return fin.get("application_protocol")


def keep(cases_path, results_path, outdir):
    with open(cases_path) as f:
        cs = json.load(f)["cases"]
    with open(results_path) as f:
        res = json.load(f)["results"]
    res = res if isinstance(res, dict) else {r["id"]: r for r in res}
    kept = {"dev": [], "holdout": []}
    for c in cs:
        fin = (res.get(c["id"]) or {}).get("final") or (res.get(c["id"]) or {}).get("observation") or {}
        if fin.get("status") != "identified" or label_of(fin) != c["_family"]:
            continue
        hexs = c.get("payload") or "".join(c.get("chunks", []))
        h = hashlib.sha256(c["id"].encode()).hexdigest()
        split = "dev" if int(h[-1], 16) % 2 == 0 else "holdout"
        kept[split].append({"input_id": "lm-" + h[:12], "transport": "udp" if c["kind"] == "datagram" else "tcp", "hex": hexs,
                            "label": c["_family"], "family_case": True, "provenance": "supplied",
                            "source": "len_mutate.py %s (kept: the base detector identifies it as %s)" % (c["id"], c["_family"]),
                            "split": split})
    os.makedirs(outdir, exist_ok=True)
    for split, rs in kept.items():
        with open(os.path.join(outdir, "lenmut_%s.jsonl" % split), "w") as f:
            for r in rs:
                f.write(json.dumps(r, sort_keys=True) + "\n")
    print(json.dumps({s: len(v) for s, v in kept.items()}))


def self_test():
    # record mark 0x80000000|n over an XDR body with a 4-byte length-prefixed opaque of 8 bytes
    body = b"\x00\x00\x00\x01" + b"\x00\x00\x00\x08" + b"ABCDEFGH" + b"\x00\x00\x00\x02"
    b = (0x80000000 | len(body)).to_bytes(4, "big") + body
    fs = fields(b)
    assert (8, 4, 8) in fs and (0, 4, len(body)) in fs
    m = grow(b, (8, 4, 8), 16, fs)
    assert int.from_bytes(m[8:12], "big") == 24 and int.from_bytes(m[0:4], "big") == 0x80000000 | (len(body) + 16)
    assert m[12:20] == b"ABCDEFGH" and m[-4:] == b"\x00\x00\x00\x02" and len(m) == len(b) + 16
    assert all(len(x[2]) > len(b) for x in mutants(b))
    print("len_mutate self-test ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--self-test"]:
        self_test()
    elif len(a) == 5 and a[0] == "cases":
        cases(*a[1:])
    elif len(a) == 4 and a[0] == "keep":
        keep(*a[1:])
    else:
        sys.exit(__doc__)
