#!/usr/bin/env python3
"""XFER-2 harness, one command per new labelled source (NEXTSRC-XFER). DEV ONLY, NOT COUNTED.

  python3 -B reuse.py count --config CONFIG.json --out DIR      S0, S-shift and opportunity stops + decision (label-free
                                                                 w.r.t. held-out hits); writes DIR/count.json,
                                                                 DIR/manifest.json, DIR/SHA256SUMS
  python3 -B reuse.py run --config CONFIG.json --out DIR --count DIR0/count.json --cf-ok TIME --rt-ok TIME
                                                                 the one design run (arm, 20 permuted-label controls,
                                                                 seeded null, gate), only after count said RUN
  python3 -B reuse.py --self-test                                fixed-seed synthetic checks (no project data)

The arm is arm.py (a standard-library port of the pinned XFER-2 arm, project files synth_b/xfer2/code/xfer2.py e591653f,
arm RULE rev 6 cf27e319). CONFIG names every input with its sha256 (see REUSE.md). Refusals: an input sha mismatch, an
existing --out, a SEL-FINAL family anywhere in the inputs, a cluster file whose stated count differs from its parse, a
source row whose class is not kept-!/kept-valid being used, a kept-! row whose attributed family is not its family.
No row id or payload is written; families appear as sha8 tokens. Python 3.9 syntax, standard library only.
"""
import argparse
import functools
import hashlib
import json
import os
import platform
import random
import re
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arm  # noqa: E402

# SPLIT rev 2.1 SEL-FINAL families: always refused, whatever the config says (SYNTH-B's FINAL pass is unspent).
SEL_FINAL_FLOOR = ("0fb4af4a", "31e14d41", "f718933d", "1f744acf", "30bc3e44", "a478b456", "d3793acf")
KEPT_BANG, KEPT_VALID = "kept-!", "kept-valid"
INPUTS = ("design_traffic", "b0_result", "source", "clusters", "seeds")


def _text(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ------------------------------------------------------------------------------------------------------------- inputs
def load_config(path):
    cfg = json.loads(_text(path))
    for k in INPUTS:
        e = cfg.get(k)
        if not isinstance(e, dict) or not e.get("path") or not e.get("sha256"):
            raise SystemExit("config: %s needs path and sha256: refused" % k)
        if not sha(e["path"]).startswith(e["sha256"]) or len(e["sha256"]) < 8:
            raise SystemExit("config: %s sha mismatch: refused" % k)
    for k in ("fable_dev", "rule_sha", "sel_design"):
        if not cfg.get(k):
            raise SystemExit("config: %s missing: refused" % k)
    final = set(SEL_FINAL_FLOOR) | set(cfg.get("sel_final") or ())
    if final & set(cfg["sel_design"]):
        raise SystemExit("config: a SEL-FINAL family is listed as a design family: refused")
    cfg["_final"] = final
    cfg.setdefault("point", "balanced")
    check_bars(cfg.get("gate"))
    cfg["_config_sha256"] = sha(path)
    cfg["_fable_dev_tree"] = tree_hash(cfg["fable_dev"])
    return cfg


def tree_hash(d):
    """content hash of a code tree: sha256 over the sorted 'relative-path sha256' lines of its .py files"""
    lines = []
    for root, dirs, files in os.walk(d):
        dirs[:] = sorted(x for x in dirs if x != "__pycache__")
        for n in sorted(files):
            if n.endswith(".py"):
                fp = os.path.join(root, n)
                lines.append("%s %s" % (os.path.relpath(fp, d), sha(fp)))
    if not lines:
        raise SystemExit("fable_dev holds no .py files: refused")
    return hashlib.sha256("\n".join(sorted(lines)).encode()).hexdigest()


def parse_clusters(text):
    """KH DATA3_CLUSTERS.md format: under '## Clusters (N clusters ...)', lines '- pair N: tok, tok' / '- <name>: tok, ...'
    (one cluster each) and '- singletons: tok, ...' (each its own cluster). Refuses a token placed twice and a stated N
    that differs from the parse (or is missing)."""
    cl, on, stated = {}, False, None
    for line in text.splitlines():
        s_ = line.strip()
        if s_.startswith("## "):
            on = s_.lower().startswith("## clusters")
            if on:
                mm = re.search(r"\((\d+) clusters", s_)
                stated = int(mm.group(1)) if mm else None
            continue
        if not on or not s_.startswith("- ") or ":" not in s_:
            continue
        name, rest = s_[2:].split(":", 1)
        toks = [t.strip(" `.") for t in rest.replace(",", " ").split()]
        toks = [t for t in toks if len(t) == 8 and all(c in "0123456789abcdef" for c in t)]
        single = name.strip().lower().startswith("singleton")
        for t in toks:
            if t in cl:
                raise SystemExit("family %s in two clusters: refused" % t)
            cl[t] = ("single-" + t) if single else name.strip()
    if stated is None or stated != len(set(cl.values())):
        raise SystemExit("cluster file states %s clusters but parses to %d: refused" % (stated, len(set(cl.values()))))
    return cl


def parse_seeds(text):
    nums = [int(x) for x in text.split("\n") if x.strip() and not x.startswith("#")]
    if len(nums) != 21:
        raise SystemExit("seeds file must hold 20 control seeds and 1 null seed")
    return nums[:20], nums[20]


def source_rows(path, final):
    """Source schema (REUSE.md): JSON lines with id (mutant_id or id), seed_label (or family), hex, class (data3_class or
    class), optional parent_id, unit, ref_family, ref_candidates. Rows of other classes are counted, never used."""
    rows, counts = [], {}
    for n, line in enumerate(_text(path).splitlines(), 1):
        if not line.strip():
            continue
        m = json.loads(line)
        fam = m.get("seed_label") or m.get("family")
        cls = m.get("data3_class") or m.get("class")
        rid = m.get("mutant_id") or m.get("id")
        if not fam or not rid or m.get("hex") is None:
            raise SystemExit("source line %d lacks id, family or hex: refused" % n)
        attrib = [x for x in [m.get("ref_family")] + list(m.get("ref_candidates") or []) if x]
        if arm.tok(fam) in final or any(arm.tok(x) in final for x in attrib):
            raise SystemExit("source line %d names a SEL-FINAL family: refused" % n)
        c = counts.setdefault(arm.tok(fam), {KEPT_BANG: 0, KEPT_VALID: 0, "other": 0})
        if cls not in (KEPT_BANG, KEPT_VALID):
            c["other"] += 1
            continue
        if cls == KEPT_BANG and "ref_family" in m and m["ref_family"] != fam:
            raise SystemExit("source line %d: kept-! whose attributed family is not its family: refused (K8)" % n)
        c[cls] += 1
        rows.append({"id": rid, "fam": fam, "x": bytes.fromhex(m["hex"]), "y": 1 if cls == KEPT_BANG else 0,
                     "parent": m.get("parent_id"), "unit": m.get("unit"), "attrib": attrib})
    return rows, counts


def setup_bench(fable_dev, traffic, targets):
    sys.path.insert(0, os.path.abspath(fable_dev))
    import fdata
    import harness
    import nested
    fdata.TARGET_TOKENS = list(targets)
    harness.TARGET_TOKENS = list(targets)
    B = harness.Bench(traffic, check_sha=False)
    nested._W["B"], nested._W["E"] = B, {}
    return B, nested


def build(cfg):
    """Items (real positives + source rows) and fable-b0 hits at cfg['point'] (no hit label read)."""
    final = cfg["_final"]
    B, nested = setup_bench(cfg["fable_dev"], cfg["design_traffic"]["path"], cfg["sel_design"])
    if any(arm.tok(lab) in final for lab in B.data.labels):
        raise SystemExit("a SEL-FINAL label is in the design traffic: refused")
    from core import bits
    fams = list(B.targets)
    by_tok = parse_clusters(_text(cfg["clusters"]["path"]))
    miss = [arm.tok(G) for G in fams if arm.tok(G) not in by_tok]
    if miss:
        raise SystemExit("cluster file does not place %s: refused" % ",".join(miss))
    clusters = {G: by_tok[arm.tok(G)] for G in fams}
    fam_rows = {F: [bytes(B.U.msgs[i]) for i in bits(B.related(F))] for F in fams}
    fam_units = {F: {B.unit[i] for i in bits(B.related(F))} for F in fams}
    pos_of = {G: list(bits(B.label_mask[G])) for G in fams}
    items = [arm.Item(bytes(B.U.msgs[i]), G, B.unit[i], "real", 0, label="r%d" % i) for G in fams for i in pos_of[G]]
    idx = {}
    for i in range(B.n):
        idx.setdefault((B.data.rows[i]["transport"], bytes(B.U.msgs[i])), i)
    id2row = {}
    for line in _text(cfg["design_traffic"]["path"]).splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if "input_id" in r:
            id2row[r["input_id"]] = idx.get((r["transport"], bytes.fromhex(r.get("hex") or "")))
    rows, counts = source_rows(cfg["source"]["path"], final)
    by_label = {G: G for G in fams}
    for r in rows:
        G = by_label.get(r["fam"])
        if G is None:
            raise SystemExit("source row with a family outside the design families: refused")
        if r["parent"] is not None:
            si = id2row.get(r["parent"])
            if si is None or si not in set(pos_of[G]):
                raise SystemExit("source row parent is not a positive row of its family: refused")
            unit, seed = B.unit[si], bytes(B.U.msgs[si])
        elif r["unit"] is not None:
            unit, seed = "src:" + str(r["unit"]), None
        else:
            raise SystemExit("source row has neither parent_id nor unit: refused")
        items.append(arm.Item(r["x"], G, unit, "mut", r["y"], seed=seed, label=r["id"] + "|" + "\x1f".join(r["attrib"])))
    a1 = {}
    for it in items:
        if it.kind == "mut":
            attrib = set(it.label.split("|", 1)[1].split("\x1f")) - {""}
            for F in fams:
                if it.fam != F and any(H in attrib for H in fams if clusters[H] == clusters[F]):
                    it.near.add(F)
                    a1[arm.tok(F)] = a1.get(arm.tok(F), 0) + 1
    arm.mark_near(items, fam_rows, fam_units)
    for it in items:
        P = [bytes(B.U.msgs[i]) for i in pos_of[it.fam] if B.unit[i] != it.unit]
        it.f = arm.feat(it.x, P) if P else None
    no_p = sum(1 for it in items if it.f is None)
    items = [it for it in items if it.f is not None]
    b0 = json.loads(_text(cfg["b0_result"]["path"]))["conservative"]["result"]
    hits = []
    for F in fams:
        e, c_, t_, u_ = b0["picks"][cfg["point"]][arm.tok(F)]
        E = nested.engine(e)
        prior = E.prior(exclude=(F,), removed=B.related(F))
        inner = nested.make_learner(E, t_, c_, u_)
        for k in range(5):
            task, test = B.task(F, k, 0, prior)
            rule = inner(task) if task.pos else []
            if not rule:
                continue
            P = [bytes(B.U.msgs[i]) for i in bits(task.pos)]
            for i in bits(B.U.rule_mask(rule, test)):
                hits.append({"F": F, "k": k, "i": i, "f": arm.feat(bytes(B.U.msgs[i]), P)})
    return {"B": B, "fams": fams, "clusters": clusters, "items": items, "hits": hits, "class_counts": counts,
            "no_p": no_p, "a1_drops": a1}


# ---------------------------------------------------------------------------------------------------------- run mode
def score(B, hits, vet):
    """labels are read only here (run mode); same counts and cell order as e591653f score()"""
    res = {"tp": 0, "bang": 0, "other": 0, "tp_lost": 0, "bang_removed": 0, "bang_removed_tp_cells": 0,
           "bang_removed_free_cells": 0, "groups_lost": 0, "per_family": {}}
    cells = {}
    for j, h in enumerate(hits):
        cells.setdefault((arm.tok(h["F"]), h["k"]), []).append(j)
    lost = set()
    for key in sorted(cells):
        js = cells[key]
        posm = B.label_mask[hits[js[0]]["F"]]
        tp_cell = any((posm >> hits[j]["i"]) & 1 for j in js)
        pf = res["per_family"].setdefault(key[0], {"tp": 0, "bang": 0, "other": 0, "tp_lost": 0, "bang_removed": 0})
        for j in js:
            i = hits[j]["i"]
            kind = "tp" if (posm >> i) & 1 else ("bang" if (B.bang >> i) & 1 else "other")
            if j in vet:
                if kind == "tp":
                    res["tp_lost"] += 1
                    pf["tp_lost"] += 1
                    lost.add(B.unit[i])
                elif kind == "bang":
                    res["bang_removed"] += 1
                    pf["bang_removed"] += 1
                    res["bang_removed_tp_cells" if tp_cell else "bang_removed_free_cells"] += 1
            else:
                res[kind] += 1
                pf[kind] += 1
    res["groups_lost"] = len(lost)
    return res


# DATA-3 RULE rev 3.2 §6.3 bars for the 15 SEL-DESIGN families against fable-b0 balanced (109 TP / 22 '!'). A new
# source with other families or another comparator needs its own RULE: put its bars under "gate" in the config.
GATE_DEFAULT = {"tp_min": 104, "bang_max": 16, "other_max": 0, "tpcell_removals_min": 6, "null_share_max": 0.05}
# direction in which a bar is stricter: +1 = a larger value is stricter, -1 = a smaller value is stricter
_STRICTER = {"tp_min": 1, "bang_max": -1, "other_max": -1, "tpcell_removals_min": 1, "null_share_max": -1}


def check_bars(bars):
    """A config may only tighten the DATA-3 §6.3 bars (never loosen them after a count was seen)."""
    for k, v in (bars or {}).items():
        if k not in GATE_DEFAULT:
            raise SystemExit("config: unknown gate bar %s: refused" % k)
        if not isinstance(v, (int, float)) or isinstance(v, bool) or (v - GATE_DEFAULT[k]) * _STRICTER[k] < 0:
            raise SystemExit("config: gate bar %s=%r is looser than DATA-3 default %r: refused" % (k, v, GATE_DEFAULT[k]))


def gate(arm_s, controls, null_share, bars=None):
    b = dict(GATE_DEFAULT, **(bars or {}))
    return {"tp_ge_min": arm_s["tp"] >= b["tp_min"], "bang_le_max": arm_s["bang"] <= b["bang_max"],
            "other_le_max": arm_s["other"] <= b["other_max"],
            "tpcell_removals_ge_min": arm_s["bang_removed_tp_cells"] >= b["tpcell_removals_min"],
            "beats_every_control": all(arm_s["bang_removed_tp_cells"] > c["bang_removed_tp_cells"] for c in controls),
            "null_share_le_max": null_share <= b["null_share_max"]}


def null_draws(hits, vet, seed, n=1000):
    rng = random.Random(seed)
    cells = {}
    for j, h in enumerate(hits):
        cells.setdefault((arm.tok(h["F"]), h["k"]), []).append(j)
    out = []
    for _ in range(n):
        nv = set()
        for key in sorted(cells):
            js = cells[key]
            nv |= set(rng.sample(js, sum(1 for j in js if j in vet)))
        out.append(nv)
    return out


# --------------------------------------------------------------------------------------------------------------- main
def check_count(cnt, cfg):
    """run only on the count's exact arm, inputs, config file and fable_dev code tree"""
    if cnt.get("decision") != "RUN":
        raise SystemExit("count.json decision is not RUN: refused")
    if cnt.get("arm_sha256") != sha(os.path.join(HERE, "arm.py")):
        raise SystemExit("count.json is from another arm.py: refused")
    if cnt.get("inputs") != {k: sha(cfg[k]["path"]) for k in INPUTS}:
        raise SystemExit("count.json is from other inputs: refused")
    if cnt.get("config_sha256") != cfg["_config_sha256"]:
        raise SystemExit("config file differs from the count's: refused")
    if cnt.get("fable_dev_tree_sha256") != cfg["_fable_dev_tree"]:
        raise SystemExit("fable_dev code tree differs from the count's: refused")


def write_out(out, res, cfg, mode, t0):
    res.update({"mode": mode, "rule_sha": cfg["rule_sha"], "point": cfg["point"],
                "arm_sha256": sha(os.path.join(HERE, "arm.py")), "reuse_sha256": sha(os.path.abspath(__file__)),
                "inputs": {k: sha(cfg[k]["path"]) for k in INPUTS}, "python": platform.python_version(),
                "config_sha256": cfg["_config_sha256"], "fable_dev_tree_sha256": cfg["_fable_dev_tree"],
                "seconds": round(time.time() - t0), "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "label": "(R) transferred from known families' reference labels; DEV, SELECTED-ON, NOT COUNTED"})
    os.makedirs(out)
    name = "count.json" if mode == "count" else "run.json"
    with open(os.path.join(out, name), "w") as f:
        json.dump(res, f, indent=1, sort_keys=True)
    with open(os.path.join(out, "manifest.json"), "w") as f:
        json.dump({"argv": sys.argv[1:], "inputs": res["inputs"], "arm_sha256": res["arm_sha256"],
                   "config_sha256": cfg["_config_sha256"], "fable_dev_tree_sha256": cfg["_fable_dev_tree"],
                   "reuse_sha256": res["reuse_sha256"], "rule_sha": cfg["rule_sha"], "time_utc": res["time_utc"]}, f,
                  indent=1, sort_keys=True)
    with open(os.path.join(out, "SHA256SUMS"), "w") as f:
        for n in sorted(os.listdir(out)):
            if n != "SHA256SUMS":
                f.write("%s  %s\n" % (sha(os.path.join(out, n)), n))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", nargs="?", choices=("count", "run"))
    ap.add_argument("--self-test", action="store_true")
    for k in ("--config", "--out", "--count", "--cf-ok", "--rt-ok"):
        ap.add_argument(k)
    ap.add_argument("--final-pass")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.final_pass:
        raise SystemExit("--final-pass is not available here (a FINAL RULE and its own code rev come first): refused")
    if not a.mode or not a.config or not a.out:
        raise SystemExit("usage: reuse.py count|run --config CONFIG.json --out DIR")
    if os.path.exists(a.out):
        raise SystemExit("--out exists: refused")
    cfg = load_config(a.config)
    t0 = time.time()
    if a.mode == "count":
        ctx = build(cfg)
        res = arm.count(ctx["fams"], ctx["clusters"], ctx["items"], ctx["hits"])
        res.update({"class_counts": ctx["class_counts"], "items_without_P": ctx["no_p"], "a1_drops": ctx["a1_drops"],
                    "items": {"real": sum(1 for it in ctx["items"] if it.kind == "real"),
                              "kept_bang": sum(1 for it in ctx["items"] if it.kind == "mut" and it.y == 1),
                              "kept_valid": sum(1 for it in ctx["items"] if it.kind == "mut" and it.y == 0)}})
        write_out(a.out, res, cfg, "count", t0)
        print(json.dumps({k: res[k] for k in ("decision", "S0_neg_vs_posmut", "S0_neg_vs_posreal",
                                              "S_shift_outside_share", "opportunity_vetoes_any_label")}))
        return 0
    if not (a.cf_ok and a.rt_ok and a.count):
        raise SystemExit("run needs --count and both pre-read OK times: refused")
    cnt = json.loads(_text(a.count))
    check_count(cnt, cfg)
    ctrl_seeds, null_seed = parse_seeds(_text(cfg["seeds"]["path"]))
    ctx = build(cfg)
    B, hits = ctx["B"], ctx["hits"]
    vet, info = arm.veto_set(ctx["fams"], ctx["clusters"], ctx["items"], hits, arm.SUBSETS["full"], arm.own_y)
    if len(vet) != cnt["opportunity_vetoes_any_label"]:
        raise SystemExit("veto count differs from count.json: VOID")
    arm_s = score(B, hits, vet)
    controls = []
    for s in ctrl_seeds:
        perm = arm.permuted_labels(ctx["items"], s)
        cv, _ = arm.veto_set(ctx["fams"], ctx["clusters"], ctx["items"], hits, arm.SUBSETS["full"],
                             functools.partial(arm.perm_y, perm))
        c = score(B, hits, cv)
        c.update({"seed": s, "vetoes": len(cv)})
        controls.append(c)
    nulls = [score(B, hits, nv) for nv in null_draws(hits, vet, null_seed)]
    null_tpc = sorted(n["bang_removed_tp_cells"] for n in nulls)
    share = sum(1 for v in null_tpc if v >= arm_s["bang_removed_tp_cells"]) / len(null_tpc)   # ties count against
    abl = {}
    for name in ("A_only", "B_only", "type_proxies"):
        av, ai = arm.veto_set(ctx["fams"], ctx["clusters"], ctx["items"], hits, arm.SUBSETS[name], arm.own_y)
        abl[name] = {"vetoes": len(av), "overlap_with_full": len(av & vet),
                     "S0_neg_vs_posmut": arm.mean_s0(ai, "s0_neg_vs_posmut"),
                     "S0_neg_vs_posreal": arm.mean_s0(ai, "s0_neg_vs_posreal")}
    g = gate(arm_s, controls, share, cfg.get("gate"))
    bars = dict(GATE_DEFAULT, **(cfg.get("gate") or {}))
    res = {"pre_read_ok": {"CF": a.cf_ok, "RT": a.rt_ok}, "fable_b0": score(B, hits, set()), "arm": arm_s,
           "vetoes_any_label": len(vet), "controls": controls,
           "control_max_tpcell_removals": max(c["bang_removed_tp_cells"] for c in controls),
           "null": {"median_tpcell_removals": null_tpc[len(null_tpc) // 2], "null_share": share,
                    "mean_tp_lost": arm.mean([n["tp_lost"] for n in nulls]),
                    "mean_bang_removed": arm.mean([n["bang_removed"] for n in nulls]),
                    "mean_groups_lost": arm.mean([n["groups_lost"] for n in nulls])},
           "ablations": abl, "gate_bars": bars, "gate_bars_note": (
               "bars equal DATA-3 §6.3" if bars == GATE_DEFAULT else
               "bars differ from DATA-3 §6.3 (stricter only), set by RULE %s" % cfg["rule_sha"]), "gate": g, "PASS": all(g.values()), "per_family_info": info,
           "class_counts": ctx["class_counts"]}
    write_out(a.out, res, cfg, "run", t0)
    print(json.dumps({"PASS": res["PASS"], "gate": g}))
    return 0


# ---------------------------------------------------------------------------------------------------------- self-test
# fixed-seed golden values; equal (to 1e-12) to the pinned numpy arm e591653f run on the same synthetic tasks
GOLDEN = (({}, {"S0_neg_vs_posmut": 1.0, "S0_neg_vs_posreal": 1.0, "opportunity_vetoes_any_label": 5, "hits": 20,
                "S_shift_outside_share": 0.2, "decision": "NOT EXERCISED"}),
          ({"seed": 11, "nfam": 6, "noise": 0.3},
           {"S0_neg_vs_posmut": 0.7451822916666666, "S0_neg_vs_posreal": 1.0, "opportunity_vetoes_any_label": 6,
            "hits": 24, "S_shift_outside_share": 0.0, "decision": "RUN"}))


def self_test():
    fails = []

    def check(c, what):
        if not c:
            fails.append(what)
    rng = random.Random(5)
    for _ in range(300):
        a = bytes(rng.randrange(4) for _ in range(rng.randrange(0, 9)))
        b = bytes(rng.randrange(4) for _ in range(rng.randrange(0, 9)))
        check(arm.lev_lt3(a, b) == (arm.lev(a, b) < 3), "lev_lt3 disagrees with lev")
    check(arm.percentile([1, 2, 3, 4], 25) == 1.75 and arm.percentile([5], 50) == 5, "percentile is not numpy-linear")
    check(arm.wquantile([3.0, 1.0, 2.0], [1, 1, 2], 0.5) == 2.0, "wquantile")
    X = [[rng.gauss(1 if i % 2 else -1, 1)] for i in range(200)]
    y = [float(i % 2) for i in range(200)]
    beta, conv = arm.fit_logit(X, y, [1.0] * 200, 1.0)
    check(conv and beta[1] > 0.5, "logit")
    for kw, gold in GOLDEN:
        r = arm.count(*arm.synthetic(**kw))
        for k, v in gold.items():
            check(abs(r[k] - v) < 1e-12 if isinstance(v, float) else r[k] == v, "golden %r %s: %r != %r" % (kw, k, r[k], v))
    fams, clusters, items, hits = arm.synthetic()
    r = arm.count(fams, clusters, items, hits)
    r2 = arm.count(*arm.synthetic())
    check(json.dumps(r, sort_keys=True) == json.dumps(r2, sort_keys=True), "count not deterministic")
    tr = arm.fold_train(fams[0], items, fams, clusters)[1]
    for bad in (arm.Item(b"x", fams[0], "z", "mut", 1),):
        try:
            arm.check_fold(fams[0], tr + [bad], clusters)
            fails.append("outer refusal")
        except SystemExit:
            pass
    trh = arm.inner_train(fams[1], tr, clusters)
    try:
        arm.check_inner(fams[0], fams[1], trh + [arm.Item(b"y", fams[1], "z", "mut", 1)], clusters)
        fails.append("inner refusal")
    except SystemExit:
        pass
    ct = "## Clusters (3 clusters)\n- pair 1: 14df4932, 31e14d41\n- singletons: 0a12656f, 0fb4af4a\n"
    check(len(set(parse_clusters(ct).values())) == 3, "cluster parse")
    for bad in (ct.replace("(3", "(2"), ct + "- pair 2: 14df4932, 12345678\n"):
        try:
            parse_clusters(bad)
            fails.append("cluster refusal")
        except SystemExit:
            pass
    p1 = arm.permuted_labels(items, 20261221)
    check(p1 == arm.permuted_labels(items, 20261221), "permutation not deterministic")
    if fails:
        print("SELF-TEST FAILED:\n  " + "\n  ".join(fails))
        return 1
    print("self-test ok (lev, percentile, wquantile, logit, golden synthetic count, determinism, refusals, clusters, "
          "permutation)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
