"""Stage 2: a small yes/no decision model (jevos-v4, a local open model in the style of TypeSafe's Jev) as a RANKER of rule shapes. It writes nothing.
    python3 rank.py score OUT MODEL.gguf     ask the model once about each shape of one fixed random pool (no format is shown, so one list serves all)
    python3 rank.py fit OUT                  which shapes of the pool capture each hidden relation of the test formats (truth only used for scoring)
    python3 rank.py report OUT               how many shapes must be tried until a relation is caught: ranked, random order, shortest first
A shape CATCHES a relation if the filled-in rule, found from five example files only, accepts 98% of valid files and rejects 90% of files that break it."""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [ROOT]
from multiprocessing import Pool
from learners.llm_proposer.language import Bound, Refused, Template, TimeUp, limit
from learners.llm_proposer.writers import RandomWriter
from unified.poc_llm.run import SETS, seeds_of

POOL = 1000
TEXT = ("A designer of a binary file format makes one byte depend on others, so that damaged files are refused. b is the list of byte values of a file, len(b) its length. "
        "P, Q, R are positions, K, A, C are constants.")
ASK = "Is this a sensible rule that a real file format designer would choose, neither trivial nor meaningless? Rule: %s"


def pool(): return RandomWriter().write(None, None, POOL, random.Random("pool"))


def score(OUT, path):
    from llama_cpp import Llama
    import time
    m = Llama(model_path=path, n_ctx=1024, n_threads=4, logits_all=False, verbose=False); t0 = time.time(); out = []
    zero, one = (m.tokenize(s.encode(), add_bos=False)[-1] for s in ("0", "1")); assert zero != one
    for s in pool():
        # the model's own prompt form (feder-cr/jev src/prompt.hpp): bos, evidence, question; read the scores of "0" and "1"
        ids = m.tokenize(("<evidence>\n%s\n</evidence>\n\nQuestion: %s\nAnswer:" % (TEXT, ASK % s)).encode(), add_bos=True, special=True)
        n = m.n_tokens; same = 0
        while same < min(n, len(ids) - 1) and m.input_ids[same] == ids[same]: same += 1
        m.n_tokens = same; m._ctx.kv_cache_seq_rm(-1, same, -1); m.eval(ids[same:]); import ctypes, llama_cpp
        lg = llama_cpp.llama_get_logits_ith(m._ctx.ctx, -1); a, b = lg[zero], lg[one]; out.append((s, 1 / (1 + math.exp(a - b))))
    json.dump(dict(scores=out, seconds=time.time() - t0), open(OUT + "/rank_scores.json", "w")); print("seconds", round(time.time() - t0), "ms each", round(1000 * (time.time() - t0) / POOL))
    out.sort(key=lambda z: -z[1]); print("top", out[:8]); print("bottom", out[-5:])


def fit_one(a):
    seed, fams, L = a; from unified.poc_llm import invent as I; f = I.Format(seed, fams); S = seeds_of(f); r = random.Random("rank %s" % seed); good = [f.make(r) for _ in range(50)]; bad = [[f.make(r, i) for _ in range(30)] for i in range(2)]; out = [[], []]
    for i, s in enumerate(L):
        try:
            T = Template(s); F = []
            for t in T.variants():
                x, _ = t.fits(S, 3); F += [t.bind(v) for v in x[:40]]
            with limit(6):
                for e in F:
                    k = Bound(e)
                    if all(map(k.holds, good[:8])) and sum(map(k.holds, good)) >= 49:
                        for j in range(2):
                            if i not in out[j] and sum(not k.holds(x) for x in bad[j]) >= 27: out[j].append(i)
        except (Refused, TimeUp): pass
    return dict(seed=seed, rels=[(k.name, k.text) for k in f.rels], hits=out)


def report(OUT):
    d = json.load(open(OUT + "/rank_scores.json")); H = json.load(open(OUT + "/rank_hits.json")); L = pool(); assert [s for s, _ in d["scores"]] == L; p = [x for _, x in d["scores"]]; n = len(L)
    orders = {"jev style ranker": sorted(range(n), key=lambda i: -p[i]), "shortest first": sorted(range(n), key=lambda i: len(L[i])), "worst first (check)": sorted(range(n), key=lambda i: p[i])}
    hits = [h for x in H for h in x["hits"]]; can = [set(h) for h in hits if h]; print("relations", len(hits), "that some shape of the pool catches", len(can))
    def first(o): return [next(i + 1 for i, k in enumerate(o) if k in h) for h in can]
    med = lambda v: sorted(v)[len(v) // 2]
    R = [];
    for z in range(200): o = list(range(n)); random.Random(z).shuffle(o); R.append(first(o))
    for name, F in [(k, first(o)) for k, o in orders.items()]:
        print("%-22s shapes tried, mean %.0f median %d | caught within 50/100/200: %s" % (name, sum(F) / len(F), med(F), [sum(x <= c for x in F) for c in (50, 100, 200)]))
    ms = sorted(sum(F) / len(F) for F in R)
    print("%-22s mean %.0f (5%%..95%% of 200 shuffles %.0f..%.0f) | caught within 50/100/200: %s" % ("random order", sum(ms) / 200, ms[10], ms[189], [round(sum(sum(x <= c for x in F) for F in R) / 200, 1) for c in (50, 100, 200)]))


if __name__ == "__main__":
    what, OUT = sys.argv[1:3]
    if what == "score": score(OUT, sys.argv[3])
    if what == "fit":
        with Pool(4) as p: json.dump(p.map(fit_one, [(f.seed, f.fams, pool()) for f in SETS["test"]()], chunksize=1), open(OUT + "/rank_hits.json", "w"))
    if what == "report": report(OUT)
