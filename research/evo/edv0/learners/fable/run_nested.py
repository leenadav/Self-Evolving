#!/usr/bin/env python3
"""Runs Fable's frozen learner (research/evo/edv0/fable_dev, unchanged) on a filtered traffic file, in its own process: fable_dev has a module named `core`
that must not meet this package's `core`. The body is fable_b0.run_nested 772bf462, unchanged in behaviour.
    python3 run_nested.py FABLE_DEV TRAFFIC OUT_JSON PROCS CONTROLS(0|1) TARGET...
Writes OUT_JSON = {"result": ..., "shuffled": ...} as fable_b0 builds it."""
import json
import sys

MENU = "conservative"


def main(argv):
    fable_dev, traffic, out, procs, controls = argv[0], argv[1], argv[2], int(argv[3]), argv[4] == "1"
    targets = argv[5:]
    sys.path.insert(0, fable_dev)
    import fdata
    import harness
    import nested
    fdata.TARGET_TOKENS = list(targets)
    harness.TARGET_TOKENS = list(targets)
    engines, late = next((e, lt) for m, e, lt in nested.MENUS if m == MENU)
    res = nested.run(traffic, engines, procs, check_sha=False, late=late, log=lambda s: print(s, flush=True))
    ctl = None
    if controls:
        ctl = nested.run(traffic, engines, procs, permute_seed=nested.PERMUTE_SEED, with_curve=False, check_sha=False,
                         log=lambda s: None, late=late)
    js = json.loads(json.dumps({"result": res, "shuffled": ctl}, sort_keys=True, default=str))
    with open(out, "w") as f:
        json.dump(js, f)


if __name__ == "__main__":
    main(sys.argv[1:])
