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
import time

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
LENFIELD_C_MIN = -4      # the compiler's lenfield range (profile/1)
TOKEN_LENS = (1, 2, 3, 4)
K_MAX = 4
PREFIX_MAX = 32
NEAR = 2
ARMS = ("MEMORISE", "FIXED-PREFIX", "SIG-OFFSET", "STRUCT0-ALONE", "FIXED-PREFIX+M", "SIG-OFFSET+M")


class Refused(Exception):
    pass


class MenuVoid(Exception):
    """The uncharged menu search hit its wall bound: the run refuses (nonzero exit, no output) and is reported VOID."""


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


def _offer(target, arm, per_t, chk, seen=None):
    """Offer candidate profiles: step i uses the i-th atom list of every transport (the last one when a transport's list is
    exhausted). Identical profiles are offered once. Stops at the first pass, or when B is spent. Returns the passing profile."""
    seen = set() if seen is None else seen
    depth = max(len(c) for c in per_t.values())
    for i in range(depth):
        clauses = [{"transport": t, "atoms": cands[min(i, len(cands) - 1)]} for t, cands in sorted(per_t.items())]
        prof = doc(target, arm, clauses=clauses)
        key = json.dumps(prof, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        if chk.used >= B:
            break
        if chk.check(prof):
            return prof
    return None


def _prefix_cands(Pd, Nd):
    """FIXED-PREFIX's rule on one transport: the common prefix of P (<= PREFIX_MAX), lengths L..1, free of N."""
    pre = _common_prefix(Pd)[:PREFIX_MAX]
    return [pre[:n] for n in range(len(pre), 0, -1) if not any(d.startswith(pre[:n]) for d in Nd)]


def _prefix_atoms(b):
    return [{"a": "len_ge", "n": len(b)}, {"a": "bytes", "at": "start", "o": 0, "hex": b.hex()}]


def fixed_prefix(target, P, N, chk):
    per_t = {}
    for t in sorted({r["transport"] for r in P}):
        cands = _prefix_cands([r["d"] for r in P if r["transport"] == t], [r["d"] for r in N if r["transport"] == t])
        if cands:
            per_t[t] = [_prefix_atoms(b) for b in cands]
    if not per_t:
        return None, "no common prefix of length >= 1 is free of dev negatives on any transport"
    prof = _offer(target, "FIXED-PREFIX", per_t, chk)
    return (prof, None) if prof else (None, "no candidate passed the dev check within B")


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


TOKEN_ORDERS = [list(range(k)) for k in range(1, K_MAX + 1)] + [[i, j] for i in range(K_MAX) for j in range(i + 1, K_MAX)]


def _token_picks(toks):
    return [[toks[i] for i in sel if i < len(toks)] or [toks[0]] for sel in TOKEN_ORDERS]


def _token_atoms(pick):
    atoms = [{"a": "bytes", "at": "start", "o": o, "hex": s.hex()} for _, _, o, s in pick]
    atoms.append({"a": "len_ge", "n": max(o + len(s) for _, _, o, s in pick)})
    return atoms


def sig_offset(target, P, N, chk):
    per_t = {}
    for t in sorted({r["transport"] for r in P}):
        toks = _tokens([r["d"] for r in P if r["transport"] == t], [r["d"] for r in N if r["transport"] == t])
        if toks:
            per_t[t] = [_token_atoms(pick) for pick in _token_picks(toks[:K_MAX])]
    if not per_t:
        return None, "no token with support >= 90% in P and 0 in N on any transport"
    prof = _offer(target, "SIG-OFFSET", per_t, chk)
    return (prof, None) if prof else (None, "no candidate passed the dev check within B")


# --------------------------------------------------------------------------------------- +M arms (plan rev 2, 2c20a8f7)
# The shared transform menu rev 2 (struct0-transform-menu/2, a2fe8e2a), exactly: transforms in menu order with the compiler's
# names, starts 0 then the end of each start-anchored length field, const_run never with xor1/autokey. Selection is the engine
# entrant's rule: for each validator, the FIRST setting (t, k, s) in menu order that holds on EVERY positive (params from P only).
# Decoding and validators are the compiler's own functions (tv_decode, tv_holds), so the arm and the compiled Go agree.
MENU_TRANSFORMS = ("id", "xor", "autokey", "base64", "zlib", "deflate")
CONST_RUN_NOT_WITH = ("xor", "autokey")
VALIDATORS = ("const_run", "json", "printable_balanced")      # the fixed step order (plan rev 2 section 3)
MENU_SHA256 = "a2fe8e2a3e7d1ab439b7b889f99496484d5f5cdcb23a2b1302d947a8432605cf"   # transform_menu.json rev 2
# menu rev 3 text (edv0/synth/menu_rev3/MENU_REV3.md; the js atom and lenient mode on top of rev 2's transforms). Reported, with
# rev 2's sha, whenever the compiler offers js. Repinned to the final text before the DEV freeze.
MENU_REV3_SHA256 = "93b3b1ae7fc01d7a13cf265bbbe5018864e0cdd5feb01a24d066b369ade3e6b6"
MENU_WALL_S = 600.0                                            # bound on the uncharged menu search per arm per target


def _lenfields(Pd):
    """Every start-anchored length field that holds on every positive: field == len(d) - c for one c (LENFIELD_C_MIN <= c),
    as (o, w, e, c) sorted by o, w, e. Its end o + w is a menu start."""
    out = []
    for o in range(MAX_OFFSET + 1):
        for w in (1, 2, 4):
            for e in (("be",) if w == 1 else ("be", "le")):
                if any(len(d) < o + w for d in Pd):
                    continue
                cs = {len(d) - int.from_bytes(d[o:o + w], "big" if e == "be" else "little") for d in Pd}
                if len(cs) == 1 and LENFIELD_C_MIN <= next(iter(cs)) <= 65535:
                    out.append((o, w, e, next(iter(cs))))
    return out


def _settings(lfs):
    starts = [0] + sorted({o + w for o, w, _, _ in lfs if o + w <= 63})
    for t in MENU_TRANSFORMS:
        for k in (range(256) if t in ("xor", "autokey") else (0,)):
            for s in starts:
                yield t, k, s


def _frame_atoms(tr, s, lfs):
    """TCP: a tv atom needs a lenfield in its clause (the compiler frames the stream by it). Use the length field that ends at
    s (s = 0: the first one). None when the transport is TCP and no length field holds on every positive."""
    if tr != "tcp":
        return []
    for o, w, e, c in lfs:
        if s == 0 or o + w == s:
            return [{"a": "lenfield", "o": o, "w": w, "e": e, "c": c}]
    return None


def _decoded(C, t, k, s, ds):
    out = []
    for d in ds:
        if s > len(d):
            out.append(None)
        else:
            out.append(C.tv_decode(t, k, bytes(d[s:])))
    return out


def _tv_const(t, k, s, o, b):
    return {"a": "tv", "t": t, "k": k, "s": s, "v": "const_run", "o": o, "hex": b.hex()}


def _menu_arm(C, target, arm, P, N, chk, step1, holds):
    """holds(decoded P) -> bool: the setting holds for const_run, judged on P ONLY (plan rev 2; CF 21:32Z). step1(Pd, Nd, t, k, s,
    frame_atoms) -> the atom lists for the const_run step (identity s = 0: exactly the plain arm's own list), possibly empty."""
    t0 = time.monotonic()
    js_on = hasattr(C, "offer_js")               # menu rev 3 compilers only; with rev 2, js is not available to anyone
    report = {"selected": {}, "passed_by": None, "js": "available" if js_on else "not available (menu rev 2 compiler)"}
    js_step = {}
    per_step = {v: {} for v in VALIDATORS}
    for tr in sorted({r["transport"] for r in P}):
        Pd = [r["d"] for r in P if r["transport"] == tr]
        Nd = [r["d"] for r in N if r["transport"] == tr]
        sel = {}
        lfs = _lenfields(Pd)
        for t, k, s in _settings(lfs):
            if time.monotonic() - t0 > MENU_WALL_S:     # CF: a timing-dependent abstain would make the result machine-dependent
                raise MenuVoid("menu search exceeded %d s: run VOID, no output" % MENU_WALL_S)
            if len(sel) == len(VALIDATORS):
                break
            fr = _frame_atoms(tr, s, lfs)
            for v in VALIDATORS:
                if v in sel or (v == "const_run" and t in CONST_RUN_NOT_WITH):
                    continue
                if fr is None and not (v == "const_run" and t == "id" and s == 0):
                    continue                     # TCP with no length field: a tv atom cannot be framed, so nothing to offer
                if v == "const_run":
                    pdec = _decoded(C, t, k, s, Pd)
                    if any(x is None for x in pdec):
                        continue
                    if not holds(pdec):
                        continue
                    sel[v] = (t, k, s)               # the FIRST setting that holds on P is taken (the entrant's rule), even
                    ndec = [x for x in _decoded(C, t, k, s, Nd) if x is not None]   # if N then leaves no candidate
                    cands = step1(pdec, ndec, t, k, s, fr or [])
                    if cands:
                        per_step[v][tr] = cands
                elif all(C.tv_holds({"a": "tv", "t": t, "k": k, "s": s, "v": v}, d) for d in Pd):
                    sel[v] = (t, k, s)
                    tv = {"a": "tv", "t": t, "k": k, "s": s, "v": v}
                    per_step[v][tr] = [[tv] + fr]
        report["selected"][tr] = {v: (list(sel[v]) if v in sel else None) for v in VALIDATORS}
        if js_on:
            # menu rev 3 (plan JS_RULE rev 1, prereg §B5): the ONE shared offer rule, compile.offer_js, called, never re-implemented.
            # Strict pass over the menu order, then a lenient pass only if no setting is strict on every positive; limits from
            # fit_js. Starts: those this transport can frame (TCP: a length field ends there), in the arms' own start order.
            starts = sorted({s for _, _, s in _settings(lfs) if _frame_atoms(tr, s, lfs) is not None})
            js = C.offer_js(Pd, starts=starts) if starts else None
            if time.monotonic() - t0 > MENU_WALL_S:
                raise MenuVoid("menu search exceeded %d s: run VOID, no output" % MENU_WALL_S)
            if js is not None:
                fr = _frame_atoms(tr, js["s"], lfs)
                mode = js.get("mode", "strict")
                report.setdefault("json_mode", {})[tr] = mode
                if mode == "strict":
                    # tv json requires UTF-8 + strict JSON, as offer_js's strict pass does: the two must pick one setting
                    if sel.get("json") != (js["t"], js["k"], js["s"]):
                        raise Refused("offer_js strict setting %r differs from the tv json selection %r" % (
                            [js["t"], js["k"], js["s"]], sel.get("json")))
                    tv = {"a": "tv", "t": js["t"], "k": js["k"], "s": js["s"], "v": "json"}
                    js_step[tr] = [[tv, js] + fr]                # step (b): tv json + js, offered only after (a) FP > 0
                else:
                    per_step["json"][tr] = [[js] + fr]           # ONE lenient profile; no strict tv json atom exists
                    report["selected"][tr]["json"] = [js["t"], js["k"], js["s"]]
    wall = time.monotonic() - t0
    if not any(per_step.values()):
        if any(v is not None for sel in report["selected"].values() for v in sel.values()):
            return None, "the selected settings leave no candidate free of dev negatives", report, wall
        return None, "no menu setting holds on every positive for any validator on any transport", report, wall
    seen = set()
    for v in VALIDATORS:
        if not per_step[v]:
            continue
        used_before = chk.used
        prof = _offer(target, arm, per_step[v], chk, seen)
        if prof is not None:
            report["passed_by"] = {tr: ("identity" if v == "const_run" and report["selected"][tr][v] == ["id", 0, 0] else
                                        "menu json lenient js %s" % (report["selected"][tr][v],)
                                        if v == "json" and report.get("json_mode", {}).get(tr) == "lenient" else
                                        "menu %s %s" % (v, report["selected"][tr][v])) for tr in per_step[v]}
            return prof, None, report, wall
        if v == "json" and js_step:
            for tr in per_step["json"]:              # a lenient transport keeps its one lenient profile in the (b) offer
                js_step.setdefault(tr, per_step["json"][tr])
        if v == "json" and js_step and chk.used > used_before and chk.log[-1].get("fp", 0) > 0 and chk.used < B:
            # (CF 07:31Z) the FP read is the json step's OWN last charged check: if json charged nothing (every profile was
            # already offered), log[-1] belongs to an earlier step and must not trigger (b).
            # menu rev 3 (CF 2c): ONE more profile, tv json + one js atom fitted on P, only because tv json alone admitted a
            # negative ('!' rows count). Then the step stops: no further narrowing, nothing fitted on N.
            prof = _offer(target, arm, js_step, chk, seen)
            if prof is not None:
                report["passed_by"] = {tr: "menu json+js %s" % report["selected"][tr]["json"] for tr in js_step}
                return prof, None, report, wall
        if chk.used >= B:
            break
    return None, "no candidate passed the dev check within B", report, wall


def _prefix_holds(pdec):
    return len(_common_prefix(pdec)) >= 1                  # the decoded positives share a prefix of at least 1 byte


def _token_holds(pdec):
    return bool(_tokens(pdec, []))                       # some token has the support rule on P (N plays no part here)


def _prefix_step(pdec, ndec, t, k, s, fr):
    cands = _prefix_cands(pdec, ndec)
    if t == "id" and s == 0:
        return [_prefix_atoms(b) for b in cands]        # identity at menu position 1: exactly FIXED-PREFIX's own candidates
    return [[_tv_const(t, k, s, 0, b)] + fr for b in cands]


def _token_step(pdec, ndec, t, k, s, fr):
    toks = _tokens(pdec, ndec)
    if not toks:
        return []
    picks = _token_picks(toks[:K_MAX])
    if t == "id" and s == 0:
        return [_token_atoms(p) for p in picks]          # identity at menu position 1: exactly SIG-OFFSET's own candidates
    return [[_tv_const(t, k, s, o, w) for _, _, o, w in p] + fr for p in picks]


EDV0_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "evo", "edv0"))


def edv0_module(name):
    """research/evo/edv0/run/<name>.py from this checkout: synth (the engine entrant's structure/1 -> profile/1 mapping) and
    synth_select (the one pinned dev split). Imported, never copied, so the arms and the entrant cannot drift apart."""
    d = os.path.join(EDV0_DIR, "run")
    if d not in sys.path:
        sys.path.insert(0, d)
    return __import__(name)


def struct0_to_profile(target, st, P=None):
    """structure/1 record(s) -> profile/1 (addendum 1, CF ruling (ii)): one clause per record and transport, the records of a
    target ORed; each predicate mapped by the ENTRANT's synth.atoms() + merge_const_runs(). A record with a predicate the
    mapping cannot express is LEFT OUT (never widened); the arm abstains only when no record is left.
    Returns (profile, report); raises Refused when nothing is left."""
    S = edv0_module("synth")
    recs = st if isinstance(st, list) else [st]
    clauses, left = [], []
    for i, rec in enumerate(recs):
        if rec.get("abstain"):
            left.append({"record": i, "pred": None, "why": "STRUCT-0 abstained: %r" % (rec.get("abstain"),)})
            continue
        ats, bad = [], None
        for p in rec.get("conjunction") or []:
            try:
                a, why = S.atoms(p)
            except ValueError as e:              # a predicate kind outside the rule language
                a, why = [], str(e)
            if why:
                bad = {"record": i, "pred": p.get("pred"), "why": why}
                break
            ats += a
        if bad is None and not ats:
            bad = {"record": i, "pred": None, "why": "no byte or length predicate (the clause would match everything)"}
        if bad:
            left.append(bad)
            continue
        trans = [p for p in rec["conjunction"] if p.get("pred") == "transport"]
        if not trans:                            # CF 21:35Z: a clause on a transport the record never named would widen it
            left.append({"record": i, "pred": None, "why": "no transport predicate (refused rather than widened to P's transports)"})
            continue
        ats = S.merge_const_runs(ats)
        ts = sorted(set(trans[0]["values"]))
        clauses += [{"transport": t, "atoms": list(ats)} for t in ts]
    m = len(recs)
    report = {"records": m, "used": m - len(left), "left_out": left,
              "row_label": "STRUCT0-ALONE" if not left else "STRUCT0-ALONE (partial: %d of %d records)" % (m - len(left), m)}
    if not clauses:
        if m == 1 and left and left[0]["pred"] is None and left[0]["why"].startswith("STRUCT-0 abstained"):
            raise Refused(left[0]["why"])
        raise Refused("no STRUCT-0 record left: %s" % "; ".join("record %d %s: %s" % (x["record"], x["pred"], x["why"])
                                                                for x in left))
    return doc(target, "STRUCT0-ALONE", clauses=clauses), report


def struct0_alone(target, P, N, chk, structure=None):
    if structure is None:
        return None, "no STRUCT-0 output given", None
    try:
        prof, rep = struct0_to_profile(target, structure, P)
        return prof, None, rep
    except Refused as e:
        return None, str(e), None


def messages_sha(rows):
    """struct0.messages_sha over the rows read: sha256 of the sorted "transport:hex" lines (the key a held-out label is checked by)."""
    return hashlib.sha256("\n".join(sorted("%s:%s" % (r["transport"], r["d"].hex()) for r in rows)).encode()).hexdigest()


def dev_half_rows(rows, half):
    """(rows on `half`, rows on the other half) of the one pinned dev split (synth_select.side, payload-grouped, hex only)."""
    SS = edv0_module("synth_select")
    on = [r for r in rows if SS.side(r["d"].hex(), SS.DEV_SPLIT_SEED) == half]
    off = [r for r in rows if SS.side(r["d"].hex(), SS.DEV_SPLIT_SEED) != half]
    return on, off


def run(C, rows, target, arm, structure=None, permute_seed=None, dev_half=None, structure_manifest=None):
    other = None
    if dev_half is not None:
        rows, other = dev_half_rows(rows, dev_half)
    P, N = split(rows, target, permute_seed)
    chk = Checker(C, P, N)
    fn = {"MEMORISE": memorise, "FIXED-PREFIX": fixed_prefix, "SIG-OFFSET": sig_offset}.get(arm)
    menu, wall, s0 = None, None, None
    if arm == "STRUCT0-ALONE":
        prof, why, s0 = struct0_alone(target, P, N, chk, structure)
    elif arm in ("FIXED-PREFIX+M", "SIG-OFFSET+M"):
        prof, why, menu, wall = (_menu_arm(C, target, arm, P, N, chk, _prefix_step, _prefix_holds) if arm == "FIXED-PREFIX+M"
                                 else _menu_arm(C, target, arm, P, N, chk, _token_step, _token_holds))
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
            if s0 is not None:               # CF 21:35Z: never to be read as a STRUCT-0 abstain
                why = "compiler refused whole profile (%d records): %s" % (s0["used"], e)
                s0 = dict(s0, row_label="STRUCT0-ALONE (compiler refused whole profile, %d records)" % s0["used"])
    if prof is not None and arm in ONE_SHOT_ARMS:
        chk.check(prof)                  # the arm's one compiled profile is charged, like every other arm's (CF ruling c)
    if prof is not None:
        tp, fp = chk.score(prof)
        final = {"sha256": C.sha256_profile(prof), "dev_tp": tp, "dev_fp": fp, "n_pos": len(P), "n_neg": len(N)}
    res = {"arm": arm, "target": target, "profile": prof, "abstain": why, "checks_used": chk.used, "budget": B,
           "check_log": chk.log, "final": final, "pos_ids_sha256": ids_sha(P), "neg_ids_sha256": ids_sha(N),
           "permute_seed": permute_seed}
    if s0 is not None:
        res["struct0"] = s0
    if dev_half is not None:
        res["dev_half"] = {"half": dev_half, "dev_split_seed": edv0_module("synth_select").DEV_SPLIT_SEED,
                           "rows_read": len(rows), "rows_read_messages_sha256": messages_sha(rows)}
        if structure_manifest is not None:       # KH R-S1: held out only if the structure step also saw this half alone
            ok = (structure_manifest.get("dev_half") == dev_half and
                  (structure_manifest.get("datasets") or [{}])[0].get("rows_read_messages_sha256") == messages_sha(rows))
            res["dev_half"]["structure_same_half"] = ok
        if prof is not None:                     # read ONCE on the frozen profile; fed back to nothing (CF, addendum 1 (A))
            oP, oN = split(other, target, permute_seed)
            tp = sum(1 for r in oP if C.matches(prof, r["transport"], r["d"]))
            fp = sum(1 for r in oN if C.matches(prof, r["transport"], r["d"]))
            lab = "held-out dev (dev-%s), report-only, never counted" % ("B" if dev_half == "A" else "A")
            if arm == "STRUCT0-ALONE" and not res["dev_half"].get("structure_same_half"):
                lab = "dev-%s in-sample for the structure step (structure not shown to be built from dev-%s alone), report-only" % (
                    "B" if dev_half == "A" else "A", dev_half)
            res["heldout_dev"] = {"label": lab,
                                  "tp": tp, "n_pos": len(oP), "fp": fp, "n_neg": len(oN)}
    if menu is not None:
        res["menu"] = dict(menu, transform_menu_sha256=MENU_SHA256, wall_bound_s=MENU_WALL_S)
        if menu.get("js") == "available":            # CF 07:31Z: a result that could use js names menu rev 3 as well
            res["menu"].update(menu_rev=3, menu_rev3_sha256=MENU_REV3_SHA256)
        else:
            res["menu"]["menu_rev"] = 2
        res["_menu_search_wall_s"] = wall     # moved to the manifest by main(): the output file stays byte-deterministic
    return res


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
    ap.add_argument("--structure-manifest", help="the STRUCT-0 run manifest of --structure: with --dev-half, STRUCT0-ALONE's "
                    "other-half score is labelled held out only if this shows the structure was built from the same half alone")
    ap.add_argument("--dev-half", choices=("A", "B"), help="learn on this half of the pinned dev split only; the other half is "
                    "scored once on the frozen profile, report-only")
    ap.add_argument("--out", required=True)
    ap.add_argument("--manifest", required=True)
    a = ap.parse_args(argv)
    C = load_compiler(a.compiler)
    rows, tsha = load_rows(a.traffic)
    st = None
    if a.structure:
        with open(a.structure) as f:
            st = json.load(f)
    sm = None
    if a.structure_manifest:
        with open(a.structure_manifest) as f:
            sm = json.load(f)
    res = run(C, rows, a.target, a.arm, st, a.permute_seed, a.dev_half, sm)
    wall = res.pop("_menu_search_wall_s", None)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    here = os.path.abspath(__file__)
    man = {"schema": "newproto-arms-manifest/1", "arm": a.arm, "target": a.target, "budget": B,
           "files_read": [{"path": os.path.abspath(a.traffic), "sha256": tsha, "keys": list(ROW_KEYS)}]
           + ([{"path": os.path.abspath(a.structure), "sha256": sha_file(a.structure)}] if a.structure else [])
           + ([{"path": os.path.abspath(a.structure_manifest), "sha256": sha_file(a.structure_manifest)}] if a.structure_manifest else []),
           "code": {"arms.py": sha_file(here), "compile.py": sha_file(os.path.join(a.compiler, "compile.py"))},
           "pos_ids_sha256": res["pos_ids_sha256"], "neg_ids_sha256": res["neg_ids_sha256"], "permute_seed": a.permute_seed,
           "out_sha256": sha_file(a.out)}
    if wall is not None:
        man["menu_search_wall_s"] = round(wall, 3)
    if a.arm == "STRUCT0-ALONE":
        man["code"]["synth.py"] = sha_file(os.path.join(EDV0_DIR, "run", "synth.py"))
    if a.dev_half:
        man["code"]["synth_select.py"] = sha_file(os.path.join(EDV0_DIR, "run", "synth_select.py"))
        man.update({k: res["dev_half"][k] for k in ("rows_read", "rows_read_messages_sha256", "dev_split_seed")})
        man["dev_half"] = a.dev_half
    with open(a.manifest, "w") as f:
        json.dump(man, f, indent=1, sort_keys=True)
    print(json.dumps({"arm": a.arm, "target": a.target, "abstain": res["abstain"], "checks_used": res["checks_used"],
                      "final": res["final"]}))


if __name__ == "__main__":
    main()
