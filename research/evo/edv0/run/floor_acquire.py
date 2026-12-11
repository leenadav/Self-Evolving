"""FLOOR-1 (PLAN_FLOOR1.md rev 2): oracle-labelled acquisition for gaps under the triage floor. Dev-only, opt-in, record-only, R.

For every M1 gap with fewer observations than the triage floor (pooled rule: no gap or family is named), ONE generator derives new
inputs from the gap's own inputs with a CLOSED list of operators:
  len     dev_gaps/len_mutate.py's field growth (its DELTAS), on the first client payload;
  pad     append 1, 4 or 16 zero bytes to the first client payload;
  splice  the prefix of seed a up to 25/50/75% of its first client payload + the suffix of seed b from the same offset (a != b, both
          seeds of the same gap; a one-seed gap gets no splice).
A candidate is KEPT only if (a) the BASE build (the unmodified pinned tree) identifies it as its seed's own supplied label and (b) the
loop's own build (d0) does NOT answer that label for it (its behaviour changes under replay). (a) only validates the seed's supplied
label; it is the knockout's answer key, so a result is "oracle-labelled acquisition (R)", never "the loop acquired".
Variant A writes the kept rows with the seed's supplied label; variant B writes the same rows unlabelled.
The kept rows are OBSERVATION ONLY: a second M1 + triage pass on corpus + kept rows is recorded; admission, ordering and stopping never
see them, and the rows never enter the supplied traffic, the holdout or any gate path (they live in the run's own floor1/ dir).
The operators were developed on these dev sets (D6 caveat); none is added after results.

  python3 -B run/floor_acquire.py --self-test"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from adapter.protocol import frames as FR, observe as OB   # noqa: E402
from dev_gaps import len_mutate as LM   # noqa: E402

FLOOR = 8
PADS = (1, 4, 16)
CUTS = (0.25, 0.5, 0.75)
CAP_PER_SEED, CAP_PER_GAP, CAP_PER_RUN, KEEP_PER_GAP = 64, 512, 2048, 24   # fixed in the plan before any result
MAX_INDEP_SEEDS = 8   # PR F: independent seeds per gap (fixed before any result)
PROVENANCE = "generated:floor1"
REFUSED = ("_h.jsonl", "holdout", "task_source_sealed_7c3e", "m5_selection_sealed_2b9d", "baseline_prompts_fadbd58b34ae",
           "/srv/edv0", "research/evo/gate")


def refuse_path(p):
    s = os.path.abspath(p)
    bad = [r for r in REFUSED if r in s or r in os.path.basename(p)]
    if bad:
        raise ValueError("floor_acquire refuses %s (%s)" % (p, bad[0]))


def _first_c(data):
    dec = FR.decode(data)
    if not dec:
        return None
    tr, port, recs = dec
    for k, (d, p) in enumerate(recs):
        if d == "C" and p:
            return tr, port, recs, k
    return None


def _with_c(parts, payload):
    tr, port, recs, k = parts
    recs = list(recs)
    recs[k] = ("C", payload)
    if tr == "udp" and len(payload) > 0xFFFF:
        return None
    return FR.encode(tr, recs, port)


def candidates(seeds):
    """seeds: [(seed_id, evo-input bytes)] of ONE gap, sorted. -> [(seed_id, op, param, bytes)], deterministic, capped."""
    out, seen = [], set(b for _, b in seeds)
    parsed = [(sid, _first_c(b)) for sid, b in seeds]
    parsed = [(sid, p) for sid, p in parsed if p]
    for sid, p in parsed:
        n0 = len(out)
        pay = p[2][p[3]][1]
        props = [("len", "%d+%d@%d" % (f[1], d, f[0]), m) for f, d, m in LM.mutants(pay)]
        props += [("pad", str(n), pay + bytes(n)) for n in PADS]
        for sid_b, pb in parsed:
            if sid_b == sid:
                continue
            payb = pb[2][pb[3]][1]
            for c in CUTS:
                o = int(len(pay) * c)
                if 0 < o < len(payb):
                    props.append(("splice", "%s@%g" % (sid_b, c), pay[:o] + payb[o:]))
        for op, prm, newpay in props:
            if len(out) - n0 >= CAP_PER_SEED or len(out) >= CAP_PER_GAP:
                break
            b = _with_c(p, newpay)
            if b is None or b in seen:
                continue
            seen.add(b)
            out.append((sid, op, prm, b))
    return out


def keep(cands, label_of, proj_base, proj_d0):
    """label_of: seed_id -> the seed's supplied expected family. Kept iff base answers it (a) and d0 does not (b)."""
    kept = []
    for cid, (sid, op, prm, b) in cands:
        exp = label_of.get(sid)
        if not exp:
            continue
        if OB.classify(proj_base.get(cid, "!error"), exp, True) != "correct":
            continue
        if OB.classify(proj_d0.get(cid, "!error"), exp, True) == "correct":
            continue
        kept.append((cid, sid, op, prm, b))
        if len(kept) >= KEEP_PER_GAP:
            break
    return kept


def cid_of(b):
    return "fl1-" + hashlib.sha256(b).hexdigest()[:12]


def seed_rows(ad, traffic_path, gap_ids):
    """The traffic rows behind a gap's inputs, read ONLY from traffic_path, dev split, labelled, no session options."""
    refuse_path(traffic_path)
    want = {}
    for iid in gap_ids:
        for src in (ad.by_id.get(iid) or {}).get("sources") or []:
            f, _, rid = src.partition(":")
            if f == os.path.basename(traffic_path):
                want[rid] = iid
    rows = {}
    with open(traffic_path) as f:
        for x in f:
            if x.strip():
                r = json.loads(x)
                if r.get("input_id") in want:
                    if r.get("split") != "dev":
                        raise ValueError("floor_acquire: seed row %s is not dev split" % r.get("input_id"))
                    rows[want[r["input_id"]]] = r
    return {iid: r for iid, r in rows.items() if not r.get("replay_options") and (ad.by_id.get(iid) or {}).get("labelled")}


def independent_pool(ad, gap_ids, cap=MAX_INDEP_SEEDS):
    """PR F (CF condition, 6 Dec): the seeds a gap may count generated rows from are DISJOINT from the gap's own inputs. Pool =
    labelled dev inputs outside the gap whose supplied expected label is one of the gap's own seed labels, sorted by id, first cap."""
    own = set(gap_ids)
    labels = {(ad.by_id.get(i) or {}).get("expected") for i in own if (ad.by_id.get(i) or {}).get("labelled")} - {None, ""}
    pool = sorted(i for i, m in ad.by_id.items() if i not in own and m.get("labelled") and m.get("expected") in labels)
    return pool[:cap]


def acquire(ad, base_artifact, gaps, traffic_path, outdir, variant="A", floor=FLOOR, independent=False):
    """Generate + keep for every gap under the floor; write outdir/floor1_rows.jsonl. Returns (path or None, record).
    independent=True (opt-in, default off): generate ONLY from seeds disjoint from the gap's own inputs (independent_pool), so the
    generated rows that join the gap's cluster never derive from its own seeds; the keep rule is unchanged."""
    assert variant in ("A", "B")
    if getattr(ad, "m1_arm", None) == "R-none":
        raise ValueError("floor_acquire runs in the supplied arm only (m1_arm R-label); the withheld arm has no label to validate")
    refuse_path(outdir)
    os.makedirs(outdir, exist_ok=True)
    d0 = ad.current_build()
    under = [g for g in gaps if len([i for i in ((g.get("input_cluster") or {}).get("input_ids") or []) if i in ad.by_id]) < floor]
    rec = {"variant": variant, "floor": floor, **({"independent_seeds": True} if independent else {}), "caps": [CAP_PER_SEED, CAP_PER_GAP, CAP_PER_RUN, KEEP_PER_GAP], "gaps": [],
           "traffic_sha256": hashlib.sha256(open(traffic_path, "rb").read()).hexdigest(), "replays": 0, "cap_hit": False,
           "knowledge": "R, oracle-labelled acquisition (base build validates the seed's supplied label)"}
    rows, total = [], 0
    for g in sorted(under, key=lambda g: g.get("gap_id") or ""):
        ids = sorted((g.get("input_cluster") or {}).get("input_ids") or [])
        own_srows = seed_rows(ad, traffic_path, ids)
        pool = independent_pool(ad, ids) if independent else []
        srows = seed_rows(ad, traffic_path, pool) if independent else own_srows
        seeds = [(iid, ad._input_bytes(iid)) for iid in sorted(srows)]
        cands = candidates(seeds)
        if total + len(cands) > CAP_PER_RUN:
            cands, rec["cap_hit"] = cands[:max(CAP_PER_RUN - total, 0)], True
        total += len(cands)
        items = [(cid_of(b), b) for _, _, _, b in cands]
        pb = OB.project_bytes(base_artifact, items) if items else {}
        pd = OB.project_bytes(d0, items) if items else {}
        rec["replays"] += 2 * len(items)
        kept = keep([(cid_of(c[3]), c) for c in cands], {i: ad.by_id[i]["expected"] for i in srows}, pb, pd)
        ops = {}
        for cid, sid, op, prm, b in kept:
            ops[op] = ops.get(op, 0) + 1
            parts = _first_c(b)
            src = srows[sid]
            row = {"input_id": cid, "transport": parts[0], "hex": parts[2][parts[3]][1].hex(), "split": "dev", "provenance": PROVENANCE,
                   "source": "floor1 %s %s from %s" % (op, prm, src.get("input_id")), "family_case": False}
            if len([1 for d, _ in parts[2] if d == "C"]) != 1 or parts[1]:
                row["records"] = [[d, p.hex()] for d, p in parts[2]]
                if parts[1]:
                    row["server_port"] = parts[1]
            if variant == "A":
                row["label"] = src.get("label")
            rows.append(row)
        gr = {"gap_id": g.get("gap_id"), "n": len(ids), "seeds": len(seeds), "candidates": len(cands), "kept": len(kept), "kept_by_op": ops}
        if independent:
            gr.update(independent_pool=len(pool), disjoint_from_own=not (set(srows) & set(ids)))
        rec["gaps"].append(gr)
    if not rows:
        return None, rec
    path = os.path.join(outdir, "floor1_rows_%s.jsonl" % variant)
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    rec["rows"] = len(rows)
    rec["rows_sha256"] = hashlib.sha256(open(path, "rb").read()).hexdigest()
    return path, rec


def self_test():
    import tempfile
    t = FR.encode("tcp", [("C", b"\x00\x00\x00\x04abcd")])
    u = FR.encode("tcp", [("C", b"\x00\x00\x00\x04wxyz")])
    c1 = candidates([("s1", t), ("s2", u)])
    c2 = candidates([("s1", t), ("s2", u)])
    assert c1 == c2 and c1, "deterministic and non-empty"
    assert {op for _, op, _, _ in c1} == {"len", "pad", "splice"}
    assert all(b not in (t, u) for *_, b in c1) and len(set(b for *_, b in c1)) == len(c1)
    assert not [1 for _, op, _, _ in candidates([("s1", t)]) if op == "splice"], "a one-seed gap gets no splice"
    many = candidates([("s%02d" % i, FR.encode("tcp", [("C", bytes([i]) * 40 + b"\x00\x00\x00\x08" + bytes(8))])) for i in range(20)])
    from collections import Counter
    assert len(many) <= CAP_PER_GAP and max(Counter(s for s, *_ in many).values()) <= CAP_PER_SEED
    # keep rule: (a) base answers the seed's label, (b) d0 does not
    cs = [("k1", ("s1", "pad", "1", t)), ("k2", ("s1", "pad", "4", t)), ("k3", ("s1", "pad", "16", t))]
    pb = {"k1": "identified foo", "k2": "identified foo", "k3": "unknown"}
    pd = {"k1": "unknown", "k2": "identified foo", "k3": "unknown"}
    assert [k[0] for k in keep(cs, {"s1": "foo"}, pb, pd)] == ["k1"]
    assert keep(cs, {}, pb, pd) == [], "an unlabelled seed gives nothing"
    for bad in ("/x/dk2_h.jsonl", "/x/traffic_holdout.jsonl", "/mnt/x/task_source_sealed_7c3e/a.jsonl", "/srv/edv0/spool"):
        try:
            refuse_path(bad)
            raise AssertionError("not refused: " + bad)
        except ValueError:
            pass
    refuse_path("/x/dk2.jsonl")
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "dk.jsonl")
        with open(p, "w") as f:
            f.write(json.dumps({"input_id": "a", "split": "holdout", "label": "foo", "hex": "00"}) + "\n")

        class Ad:
            by_id = {"i1": {"sources": ["dk.jsonl:a"], "labelled": True, "expected": "foo"}}
        try:
            seed_rows(Ad(), p, ["i1"])
            raise AssertionError("a holdout seed row was not refused")
        except ValueError:
            pass

        class AdN:
            m1_arm = "R-none"
        try:
            acquire(AdN(), None, [], p, d)
            raise AssertionError("R-none not refused")
        except ValueError:
            pass
    class AdI:
        by_id = {"a": {"labelled": True, "expected": "foo"}, "b": {"labelled": True, "expected": "foo"}, "c": {"labelled": True, "expected": "bar"},
                 "d": {"labelled": False, "expected": "foo"}, "e": {"labelled": True, "expected": "foo"}}
    assert independent_pool(AdI(), ["a"]) == ["b", "e"], "same label, labelled, never the gap's own inputs"
    assert independent_pool(AdI(), ["a"], cap=1) == ["b"] and independent_pool(AdI(), ["c"]) == []
    print("self-test ok: operators, determinism, caps, keep rule, path refusals, holdout seed refusal, R-none refusal")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        sys.exit(__doc__)
