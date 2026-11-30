"""Attempt-matched placebo for the host-refit operator. See PLAN_HOSTREFIT_PLACEBO.md. Independently agent-authored. Demo pool only."""
import argparse, ast, json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TWO = os.path.join(HERE, "..", "..", "..", "rnd", "two_edit")
sys.path.insert(0, TWO)
import host_refit as H  # noqa
import host_refit_mask as HM  # noqa
import lib_replace as LR  # noqa
import lib_replace_d as LD  # noqa
import library as L  # noqa
import two_edit as TE  # noqa
TA = L.TA
SEED = 20261130
_tasks, _err, _ho = {}, {}, {}
LAST = []  # picks of the latest draw_task: (label, ri, ai, new_text)


def cands(src, probes, lab, mode):
    """Clean candidates (ri, ai, new_text) for label lab. mode: 'blind' (all widths) or 'siteblind' (operator's width, floor 4)."""
    ns = H.helper_ns(src)
    out = []
    for ri, ai, v in H.rule_sites(src, lab):
        if not (isinstance(v, ast.Compare) and len(v.ops) == 1 and isinstance(v.ops[0], ast.Eq)):
            continue
        const = isinstance(v.comparators[0], ast.Constant)
        A, B = ast.unparse(v.left), ast.unparse(v.comparators[0])
        expr = A if const else "(%s) - (%s)" % (A, B)
        vals = sorted({H.ev(expr, ns, m) for m, y in probes if y == lab})
        if not vals or not all(isinstance(x, int) and not isinstance(x, bool) for x in vals):
            continue
        if len(vals) <= 3:
            out.append((ri, ai, "%s == %d" % (expr, vals[0]) if len(vals) == 1 else "%s in (%s)" % (expr, ", ".join(map(str, vals)))))
            continue
        v0 = vals[0]
        kop = min(HM.tz(x - v0) for x in vals[1:])
        ks = range(1, 17) if mode == "blind" else ([kop] if kop >= HM.KMIN else [])
        for k in ks:
            out.append((ri, ai, "%s & %d == %d" % (expr, (1 << k) - 1, v0 & ((1 << k) - 1))))
    return out


def draw_task(d, mode, rng):
    del LAST[:]
    if d not in _tasks:
        _tasks[d] = TA.task(d)
    t = _tasks[d]; src = t.src
    E = LD.errors(src, t.probes)
    labs = sorted(set(E.values()), key=lambda x: (-sum(v == x for v in E.values()), x))
    for lab in labs:
        if not [i for i, v in E.items() if v == lab and t.probes[i][1] == lab]:
            return None
        rest = {i for i, v in E.items() if v != lab}
        clean = []
        for ri, ai, new in cands(src, t.probes, lab, mode):
            out = LR.replaced(src, ri, ai, new, {})
            if out is None:
                continue
            if out not in _err:
                try:
                    _err[out] = LD.errors(out, t.probes)
                except Exception:
                    _err[out] = None
            e2 = _err[out]
            if e2 is not None and set(e2) <= rest:
                clean.append((out, e2, (lab, ri, ai, new)))
        if not clean:
            return None
        src, E, pick = rng.choice(clean)
        LAST.append(pick)
    if E:
        return None
    if (d, src) not in _ho:
        _ho[(d, src)] = TE.holdout_ok(d, src)
    return "correct" if _ho[(d, src)] else "wrong"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pool"); ap.add_argument("--out"); ap.add_argument("--draws", type=int, default=300)
    a = ap.parse_args()
    anat = json.load(open(os.path.join(TWO, "results", "open_anatomy.json")))
    tids = sorted(t for t, r in anat.items() if r["fn"])
    d3 = json.load(open(os.path.join(TWO, "results", "host_refit_mask.json")))["tasks"]
    res = {"d3": {"tasks": len(tids), "attempted": sum(not d3[t]["abstain"] for t in tids), "covered": sum(d3[t]["all"] for t in tids),
                  "wrong": sum(d3[t]["train"] and not d3[t]["all"] for t in tids)}}
    for mode in ("blind", "siteblind"):
        per = {t: {"correct": 0, "wrong": 0, "abstain": 0} for t in tids}
        tally = {}
        rows = []
        for dr in range(a.draws):
            r = {"correct": 0, "wrong": 0}
            for t in tids:
                o = draw_task(os.path.join(a.pool, t), mode, random.Random("%d:%s:%d:%s" % (SEED, t, dr, mode)))
                if o is not None:
                    sig = " | ".join("%s r%d.a%d %s" % (l, ri, ai, ("MASK&" + nw.split("&")[1].split("==")[0].strip() if "&" in nw else "VALUE")) for l, ri, ai, nw in LAST)
                    tally.setdefault(t, {}).setdefault(o, {}).setdefault(sig, 0)
                    tally[t][o][sig] += 1
                if o is None:
                    per[t]["abstain"] += 1
                else:
                    per[t][o] += 1; r[o] += 1
            rows.append(r)
        att = sorted(r["correct"] + r["wrong"] for r in rows)
        cov = sorted(r["correct"] for r in rows); wr = sorted(r["wrong"] for r in rows)
        n = len(rows); q = lambda v, p: v[min(n - 1, int(p * n))]
        mean = lambda v: sum(v) / len(v)
        res[mode] = {"draws": n, "attempted_mean": mean(att), "attempted_range90": [q(att, .05), q(att, .95)],
                     "covered_mean": mean(cov), "covered_range90": [q(cov, .05), q(cov, .95)],
                     "wrong_mean": mean(wr), "wrong_range90": [q(wr, .05), q(wr, .95)],
                     "wrong_rate": mean(wr) / max(1e-9, mean(att)),
                     "picks": tally, "per_task_p": {t: {"cover": per[t]["correct"] / n, "wrong": per[t]["wrong"] / n, "abstain": per[t]["abstain"] / n} for t in tids}}
        print(mode, json.dumps({k: v for k, v in res[mode].items() if k != "per_task_p"}), flush=True)
    json.dump(res, open(a.out, "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    main()
