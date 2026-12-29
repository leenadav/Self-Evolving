"""U6 hook demonstration: the same dev formats with the adapter's rule kinds removed (adapter.ablated()), printed beside the full score. build 0 only.
    python3 ablation_smoke.py BINARY OUT_JSON         Hook demonstration, not a result about learning."""
import json
import os
import random
import sys

os.environ["OMP_NUM_THREADS"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, HERE]
from multiprocessing import Pool

DEV = ("png", "gif", "bmp", "gzip", "wav", "jpeg", "lz4", "bplist")
BINARY, OUT = sys.argv[1], sys.argv[2]
OLD = "/mnt/project-files/newhost/format1/dev2"


def task(f):
    os.dup2(os.open(os.devnull, os.O_WRONLY), 2)
    from adapter.format import FormatAdapter, test_set
    from adapter.format.config import CONFIG
    from core import scoring as SC
    from format2_replay import good
    from unified.wire import format_engine
    old = json.load(open("%s/%s_0.json" % (OLD, f))); full = FormatAdapter(f, BINARY); res = dict(format=f)
    t = random.Random("test dev %s" % f); files = good(full, f, t, 80); o = full.checker(None); T, y, g = test_set(files, o, t); o.close(); assert y == old["y"]
    seeds = [s for s in good(full, f, random.Random("seeds dev %s 0" % f), 8) if s not in files][:5]
    for label, ad in (("full", full), ("ablated", full.ablated())):
        c = ad.checker(20000)
        try:
            e = format_engine(ad, c, CONFIG); e.run(seeds, random.Random("engine 2 %s 0" % f)); ev = SC.evaluate(y, [e.verdict(x) for x in T], None, CONFIG["combine"])
            res[label] = dict(balanced=ev["combined"]["balanced"], rules=len(e.admitted), questions=c.used)
        except Exception as x:
            res[label] = dict(balanced=0.5, rules=0, questions=c.used, crash=repr(x))
        c.close()
    return res


if __name__ == "__main__":
    with Pool(4, maxtasksperchild=1) as p:
        out = p.map(task, DEV)
    json.dump(out, open(OUT, "w"), indent=1)
    print("%-7s %-22s %-22s" % ("format", "FULL (balanced, rules)", "ADAPTER-ABLATED"))
    for r in out:
        print("%-7s %.3f  %3d rules       %.3f  %3d rules %s" % (r["format"], r["full"]["balanced"], r["full"]["rules"], r["ablated"]["balanced"], r["ablated"]["rules"], r["ablated"].get("crash", "")))
