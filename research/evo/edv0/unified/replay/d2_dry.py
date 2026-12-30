"""D2 dev check (corev2/D2_FILL_CHECK.md rev 1.1): COUNTS ONLY on fresh KH-drawn invented dev seeds. No score, no verdict, no test item read
(the test files are built only to fence them, hash only, as r1_run.py does). Labelled "dev, fresh KH seeds, counts only, not a look".

    python3 -B d2_dry.py INVENT_DIR OUT_DIR --jobs kind:seed,kind:seed,... [--procs 2]

Arms, ADAPTER-ABLATED menu, same seeds, rng labels and budget (ReserveChecker holds K + FILL_Q in BOTH arms, so composition gets
20,000 - K - FILL_Q in both; only B's stage releases FILL_Q):
  A  composition + counted kinds (core/kinds_target.py), no fill stage
  B  A + the fill stage (core/fill.py, flag 'fill')
N_max = max(5000, composition dry-run count + 444,348), K from COMPARE §6. Per build and arm it prints counts (never a rule text);
summary.json applies the bars fixed in the note (section "Rev 1.1"): counted builds = uncapped in BOTH arms; NOT EXERCISED if fewer than
2 counted builds, kinds admitted in A summed below N0 = 100, or fewer than 20 odd-index accepted fills; MISS if B admits more than 20% of
A's kinds, more than 5% of B's admitted kinds fire on an odd-index accepted fill, or composition's admitted set (sha) differs; else PASS.
A pass shows that fills remove kinds, not that they remove the wrong ones."""
import argparse
import hashlib
import json
import os
import random
import sys
import time

os.environ["OMP_NUM_THREADS"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, HERE]

import r1_run as R1  # noqa: E402
from core.questions import default_key  # noqa: E402

LABEL = "dev, fresh KH seeds, counts only, not a look"
KINDS_PROGRAMS = 444348
N0, BAR2, BAR2B, ODD_MIN, MIN_BUILDS = 100, 0.20, 0.05, 20, 2
ARMS = (("A", False), ("B", True))


def engine(ad, checker, fill_on, n_max, K, shares, label, bounds):
    from adapter.format.config import CONFIG
    from core import kinds as KD
    from core import kinds_target as KT
    from core.engine import Config, LearnerSpec, UnifiedEngine
    from core.fill import FillStage
    from unified.wire import composition_spec
    specs = [composition_spec(ad), LearnerSpec("kinds", KT.factory(KD.KindConfig.load_global(), ad.mutate, n_max, shares, work_cap=bounds["WORK_CAP"]))]
    c = Config({"composition": True, "kinds": True}, combine=CONFIG["combine"], K=K, N_max=n_max, tolerance=CONFIG["tolerance"],
               min_fire=CONFIG["min_fire"], check=CONFIG["check"], confirm_label=label, fill=fill_on)
    return UnifiedEngine(specs, c, checker, make_changed=ad.mutate, fill_stage=FillStage(bounds) if fill_on else None)


def sha_texts(texts):
    return hashlib.sha256("\n".join(sorted(texts)).encode()).hexdigest()


def one(job):
    kind, seed, invent_dir, out_dir = job
    sys.path.insert(0, invent_dir)
    import invent as I
    from core.fill import load_bounds
    from core.target import is_kind
    bounds = load_bounds()
    t0 = time.time(); ok, seeds, T, y, g = R1.data(I, kind, seed)
    fence = frozenset(default_key(x) for x in T); del T, y, g
    res = dict(kind=kind, seed=seed, label=LABEL, bounds=bounds, arms={})
    em, q, crash = R1.dry(ok, seeds, fence, kind, seed, True)
    res["composition_dry"] = dict(emitted=em, questions=q, crash=crash)
    a_kinds = None
    for name, fill_on in ARMS:
        t1 = time.time()
        n_max = max(R1.NMIN, (em or 0) + KINDS_PROGRAMS); K = R1.k_for(n_max)
        shares = dict(composition=n_max - KINDS_PROGRAMS, kinds=KINDS_PROGRAMS)
        ad = R1.InventedFormat(ok, True); ch = ad.checker(R1.B, K + bounds["FILL_Q"], fence)
        label = "d2 confirm %s %d" % (kind, seed)   # the same confirmation label in both arms
        a = dict(N_max=n_max, K=K, composition_budget=R1.B - K - bounds["FILL_Q"], confirm_label=label)
        e = None
        try:
            e = engine(ad, ch, fill_on, n_max, K, shares, label, bounds)
            e.run(seeds, random.Random("r1 engine %s %d" % (kind, seed)))
        except Exception as x:
            a["crash"] = repr(x)[:300]
        a.update(questions=ch.used, by_role=ch.ledger.by_role(), fenced=ch.fenced)
        if e is not None:
            kl = [ln for ln in e.learners if getattr(ln, "name", "") == "kinds"][0]
            adm_k = [c for c in e.admitted if is_kind(c)]
            comp = sorted(c.text for c in e.admitted if not is_kind(c))
            capped = bool(kl.work.over() or kl.work_capped)
            a.update(closed=len(e.closed), admitted=len(e.admitted), admitted_kinds=len(adm_k), composition_admitted=len(comp),
                     composition_admitted_sha=sha_texts(comp), kinds_after_dedupe=kl.stats.get("kinds_after_dedupe"),
                     survivors_seeds=kl.stats.get("survivors_seeds"), work_capped=capped, work=kl.work.n, work_by_stage=dict(kl.work.by_stage),
                     confirm_draw_sha=hashlib.sha256(repr(getattr(e, "confirm_drawn", None)).encode()).hexdigest(),
                     confirm_skipped=getattr(e, "confirm_skipped", None))
            if fill_on:
                st = e.fill_stage
                a["fill"] = st.stats()
                a["holdout_fires"] = st.holdout_fires(e.admitted) if not capped else None
                a["work_by_stage"] = dict(kl.work.by_stage)
                if a_kinds is not None:
                    a["A_kinds_surviving_in_B"] = len(a_kinds & {c.text for c in adm_k})
            else:
                a_kinds = {c.text for c in adm_k}
        a["seconds"] = round(time.time() - t1, 1)
        res["arms"][name] = a
        print(time.strftime("%H:%M:%S"), kind, seed, name, json.dumps({k: a.get(k) for k in ("N_max", "K", "questions", "closed", "admitted_kinds",
              "composition_admitted", "work_capped", "seconds", "crash")}), flush=True)
    res["seconds"] = round(time.time() - t0, 1)
    with open(os.path.join(out_dir, "%s_%d.json" % (kind, seed)), "w") as f:
        json.dump(res, f, indent=1, sort_keys=True, default=str)
    return res


def judge(R):
    """The bars of D2_FILL_CHECK.md rev 1.1, applied to counts only."""
    ok = lambda r: all("crash" not in r["arms"][n] for n, _ in ARMS)
    counted = [r for r in R if ok(r) and not r["arms"]["A"].get("work_capped") and not r["arms"]["B"].get("work_capped")]
    capped_one = ["%s_%d" % (r["kind"], r["seed"]) for r in R if ok(r) and r not in counted
                  and r["arms"]["A"].get("work_capped") != r["arms"]["B"].get("work_capped")]
    sa = sum(r["arms"]["A"]["admitted_kinds"] for r in counted)
    sb = sum(r["arms"]["B"]["admitted_kinds"] for r in counted)
    odd = sum(r["arms"]["B"]["fill"]["accepted_odd"] for r in counted)
    hold = sum(r["arms"]["B"]["holdout_fires"] or 0 for r in counted)
    comp_same = all(r["arms"]["A"]["composition_admitted_sha"] == r["arms"]["B"]["composition_admitted_sha"] for r in counted)
    out = dict(counted=["%s_%d" % (r["kind"], r["seed"]) for r in counted], capped_in_one_arm_only=capped_one,
               crashed=["%s_%d" % (r["kind"], r["seed"]) for r in R if not ok(r)], kinds_admitted_A=sa, kinds_admitted_B=sb,
               odd_accepted=odd, holdout_fires=hold, composition_identical=comp_same,
               bars=dict(N0=N0, BAR2=BAR2, BAR2B=BAR2B, ODD_MIN=ODD_MIN, MIN_BUILDS=MIN_BUILDS))
    why = []
    if len(counted) < MIN_BUILDS:
        why.append("fewer than %d counted builds" % MIN_BUILDS)
    if sa < N0:
        why.append("no kinds to prune (A admitted %d < %d)" % (sa, N0))
    if odd < ODD_MIN:
        why.append("bar 2b cannot be judged (%d odd accepted fills < %d; few distinct fills where seeds have few free positions)" % (odd, ODD_MIN))
    if why:
        out.update(verdict="NOT EXERCISED", why=why)
        return out
    miss = []
    if sb > BAR2 * sa:
        miss.append("bar 2: B admitted %d > %.0f%% of A's %d" % (sb, 100 * BAR2, sa))
    if hold > BAR2B * sb:
        miss.append("bar 2b: %d of B's %d admitted kinds fire on an odd accepted fill (> %.0f%%)" % (hold, sb, 100 * BAR2B))
    if not comp_same:
        miss.append("bar 3: composition's admitted set differs between A and B")
    ok_why = ["all bars hold; a pass shows fills remove kinds, not that they remove the wrong ones"]
    if sb == 0:
        ok_why.append("2b vacuous, B admitted 0")   # CF 15:39Z (a)
    out.update(verdict="MISS" if miss else "PASS", why=miss or ok_why)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("invent_dir"); ap.add_argument("out_dir"); ap.add_argument("--jobs", required=True); ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    shas = {}
    for name, p in (("invent.py", os.path.join(a.invent_dir, "invent.py")), ("d2_dry.py", os.path.abspath(__file__)),
                    ("fill.py", os.path.join(ROOT, "core", "fill.py")), ("fill_bounds.json", os.path.join(ROOT, "core", "fill_bounds.json")),
                    ("kinds.py", os.path.join(ROOT, "core", "kinds.py")), ("kinds_target.py", os.path.join(ROOT, "core", "kinds_target.py")),
                    ("target.py", os.path.join(ROOT, "core", "target.py")), ("engine.py", os.path.join(ROOT, "core", "engine.py")),
                    ("kinds_bounds.json", os.path.join(ROOT, "core", "kinds_bounds.json")), ("r1_run.py", os.path.join(HERE, "r1_run.py"))):
        with open(p, "rb") as f:
            shas[name] = hashlib.sha256(f.read()).hexdigest()
    print("D2 dev check, %s; jobs sha %s; shas %s" % (LABEL, hashlib.sha256(a.jobs.encode()).hexdigest()[:16], json.dumps(shas, sort_keys=True)), flush=True)
    jobs = [(k, int(s), os.path.abspath(a.invent_dir), os.path.abspath(a.out_dir)) for k, s in (j.split(":") for j in a.jobs.split(","))]
    if a.procs > 1:
        from multiprocessing import Pool
        with Pool(a.procs, maxtasksperchild=1) as p:
            R = p.map(one, jobs, chunksize=1)
    else:
        R = [one(j) for j in jobs]
    J = judge(R)
    with open(os.path.join(a.out_dir, "summary.json"), "w") as f:
        json.dump(dict(label=LABEL, shas=shas, judge=J, builds=[dict(kind=r["kind"], seed=r["seed"], arms=r["arms"]) for r in R]), f, indent=1,
                  sort_keys=True, default=str)
    print("D2 verdict: %s (%s)" % (J["verdict"], "; ".join(J["why"])), flush=True)
    print(json.dumps({k: v for k, v in J.items() if k not in ("verdict", "why")}, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
