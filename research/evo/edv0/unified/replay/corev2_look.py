"""CORE_V2_COMPARE section 2 look runner: arms of the one engine on FORMAT-2's 8 development formats x 3 builds, scored on the TRAIN-SIDE
PROXY only. The test is never scored here: its answers are checked against FORMAT-1's (the runner stops on a difference) and its hashes are
fenced, nothing else. Development formats only; never a fresh format.

    python3 -B corev2_look.py OUT BINARY --arm NAME=FLAGS [--arm NAME=FLAGS ...] [--formats f ...] [--builds 0 1 2] [--budget 20000]
    FLAGS: a comma list from two_sided, split, kinds, repair, probe, or 'v1' for none (core v1.1). Example: --arm A=v1 --arm A+F4=two_sided

Per format and build (same files, seeds and rng labels as format2_replay.py and every arm):
  test     80 files x 12 copies, rng 'test dev <f>', answers equal to FORMAT-1's stored ones (else stop). Hashes fenced, never scored.
  proxy    400 items: for each of the 5 seeds, 80 changed copies by the adapter's change maker (the confirmation maker), rng label
           'core-v2 proxy <f> <b>', distinct and hash-disjoint from the test set and the seeds (a colliding draw is redrawn and counted). Labelled by the
           parser OUTSIDE the 20,000 budget ("proxy labelling", counted and printed). Hashes fenced from every arm's questions; never fed to
           any learner.
  fence    every arm's checker refuses (charged, not run, counted) any question whose key is a test or proxy key (COMMON_RULE section 4;
           hash only; the core Checker's fence). The fenced count and its share of the build's questions are printed per arm.
  dry run  counts-only, train side, per arm and menu: the arm with K = 0 and no N_max on the same seeds and rng labels, 20,000 questions,
           fenced; no test or proxy item is read for a score. N_max = max(5000, emitted), K = ceil(ln(0.05 / N_max) / ln(0.95)). The
           engine's emitted set includes every program the repair stage visits, so N_max follows repair. Plug-in shares are stated and the
           same in both runs: kinds = its full count, repair = REPAIR_SHARE.
  run      the arm with that N_max and K, the learners held to budget - K and K kept for confirmation (r1_run.ReserveChecker), confirm
           label = the format adapter's confirm_label(f, b) for every arm (the same draw for every arm), over_cap 'raise'.
  score    rules-first balanced accuracy on the proxy, ADAPTER-ABLATED (primary) and full; false-accept rate = share of parser-refused
           proxy items the engine accepts. A crash counts as accepts everything.
--smoke runs every stage and never scores the proxy (no balanced, no false-accept, no verdicts): a runner check, not a look.
Writes OUT/<arm>/<f>_<b>.json and OUT/proxy_<f>_<b>.json (proxy item hashes and labels, no bytes) and prints one line per run."""
import argparse
import hashlib
import json
import math
import os
import random
import sys
import time

os.environ["OMP_NUM_THREADS"] = "1"  # speed only, as in FORMAT-2
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, HERE]

DEV = ("png", "gif", "bmp", "gzip", "wav", "jpeg", "lz4", "bplist")
FILES, K_SEEDS, PER_SEED, NMIN = 80, 5, 80, 5000
REPAIR_SHARE = 500000   # the repair stage's stated share of N_max, the SAME in the dry run and the real run (CF 03:15Z (3); = item 1's EVAL_CAP;
                        # chosen after a runtime smoke, not after a score; to be stated in COMPARE before any scored look)
FLAGS = ("two_sided", "split", "kinds", "repair", "probe")
OLD = os.environ.get("OLD", "/mnt/project-files/newhost/format1/dev2")   # FORMAT-1's stored answers (read only)


def k_for(n_max):
    return int(math.ceil(math.log(0.05 / n_max) / math.log(0.95)))


def key(x):
    return hashlib.sha256(x).hexdigest()[:16]   # the format adapter's checker key


def parse_arm(s):
    name, _, fl = s.partition("=")
    flags = () if fl in ("", "v1") else tuple(fl.split(","))
    bad = set(flags) - set(FLAGS)
    if not name or bad:
        raise SystemExit("bad --arm %r (unknown flags %s)" % (s, sorted(bad)))
    return name, flags


def proxy_draw(seeds, test_keys, mutate, r, per=PER_SEED):
    """PER_SEED changed copies of each seed, distinct, hash-disjoint from the test keys and from the seeds (CF (2): a proxy item equal to a
    seed would fence the seed itself). Returns (items, redrawn)."""
    seed_keys = {key(s) for s in seeds}; P, pk, redrawn = [], set(), 0
    for s in seeds:
        n = 0
        while n < per:
            x = mutate(s, seeds, r); k = key(x)
            if k in test_keys or k in seed_keys or k in pk:
                redrawn += 1
                continue
            P.append(x); pk.add(k); n += 1
    return P, redrawn


def fenced_in_confirm(drawn, fence):
    """CF (2): how many distinct confirmation-drawn items are fenced (answered refused without being run)."""
    return len({key(x) for x in drawn} & fence)


def good(ad, f, r, n):
    """format2_replay.py's good(), copied unchanged (importing that script runs its command line)."""
    from dev_makers import MAKE
    o = ad.checker(None); out = []
    while len(out) < n:
        x = MAKE[f](r)
        if x not in out and o(x) and len(x) < 6000:
            out.append(x)
    o.close(); return out


def data(ad, f, b):
    """Test (checked against FORMAT-1, fenced, never scored), seeds and the proxy, as the module docstring says."""
    from adapter.format import test_set
    old = json.load(open("%s/%s_%d.json" % (OLD, f, b)))
    for again in range(6):  # as run2.py / format2_replay.py: the stored answers are the reference
        t = random.Random("test dev %s" % f); files = good(ad, f, t, FILES); o = ad.checker(None); T, y, g = test_set(files, o, t); o.close()
        if y == old["y"] and g == old["g"]:
            break
    if not (y == old["y"] and g == old["g"]):
        raise SystemExit("not the same test: %s %d" % (f, b))
    seeds = [s for s in good(ad, f, random.Random("seeds dev %s %d" % (f, b)), K_SEEDS + 3) if s not in files][:K_SEEDS]
    test_keys = {key(x) for x in T}
    P, redrawn = proxy_draw(seeds, test_keys, ad.mutate, random.Random("core-v2 proxy %s %d" % (f, b)))
    lab = ad.checker(None); py = lab.many(P); labelling = lab.used; lab.close()
    return dict(seeds=seeds, test_keys=test_keys, P=P, py=py, labelling=labelling, redrawn=redrawn)


def make_engine(ad, chk, flags, n_max, K, label, say):
    from adapter.format.config import CONFIG
    from core import kinds as KD
    from core import repair as RP
    from core.engine import Config, LearnerSpec, UnifiedEngine
    from unified.wire import composition_spec
    specs, fl = [composition_spec(ad)], {"composition": True}
    kcfg = KD.KindConfig.load_global(); rcfg = RP.RepairConfig.load_global()
    shares = {}   # each plug-in's stated share; the engine's N_max (Config) is the arm's, from the dry run
    if "kinds" in flags:
        kn = sum(KD.count_formula(kcfg).values()); shares["kinds"] = kn
        specs.append(LearnerSpec("kinds", KD.factory(kcfg, ad.mutate, kn, {"kinds": kn}))); fl["kinds"] = True
    repair = probe = None
    if "repair" in flags:
        repair = RP.RepairStage(rcfg, kcfg, REPAIR_SHARE, {"repair": REPAIR_SHARE})   # same stated share in the dry and the real run
    if "probe" in flags:
        probe = RP.ProbeStage(rcfg, ad.mutate)
    c = Config(fl, combine=CONFIG["combine"], K=K, N_max=n_max, tolerance=CONFIG["tolerance"], min_fire=CONFIG["min_fire"], check=CONFIG["check"],
               confirm_label=label if K > 0 else None, two_sided="two_sided" in flags, choice="split" if "split" in flags else "random",
               repair=repair is not None, probe=probe is not None)
    return UnifiedEngine(specs, c, chk, make_changed=ad.mutate, say=say, repair_stage=repair, probe_stage=probe)


def checker(ad, budget, reserve, fence):
    from adapter.format.adapter import ParserOracle
    from r1_run import ReserveChecker
    return ReserveChecker(ParserOracle(ad.name, ad.binary), budget, reserve, key=key, fence=fence)


def one(job):
    f, b, arms, binary, out, budget, smoke = job
    os.dup2(os.open(os.devnull, os.O_WRONLY), 2)
    from adapter.format import FormatAdapter
    from adapter.format.config import confirm_label
    from core import scoring as SC
    full = FormatAdapter(f, binary); t0 = time.time(); D = data(full, f, b)
    fence = frozenset(D["test_keys"]) | frozenset(key(x) for x in D["P"])
    neg = [i for i, a in enumerate(D["py"]) if not a]
    with open(os.path.join(out, "proxy_%s_%d.json" % (f, b)), "w") as fh:
        json.dump(dict(format=f, build=b, keys=[key(x) for x in D["P"]], y=D["py"], labelling=D["labelling"], redrawn=D["redrawn"],
                       seeds_sha=[hashlib.sha256(s).hexdigest() for s in D["seeds"]]), fh)
    lines = []
    for name, flags in arms:
        res = dict(format=f, build=b, arm=name, flags=list(flags), budget=budget, proxy_labelling=D["labelling"], proxy_redrawn=D["redrawn"], menus={})
        for menu, ad in (("ablated", full.ablated()), ("full", full)):
            r = dict()
            ch = checker(ad, budget, 0, fence)
            try:   # counts-only dry run: K = 0, no N_max, train side; the proxy and test are not read for a score
                e = make_engine(ad, ch, flags, None, 0, None, lambda *m: None); e.run(D["seeds"], random.Random("engine 2 %s %d" % (f, b)))
                r["dry_emitted"] = len(e.emitted)
            except Exception as x:
                r["dry_emitted"], r["dry_crash"] = None, repr(x)[:300]
            r["dry_questions"] = ch.used; ch.raw.close()
            n_max = max(NMIN, r["dry_emitted"] or 0); K = k_for(n_max)
            r.update(N_max=n_max, K=K, learner_budget=budget - K)
            ch = checker(ad, budget, K, fence); said = []; e = None; t1 = time.time()
            try:
                e = make_engine(ad, ch, flags, n_max, K, confirm_label(f, b), lambda *m: said.append(" ".join(map(str, m))[:300]))
                e.run(D["seeds"], random.Random("engine 2 %s %d" % (f, b)))
                V = None if smoke else [e.verdict(x) for x in D["P"]]   # --smoke: the proxy is never scored
            except Exception as x:
                V = None; r["crash"] = repr(x)[:300]
            if smoke:
                p = None
            elif V is None:
                p = [1.0] * len(D["P"])
            else:
                p = [float(v.p_yes()) for v in V]
            if p is not None:
                ev = SC.evaluate(D["py"], [SC.Verdict.yes_no(v) for v in p], None, SC.RULES_FIRST)
                r.update(balanced=ev["combined"]["balanced"], recall_yes=ev["combined"]["recall_yes"], recall_no=ev["combined"]["recall_no"],
                         false_accept=sum(p[i] >= .5 for i in neg) / max(len(neg), 1), proxy_p=p)
            r.update(questions=ch.used, by_role=ch.ledger.by_role(),
                     by_phase=ch.ledger.by_phase(), fenced=ch.fenced, fenced_share=ch.fenced / max(ch.used, 1), ledger_digest=ch.ledger.digest(),
                     seconds=time.time() - t1)
            if e is not None:
                r.update(emitted=len(e.emitted), capped=e.capped, overflow=e.overflow, closed=len(e.closed), admitted=len(e.admitted),
                         rules=[c.text[:200] for c in e.admitted], config_sha=e.cfg.sha())
                if K > 0 and getattr(e, "confirm_drawn", None) is not None:
                    r["confirm_draw_sha"] = hashlib.sha256(repr(e.confirm_drawn).encode()).hexdigest()
                    r["fenced_in_confirm"] = fenced_in_confirm(e.confirm_drawn, fence)   # CF (2): fenced confirm draws, printed apart
            ch.raw.close(); res["menus"][menu] = r
        res["seconds"] = time.time() - t0
        d = os.path.join(out, name); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "%s_%d.json" % (f, b)), "w") as fh:
            json.dump(res, fh, sort_keys=True, default=str)
        a, fu = res["menus"]["ablated"], res["menus"]["full"]
        if smoke:
            lines.append("%s %s %d SMOKE (not scored): N_max %d/%d, K %d/%d, questions %d/%d, fenced %d/%d, admitted %s/%s%s" % (
                name, f, b, a["N_max"], fu["N_max"], a["K"], fu["K"], a["questions"], fu["questions"], a["fenced"], fu["fenced"], a.get("admitted"),
                fu.get("admitted"), " CRASH" if "crash" in a or "crash" in fu else ""))
            continue
        lines.append("%s %s %d ablated %.3f FA %.3f (N_max %d, K %d, learners %d, fenced %d) full %.3f%s" % (
            name, f, b, a["balanced"], a["false_accept"], a["N_max"], a["K"], a["learner_budget"], a["fenced"], fu["balanced"],
            " CRASH" if "crash" in a or "crash" in fu else ""))
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out"); ap.add_argument("binary"); ap.add_argument("--arm", action="append", required=True)
    ap.add_argument("--formats", nargs="*", default=list(DEV)); ap.add_argument("--builds", nargs="*", type=int, default=[0, 1, 2])
    ap.add_argument("--budget", type=int, default=20000); ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--smoke", action="store_true", help="run every stage but never score the proxy (a runner check, not a look)")
    a = ap.parse_args()
    assert all(f in DEV for f in a.formats), "development formats only"
    arms = [parse_arm(s) for s in a.arm]; os.makedirs(a.out, exist_ok=True)
    with open(os.path.abspath(__file__), "rb") as fh:
        me = hashlib.sha256(fh.read()).hexdigest()
    print("core v2 %s (proxy only, test never scored): arms %s; budget %d; runner %s" % ("SMOKE, nothing scored" if a.smoke else "look", arms, a.budget, me),
          flush=True)
    jobs = [(f, b, arms, a.binary, a.out, a.budget, a.smoke) for f in a.formats for b in a.builds]
    from multiprocessing import Pool
    with Pool(a.procs, maxtasksperchild=1) as p:
        for lines in p.imap_unordered(one, jobs, chunksize=1):
            for ln in lines:
                print(time.strftime("%H:%M:%S"), ln, flush=True)


if __name__ == "__main__":
    main()
