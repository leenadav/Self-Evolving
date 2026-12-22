#!/usr/bin/env python3
"""LSK-1 driver: every arm and control of LSK-1 RULE rev 1.8 (edv0/phase2/lsk1/PLAN.md 332fcd91) with errata E1 (PLAN_ERRATA.md rev 1 bcf926b3) in ONE invocation
(dev only, NEVER COUNTED, SEL-DESIGN only). Rule transforms: lsk_hook.py.

The rows, folds, priors and picks are those of the fable-b0 design run b0_design_v3 (fable_b0.py 772bf462 on fable_dev
67d1ed8, pinned by result.json db863937 and the .py tree sha; result.json d7127776): for each of the 15 SEL-DESIGN families the balanced pick is read from that result, the
outer fold rules are rebuilt once with fable_dev's own learner, and every arm is that same rule transformed. Arm b0 must
reproduce P4's balanced outer numbers on every family (through fable_dev's own B.cv and through this driver's scorer),
otherwise the run is VOID. fable_b0.py itself is not changed by LSK-1.

Arms (ids): b0; G (LSK-G: G1-G4); G-G1, G-G2, G-G3, G-G4 (LSK-G minus one item); VW, VC (LSK-V WIDEN, CLOSED);
GVW, GVC (LSK-G + LSK-V). Controls (for VW, VC, GVW, GVC; K draws each, seeds of RULE §4): locrand (i), derange (ii),
random (iii). Families without a vocabulary file get no V item in any V arm or control (their own column). On every
design row, b0 <= VW, VC <= VW, G <= GVW and GVC <= GVW (accepted rows), for the real vocabulary and every control draw,
else VOID. The pool is fork-based (state is set before the fork), stated by multiprocessing.get_context("fork").

  count  label-free opportunity counts: per arm and per control draw, the design rows (any label) whose decision differs
         from b0, plus item coverage. No TP / FP is computed. RULE §4: goes to the CF and red team before any scoring.
  run    the scores (TP of 189, '!' FP, other FP, per family), coverage and supplied-fold counts. Needs --count (the
         count-mode output of the same code, inputs, manifest and K); an arm with fewer than 6 pooled opportunity rows
         is NOT EXERCISED and not scored (its control draws are not scored either; draws are never gated one by one).
         `run --arms b0` alone (the reproduction check) needs no count.
  derangements  writes the control (ii) mappings for the KH to ledger before the run (no score, no rule).

  python3 lsk_run.py count|run --fable-dev DIR --design-traffic F --b0-result F --out NEW [--arms b0,G,...]
         [--vocab-dir DIR --manifest FILE] [--controls 20] [--procs 4] [--count COUNT.json]
  python3 lsk_run.py derangements --vocab-dir DIR --manifest FILE --out NEW [--controls 20]
"""
import argparse
import hashlib
import json
import multiprocessing
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lsk_hook as H  # noqa: E402

SEL_FINAL = ("0fb4af4a", "31e14d41", "f718933d", "1f744acf", "30bc3e44", "a478b456", "d3793acf")
SEL_DESIGN = ("0a12656f", "14df4932", "27db8e2f", "5804d612", "5a7b3d41", "6609654b", "878b041a", "9a881b9b", "a0680e7d",
              "ba7bfb15", "cbe2275d", "d6f84577", "dcc94faf", "f07ca109", "fa10610a")
DESIGN_SHA = "115086d6ffbfd16bc98ba0ca348d323d2eca0d5b278c47954c62fe9dd62fafd9"
B0_DESIGN_SHA = "d71277764d8eed059f55f7baaef35d6e5436c390ec16ef60e1598c6fba144e5c"
FABLE_DEV_RESULT_SHA = "db86393737e82d1bd26ed47d5c707ee0d739a80063747b2b08d228e7426baff6"
FABLE_DEV_TREE_SHA = "ef39169d4c707cbbc925bf12b73bcadb750c871685ead4bc058892f0920545c6"   # sorted "name sha" lines of fable_dev/*.py at 67d1ed8e
PLAN_SHA = "332fcd9156fc26ba82e04d9a97ac3d7e514aee4d9f22b01a07381946bc0a45b5"   # LSK-1 RULE rev 1.8 (PLAN.md 332fcd91)
ERRATA_SHA = "bcf926b3680b4f0b469b9c47f67563c487eee8027f3643aee9f2f93db81e54bf"   # PLAN_ERRATA.md rev 1 (E1: kif touch spans; later errata revs keep E1)
MIN_OPPORTUNITY = 6                                                  # RULE §4: fewer = NOT EXERCISED, not scored
POINT = "balanced"
KEYS = ("tp", "n", "fpb", "nb", "fpo", "no", "fpb_own", "units", "abst")
G_ARMS = {"G": (), "G-G1": ("G1",), "G-G2": ("G2",), "G-G3": ("G3",), "G-G4": ("G4",)}
V_ARMS = {"VW": (False, "widen"), "VC": (False, "closed"), "GVW": (True, "widen"), "GVC": (True, "closed")}
ALL_ARMS = ("b0",) + tuple(G_ARMS) + tuple(V_ARMS)
CONTROLS = ("locrand", "derange", "random")

_W = {}


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def tree_sha(d):
    """sha256 of the sorted lines "<name> <sha256>" of the top-level .py files of d (the learner code)."""
    lines = "".join("%s %s\n" % (n, sha(os.path.join(d, n))) for n in sorted(os.listdir(d)) if n.endswith(".py"))
    return hashlib.sha256(lines.encode()).hexdigest()


def tok(label):
    return hashlib.sha256(label.encode()).hexdigest()[:8]


def load_vocab(vocab_dir, manifest):
    """{token: items} for the files in vocab_dir, each checked; manifest sha256 returned. A file for a token outside the
    15 SEL-DESIGN families VOIDs the run (RULE §1)."""
    msha = sha(manifest)
    out = {}
    for name in sorted(os.listdir(vocab_dir)):
        if not name.endswith(".json"):
            continue
        t = name[:-5]
        if t not in SEL_DESIGN:
            raise SystemExit("vocabulary file for %s, which is not a SEL-DESIGN family: VOID" % t)
        with open(os.path.join(vocab_dir, name), "rb") as f:
            out[t] = H.check_vocab(json.loads(f.read()), t)
    return out, msha


def control_sets(vocab, msha, k_max):
    """{(control, k): (vocab variant, extra)} for k in 0..k_max-1."""
    out = {}
    for k in range(k_max):
        out[("locrand", k)] = (H.control_locrand(vocab, msha, k), None)
        v, mapping = H.control_derange(vocab, msha, k)
        out[("derange", k)] = (v, mapping)
        out[("random", k)] = (H.control_random(vocab, msha, k), None)
    return out


def setup(fable_dev, traffic):
    sys.path.insert(0, fable_dev)
    import fdata
    import harness
    import nested
    import core
    import m_text
    fdata.TARGET_TOKENS = list(SEL_DESIGN)
    harness.TARGET_TOKENS = list(SEL_DESIGN)
    B = harness.Bench(traffic, check_sha=False)
    nested._W["B"], nested._W["E"] = B, {}
    H.register(core, m_text)
    return B, nested


def fold_rules(B, nested, F, cfg):
    """fable-b0's outer fold rules for F at cfg, with each fold's training positives [(unit, msg)] and test mask.
    Asserts the fold check: no row of the scored fold is a training row."""
    from core import bits
    from fdata import FOLDS
    e, c, t, u = cfg
    E = nested.engine(e)
    prior = E.prior(exclude=(F,), removed=B.related(F))
    learner = nested.make_learner(E, t, c, u)
    out = []
    for k in range(FOLDS):
        task, test = B.task(F, k, 0, prior)
        check_fold(task, test)
        rule = learner(task) if task.pos else []
        pos = [(task.unit[i], task.U.msgs[i]) for i in bits(task.pos)]
        out.append((rule, pos, test))
    return out, prior


def check_fold(task, test):
    """RULE §3.3 fold check: 'observed' (task.pos) and every training row are outside the scored fold."""
    if task.pos & test or task.train & test or task.pos & ~task.train:
        raise AssertionError("fold check: a row of the scored fold is in the training rows")


def score(B, F, rules, tests):
    """B.cv's counts for fixed fold rules (same formulas as harness.Bench.cv)."""
    from core import bits
    posm = B.label_mask[F]
    rel = B.related(F)
    r = dict.fromkeys(KEYS, 0)
    masks = []
    for rule, test in zip(rules, tests):
        m = B.U.rule_mask(rule, test) if rule else 0
        masks.append(m)
        tpos, tb, to = test & posm, test & B.bang, test & ~B.bang & ~posm
        r["tp"] += (m & tpos).bit_count()
        r["n"] += tpos.bit_count()
        r["fpb"] += (m & tb).bit_count()
        r["nb"] += tb.bit_count()
        r["fpo"] += (m & to).bit_count()
        r["no"] += to.bit_count()
        r["fpb_own"] += (m & tb & rel).bit_count()
        r["abst"] += 0 if rule else 1
    r["units"] = len({B.unit[i] for i in bits(posm)})
    return r, masks


def masks_only(B, rules, tests):
    return [B.U.rule_mask(rule, test) if rule else 0 for rule, test in zip(rules, tests)]


def transformed(base, arm, items):
    """Fold rules of `arm` from the base fold rules; returns (rules, summed transform stats, supplied fold count)."""
    if arm == "b0":
        return [r for r, _, _ in base], {}, 0
    g = arm in G_ARMS or (arm in V_ARMS and V_ARMS[arm][0])
    skip = G_ARMS.get(arm, ())
    vmode = V_ARMS[arm][1] if arm in V_ARMS else None
    rules, stats, sup = [], {}, 0
    for rule, pos, _ in base:
        new = []
        for conj in rule:
            c2, st = H.transform(conj, pos, g=g, g_skip=skip, v_items=items if vmode else None, v_mode=vmode)
            new.append(c2)
            for key, val in st.items():
                stats[key] = stats.get(key, 0) + val
        sup += any(H.is_supplied(c) for c in new)
        rules.append(new)
    return rules, stats, sup


def family_job(fi):
    B, nested, mode = _W["B"], _W["nested"], _W["mode"]
    F = B.targets[fi]
    ft = tok(F)
    cfg = tuple(_W["picks"][ft])
    base, prior = fold_rules(B, nested, F, cfg)
    tests = [t for _, _, t in base]
    res = {"family": ft, "arms": {}, "controls": {}, "void": []}
    b0_rules = [r for r, _, _ in base]
    b0_masks = masks_only(B, b0_rules, tests)
    if mode == "run":
        s0, _ = score(B, F, b0_rules, tests)
        cv = nested.slim(B.cv(F, nested.make_learner(nested.engine(cfg[0]), cfg[2], cfg[1], cfg[3]), removed=0, ctx=prior))
        p4 = {k: _W["p4_outer"][ft][k] for k in KEYS}
        if s0 != p4 or cv != p4:
            res["void"].append("b0 not reproduced for %s" % ft)

    masks = {("b0", ""): b0_masks}

    def one(arm, items, key=""):
        rules, stats, sup = transformed(base, arm, items)
        out = {"coverage": stats, "folds_supplied": sup, "folds": len(rules)}
        if mode == "count" or arm in _W["not_exercised"]:
            ms = masks_only(B, rules, tests)
            if mode == "run":
                out["not_exercised"] = True
        else:
            out["score"], ms = score(B, F, rules, tests)
        out["opportunity_rows"] = sum((a ^ b).bit_count() for a, b in zip(ms, b0_masks))
        masks[(arm, key)] = ms
        return out

    vocab = _W["vocab"]
    for arm in _W["arms"]:
        items = vocab.get(ft) if arm in V_ARMS else None
        if arm in V_ARMS and items is None:
            res["arms"][arm] = {"no_vocab": True}
            continue
        res["arms"][arm] = one(arm, items)
    for arm in [a for a in _W["arms"] if a in V_ARMS]:
        res["controls"][arm] = {}
        for (ctl, k), (variant, mapping) in sorted(_W["controls"].items()):
            items = variant.get(ft)
            key = "%s/%d" % (ctl, k)
            if items is None:
                res["controls"][arm][key] = {"no_vocab": True, "source": mapping.get(ft) if mapping else None}
                continue
            r = one(arm, items, key)
            if mapping:
                r["source"] = mapping.get(ft)
            if ft in vocab:
                r["value_share"] = H.value_share(vocab[ft], items)
            res["controls"][arm][key] = r
    res["void"] += order_violations(masks, ft)
    return res


ORDER = (("b0", "VW", "WIDEN accepts a superset of b0"), ("VC", "VW", "CLOSED accepts a subset of WIDEN"),
         ("G", "GVW", "G+V WIDEN accepts a superset of G"), ("GVC", "GVW", "G+V CLOSED accepts a subset of G+V WIDEN"))


def order_violations(masks, ft):
    """RULE §3.3 post-build order, checked on every design row (each row is in one outer test fold) for the real
    vocabulary and for every control draw: for each (sub, sup) pair present, sub's accepted rows are a subset of sup's.
    b0 and G have no control draws, so a draw is compared with them directly. Any violation VOIDs the run."""
    out = []
    for sub, sup, what in ORDER:
        for (arm, key), big in sorted(masks.items()):
            if arm != sup:
                continue
            small = masks.get((sub, "" if sub in ("b0", "G") else key))
            if small is not None and any(a & ~b for a, b in zip(small, big)):
                out.append("%s: %s violated (%s)" % (ft, what, key or "real vocabulary"))
    return out


def check_count(path, pins, arms):
    """RULE §4: scoring needs the label-free count made first by the same code, inputs, manifest and controls. Returns
    (arms with fewer than MIN_OPPORTUNITY pooled opportunity rows: NOT EXERCISED, not scored; the count file's sha).
    Control draws are reported, never gated."""
    if not path:
        raise SystemExit("run needs --count COUNT.json from count mode (RULE §4: counts first): refused")
    with open(path) as f:
        c = json.load(f)
    if c.get("mode") != "count" or c.get("void"):
        raise SystemExit("--count is not a clean count-mode output: refused")
    diff = sorted(k for k in pins if c.get("pins", {}).get(k) != pins[k])
    if diff:
        raise SystemExit("--count was made with other %s: refused" % diff)
    missing = [x for x in arms if x != "b0" and x not in c["summary"]["arms"]]
    if missing:
        raise SystemExit("--count has no opportunity count for %s: refused" % missing)
    low = {x for x in arms if x != "b0" and c["summary"]["arms"][x].get("opportunity_rows", 0) < MIN_OPPORTUNITY}
    return low, sha(path)


def pooled(fams, path):
    s = {}
    for f in fams.values():
        node = f
        for p in path:
            node = node.get(p, {}) if isinstance(node, dict) else {}
        if not node or node.get("no_vocab"):
            continue
        for k, v in (node.get("score") or {}).items():
            s[k] = s.get(k, 0) + v
        s["opportunity_rows"] = s.get("opportunity_rows", 0) + node.get("opportunity_rows", 0)
        s["folds_supplied"] = s.get("folds_supplied", 0) + node.get("folds_supplied", 0)
        if "score" in node:
            sc = node["score"]
            s["fam_090_0fp"] = s.get("fam_090_0fp", 0) + int(bool(sc["n"]) and sc["tp"] >= 0.9 * sc["n"]
                                                             and not sc["fpb"] and not sc["fpo"])
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("count", "run", "derangements"))
    for k in ("--fable-dev", "--design-traffic", "--b0-result", "--vocab-dir", "--manifest", "--count"):
        ap.add_argument(k)
    ap.add_argument("--out", required=True)
    ap.add_argument("--arms", default=None)
    ap.add_argument("--controls", type=int, default=20)
    ap.add_argument("--procs", type=int, default=min(4, os.cpu_count() or 1))
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit("--out %s already exists (RULE §4: one run, new directory): refused" % a.out)
    if bool(a.vocab_dir) != bool(a.manifest):
        raise SystemExit("--vocab-dir and --manifest go together: refused")
    vocab, msha = load_vocab(a.vocab_dir, a.manifest) if a.vocab_dir else ({}, None)
    if a.mode == "derangements":
        if not vocab:
            raise SystemExit("derangements need --vocab-dir and --manifest: refused")
        os.makedirs(a.out)
        maps = {str(k): H.control_derange(vocab, msha, k)[1] for k in range(a.controls)}
        distinct = len({json.dumps(m, sort_keys=True) for m in maps.values()})
        path = os.path.join(a.out, "derangements.json")
        with open(path, "w") as f:
            json.dump({"manifest_sha256": msha, "draws": maps, "distinct": distinct,
                       "kinds": {t: H.file_kind(v) for t, v in sorted(vocab.items())}}, f, indent=1, sort_keys=True)
        print(json.dumps({"derangements": path, "sha256": sha(path), "distinct": distinct}))
        return 0
    arms = tuple(a.arms.split(",")) if a.arms else (ALL_ARMS if vocab else ("b0",) + tuple(G_ARMS))
    bad = [x for x in arms if x not in ALL_ARMS]
    if bad:
        raise SystemExit("unknown arm(s) %s: refused" % bad)
    if any(x in V_ARMS for x in arms) and not vocab:
        raise SystemExit("an LSK-V arm needs --vocab-dir and --manifest: refused")
    if not a.fable_dev or not a.design_traffic or not a.b0_result:
        raise SystemExit("count/run need --fable-dev, --design-traffic and --b0-result: refused")
    if sha(a.design_traffic) != DESIGN_SHA or sha(a.b0_result) != B0_DESIGN_SHA:
        raise SystemExit("design traffic or b0 result sha mismatch: refused")
    fable_dev = os.path.abspath(a.fable_dev)
    if sha(os.path.join(fable_dev, "result.json")) != FABLE_DEV_RESULT_SHA or tree_sha(fable_dev) != FABLE_DEV_TREE_SHA:
        raise SystemExit("fable_dev is not the pinned tree (result.json or .py tree sha): refused")
    pins = {"design_traffic_sha256": DESIGN_SHA, "b0_result_sha256": B0_DESIGN_SHA,
            "fable_dev_result_sha256": FABLE_DEV_RESULT_SHA, "fable_dev_tree_sha256": FABLE_DEV_TREE_SHA,
            "plan_sha256": PLAN_SHA, "errata_sha256": ERRATA_SHA, "manifest_sha256": msha,
            "lsk_hook_sha256": sha(os.path.join(HERE, "lsk_hook.py")),
            "lsk_run_sha256": sha(os.path.abspath(__file__)),
            "controls_k": a.controls if vocab and any(x in V_ARMS for x in arms) else 0}
    not_exercised, count_sha = set(), None
    if a.mode == "run" and arms != ("b0",):
        not_exercised, count_sha = check_count(a.count, pins, arms)
    elif a.count:
        raise SystemExit("--count goes with run mode on arms other than b0 alone: refused")
    with open(a.b0_result) as f:
        b0 = json.load(f)["conservative"]["result"]
    os.makedirs(a.out)
    t0 = time.time()
    B, nested = setup(fable_dev, a.design_traffic)
    if any(tok(x) in SEL_FINAL for x in B.data.labels):
        raise SystemExit("a SEL-FINAL label is in the design traffic: refused")
    controls = control_sets(vocab, msha, pins["controls_k"]) if pins["controls_k"] else {}
    _W.update(B=B, nested=nested, mode=a.mode, picks=b0["picks"][POINT], p4_outer=b0["outer"][POINT], arms=arms,
              vocab=vocab, controls=controls, not_exercised=not_exercised)
    jobs = list(range(len(B.targets)))
    if a.procs > 1:
        with multiprocessing.get_context("fork").Pool(a.procs) as pool:
            fams = pool.map(family_job, jobs, chunksize=1)
    else:
        fams = [family_job(i) for i in jobs]
    by = {f["family"]: f for f in fams}
    void = [v for f in fams for v in f["void"]]
    summary = {"arms": {arm: pooled(by, ("arms", arm)) for arm in arms}, "controls": {},
               "not_exercised": sorted(not_exercised)}
    if vocab:   # RULE §5: the LSK-V routes compare on the covered families, so b0 is pooled on them too
        summary["b0_on_covered"] = pooled({f: v for f, v in by.items() if f in vocab}, ("arms", "b0"))
    for arm in [x for x in arms if x in V_ARMS]:
        summary["controls"][arm] = {key: pooled(by, ("controls", arm, key)) for key in
                                    sorted({"%s/%d" % ck for ck in controls})}
    out = {"mode": a.mode, "point": POINT, "arms": list(arms), "families": by, "summary": summary, "void": void,
           "no_vocab_families": sorted(set(SEL_DESIGN) - set(vocab)) if vocab else None,
           "pins": dict(pins, count_sha256=count_sha),
           "status": "dev, SELECTED-ON (SEL-DESIGN), SUPPLIED (LSK-1), NOT COUNTED"}
    path = os.path.join(a.out, "lsk_%s.json" % a.mode)
    with open(path, "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    line = {"mode": a.mode, "output_sha256": sha(path), "seconds": round(time.time() - t0), "void": void,
            "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    line.update(out["pins"])
    with open(os.path.join(a.out, "manifest.jsonl"), "a") as f:
        f.write(json.dumps(line, sort_keys=True) + "\n")
    print(json.dumps({"mode": a.mode, "output_sha256": line["output_sha256"], "seconds": line["seconds"], "void": void}))
    return 1 if void else 0


if __name__ == "__main__":
    sys.exit(main())
