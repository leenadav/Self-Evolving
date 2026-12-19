#!/usr/bin/env python3
"""POST-HOC variants, written AFTER the single outer pass. Not part of the registered pipeline. INNER FOLDS ONLY: it prints
the predicted numbers of the registered two-stage pick (conservative menu) and never runs an outer pass.

Both variants were motivated by the anatomy of the outer errors (devscripts/outer_anatomy.py), so any use of them would be
"selected-on". Neither helped.

  --own-min m ...        the own-table prior is used only when a task has at least m training groups (registered: 2)
  --tau-scale G s ...    for a task with fewer than G training groups the threshold tau is multiplied by s (registered: 1)

    python3 devscripts/posthoc_variants.py --traffic <path> --own-min 2 4 8 12
    python3 devscripts/posthoc_variants.py --traffic <path> --tau-scale 9 1 0.3 0.5 2 3
"""
import argparse, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import nested                                                                  # noqa: E402
from core import bits                                                          # noqa: E402

ORIG = nested.make_learner


def report(tag, res):
    print(tag, "  ".join("%s %.1f/%.1f/%.1f" % ((p,) + tuple(res["predicted"][p])) for p in res["points"] if not p.endswith("*")), flush=True)
    cnt = {}
    for cfg in res["picks"]["balanced"].values():
        cnt[tuple(cfg)] = cnt.get(tuple(cfg), 0) + 1
    print("    picks balanced:", sorted(cnt.items(), key=lambda kv: -kv[1])[:3], flush=True)


def inner(path, late):
    nested._W["E"].clear()
    return nested.run(path, ("gt-plain", "bucket-plain"), 4, inner_only=True, late=(late,), log=lambda *a, **k: None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--own-min", type=int, nargs="*", default=[])
    ap.add_argument("--tau-scale", type=float, nargs="*", default=[])
    a = ap.parse_args()
    print("predicted TP / \"!\" FP / other FP of 266 positives (198 groups), inner folds only")
    for m in a.own_min:
        name = "own%d-plain" % m
        nested.ENGINES[name] = ("own", nested.MINERS_PLAIN, {"w_own": 16.0, "own_min": m})
        report("own table from %2d training groups:" % m, inner(a.traffic, name))
    if a.tau_scale:
        G = int(a.tau_scale[0])
        for s in a.tau_scale[1:]:
            def make(E, tau, cover, gate=0, clean=None, s=s):
                small, big = ORIG(E, tau * s, cover, gate, clean), ORIG(E, tau, cover, gate, clean)
                return lambda task: (small if len({task.unit[i] for i in bits(task.pos)}) < G else big)(task)
            nested.make_learner = make
            report("tau x %.2f below %d training groups:" % (s, G), inner(a.traffic, "own-plain"))
        nested.make_learner = ORIG


if __name__ == "__main__":
    main()
