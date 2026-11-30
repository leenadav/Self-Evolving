"""No-LLM comparators for Amendment F (carry-over, use-time guard) and the self-only mask operator. See PLAN_CLAIMS_BASELINE.md.
Independently agent-authored. Demo pool only. Frozen M12 scripts are imported unchanged.
  f --pool P --out F [--draws 2000]     (Part F)
  m --pool P --out F                    (Part M)
"""
import argparse, ast, json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TWO = os.path.join(HERE, "..", "..", "..", "rnd", "two_edit")
sys.path.insert(0, TWO)
import carryover as CO  # noqa
import host_refit as H  # noqa
import host_refit_guard2 as G2  # noqa
import host_refit_mask as HM  # noqa
import library as L  # noqa
SEED = 20261130
TA, LD, LR, TE = CO.TA, CO.LD, CO.LR, CO.TE

VARIANTS = {
    "none": lambda n, h: True,
    "frozen": lambda n, h: n >= 4 and h / n <= 1 / 16,
    "size_only": lambda n, h: n >= 4,
    "rate_only": lambda n, h: n == 0 or h / n <= 1 / 16,
}
for c in (1, 2, 8):
    VARIANTS["cmin%d" % c] = (lambda c: lambda n, h: n >= c and h / n <= 1 / 16)(c)
for r, nm in ((0, "0"), (1 / 8, "1_8"), (1 / 4, "1_4")):
    VARIANTS["rate%s" % nm] = (lambda r: lambda n, h: n >= 4 and h / n <= r)(r)

_task, _err, _con, _ho = {}, {}, {}, {}


def use_step(d, extras, admit):
    if d not in _task:
        _task[d] = TA.task(d)
    t = _task[d]; src = t.src
    E = LD.errors(src, t.probes)
    labs = sorted(set(E.values()), key=lambda x: (-sum(v == x for v in E.values()), x))
    for lab in labs:
        rl = LD.rule_labels(src)
        st = [(ri, ai) for ri, ai in LR.sites(src) if rl[ri] == lab]
        rest = {i for i, v in E.items() if v != lab}
        done = False
        for at, dh in extras:
            for ri, ai in st:
                new = LR.replaced(src, ri, ai, at, dh)
                if new is None:
                    continue
                if new not in _err:
                    try:
                        _err[new] = LD.errors(new, t.probes)
                    except Exception:
                        _err[new] = None
                e2 = _err[new]
                if e2 is None:
                    continue
                if set(e2) <= rest:
                    key = (new, lab, ri, ai, at)
                    if key not in _con:
                        _con[key] = G2.contrast(new, t.probes, lab, ri, ai, at)
                    n, hit = _con[key]
                    if not admit(n, hit):
                        continue
                    src, E, done = new, e2, True
                    break
            if done:
                break
        if not done:
            return None
    if E:
        return None
    if (d, src) not in _ho:
        _ho[(d, src)] = TE.holdout_ok(d, src)
    return "correct" if _ho[(d, src)] else "wrong"


def part_f(pool, draws):
    eng = L.engines(pool); chain = {t: c for t, c, _ in eng}
    chains = sorted(set(chain.values())); size = math.ceil(len(chains) / 4)
    block = {c: i // size + 1 for i, c in enumerate(chains)}
    O = sorted(t for t, v in json.load(open(os.path.join(TWO, "results", "lib_replace_t.json")))["tasks"].items() if not v["all"])
    anatomy = json.load(open(os.path.join(TWO, "results", "open_anatomy.json")))
    carry, per_cycle = [], {}
    for k in range(1, 5):
        tids = [t for t in O if block[chain[t]] == k]
        per_cycle[k] = (tids, list(carry))
        carry += [x for x in CO.promote(pool, tids, "host_refit_guard2.py", anatomy) if x[0] not in [y for y, _ in carry]]
    ref = json.load(open(os.path.join(TWO, "results", "carryover_hm22.json")))
    # promotion lists must equal the frozen run's (carry arm after the last cycle)
    last = [json.loads(l) for l in open(os.path.join(TWO, "results", "carryover_hm22_log.txt")) if l.startswith('{"after_cycle": 4')][0]
    assert [a for a, _ in carry] == last["carry"], "promotion list differs from the frozen run"
    out = {"variants": {}, "frozen_order": {}}
    def run_all(orders, variant):
        res = []
        for k in range(2, 5):
            tids, ex = per_cycle[k]
            for t in tids:
                if ex:
                    r = use_step(os.path.join(pool, t), orders[k], VARIANTS[variant])
                    if r:
                        res.append((t, r))
        return res
    frozen = {v: run_all({k: per_cycle[k][1] for k in per_cycle}, v) for v in VARIANTS}
    summ = lambda res: {"correct": sum(r == "correct" for _, r in res), "wrong": sum(r == "wrong" for _, r in res)}
    out["frozen_order"] = {v: summ(r) for v, r in frozen.items()}
    assert out["frozen_order"]["none"] == {"correct": 2, "wrong": 1} and out["frozen_order"]["frozen"] == {"correct": 2, "wrong": 0}, out["frozen_order"]
    rows = []
    for dr in range(draws):
        rng = random.Random("%d:F:%d" % (SEED, dr)); orders = {}
        for k in range(2, 5):
            o = list(per_cycle[k][1]); rng.shuffle(o); orders[k] = o
        res = {v: run_all(orders, v) for v in VARIANTS}
        rows.append({v: summ(r) | {"set": sorted(f"{t}:{x}" for t, x in r)} for v, r in res.items()})
        if dr % 50 == 0:
            print("draw", dr, flush=True)
    agg = {}
    for v in VARIANTS:
        c = [r[v]["correct"] for r in rows]; w = [r[v]["wrong"] for r in rows]
        agg[v] = {"correct_mean": sum(c) / len(c), "wrong_mean": sum(w) / len(w), "wrong_ge1_draws": sum(x >= 1 for x in w)}
    sep = {}
    for v in VARIANTS:
        if v == "none":
            continue
        base = [r for r in rows if r["none"]["wrong"] >= 1]
        ok = [r for r in base if r[v]["wrong"] == 0 and r[v]["correct"] >= r["none"]["correct"]]
        sep[v] = {"draws_with_wrong": len(base), "removed_all_wrong_lost_no_correct": len(ok)}
    # random-reject null for the frozen guard
    nulls = []
    for r in rows:
        w0, c0 = r["none"]["wrong"], r["none"]["correct"]
        if w0 < 1:
            continue
        m = (w0 + c0) - (r["frozen"]["wrong"] + r["frozen"]["correct"])  # uses the frozen guard removed
        nulls.append(1 / math.comb(w0 + c0, w0) if m == w0 else 0.0)
    out.update({"draws": draws, "aggregate": agg, "separation": sep,
                "random_reject_null_mean_P": (sum(nulls) / len(nulls)) if nulls else None, "random_reject_n": len(nulls)})
    return out


def part_m(pool):
    anat = json.load(open(os.path.join(TWO, "results", "open_anatomy.json")))
    tids = sorted(t for t, r in anat.items() if r["fn"])
    orig = HM._orig

    def make(kmode, kfixed=None):
        def refit(src, probes, lab, missed):
            fx, why = orig(src, probes, lab, missed)
            if fx is not None or not (why or "").startswith("values ") or why == "values unreadable":
                return fx, why
            ns = H.helper_ns(src); st = H.rule_sites(src, lab)
            for ri, ai, v in st:
                if not (isinstance(v, ast.Compare) and len(v.ops) == 1 and isinstance(v.ops[0], ast.Eq)):
                    continue
                if isinstance(v.comparators[0], ast.Constant):
                    continue
                txt = ast.unparse(v)
                if not all(H.ev(txt, ns, m) in (False, None) for m in missed):
                    continue
                expr = "(%s) - (%s)" % (ast.unparse(v.left), ast.unparse(v.comparators[0]))
                vals = sorted({H.ev(expr, ns, m) for m, y in probes if y == lab})
                if None in vals:
                    return None, why
                v0 = vals[0]; k = min(HM.tz(x - v0) for x in vals[1:])
                if kmode == "op" and k < HM.KMIN:
                    return None, "%s; mask k=%d" % (why, k)
                if kmode == "noabstain":
                    if k < 1:
                        return None, "%s; k=0" % why
                if kmode == "fixed":
                    k = kfixed
                mask = (1 << k) - 1
                return (ri, ai, "%s & %d == %d" % (expr, mask, v0 & mask)), None
            return None, why
        return refit

    def run(kmode, kfixed=None):
        H.refit = make(kmode, kfixed)
        res = {}
        for t in tids:
            r = H.run_task(os.path.join(pool, t))
            res[t] = {"train": r["train"], "all": r["all"], "mask": any("&" in f for f in r.get("fixes", []))}
        return res
    ops = run("op")
    ref = json.load(open(os.path.join(TWO, "results", "host_refit_mask.json")))["tasks"]
    assert all(ops[t]["all"] == ref[t]["all"] and ops[t]["train"] == ref[t]["train"] for t in tids), "operator not reproduced"
    table = {k: run("fixed", k) for k in range(1, 17)}
    noab = run("noabstain")
    H.refit = HM._orig
    per = {}
    for t in tids:
        clean = [k for k in range(1, 17) if table[k][t]["train"]]
        ho = [k for k in clean if table[k][t]["all"]]
        per[t] = {"mask_task": ops[t]["mask"] or any(table[k][t]["mask"] for k in range(1, 17)), "op_all": ops[t]["all"], "op_train": ops[t]["train"],
                  "n_clean_widths": len(clean), "n_clean_pass_holdout": len(ho),
                  "p_random_cover": (len(ho) / len(clean)) if clean else 0.0,
                  "min_width_all": table[clean[0]][t]["all"] if clean else False, "max_width_all": table[clean[-1]][t]["all"] if clean else False,
                  "noabstain_train": noab[t]["train"], "noabstain_all": noab[t]["all"]}
    mask_tasks = [t for t in tids if per[t]["mask_task"]]
    s = {"tasks": len(tids), "op_covers": sum(per[t]["op_all"] for t in tids), "op_covers_mask_tasks": sum(per[t]["op_all"] for t in mask_tasks), "mask_tasks": len(mask_tasks),
         "random_width_expected_covers": sum(per[t]["p_random_cover"] for t in tids),
         "random_width_expected_covers_mask_tasks": sum(per[t]["p_random_cover"] for t in mask_tasks),
         "min_width_covers": sum(per[t]["min_width_all"] for t in tids), "max_width_covers": sum(per[t]["max_width_all"] for t in tids),
         "noabstain_train": sum(per[t]["noabstain_train"] for t in tids), "noabstain_covers": sum(per[t]["noabstain_all"] for t in tids),
         "noabstain_holdout_failures": sum(per[t]["noabstain_train"] and not per[t]["noabstain_all"] for t in tids)}
    return {"summary": s, "tasks": per}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("--pool"); ap.add_argument("--out"); ap.add_argument("--draws", type=int, default=2000)
    a = ap.parse_args()
    out = part_f(a.pool, a.draws) if a.cmd == "f" else part_m(a.pool)
    json.dump(out, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps(out.get("summary", {k: out[k] for k in out if k != "variants"}), sort_keys=True)[:3000])


if __name__ == "__main__":
    main()
