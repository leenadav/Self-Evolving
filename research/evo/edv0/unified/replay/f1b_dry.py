"""F1b step 1 (design note F1_SUCCESSOR_DESIGN.md rev 2.3, sections 5, 7, 8 and 11): a COUNTS-ONLY dry run on the builder-seen dev seeds
(invented records 201 and tables 200, KH seq 308). No score, no verdict, no test item read: the test files are built only to fence them
(hash only), exactly as r1_run.py does. Labelled "dev, builder-seen seeds, counts only".

    python3 -B f1b_dry.py INVENT_DIR OUT_DIR [--procs 2] [--jobs records:201,tables:200] [--diag 200]

Arms, ADAPTER-ABLATED menu (the scored menu), same seeds, rng labels and budget:
  f1b   composition + F1b kinds (core/kinds_target.py) + the targeting stage (flag 'target')
  v11t  composition + the targeting stage   ("v1.1 + targeting", G1)
Both: N_max = max(5000, composition dry-run count + 444,348 kinds programs), K from COMPARE §6, TARGET_Q and WORK_CAP from
core/target_bounds.json; the learners get 20,000 - K - TARGET_Q (ReserveChecker holds K + TARGET_Q; the stage releases TARGET_Q).
Plain v1.1 needs no targeting counts and is not run here.
Prints per build and arm: N_max, K, budgets, questions by role, kinds counts, targeting counts per learner, WORK by stage (units apart),
work-capped yes/no, closed and admitted counts (no texts on the mount), questions (also on a capped build), wall time. --diag N: for the first
N queued candidates, how many positions would flip each one on its targeting seed (RT T2), and whether the traced scan gives the same copy
as a full scan over every position (CF tier 2, point 3; differences must be 0). DIAGNOSTIC ONLY: an uncounted Work, outside WORK, never in
a scored run. The cap is decided at the end of confirmation; verdict WORK (none here: no verdict is run) cannot cap."""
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

LABEL = "dev, builder-seen seeds, counts only"
KINDS_PROGRAMS = 444348
ARMS = (("v11t", False), ("f1b", True))


def engine(ad, checker, kinds_on, n_max, K, shares, label, say, bounds):
    from adapter.format.config import CONFIG
    from core import kinds as KD
    from core import kinds_target as KT
    from core.engine import Config, LearnerSpec, UnifiedEngine
    from core.target import TargetStage
    from unified.wire import composition_spec
    specs = [composition_spec(ad)]; flags = {"composition": True}
    if kinds_on:
        specs.append(LearnerSpec("kinds", KT.factory(KD.KindConfig.load_global(), ad.mutate, n_max, shares, work_cap=bounds["WORK_CAP"])))
        flags["kinds"] = True
    c = Config(flags, combine=CONFIG["combine"], K=K, N_max=n_max, tolerance=CONFIG["tolerance"], min_fire=CONFIG["min_fire"], check=CONFIG["check"],
               confirm_label=label if K > 0 else None, target=True)
    return UnifiedEngine(specs, c, checker, make_changed=ad.mutate, say=say, target_stage=TargetStage(bounds))


def flips(st, c, seeds):
    """Diagnostic: the number of (position, +1/-1) changes that flip c on its targeting seed. Uncounted (a throwaway Work)."""
    from core import kinds_target as KT
    from core.target import is_kind
    w, st.work = st.work, KT.Work()
    try:
        for seed in seeds:
            if st.fires(c, seed):
                continue
            ps = range(len(seed))
            if is_kind(c):
                ps = KT.reads(c.rule.prog, seed)[0]
            n = 0
            for p in ps:
                for d in (1, -1):
                    y = bytearray(seed); y[p] = (y[p] + d) % 256
                    n += st.fires(c, bytes(y))
            return n
        return None
    finally:
        st.work = w


def traced_vs_full(st, c, seeds):
    """Diagnostic (CF tier 2, point 3): the stage's traced copy and a full scan over every position, same wrapped order from the same
    sha256 offset, +1 then -1; both on a throwaway Work (uncounted). Returns True when they give the same copy."""
    from core import kinds_target as KT
    w, st.work = st.work, KT.Work()
    try:
        traced = st.copy(c, seeds)
        full = None
        for seed in seeds:
            if st.fires(c, seed):
                continue
            n = len(seed)
            o = int(hashlib.sha256(c.text.encode("utf-8")).hexdigest(), 16) % n if n else 0
            for p in [(o + i) % n for i in range(n)]:
                for d in (1, -1):
                    y = bytearray(seed); y[p] = (y[p] + d) % 256
                    if full is None and st.fires(c, bytes(y)):
                        full = bytes(y)
                if full is not None:
                    break
            break
        return traced == full
    finally:
        st.work = w


def one(job):
    kind, seed, invent_dir, out_dir, diag = job
    sys.path.insert(0, invent_dir)
    import invent as I
    from core.target import load_bounds
    bounds = load_bounds()
    t0 = time.time(); ok, seeds, T, y, g = R1.data(I, kind, seed)
    fence = frozenset(default_key(x) for x in T); del T, y, g   # fence only: no test item is read again
    res = dict(kind=kind, seed=seed, label=LABEL, bounds=bounds, arms={})
    em, q, crash = R1.dry(ok, seeds, fence, kind, seed, True)
    res["composition_dry"] = dict(emitted=em, questions=q, crash=crash)
    for name, kinds_on in ARMS:
        t1 = time.time()
        n_max = max(R1.NMIN, (em or 0) + KINDS_PROGRAMS); K = R1.k_for(n_max)
        shares = dict(composition=n_max - KINDS_PROGRAMS, kinds=KINDS_PROGRAMS)
        ad = R1.InventedFormat(ok, True); ch = ad.checker(R1.B, K + bounds["TARGET_Q"], fence)
        a = dict(N_max=n_max, K=K, composition_budget=R1.B - K - bounds["TARGET_Q"], target_q=bounds["TARGET_Q"], kinds_on=kinds_on)
        e = None
        try:
            e = engine(ad, ch, kinds_on, n_max, K, shares if kinds_on else None, "f1b confirm %s %d %s" % (kind, seed, name), lambda *m: None, bounds)
            e.run(seeds, random.Random("r1 engine %s %d" % (kind, seed)))
        except Exception as x:
            a["crash"] = repr(x)[:300]
        a.update(questions=ch.used, by_role=ch.ledger.by_role(), fenced=ch.fenced, reader_raised=ch.raw.raised)
        if e is not None:
            st = e.target_stage
            a.update(emitted=len(e.emitted), closed=len(e.closed), admitted=len(e.admitted),
                     admitted_kinds=sum("kinds" in getattr(c, "proposers", []) for c in e.admitted),
                     work_capped=bool(st.work is not None and st.work.over()) or bool(st.aborted))
            ts = st.stats() if st.work is not None else {}
            a["target"] = {k: v for k, v in ts.items()}
            kl = [ln for ln in e.learners if getattr(ln, "name", "") == "kinds"]
            if kl:
                a["kinds_stats"] = {k: v for k, v in kl[0].stats.items() if k not in ("library", "config")}
            if diag and st.queued:
                d = [flips(st, c, seeds) for c in st.queued[:diag]]
                v = sorted(x for x in d if x is not None)
                a["diag_flip_positions"] = dict(label="DIAGNOSTIC ONLY, uncounted, never scored", candidates=len(d), none=d.count(None),
                                                min=v[0] if v else None, median=v[len(v) // 2] if v else None, max=v[-1] if v else None,
                                                one_flip=sum(x == 1 for x in v))
                same = [traced_vs_full(st, c, seeds) for c in st.queued[:diag]]
                a["diag_traced_vs_full"] = dict(label="DIAGNOSTIC ONLY, uncounted, never scored; differences must be 0", compared=len(same),
                                                differences=same.count(False))
        a["seconds"] = round(time.time() - t1, 1)
        res["arms"][name] = a
        print(time.strftime("%H:%M:%S"), kind, seed, name, json.dumps({k: a.get(k) for k in ("N_max", "K", "composition_budget", "questions", "closed",
              "admitted", "admitted_kinds", "work_capped", "seconds", "crash")}), flush=True)
    res["seconds"] = round(time.time() - t0, 1)
    with open(os.path.join(out_dir, "%s_%d.json" % (kind, seed)), "w") as f:
        json.dump(res, f, indent=1, sort_keys=True, default=str)
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("invent_dir"); ap.add_argument("out_dir"); ap.add_argument("--procs", type=int, default=2)
    ap.add_argument("--jobs", default="records:201,tables:200"); ap.add_argument("--diag", type=int, default=200)
    a = ap.parse_args()
    os.makedirs(a.out_dir, exist_ok=True)
    shas = {}
    for name, p in (("invent.py", os.path.join(a.invent_dir, "invent.py")), ("f1b_dry.py", os.path.abspath(__file__)),
                    ("kinds.py", os.path.join(ROOT, "core", "kinds.py")), ("kinds_target.py", os.path.join(ROOT, "core", "kinds_target.py")),
                    ("target.py", os.path.join(ROOT, "core", "target.py")), ("engine.py", os.path.join(ROOT, "core", "engine.py")),
                    ("target_bounds.json", os.path.join(ROOT, "core", "target_bounds.json")), ("kinds_bounds.json", os.path.join(ROOT, "core", "kinds_bounds.json"))):
        with open(p, "rb") as f:
            shas[name] = hashlib.sha256(f.read()).hexdigest()
    print("F1b step 1, %s; shas %s" % (LABEL, json.dumps(shas, sort_keys=True)), flush=True)
    jobs = [(k, int(s), os.path.abspath(a.invent_dir), os.path.abspath(a.out_dir), a.diag) for k, s in (j.split(":") for j in a.jobs.split(","))]
    if a.procs > 1:
        from multiprocessing import Pool
        with Pool(a.procs, maxtasksperchild=1) as p:
            R = p.map(one, jobs, chunksize=1)
    else:
        R = [one(j) for j in jobs]
    with open(os.path.join(a.out_dir, "summary.json"), "w") as f:
        json.dump(dict(label=LABEL, shas=shas, builds=[dict(kind=r["kind"], seed=r["seed"], arms=r["arms"]) for r in R]), f, indent=1, sort_keys=True, default=str)


if __name__ == "__main__":
    main()
