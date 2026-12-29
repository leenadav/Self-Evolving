"""No-harm replay (UNI-1 step 1): the unified engine (core + composition plug-in + format adapter) on FORMAT-2's 8 development formats x 3 builds.
    python3 format2_replay.py OUT BINARY [format ...]
Same seeds, test files, 20,000-question budget and random streams as FORMAT-2's run2.py; confirmation stage OFF, N_max not set (see DECLARATION).
Writes one json per build in the same shape as run2.py's, so judge2.py (f48ad076) can be re-run on the new raw files.
Development formats only: png gif bmp gzip wav jpeg lz4 bplist. Never the spent test formats of FORMAT-1, never a fresh format."""
import json
import os
import random
import sys
import time

os.environ["OMP_NUM_THREADS"] = "1"  # speed only, as in FORMAT-2
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, HERE]
from multiprocessing import Pool

DEV = ("png", "gif", "bmp", "gzip", "wav", "jpeg", "lz4", "bplist")
B, K, FILES, BUILDS = 20000, 5, 80, 3
A = sys.argv[1:]; OUT, BINARY = A[0], A[1]; WANT = A[2:] or DEV
assert all(f in DEV for f in WANT), "development formats only"
OLD = os.environ.get("OLD", "/mnt/project-files/newhost/format1/dev2")   # FORMAT-1's stored rival answers (read only)


def good(ad, f, r, n):
    from dev_makers import MAKE
    o = ad.checker(None); out = []
    while len(out) < n:
        x = MAKE[f](r)
        if x not in out and o(x) and len(x) < 6000:
            out.append(x)
    o.close(); return out


def task(a):
    f, b = a; os.dup2(os.open(os.devnull, os.O_WRONLY), 2)
    from adapter.format import FormatAdapter, test_set
    from adapter.format.config import CONFIG
    from core import scoring as SC
    from unified.wire import format_engine
    ad = FormatAdapter(f, BINARY); old = json.load(open("%s/%s_%d.json" % (OLD, f, b)))
    for again in range(6):  # as run2.py: an input near the parser's limit may be answered differently now and then; the stored answers are the reference
        t = random.Random("test dev %s" % f); files = good(ad, f, t, FILES); o = ad.checker(None); T, y, g = test_set(files, o, t); o.close()
        if y == old["y"] and g == old["g"]:
            break
        print("TEST DIFFERED", f, b, "try", again, flush=True)
    assert y == old["y"] and g == old["g"], "not the same test"
    seeds = [s for s in good(ad, f, random.Random("seeds dev %s %d" % (f, b)), K + 3) if s not in files][:K]
    said = []; o = ad.checker(B); t0 = time.time(); ev = None; eng = None
    try:
        eng = format_engine(ad, o, CONFIG, lambda *k: said.append(" ".join(map(str, k))[:600]))
        eng.run(seeds, random.Random("engine 2 %s %d" % (f, b)))
        rules_v = [eng.verdict(x) for x in T]; rules = [c.text for c in eng.admitted]
        ev = SC.evaluate(y, rules_v, None, CONFIG["combine"]); s = [float(v.p_yes()) for v in ev["combined_verdicts"]]
    except Exception as x:  # a crash counts as "accepts everything", as in FORMAT-2
        s = [1.0] * len(T); rules = ["CRASH %r" % x]
    res = dict(format=f, build=b, y=y, z=old["z"], g=g, said=said, rules=rules, questions=o.used, seconds=time.time() - t0, ledger_digest=o.ledger.digest(),
               ledger_by_role=o.ledger.by_role(), ledger_by_phase=o.ledger.by_phase(), distinct_rule_texts=len(eng.emitted) if eng else None,
               candidates=[dict(text=c.text[:200], proposers=c.proposers) for c in (eng.closed if eng else [])])
    if ev:
        res["report"] = dict(rules=ev["rules"], fallback=ev["fallback"], combined=ev["combined"], share=ev["share"])
    o.close()
    res["scores"] = {"engine": s, **{n: v for n, v in old["scores"].items() if n != "engine"}, "engine of FORMAT-1": old["scores"]["engine"]}
    try:
        e = format_engine(ad, ad.silent(seeds), CONFIG); e.run(seeds, random.Random(b)); res["scores"]["engine 2, no questions"] = [float(e.verdict(x).p_yes()) for x in T]
    except Exception as x:
        res["scores"]["engine 2, no questions"] = [1.0] * len(T); said.append("RIVAL CRASH engine 2, no questions %r" % x)
    json.dump(res, open("%s/%s_%d.json" % (OUT, f, b), "w")); return f, b, res["questions"], round(res["seconds"]), rules[:1]


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with Pool(4, maxtasksperchild=1) as p:
        for x in p.imap_unordered(task, [(f, b) for f in WANT for b in range(BUILDS) if not os.path.exists("%s/%s_%d.json" % (OUT, f, b))], chunksize=1):
            print(time.strftime("%H:%M:%S"), *x, flush=True)
