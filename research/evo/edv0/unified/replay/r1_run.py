"""CORE_V2_COMPARE §5 R1 check: core v2 item 1 (invented kinds, flag 'kinds') on a batch of invented formats it was not designed on, labelled
"out of sample (generator known to the designers)". Dev only, no counted claim.

    python3 -B r1_run.py BATCH_JSON INVENT_DIR OUT_DIR [--procs 4]

BATCH_JSON is r1_batch.py's output (Baselines; c199a552); INVENT_DIR holds FORMAT-2's invent.py (dc5f6b8b), imported unchanged. Per (kind, seed):
  files and seeds exactly as invented_run.py / r1_batch.py: 40 test files (rng 't<seed>'), 5 seed files (rng 's<seed>'), 12 changed copies
  per test file (the format adapter's test_set, rng 't<seed>' continued). The checker is the invented format's own reader (one call = one
  question). Test items are fenced from every question (hash only, charged, refused, counted).
  Counts-only dry run first (train side: seeds and questions only, no test item read, no score): the composition learner alone at K = 0,
  N_max unset, 20,000 questions, per menu, counts its emitted rule texts; kinds.dry_run counts the language's programs (exact = formula).
  N_max per arm = max(5000, dry-run count); K = ceil(ln(0.05 / N_max) / ln(0.95)); the learners get 20,000 - K questions, K is held back
  for the confirmation stage only (ReserveChecker below; no core file changes).
  Arms: v11 = core v1.1, composition only; f1 = v1.1 + item 1 (composition, then kinds, global bounds; kinds sees the composition learner's
  accepted propose/repair answers, PI option B); over_cap stays 'raise' (CF: a real run past its N_max raises, never caps silently, and
  counts as a crash); each with the full
  menu and the ADAPTER-ABLATED menu; plus f1 ablated with walks off (the S4/S5 ablation row). Same seeds, rng labels and budget for all.
Prints per format and arm: ablated and full rules-first balanced accuracy, questions by role, N_max, K, emitted, capped, closed, admitted
(and admitted kinds), kinds counts (evaluated, survivors, kinds after dedupe, vacuous); then the batch summary. A crash counts as
"accepts everything" (0.5). Writes one json per format and summary.json."""
import argparse
import hashlib
import json
import math
import os
import random
import sys
import time

os.environ["OMP_NUM_THREADS"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, HERE]

from core.questions import Checker, default_key  # noqa: E402

B, PER, NTEST, NSEED, NMIN = 20000, 12, 40, 5, 5000
LABEL = "out of sample (generator known to the designers)"
ARMS = (("v11_full", False, False, True), ("v11_ablated", False, True, True), ("f1_full", True, False, True), ("f1_ablated", True, True, True),
        ("f1_ablated_walks_off", True, True, False))   # name, kinds on, ablated menu, walks


def k_for(n_max):
    """COMPARE §6: K = ceil(ln(0.05 / N_max) / ln(0.95)); 225 at 5,000, 315 at 500,000."""
    return int(math.ceil(math.log(0.05 / n_max) / math.log(0.95)))


class ReaderRaw(object):
    """The invented format's own reader as the field's checker transport: answer(items) -> [bool]. A reader that raises rejects (counted)."""
    def __init__(self, ok):
        self.ok, self.raised = ok, 0

    def answer(self, part):
        out = []
        for x in part:
            try:
                out.append(bool(self.ok(x)))
            except Exception:
                self.raised += 1; out.append(False)
        return out

    def close(self):
        pass


class ReserveChecker(Checker):
    """The core Checker with K questions held back for role 'confirm': every other role may use budget - reserve, so the learners get
    20,000 - K (COMPARE §6) and the confirmation stage can always ask its K. Counting, caching, fence and ledger are the core's."""
    def __init__(self, raw, budget, reserve, **kw):
        Checker.__init__(self, raw, budget, **kw); self.reserve = reserve

    def _room(self):
        return self.budget - self.used - (0 if self.role == "confirm" else self.reserve)

    def many(self, xs):
        todo = [x for x in dict.fromkeys(xs) if x not in self.cache]
        if len(todo) > self._room():
            self.ledger.note("budget: %d asked, %d left in role %s" % (len(todo), self._room(), self.role))
            raise RuntimeError("budget")
        return Checker.many(self, xs)

    def left(self):
        return self._room()


class InventedFormat(object):
    """The format field's adapter pieces for an invented format: the format adapter's mutate, test_set and menus, unchanged; the checker is
    the format's own reader instead of a parser binary. No learning code."""
    field = "format"

    def __init__(self, ok, ablated=False):
        from adapter.format.adapter import mutate
        from adapter.format.menu import build_menu, ablated_menu
        self.ok, self.mutate, self.is_ablated = ok, mutate, ablated
        self.menu = ablated_menu() if ablated else build_menu()

    def checker(self, budget=None, reserve=0, fence=()):
        raw = ReaderRaw(self.ok)
        if budget is None:
            return Checker(raw, None, default_key)
        return ReserveChecker(raw, budget, reserve, key=default_key, fence=fence)


def data(I, kind, seed):
    from adapter.format.adapter import test_set
    make, ok = getattr(I, kind)(seed)
    t = random.Random("t%d" % seed); files = [make(t) for _ in range(NTEST)]
    r = random.Random("s%d" % seed); seeds = [make(r) for _ in range(NSEED)]
    if not all(ok(x) for x in files + seeds):
        raise ValueError("not usable (r1_batch.py lists usable seeds only)")
    lab = InventedFormat(ok).checker(None); T, y, g = test_set(files, lab, t, PER); lab.close()
    return ok, seeds, T, y, g


def engine(ad, checker, kinds_on, walks, n_max, K, shares, label, say):
    from adapter.format.config import CONFIG
    from core import kinds as KD
    from core.engine import Config, LearnerSpec, UnifiedEngine
    from unified.wire import composition_spec
    specs = [composition_spec(ad)]; flags = {"composition": True}
    if kinds_on:
        cfg = KD.KindConfig.load_global() if walks else KD.KindConfig.load_global(walks=False)
        specs.append(LearnerSpec("kinds", KD.factory(cfg, ad.mutate, n_max, shares))); flags["kinds"] = True
    c = Config(flags, combine=CONFIG["combine"], K=K, N_max=n_max, tolerance=CONFIG["tolerance"], min_fire=CONFIG["min_fire"], check=CONFIG["check"],
               confirm_label=label if K > 0 else None)
    return UnifiedEngine(specs, c, checker, make_changed=ad.mutate, say=say)


def dry(ok, seeds, fence, kind, seed, ablated):
    """Counts-only, train side: composition alone, K = 0, N_max unset, 20,000 questions. Returns (emitted, questions, crash)."""
    ad = InventedFormat(ok, ablated); ch = ad.checker(B, 0, fence)
    try:
        e = engine(ad, ch, False, True, None, 0, None, None, lambda *a: None); e.run(seeds, random.Random("r1 engine %s %d" % (kind, seed)))
        return len(e.emitted), ch.used, None
    except Exception as x:
        return None, ch.used, repr(x)[:200]


def one(job):
    kind, seed, invent_dir, out_dir = job
    sys.path.insert(0, invent_dir)
    import invent as I
    from core import kinds as KD
    from core import scoring as SC
    t0 = time.time(); ok, seeds, T, y, g = data(I, kind, seed)
    fence = frozenset(default_key(x) for x in T)
    res = dict(kind=kind, seed=seed, label=LABEL, test_items=len(T), test_accepted=sum(y), dry={}, arms={})
    for ablated in (False, True):
        em, q, crash = dry(ok, seeds, fence, kind, seed, ablated)
        res["dry"]["composition_" + ("ablated" if ablated else "full")] = dict(emitted=em, questions=q, crash=crash)
    for walks in (True, False):
        cfg = KD.KindConfig.load_global() if walks else KD.KindConfig.load_global(walks=False)
        per, n, capped = KD.dry_run(cfg, seeds)
        res["dry"]["kinds_walks_" + ("on" if walks else "off")] = dict(per_size={str(s): list(v) for s, v in per.items()}, programs=n, capped=capped)
    for name, kinds_on, ablated, walks in ARMS:
        comp = res["dry"]["composition_" + ("ablated" if ablated else "full")]["emitted"] or 0
        kn = res["dry"]["kinds_walks_" + ("on" if walks else "off")]["programs"] if kinds_on else 0
        n_max = max(NMIN, comp + kn); K = k_for(n_max)
        shares = dict(composition=n_max - kn, kinds=kn) if kinds_on else None
        ad = InventedFormat(ok, ablated); ch = ad.checker(B, K, fence); said = []
        a = dict(N_max=n_max, K=K, learner_budget=B - K, shares=shares, kinds_on=kinds_on, ablated=ablated, walks=walks)
        e = None
        try:
            e = engine(ad, ch, kinds_on, walks, n_max, K, shares, "r1 confirm %s %d %s" % (kind, seed, name), lambda *m: said.append(" ".join(map(str, m))[:300]))
            e.run(seeds, random.Random("r1 engine %s %d" % (kind, seed)))
            ev = SC.evaluate(y, [e.verdict(x) for x in T], None, SC.RULES_FIRST)
            a.update(balanced=ev["combined"]["balanced"], recall_yes=ev["combined"]["recall_yes"], recall_no=ev["combined"]["recall_no"],
                     rules_decided=ev["share"]["rules_decided"])
        except Exception as x:
            a.update(balanced=0.5, crash=repr(x)[:300])
        a.update(questions=ch.used, by_role=ch.ledger.by_role(), fenced=ch.fenced, reader_raised=ch.raw.raised, ledger_digest=ch.ledger.digest())
        if e is not None:
            if K > 0 and getattr(e, "confirm_drawn", None) is not None:
                a.update(confirm_K=K, confirm_draw_sha=hashlib.sha256(repr(e.confirm_drawn).encode()).hexdigest())
            a.update(emitted=len(e.emitted), capped=e.capped, overflow=e.overflow, closed=len(e.closed), admitted=len(e.admitted),
                     admitted_kinds=sum("kinds" in getattr(c, "proposers", []) for c in e.admitted),
                     admitted_kind_texts=sorted(c.text for c in e.admitted if "kinds" in getattr(c, "proposers", [])))
            kl = [ln for ln in e.learners if getattr(ln, "name", "") == "kinds"]
            if kl:
                a["kinds_stats"] = {k: v for k, v in kl[0].stats.items() if k != "library"}
        res["arms"][name] = a
    res["seconds"] = time.time() - t0
    with open(os.path.join(out_dir, "%s_%d.json" % (kind, seed)), "w") as f:
        json.dump(res, f, indent=1, sort_keys=True, default=str)
    print(time.strftime("%H:%M:%S"), kind, seed, " ".join("%s %.3f (N_max %d, K %d, learners %d)" % (n, res["arms"][n]["balanced"], res["arms"][n]["N_max"],
          res["arms"][n]["K"], res["arms"][n]["learner_budget"]) for n, *_ in ARMS), "%.0fs" % res["seconds"], flush=True)
    return res


def summary(R):
    out = dict(label=LABEL, formats=len(R), arms={})
    for name, *_ in ARMS:
        v = [r["arms"][name]["balanced"] for r in R]
        out["arms"][name] = dict(mean=sum(v) / len(v), crashes=sum("crash" in r["arms"][name] for r in R), capped=sum(bool(r["arms"][name].get("capped")) for r in R),
                                 admitted_kinds=sum(r["arms"][name].get("admitted_kinds", 0) for r in R))
    d = [r["arms"]["f1_ablated"]["balanced"] - r["arms"]["v11_ablated"]["balanced"] for r in R]
    out["f1_minus_v11_ablated"] = dict(mean=sum(d) / len(d), above_005=sum(x >= .05 for x in d), below_005=sum(x <= -.05 for x in d))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("batch"); ap.add_argument("invent_dir"); ap.add_argument("out_dir"); ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    with open(a.batch) as f:
        raw = f.read()
    batch = json.loads(raw)["batch"]; os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.invent_dir, "invent.py"), "rb") as f:
        inv = hashlib.sha256(f.read()).hexdigest()
    with open(os.path.abspath(__file__), "rb") as f:
        me = hashlib.sha256(f.read()).hexdigest()
    print("R1 check, %s: %d formats; batch sha256 %s; invent.py %s; r1_run.py %s" % (LABEL, len(batch), hashlib.sha256(raw.encode()).hexdigest(), inv, me), flush=True)
    jobs = [(k, s, os.path.abspath(a.invent_dir), os.path.abspath(a.out_dir)) for k, s in batch]
    if a.procs > 1:
        from multiprocessing import Pool
        with Pool(a.procs, maxtasksperchild=1) as p:
            R = p.map(one, jobs, chunksize=1)
    else:
        R = [one(j) for j in jobs]
    S = summary(R); S.update(batch_sha256=hashlib.sha256(raw.encode()).hexdigest(), invent_sha256=inv, runner_sha256=me)
    with open(os.path.join(a.out_dir, "summary.json"), "w") as f:
        json.dump(S, f, indent=1, sort_keys=True)
    print("%-22s %-8s %-8s %-7s %s" % ("arm", "mean", "crashes", "capped", "admitted kinds"))
    for name, *_ in ARMS:
        s = S["arms"][name]; print("%-22s %.3f    %-8d %-7d %d" % (name, s["mean"], s["crashes"], s["capped"], s["admitted_kinds"]))
    d = S["f1_minus_v11_ablated"]
    print("f1 - v11 (ADAPTER-ABLATED): mean %+.3f; at least +0.05 on %d of %d, at most -0.05 on %d of %d" % (d["mean"], d["above_005"], len(R), d["below_005"], len(R)))


if __name__ == "__main__":
    main()
