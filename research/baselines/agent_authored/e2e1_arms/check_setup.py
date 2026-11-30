#!/usr/bin/env python3
"""Assert that several runs (dev_run.py outputs of different arms, and SYSTEM's run_meta if given as JSON) used the
SAME adapter setting (CF freeze condition 2): adapter_kwargs equal, and adapter_meta equal on every key except the
per-run ones listed in RUN_KEYS; knowledge_sha256_by_gap must agree on every gap that both runs acquired.

    python3 -B check_setup.py RUN1.json RUN2.json [...]      exit 0 and "setup equal" or exit 1 with the differences
"""
import json
import sys

RUN_KEYS = ("knowledge_sha256_by_gap",)    # filled during a run; compared gap by gap where both have the gap


def setup_of(d):
    meta = d.get("adapter_meta") if "adapter_meta" in d else d
    return d.get("adapter_kwargs"), meta or {}


def compare(runs):
    """runs: [(name, dict)]. Returns a list of difference strings (empty: equal)."""
    diffs = []
    (n0, d0), rest = runs[0], runs[1:]
    kw0, m0 = setup_of(d0)
    if m0 == {}:
        diffs.append("%s: no adapter_meta" % n0)
    for n, d in rest:
        kw, m = setup_of(d)
        if kw != kw0:
            diffs.append("adapter_kwargs %s=%r vs %s=%r" % (n0, kw0, n, kw))
        if m == {}:
            diffs.append("%s: no adapter_meta" % n)
        for k in sorted(set(m0) | set(m)):
            if k in RUN_KEYS:
                a, b = m0.get(k) or {}, m.get(k) or {}
                for g in sorted(set(a) & set(b)):
                    if a[g] != b[g]:
                        diffs.append("%s[%s]: %s=%s vs %s=%s" % (k, g, n0, a[g], n, b[g]))
            elif m0.get(k) != m.get(k):
                diffs.append("adapter_meta.%s: %s=%r vs %s=%r" % (k, n0, m0.get(k), n, m.get(k)))
    return diffs


def main(argv=None):
    paths = (argv if argv is not None else sys.argv[1:])
    if len(paths) < 2:
        raise SystemExit("give at least two run outputs")
    diffs = compare([(p, json.load(open(p))) for p in paths])
    if diffs:
        print("\n".join(diffs))
        return 1
    print("setup equal: %d runs" % len(paths))
    return 0


if __name__ == "__main__":
    sys.exit(main())
