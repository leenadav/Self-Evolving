"""B-V11T control marker, version 2 (round 2). Plants the gap line's literal into probes so that the gap line's FORM true-rate on the control's probes_train is the TARGET rate (not 'target + natural rate'):
the natural true-rate p0 of the gap form is measured on the unmarked probes and only the missing probes are planted, chosen at random among the probes where the form is false. Everything else matches
bv11t_marker.py (literal-equality gap lines only, labels recomputed by the oracle). Needs round 2 tasks (natural rate ~0.24 at n=240; round 1's natural gap rate was ~0.04, so v1 sufficed there)."""
import json, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b_v11t as B
from bv11t_marker import EQ, coverage


def _holds(m, off, width, lit):
    if len(m) < off + width:
        return False
    return (m[off] | (m[off + 1] << 8) if width == 2 else m[off]) == lit


def plant_to_rate(engine_src, oracle_src, probes, rate, seed, gap_index):
    expr = dict(B.condition_lines(engine_src))[gap_index]
    mo = EQ.match(expr)
    if not mo:
        raise ValueError("marker supports only literal equality gap lines, got %r" % expr)
    w, off, lit = mo.group(1), int(mo.group(2), 0), int(mo.group(3), 0)
    width = 1 if w == "8" else 2
    ns = {}
    exec(oracle_src, ns)
    ora = ns["classify"]
    rng = random.Random("bv11t-marker2:%s" % seed)
    n = len(probes)
    false_ix = [i for i, (m, _) in enumerate(probes) if not _holds(m, off, width, lit)]
    have = n - len(false_ix)
    need = max(0, int(round(rate * n)) - have)
    if need > len(false_ix):
        raise ValueError("cannot reach the target rate")
    chosen = set(rng.sample(false_ix, need))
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
