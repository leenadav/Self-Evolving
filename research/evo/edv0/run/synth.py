"""SYNTH-1: profile synthesis for a family whose detection rules are absent (dev-only, opt-in, default off).

Design: /mnt/project-files/edv0/synth/SYNTH0_DESIGN.md (rev 0.6, sha c0073d87, CF-accepted). Input: the `structure/1` records for a target
label T (research/evo/edv0/structure/struct0.py; rev 1.1 single record, or the rev 2 list: un-split record first, then sub-cluster
records with a "cluster" key). Nothing else describing the family is read: no traffic rows, no tree files.
Output: up to CAP candidate profiles, each a shared `profile/1` document (SYNTH-B's schema). The ONE compiler
(research/evo/edv0/profile1/compile.py) turns a profile into the Go patch, so every entrant and arm is compiled the same way.
Rule language L (SYNTH0_DESIGN section 3): <= MAX_CLAUSES clauses, <= MAX_PREDS predicates each, every constant from a record.
CAND_L for a gap = the candidates() list below.

Public-record rule: this module is generic; T and the constants appear only in generated profiles (dev data, project folder)."""
import hashlib
import json
import re

SCHEMA = "structure/1"
CAP = 6              # candidates per gap (each built candidate is charged as one check)
MAX_CLAUSES = 4
MAX_PREDS = 12
MIN_UNIQUE = 4       # unique positive payloads per clause (red-team S2a); STRUCT-0 abstains below 4 positives
CAPACITY_BYTES_PER_PAYLOAD = 4   # flag only (S2b): constant bytes per unique positive payload above this -> capacity_high



class Abstain(Exception):
    """SYNTH offers no candidate for this target (reason in args[0]); logged, nothing charged."""


# ------------------------------------------------------------------ records -> clauses
def load_records(paths, target):
    """(unsplit, parts) for target. Each file holds one structure/1 record or a list (rev 2: the un-split record, cluster null,
    then sub-cluster records). Abstained records are dropped; at most MAX_CLAUSES parts. Raises Abstain when nothing is usable."""
    unsplit, parts = [], []
    for p in paths:
        with open(p) as f:
            data = json.load(f)
        for r in (data if isinstance(data, list) else [data]):
            if r.get("schema") != SCHEMA:
                raise ValueError("%s: schema %r is not %s" % (p, r.get("schema"), SCHEMA))
            if r.get("target") != target or r.get("abstain"):
                continue
            (parts if r.get("cluster") else unsplit).append(r)
    if not unsplit and not parts:
        raise Abstain("no usable structure record for the target")
    return unsplit[:1], parts[:MAX_CLAUSES]


def unique_payloads(rec):
    """Unique positive payloads behind a record: its explicit count when given, else n_pos (an upper bound)."""
    return int(rec.get("n_unique_pos", rec.get("n_pos", 0)))


def _strip(p):
    return {k: v for k, v in p.items() if k not in ("removes", "neg_left")}


def clause_ranks(rec):
    """Ranked clauses for one record (SYNTH0_DESIGN section 4): [full conjunction, shortest separating greedy prefixes (shortest
    first, each strictly shorter than the full one), strict = full + every const/enum position not yet in it]. Deduplicated."""
    conj = [_strip(p) for p in rec.get("conjunction") or []]
    if not conj:
        return []
    full = conj[:MAX_PREDS]
    out = [("full", full)]
    raw = rec["conjunction"]
    for i in range(1, len(raw)):
        if raw[i - 1].get("neg_left") == 0 and i < len(full):
            out.append(("prefix%d" % i, full[:i]))
            break
    have = {(p["pred"], p.get("offset")) for p in full}
    extra = [{"pred": q["kind"], "offset": q["offset"], "values": q["values"]} for q in rec.get("positions") or []
             if (q["kind"], q["offset"]) not in have]
    if extra:
        out.append(("strict", (full + extra)[:MAX_PREDS]))
    seen, ranks = set(), []
    for name, c in out:
        key = json.dumps(c, sort_keys=True)
        if key not in seen:
            seen.add(key)
            ranks.append((name, c))
    # shortest separating prefix first, then full, then strict
    order = {"prefix": 0, "full": 1, "strict": 2}
    ranks.sort(key=lambda nc: order[re.sub(r"\d+$", "", nc[0])])
    return ranks


def constant_bytes(clause):
    n = 0
    for p in clause:
        if p["pred"] in ("const", "enum"):
            n += len(p["values"])
        elif p["pred"] == "prefix":
            n += len(p["hex"]) // 2
        elif p["pred"] == "transform_valid":
            n += 1 + len(p.get("run_hex", "")) // 2   # the fitted key byte (+ a fitted constant run, if any)
        elif p["pred"] == "js":   # the fitted key byte + the fitted key names (memorised bytes) + one per type/limit
            n += 1 + sum(len(h) // 2 for h in p.get("keys_hex", [])) + len(p.get("top", [])) + ("depth" in p) + ("num" in p)
    return n


def candidates(recs, cap=CAP):
    """Up to cap candidates: rank r of the disjunction = rank r of each usable record's clause list (a record with fewer ranks
    repeats its last). Records under MIN_UNIQUE unique payloads are not offered (S2a). Each candidate:
    {"rank", "clauses": [[pred...]], "transports", "min_prefix", "constant_bytes", "unique_payloads", "capacity_high", "id"}."""
    usable = [r for r in recs if unique_payloads(r) >= MIN_UNIQUE]
    if not usable:
        raise Abstain("every record has fewer than %d unique positive payloads" % MIN_UNIQUE)
    per = [clause_ranks(r) for r in usable]
    per = [(r, rk) for r, rk in zip(usable, per) if rk]
    if not per:
        raise Abstain("no record has a conjunction")
    depth = max(len(rk) for _, rk in per)
    out, seen = [], set()
    for i in range(depth):
        clauses, names, trans = [], [], set()
        for r, rk in per:
            name, c = rk[min(i, len(rk) - 1)]
            clauses.append(c)
            names.append(name)
            trans.update(r.get("transport") or [])
        key = json.dumps(clauses, sort_keys=True)
        if key in seen:
            continue
        seen.add(key)
        cb = sum(constant_bytes(c) for c in clauses)
        uniq = sum(unique_payloads(r) for r, _ in per)
        out.append({"rank": "+".join(names), "clauses": clauses, "transports": sorted(trans),
                    "min_prefix": max(min_prefix(c) for c in clauses), "constant_bytes": cb, "unique_payloads": uniq,
                    "capacity_high": cb > CAPACITY_BYTES_PER_PAYLOAD * uniq,
                    "id": hashlib.sha256(key.encode()).hexdigest()[:12]})
        if len(out) >= cap:
            break
    return out


def min_prefix(clause):
    need = 0
    for p in clause:
        k = p["pred"]
        if k in ("const", "enum"):
            need = max(need, p["offset"] + 1)
        elif k == "length_field":
            need = max(need, p["offset"] + (1 if p["order"] == "ber" else p["width"]))
        elif k == "prefix":
            need = max(need, len(p["hex"]) // 2)
        elif k == "len_min":
            need = max(need, p["value"])
    return need


# ------------------------------------------------------------------ profile/1 emission
# SYNTH-1 emits the shared profile/1 document (SYNTH-B's schema; the ONE compiler, research/evo/edv0/profile1/compile.py, turns it
# into the Go patch, so every entrant and arm is compiled the same way). A structure/1 predicate maps to profile/1 atoms as below;
# a predicate the menu cannot express is DROPPED from the clause and counted in the candidate's "dropped" list (never widened).
PROFILE_SCHEMA = "profile/1"
ENTRANT = "synth-1"
MAX_OFFSET = 63
MAX_BYTES = 32
LENFIELD_C_MIN = -4   # profile/1 draft 4
TV_T = {"identity": "id", "xor1": "xor", "autokey": "autokey", "base64": "base64", "zlib": "zlib"}
DECODE = ("text", "json", "tv", "js")


def atoms(p):
    """(atoms, dropped_reason): the profile/1 atoms for one structure/1 predicate."""
    k = p["pred"]
    if k == "transport":
        return [], None
    if k == "len_min":
        return [{"a": "len_ge", "n": int(p["value"])}], None
    if k == "len_max":
        return [{"a": "len_le", "n": int(p["value"])}], None
    if k in ("const", "enum"):
        off = int(p["offset"])
        vals = sorted({int(v) for v in p["values"]})
        if off > MAX_OFFSET:
            return [], "offset > %d" % MAX_OFFSET
        if any(v < 0 or v > 255 for v in vals) or not vals:
            raise ValueError("byte values out of range")
        if len(vals) == 1:
            return [{"a": "eq", "at": "start", "o": off, "w": 1, "e": "be", "v": vals[0]}], None
        return [{"a": "in", "at": "start", "o": off, "w": 1, "e": "be", "vs": vals}], None
    if k == "prefix":
        b = bytes.fromhex(p["hex"])[:MAX_BYTES]
        return [{"a": "bytes", "at": "start", "o": 0, "hex": b.hex()}], None
    if k == "length_field":
        if p["order"] == "ber":
            return [], "ber length form not in the profile/1 menu"
        c = int(p["adjust"])
        if c < LENFIELD_C_MIN:
            return [], "length adjust below %d not in the profile/1 menu" % LENFIELD_C_MIN
        return [{"a": "lenfield", "o": int(p["offset"]), "w": int(p["width"]), "e": {"big": "be", "little": "le"}[p["order"]],
                 "c": c}], None
    if k == "transform_valid":
        # The shared transform menu (profile/1 `tv`, struct0-transform-menu/1) is SUPPLIED designer knowledge, never discovered here.
        t = TV_T.get(p["transform"])
        if t is None:
            return [], "transform %s not in the profile/1 menu" % p["transform"]
        st = int(p.get("start", 0))
        if st > MAX_OFFSET:
            return [], "transform start > %d" % MAX_OFFSET
        if t in ("xor", "autokey") and p.get("param") is None:
            return [], "transform %s without a param (the key byte is never guessed)" % p["transform"]
        a = {"a": "tv", "t": t, "k": int(p["param"]) if t in ("xor", "autokey") else 0, "s": st, "v": p["validator"]}
        if p["validator"] == "const_run":
            h = bytes.fromhex(p["run_hex"])
            if len(h) > MAX_BYTES:
                return [], "const_run longer than %d bytes" % MAX_BYTES
            a["hex"], a["o"] = h.hex(), 0   # struct0: the decoded bytes start with run_hex
        elif p["validator"] not in ("json", "printable_balanced"):
            return [], "validator %s not in the profile/1 menu" % p["validator"]
        return [a], None
    if k == "js":
        # STRUCT-0's JSON-structure predicate (menu rev 3 js, limits fitted by the shared compiler on positives): exactly one js
        # atom with the same T/K/S; it implies the tv json atom with that T/K/S, so none is added for it
        t = dict(TV_T, deflate="deflate").get(p["transform"])   # js: the whole menu (offer_js), deflate included
        st = int(p.get("start", 0))
        if t is None:
            return [], "js transform not in the profile/1 menu"
        if st > MAX_OFFSET:   # CF on #508: counted under its own reason (behaviour unchanged: the predicate is dropped)
            return [], "js start above MAX_OFFSET %d" % MAX_OFFSET
        if t in ("xor", "autokey") and p.get("param") is None:   # CF on #508: as tv (#502), never a silent key 0
            return [], "js transform %s without a param (the key byte is never guessed)" % p["transform"]
        a = {"a": "js", "t": t, "k": int(p["param"]) if t in ("xor", "autokey") else 0, "s": st}
        a.update({f: v for f, v in p.items() if f not in ("pred", "transform", "param", "start", "removes", "neg_left")})
        return [a], None
    raise ValueError("predicate kind %r is not in the rule language" % k)


def merge_const_runs(ats):
    """Adjacent single-byte start `eq` atoms -> one `bytes` atom per maximal run (same meaning, fewer atoms)."""
    eqs = sorted((a["o"], a["v"]) for a in ats if a["a"] == "eq" and a["at"] == "start" and a["w"] == 1)
    rest = [a for a in ats if not (a["a"] == "eq" and a["at"] == "start" and a["w"] == 1)]
    runs, cur = [], []
    for o, v in eqs:
        if cur and o == cur[-1][0] + 1 and len(cur) < MAX_BYTES:
            cur.append((o, v))
        else:
            if cur:
                runs.append(cur)
            cur = [(o, v)]
    if cur:
        runs.append(cur)
    out = []
    for r in runs:
        if len(r) == 1:
            out.append({"a": "eq", "at": "start", "o": r[0][0], "w": 1, "e": "be", "v": r[0][1]})
        else:
            out.append({"a": "bytes", "at": "start", "o": r[0][0], "hex": bytes(v for _, v in r).hex()})
    return out + rest


def to_profile(target, cand, transports_of=None):
    """(profile/1 document, dropped): one clause per (structure clause, transport)."""
    clauses, dropped = [], []
    for i, c in enumerate(cand["clauses"]):
        ats = []
        for p in c:
            a, why = atoms(p)
            if why:
                dropped.append({"clause": i, "pred": p["pred"], "why": why})
            ats += a
        ats = merge_const_runs(ats)
        trans = [p for p in c if p["pred"] == "transport"]
        ts = sorted(set(trans[0]["values"])) if trans else (transports_of[i] if transports_of else cand["transports"])
        for t in ts:
            cats = ats
            if t == "tcp" and not any(x["a"] == "lenfield" for x in ats):
                # profile/1: on TCP a decode atom needs a lenfield frame (its frame has no end otherwise)
                for x in ats:
                    if x["a"] in DECODE:
                        dropped.append({"clause": i, "pred": "transform_valid", "why": "tcp decode atom without a lenfield frame"})
                cats = [x for x in ats if x["a"] not in DECODE]
                # ... and so does len_le (compile.canonical refuses it on a fixed frame): dropped and counted, never an abort
                for x in cats:
                    if x["a"] == "len_le":
                        dropped.append({"clause": i, "pred": "len_max", "why": "tcp len_le without a lenfield frame"})
                cats = [x for x in cats if x["a"] != "len_le"]
            clauses.append({"transport": t, "atoms": cats})
    doc = {"schema": PROFILE_SCHEMA, "label": target, "entrant": ENTRANT, "clauses": clauses}
    return doc, dropped


def candidate_list(unsplit, parts, cap=CAP):
    """CAND_L: the sub-cluster disjunction's ranks first (when the parts are usable), then the un-split record's ranks, deduplicated,
    at most cap. Either group may abstain alone."""
    out, why = [], []
    for group in (parts, unsplit):
        if not group:
            continue
        try:
            for c in candidates(group, cap):
                if c["id"] not in {x["id"] for x in out}:
                    c["source"] = "disjunction" if group is parts else "unsplit"
                    out.append(c)
        except Abstain as e:
            why.append(e.args[0])
    if not out:
        raise Abstain("; ".join(why) or "no candidate")
    return out[:cap]


def synthesize(target, record_paths, cap=CAP):
    """[(candidate, profile/1 doc, dropped)] for target, or raises Abstain. Pure: reads the structure records only."""
    unsplit, parts = load_records(record_paths, target)
    out = []
    for c in candidate_list(unsplit, parts, cap):
        doc, dropped = to_profile(target, c)
        if not doc["clauses"] or not all(cl["atoms"] for cl in doc["clauses"]):
            continue          # a clause with every predicate dropped would match everything, and so would the disjunction
        # a transform atom in the emitted profile comes from the SUPPLIED transform menu (structure/1 transform_note)
        c["supplied"] = ["transform_menu"] if any(a["a"] in DECODE for cl in doc["clauses"] for a in cl["atoms"]) else []
        if any(a["a"] == "js" for cl in doc["clauses"] for a in cl["atoms"]):
            c["supplied"].append("js_menu_rev3")   # JSON-specific designer knowledge, selected on one dev family
        out.append((c, doc, dropped))
    if not out:
        raise Abstain("no candidate survives the profile/1 menu")
    return out


def dropped_why(dropped):
    """Counts of dropped predicates by reason (a to_profile dropped list), for the ledger: {why: n}, keys sorted."""
    out = {}
    for d in dropped:
        out[d["why"]] = out.get(d["why"], 0) + 1
    return dict(sorted(out.items()))


def summary(cands):
    """The ledger form of a candidate list: counts and kinds only (no bytes, no target)."""
    return [{"rank": c["rank"], "id": c["id"], "source": c.get("source"), "clauses": len(c["clauses"]),
             "pred_kinds": sorted({p["pred"] for cl in c["clauses"] for p in cl}), "transports": c["transports"],
             "min_prefix": c["min_prefix"], "constant_bytes": c["constant_bytes"], "unique_payloads": c["unique_payloads"],
             "capacity_high": c["capacity_high"],
             "supplied": c.get("supplied", [])}
            for c in cands]


# ------------------------------------------------------------------ CLI (dev-only; writes profiles + summary + read manifest)
def _sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def write_run(target, record_paths, out_dir, cap=CAP):
    """Write one profile/1 file per candidate, summary.json (counts only) and manifest.json (every file read, with sha256).
    Returns the summary. An Abstain is written to summary.json too (status "abstain")."""
    import os
    os.makedirs(out_dir, exist_ok=True)
    manifest = {"tool": "run/synth.py", "tool_sha256": _sha(__file__),
                "read": [{"path": os.path.abspath(p), "sha256": _sha(p)} for p in record_paths]}
    try:
        res = synthesize(target, record_paths, cap)
        summ = {"status": "ok", "n_candidates": len(res), "candidates": summary([c for c, _, _ in res]),
                "dropped": [len(dr) for _, _, dr in res], "dropped_why": [dropped_why(dr) for _, _, dr in res]}
        for i, (c, doc, dr) in enumerate(res):
            p = os.path.join(out_dir, "cand%d_%s.profile.json" % (i, c["id"]))
            with open(p, "w") as f:
                json.dump(doc, f, indent=1, sort_keys=True)
                f.write("\n")
            summ["candidates"][i]["profile_sha256"] = _sha(p)
    except Abstain as e:
        summ = {"status": "abstain", "reason": e.args[0], "n_candidates": 0}
    for name, obj in (("summary.json", summ), ("manifest.json", manifest)):
        with open(os.path.join(out_dir, name), "w") as f:
            json.dump(obj, f, indent=1, sort_keys=True)
            f.write("\n")
    return summ


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="SYNTH-1: structure/1 records -> candidate profile/1 documents (dev-only)")
    ap.add_argument("--target", required=True, help="the target label token")
    ap.add_argument("--structure", required=True, nargs="+", help="structure/1 files (single records or rev 2 lists)")
    ap.add_argument("--out", required=True, help="output directory (profiles, summary.json, manifest.json)")
    ap.add_argument("--cap", type=int, default=CAP)
    a = ap.parse_args(argv)
    if a.cap < 1 or a.cap > CAP:
        ap.error("--cap must be 1..%d" % CAP)
    s = write_run(a.target, a.structure, a.out, a.cap)
    print(json.dumps({"status": s["status"], "n_candidates": s["n_candidates"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
