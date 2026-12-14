#!/usr/bin/env python3
"""NEWPROTO-ARMS: no-engine baselines that add a whole new family from labelled dev flows (plan
edv0/newproto_arms/PLAN_NEWPROTO_ARMS.md rev 0, cb0dbed1, CF-accepted 14 Dec 16:58Z with rulings (a)-(c) and additions 1-5).

Every arm reads ONLY hex, transport and label of the dev rows (Day 4 REV 5 section 2 / A5), emits ONE profile/1 document
(SYNTH-B's shared format), and is judged through the ONE shared compiler (research/evo/edv0/profile1/compile.py). The dev check
of a candidate = the compiler's reference semantics (compile.matches) replayed on the dev rows: FP = 0 on N and recall >= 0.80
on P (in-sample, as for every entrant; CF ruling (b)). One charged check = one compiled profile (CF ruling (c)); B = 64. MEMORISE and STRUCT0-ALONE
search nothing and are charged their one compiled profile (CF 14 Dec 17:31Z); a profile the compiler refuses is not compiled
and not charged.

Arms (deterministic; no engine, no LLM, no network):
  MEMORISE        lookup entries: every distinct P payload, near 2 (Day 4 REV 5 section 1a NEAR); 1 check
  FIXED-PREFIX    the common byte prefix of P per transport, lengths L..1 (L <= 32, the schema's bytes limit), kept only if it
                  matches no N payload of that transport; longest first; first passing candidate profile
  SIG-OFFSET      tokens (offset 0..15, 1..4 bytes) with support >= 90% in P and 0 in N per transport; conjunctions of the
                  top-k ranked tokens (k = 1..4), then each 2-subset of the top 4; first passing candidate profile
  STRUCT0-ALONE   the Synthesis lane's frozen structure/1 conjunction converted one-to-one into profile/1; 1 check; any
                  predicate the converter cannot map makes the arm abstain, with the reason logged (never dropped)

    python3 -B arms.py --compiler DIR --traffic FILE --target LABEL --arm ARM --out PROFILE.json --manifest MANIFEST.json
                       [--structure STRUCT.json] [--permute-seed N]
"""
import argparse
import hashlib
import json
import os
import random
import sys

# Exposure rule (Day 4 REV 5 section 1b, unchanged since rev 3; PI 17:04Z): the only traffic file a builder may read is dev set 1, by content sha.
ALLOWED_TRAFFIC_SHA256 = {"a2e4836492fda525a33bb181e9f7a0b304e1cae35ae52d41b8d483821e45351f"}   # edv0/dev_traffic/traffic_dev.jsonl
ONE_SHOT_ARMS = ("MEMORISE", "STRUCT0-ALONE")   # arms that emit one profile with no search
ROW_KEYS = ("hex", "transport", "label")      # the only keys an arm reads (A5)
TARGETS = ("lifx-lan", "tacacs-plus", "tplink-smarthome")   # structure/burned_targets.json: the 3 public set-1 labels

# Fixed in the plan (cb0dbed1); any change is a revision.
B = 64
RECALL_MIN = 0.80
SUPPORT_MIN = 0.90
MAX_OFFSET = 15
TOKEN_LENS = (1, 2, 3, 4)
K_MAX = 4
PREFIX_MAX = 32
NEAR = 2
ARMS = ("MEMORISE", "FIXED-PREFIX", "SIG-OFFSET", "STRUCT0-ALONE")


class Refused(Exception):
    pass


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_rows(path):
    """Rows of an allowed traffic file, reduced to (id, transport, payload bytes, label). Refuses any other file by content
    sha, so no family outside the exposed set can be read by mistake."""
    sha = sha_file(path)
    if sha not in ALLOWED_TRAFFIC_SHA256:
        raise Refused("traffic %s (sha256 %s) is not on the allowlist (dev set 1 only)" % (path, sha))
    rows = []
    with open(path) as f:
        for i, line in enumerate(f):
            r = json.loads(line)
            rows.append({"i": i, "transport": r["transport"], "d": bytes.fromhex(r["hex"]), "label": r["label"]})
    return rows, sha


def split(rows, target, permute_seed=None):
    """P = rows with the target label, N = every other row. permute_seed (rule section 4, A2 control): labels are permuted
    with that seed before the split."""
    labels = [r["label"] for r in rows]
    if permute_seed is not None:
        random.Random(permute_seed).shuffle(labels)
    P = [r for r, lab in zip(rows, labels) if lab == target]
    N = [r for r, lab in zip(rows, labels) if lab != target]
    return P, N


def ids_sha(rows):
    return hashlib.sha256(",".join(str(r["i"]) for r in sorted(rows, key=lambda r: r["i"])).encode()).hexdigest()


class Checker(object):
    """The dev check: compile.canonical + compile.matches on every dev row. Counts charged checks; refuses the B+1-th."""

    def __init__(self, C, P, N):
        self.C, self.P, self.N, self.used, self.log = C, P, N, 0, []

    def score(self, prof):
        cp = self.C.canonical(prof)
        tp = sum(1 for r in self.P if self.C.matches(cp, r["transport"], r["d"]))
        fp = sum(1 for r in self.N if self.C.matches(cp, r["transport"], r["d"]))
        return tp, fp

    def check(self, prof):
        if self.used >= B:
            raise Refused("budget B = %d spent" % B)
        self.used += 1
        try:
            tp, fp = self.score(prof)
        except self.C.ProfileError as e:
            self.log.append({"n": self.used, "pass": False, "error": str(e)})
            return False
        ok = fp == 0 and self.P and tp >= RECALL_MIN * len(self.P)
        self.log.append({"n": self.used, "pass": bool(ok), "tp": tp, "fp": fp, "sha": self.C.sha256_profile(prof)})
        return bool(ok)


def doc(target, arm, clauses=(), lookup=()):
    return {"schema": "profile/1", "label": target, "entrant": "newproto-arm:" + arm, "clauses": list(clauses), "lookup": list(lookup)}


# ------------------------------------------------------------------------------------------------------------- arms

def memorise(target, P, N, chk):
    entries = sorted({(r["transport"], r["d"].hex()) for r in P})
    if not entries:
        return None, "no dev positives"
    return doc(target, "MEMORISE", lookup=[{"transport": t, "hex": h, "near": NEAR} for t, h in entries]), None


def _common_prefix(ds):
    p = ds[0]
    for d in ds[1:]:
        n = 0
        while n < len(p) and n < len(d) and p[n] == d[n]:
            n += 1
        p = p[:n]
    return p


def fixed_prefix(target, P, N, chk):
    per_t = {}
    for t in sorted({r["transport"] for r in P}):
        pre = _common_prefix([r["d"] for r in P if r["transport"] == t])[:PREFIX_MAX]
        negs = [r["d"] for r in N if r["transport"] == t]
        cands = [pre[:n] for n in range(len(pre), 0, -1) if not any(d.startswith(pre[:n]) for d in negs)]
        if cands:
            per_t[t] = cands
    if not per_t:
        return None, "no common prefix of length >= 1 is free of dev negatives on any transport"
    # candidate profiles, longest first: step i uses the i-th candidate of every transport (the shortest left when exhausted)
    depth = max(len(c) for c in per_t.values())
    for i in range(depth):
        clauses = []
        for t, cands in sorted(per_t.items()):
            b = cands[min(i, len(cands) - 1)]
            clauses.append({"transport": t, "atoms": [{"a": "len_ge", "n": len(b)}, {"a": "bytes", "at": "start", "o": 0, "hex": b.hex()}]})
        prof = doc(target, "FIXED-PREFIX", clauses=clauses)
        if chk.used >= B:
            break
        if chk.check(prof):
            return prof, None
    return None, "no candidate passed the dev check within B"


def _tokens(Pt, Nt):
    out = []
    for o in range(MAX_OFFSET + 1):
        for w in TOKEN_LENS:
            cnt = {}
            for d in Pt:
                if len(d) >= o + w:
                    s = d[o:o + w]
                    cnt[s] = cnt.get(s, 0) + 1
            for s, c in cnt.items():
                if c >= SUPPORT_MIN * len(Pt) and not any(d[o:o + w] == s for d in Nt):
                    out.append((c, w, o, s))
    out.sort(key=lambda x: (-x[0], -x[1], x[2], x[3].hex()))
    return out


def sig_offset(target, P, N, chk):
    per_t = {}
    for t in sorted({r["transport"] for r in P}):
        toks = _tokens([r["d"] for r in P if r["transport"] == t], [r["d"] for r in N if r["transport"] == t])
        if toks:
            per_t[t] = toks[:K_MAX]
    if not per_t:
        return None, "no token with support >= 90% in P and 0 in N on any transport"
    orders = [list(range(k)) for k in range(1, K_MAX + 1)] + [[i, j] for i in range(K_MAX) for j in range(i + 1, K_MAX)]
    seen = set()
    for sel in orders:
        clauses = []
        for t, toks in sorted(per_t.items()):
            pick = [toks[i] for i in sel if i < len(toks)] or [toks[0]]
            atoms = [{"a": "bytes", "at": "start", "o": o, "hex": s.hex()} for _, _, o, s in pick]
            atoms.append({"a": "len_ge", "n": max(o + len(s) for _, _, o, s in pick)})
            clauses.append({"transport": t, "atoms": atoms})
        prof = doc(target, "SIG-OFFSET", clauses=clauses)
        key = json.dumps(prof, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        if chk.used >= B:
            break
        if chk.check(prof):
            return prof, None
    return None, "no candidate passed the dev check within B"


def struct0_to_profile(target, st):
    """structure/1 conjunction -> one profile/1 clause per transport value. Refuses any predicate it cannot map."""
    if st.get("abstain"):
        raise Refused("STRUCT-0 abstained: %r" % (st.get("abstain"),))
    conj = st.get("conjunction") or []
    transports, atoms = None, []
    for p in conj:
        k = p.get("pred")
        if k == "transport":
            transports = sorted(p["values"])
        elif k == "const":
            vs = sorted(p["values"])
            if len(vs) == 1:
                atoms.append({"a": "eq", "at": "start", "o": p["offset"], "w": 1, "e": "be", "v": vs[0]})
            else:
                atoms.append({"a": "in", "at": "start", "o": p["offset"], "w": 1, "e": "be", "vs": vs})
        elif k == "len_min":
            atoms.append({"a": "len_ge", "n": p["value"]})
        elif k == "len_max":
            atoms.append({"a": "len_le", "n": p["value"]})
        else:
            raise Refused("unmapped structure/1 predicate %r" % (k,))
    if not transports:
        raise Refused("structure/1 conjunction has no transport predicate")
    if not atoms:
        raise Refused("structure/1 conjunction has no byte or length predicate")
    return doc(target, "STRUCT0-ALONE", clauses=[{"transport": t, "atoms": list(atoms)} for t in transports])


def struct0_alone(target, P, N, chk, structure=None):
    if structure is None:
        return None, "no STRUCT-0 output given"
    try:
        return struct0_to_profile(target, structure), None
    except Refused as e:
        return None, str(e)


def run(C, rows, target, arm, structure=None, permute_seed=None):
    P, N = split(rows, target, permute_seed)
    chk = Checker(C, P, N)
    fn = {"MEMORISE": memorise, "FIXED-PREFIX": fixed_prefix, "SIG-OFFSET": sig_offset}.get(arm)
    if arm == "STRUCT0-ALONE":
        prof, why = struct0_alone(target, P, N, chk, structure)
    elif fn is not None:
        prof, why = fn(target, P, N, chk)
    else:
        raise Refused("unknown arm %r" % arm)
    final = None
    if prof is not None:
        try:
            prof = C.canonical(prof)
        except C.ProfileError as e:      # the shared compiler cannot express it: abstain, with the reason
            prof, why = None, "profile/1 refused by the compiler: %s" % e
    if prof is not None and arm in ONE_SHOT_ARMS:
        chk.check(prof)                  # the arm's one compiled profile is charged, like every other arm's (CF ruling c)
    if prof is not None:
        tp, fp = chk.score(prof)
        final = {"sha256": C.sha256_profile(prof), "dev_tp": tp, "dev_fp": fp, "n_pos": len(P), "n_neg": len(N)}
    return {"arm": arm, "target": target, "profile": prof, "abstain": why, "checks_used": chk.used, "budget": B,
            "check_log": chk.log, "final": final, "pos_ids_sha256": ids_sha(P), "neg_ids_sha256": ids_sha(N),
            "permute_seed": permute_seed}


def load_compiler(d):
    sys.path.insert(0, os.path.abspath(d))
    import compile as C   # noqa: E402  (research/evo/edv0/profile1/compile.py, SYNTH-B's shared compiler)
    return C


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--compiler", required=True, help="directory of the frozen profile1/compile.py")
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--target", required=True, choices=TARGETS)
    ap.add_argument("--arm", required=True, choices=ARMS)
    ap.add_argument("--structure", help="STRUCT-0 structure/1 JSON (STRUCT0-ALONE only), frozen by sha")
    ap.add_argument("--permute-seed", type=int)
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest", required=True)
    a = ap.parse_args(argv)
    C = load_compiler(a.compiler)
    rows, tsha = load_rows(a.traffic)
    st = None
    if a.structure:
        with open(a.structure) as f:
            st = json.load(f)
    res = run(C, rows, a.target, a.arm, st, a.permute_seed)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    here = os.path.abspath(__file__)
    man = {"schema": "newproto-arms-manifest/1", "arm": a.arm, "target": a.target, "budget": B,
           "files_read": [{"path": os.path.abspath(a.traffic), "sha256": tsha, "keys": list(ROW_KEYS)}]
           + ([{"path": os.path.abspath(a.structure), "sha256": sha_file(a.structure)}] if a.structure else []),
           "code": {"arms.py": sha_file(here), "compile.py": sha_file(os.path.join(a.compiler, "compile.py"))},
           "pos_ids_sha256": res["pos_ids_sha256"], "neg_ids_sha256": res["neg_ids_sha256"], "permute_seed": a.permute_seed,
           "out_sha256": sha_file(a.out)}
    with open(a.manifest, "w") as f:
        json.dump(man, f, indent=1, sort_keys=True)
    print(json.dumps({"arm": a.arm, "target": a.target, "abstain": res["abstain"], "checks_used": res["checks_used"],
                      "final": res["final"]}))


if __name__ == "__main__":
    main()
