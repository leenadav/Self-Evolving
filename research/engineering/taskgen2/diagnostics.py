"""DEV-ONLY diagnostics (not gates, no rev 6 change), asked for by the CF on 30 Nov. Dev vocabulary and made-up test seeds; nothing is written.
(1) How often the extra site-rule witnesses of probes.make_part trigger, per role (from chains) and per atom kind (from single tasks), and how many are added.
(2) Does the engine's wrong site literal sit within one bit flip of L - c for some c in 0..11 (the message length shown in probes_train), per atom kind: a reader comparing constants with probe lengths would get the kind from it.
python3 diagnostics.py [--n 300]"""
import argparse, collections, json, random

import engine_model as EM
import plant as P
import pool as PL
import probes as PR
import spec as S
import vocab as V


def near_length(task):
    """Is any 2-byte eq literal of the SITE forms of the engine within one bit flip of L - c, c in 0..11? Site forms = the forms that differ between the oracle's and the engine's rules."""
    hit = False
    for (lab, fo), (_, fe) in zip(task["rules_oracle"], task["rules_engine"]):
        for a, b in zip(fo, fe):
            if a != b and b["t"] == "eq" and b["w"] == 2:
                hit |= any(bin(b["k"] ^ (task["L"] - c)).count("1") == 1 for c in range(12))
    return hit


def per_kind(vocab, n):
    out = {}
    for kind in V.ATOM_KINDS + (None,):
        pids = [] if kind is None else [next(e["pid"] for e in vocab if e["atom_kind"] == kind)]
        parts = with_extra = extras = near = 0
        for i in range(n):
            t = P.make_task("diag:%s:%d" % (kind, i), vocab, pids)
            eng, ora = EM.compile_src(t["engine_src"]), EM.compile_src(t["oracle_src"])
            rng = random.Random("diag-probes:%s:%d" % (kind, i))
            for _ in range(2):
                PR.make_part(t, rng, 180, eng, ora)
                parts += 1; with_extra += PR.make_part.last_extra > 0; extras += PR.make_part.last_extra
            near += near_length(t)
        out[kind or "primitive_free"] = {"tasks": n, "parts": parts, "parts_with_extras": with_extra, "extras_total": extras, "share_parts_with_extras": round(with_extra / parts, 4),
                                         "engine_literal_within_one_bit_of_L_minus_c": near, "near_rate": round(near / n, 4)}
    return out


def per_role(vocab, seeds):
    c = collections.defaultdict(lambda: [0, 0, 0])
    for s in range(seeds):
        _, tasks = PL.build(S.load(mode="test", seed="diag-chain-%d" % s), vocab)
        for r in tasks:
            for part, e in r["extras"].items():
                x = c[r["role"]]; x[0] += 1; x[1] += e > 0; x[2] += e
    return {role: {"parts": a, "parts_with_extras": b, "extras_total": e, "share": round(b / a, 4)} for role, (a, b, e) in c.items()}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=300); ap.add_argument("--chains", type=int, default=3)
    a = ap.parse_args()
    voc = V.make_dev(64)
    print(json.dumps({"per_atom_kind": per_kind(voc, a.n), "per_role_chains": per_role(voc, a.chains), "note": "dev vocabulary and made-up seeds; not a gate"}, indent=1, sort_keys=True))
