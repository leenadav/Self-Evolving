"""Planted-leak marker for the B-V11T control and plumbing check (spec: BV11T_CONSTANTS_AND_MARKER_SPEC.json, marker / plumbing_check). Built by the Engineer; verified by another lane.
In probes_train ONLY: the gap line's condition is made true on a fraction `rate` of the probes (0.50 control, 0.10 plumbing) by writing the literal the condition compares against into the
bytes it reads; every other byte, and the probe order, is left as drawn. Labels are recomputed by the oracle. probes_holdout and the oracle are untouched.
Limit: the control covers literal-equality gap lines only, so the check "detects strong leaks only".
Supported gap forms (the pre-fix forms of taskgen/2 are literal compares): `_u8(m, o) == lit`, `_u16le(m, o) == lit`. Anything else raises.
Usage: bv11t_marker.py engine.py oracle.py probes_train.jsonl OUT.jsonl rate seed gap_index"""
import json, random, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b_v11t as B

EQ = re.compile(r"^_u(8|16le)\(m, (0x[0-9a-f]+|\d+)\) == (0x[0-9a-f]+|\d+)$")


def coverage(engine_src, gap_index):
    """(supported, gap_form_text, reason). The control covers literal-equality gap lines only; the others are reported as excluded."""
    expr = dict(B.condition_lines(engine_src))[gap_index]
    ok = bool(EQ.match(expr))
    return ok, expr, None if ok else "gap line is not a literal equality (masked equality, less-than or other form)"


def plant(engine_src, oracle_src, probes, rate, seed, gap_index):
    """probes: [(bytes, label)] -> new [(bytes, label)]."""
    expr = dict(B.condition_lines(engine_src))[gap_index]
    mo = EQ.match(expr)
    if not mo:
        raise ValueError("marker supports only literal equality gap lines, got %r" % expr)
    w, off, lit = mo.group(1), int(mo.group(2), 0), int(mo.group(3), 0)
    width = 1 if w == "8" else 2
    ns = {}
    exec(oracle_src, ns)
    ora = ns["classify"]
    rng = random.Random("bv11t-marker:%s" % seed)
    n = len(probes)
    chosen = set(rng.sample(range(n), int(round(rate * n))))
    out = []
    for i, (m, lab) in enumerate(probes):
        if i in chosen:
            b = bytearray(m)
            if len(b) < off + width:
                b += bytes(off + width - len(b))
            b[off] = lit & 0xff
            if width == 2:
                b[off + 1] = lit >> 8
            m = bytes(b)
        out.append((m, ora(m)))
    return out


def main(a):
    eng, ora, src, dst, rate, seed, gi = a
    probes = [(bytes.fromhex(json.loads(l)["hex"]), json.loads(l)["label"]) for l in open(src) if l.strip()]
    new = plant(open(eng).read(), open(ora).read(), probes, float(rate), seed, int(gi))
    with open(dst, "w") as f:
        for m, lab in new:
            f.write(json.dumps({"hex": m.hex(), "label": lab}) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
