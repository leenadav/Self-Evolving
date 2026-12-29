"""LLM proof of concept on the one engine (core v1 unchanged): invented formats, arms at the same question budget.
    python3 run.py write OUT dev|test ARM [MODEL.gguf]      write the rule shapes (LLM arms: needs llama_cpp; one process, all cores)
    python3 run.py solve OUT dev|test ARM                   run the engine with those shapes and score it (4 processes)
Writing is apart from solving only so that the model is loaded once; the writer sees the example files and the 'info' answers, which are asked again
(same random stream, so the same questions) and charged in the solving run. ARM: off, random, randomtime, or any name for an LLM."""
import json
import os
import random
import sys
import time

os.environ["OMP_NUM_THREADS"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [ROOT]
from multiprocessing import Pool
from core import scoring as SC
from core.engine import Config, LearnerSpec, UnifiedEngine
from adapter.format import FormatAdapter, test_set
from adapter.format.config import CONFIG, CONTRADICTION
from learners.llm_proposer.proposer import ProposerLearner
from learners.llm_proposer.writers import LLMWriter, RandomWriter
from unified.poc_llm import invent as I
from unified.wire import composition_spec

B, SEEDS, LINES = 20000, 5, 40
SETS = dict(dev=lambda: I.dev_formats(0, 4), test=lambda: I.test_formats(100, 2))


class Said:
    """Replays what was written for this format."""
    def __init__(self, L): self.L = L
    def write(self, files, info, n, r): return self.L[:n]


def proposer(ad, writer, lines):
    return LearnerSpec("llm_proposer", lambda checker, seeds, rng, say: ProposerLearner(checker, seeds, random.Random("proposer"), say, writer, ad.mutate, CONTRADICTION, lines=lines))


def seeds_of(f): r = random.Random("seeds %s" % f.seed); return [f.make(r) for _ in range(SEEDS)]


def solve(a):
    (seed, fams), arm, L = a; f = I.Format(seed, fams); ad = FormatAdapter("invented", None); from core.questions import Checker; import hashlib
    key = lambda x: hashlib.sha256(x).hexdigest()[:16]; S = seeds_of(f); o = Checker(I.Raw(f), B, key); t0 = time.time(); c0 = time.process_time()
    cfg = dict(CONFIG, flags={"composition": True, "llm_proposer": arm != "off"}); specs = [proposer(ad, Said(L), len(L)), composition_spec(ad)]
    e = UnifiedEngine(specs, Config(**cfg), o, make_changed=ad.mutate); crash = None
    try: e.run(S, random.Random("engine %s" % f.seed))
    except Exception as x: crash = repr(x)[:200]
    dt = time.time() - t0; cpu = time.process_time() - c0; t = random.Random("test %s" % f.seed); files = [f.make(t) for _ in range(40)]; T, y, _ = test_set(files, Checker(I.Raw(f), None, key), t)
    yes = lambda x: e.verdict(x).p_yes() >= .5
    valid = sum(yes(f.make(t)) for _ in range(100)) / 100; caught = [sum(not yes(f.make(t, i)) for _ in range(60)) / 60 for i in range(2)]
    log = e.learners[0].log if arm != "off" and e.learners else []
    return dict(seed=f.seed, arm=arm, rels=[(k.name, k.text) for k in f.rels], balanced=SC.balanced(y, [yes(x) for x in T])[0], valid=valid, caught=caught, found=[valid >= .95 and c >= .9 for c in caught],
                questions=o.used, emitted=len(e.emitted), seconds=dt, cpu_seconds=cpu, crash=crash, written=len(L), status={s: sum(r["status"] == s for r in log) for s in ("refused", "no fit", "fits by luck", "time", "kept")},
                rules=[(c.text[:160], c.proposers) for c in e.admitted], log=log if arm != "randomtime" else [])


def main():
    what, OUT, part, arm = sys.argv[1:5]; F = SETS[part](); os.makedirs(OUT, exist_ok=True); W = "%s/written_%s_%s.json" % (OUT, part, arm)
    if what == "write":
        w = LLMWriter(sys.argv[5], threads=int(os.environ.get('LLM_THREADS', '4'))); out = {}; ad = FormatAdapter("invented", None); from core.questions import Checker; import hashlib
        for f in F:
            S = seeds_of(f); p = ProposerLearner(Checker(I.Raw(f), B, lambda x: hashlib.sha256(x).hexdigest()[:16]), S, random.Random("proposer"), None, None, ad.mutate, CONTRADICTION); info = p.info()
            t0 = time.time(); k0 = w.tokens; out[f.seed] = dict(lines=w.write(S, info, LINES, random.Random("write %s" % f.seed)), seconds=0, info=info); out[f.seed].update(seconds=time.time() - t0, tokens=w.tokens - k0)
            print(f.seed, len(out[f.seed]["lines"]), "lines", round(out[f.seed]["seconds"]), "s", flush=True); json.dump(out, open(W, "w"), indent=0)
        return
    if arm == "off": L = {f.seed: [] for f in F}
    elif arm.startswith("random"): L = {f.seed: RandomWriter().write(None, None, LINES if arm == "random" else 1000, random.Random("%s %s" % (arm, f.seed))) for f in F}
    else: L = {k: v["lines"] for k, v in json.load(open(W)).items()}
    with Pool(4, maxtasksperchild=1) as p: R = p.map(solve, [((f.seed, f.fams), arm, L[f.seed]) for f in F], chunksize=1)
    json.dump(R, open("%s/result_%s_%s.json" % (OUT, part, arm), "w"), indent=0)
    n = len(R); st = {k: sum(r["status"][k] for r in R) for k in R[0]["status"]}
    print("%-22s relations found %d of %d | both %d of %d | balanced %.3f | valid accepted %.3f | questions %d | solve s %.0f | written %d %s | crashes %d" % (arm, sum(map(sum, [r["found"] for r in R])), 2 * n, sum(all(r["found"]) for r in R), n,
          sum(r["balanced"] for r in R) / n, sum(r["valid"] for r in R) / n, sum(r["questions"] for r in R) / n, sum(r["seconds"] for r in R) / n, sum(r["written"] for r in R), st, sum(bool(r["crash"]) for r in R)))
    fam = {}
    for r in R:
        for (k, _), c in zip(r["rels"], r["found"]): fam.setdefault(k, []).append(int(c))
    print("   ", " ".join("%s %d/%d" % (k, sum(v), len(v)) for k, v in sorted(fam.items(), key=lambda z: int(z[0][1:]))))


if __name__ == "__main__": main()
