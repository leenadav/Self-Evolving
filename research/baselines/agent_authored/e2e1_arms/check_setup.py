#!/usr/bin/env python3
"""Assert that several runs (dev_run.py outputs of different arms, and SYSTEM's run_meta if given as JSON) used the
SAME adapter setting (CF freeze condition 2): adapter_kwargs equal, and adapter_meta equal on every key except the
per-run ones listed in RUN_KEYS; knowledge_sha256_by_gap must agree on every gap that both runs acquired.

    python3 -B check_setup.py RUN1.json RUN2.json [...]      exit 0 and "setup equal" or exit 1 with the differences
    python3 -B check_setup.py --counted RUN.json [...]       also assert each run is on the counted E2E-1 setting (CF 01:58Z):
        adapter_kwargs go_only True, local_go_test "off", protocols_md given; run_meta go_only True, local_verify replay only,
        m1_vocabulary "exact", protocols_md_sha256 = PROTOCOLS_SHA256, m1_arm R-label (labels supplied) or R-none (withheld)
"""
import json
import sys

PER_GAP_KEYS = ("pre_truncation_sha256", "knowledge_sha256", "n_vacuous_last")   # dev_run per_gap, compared where both searched
RUN_KEYS = ("knowledge_sha256_by_gap",)    # filled during a run; compared gap by gap where both have the gap


def setup_of(d):
    meta = d.get("adapter_meta") if "adapter_meta" in d else d
    return d.get("adapter_kwargs"), meta or {}


PROTOCOLS_SHA256 = "cf282324f04ebae351c6736b1afe7ac76f39b0a33c153adaeef142b0121538c6"   # supplied PROTOCOLS_e5c0f90.md
M1_ARM = {"supplied": "R-label", "withheld": "R-none"}


def counted_errors(name, d):
    """Differences of one run output from the counted E2E-1 adapter setting (empty: counted)."""
    kw, m = setup_of(d)
    kw, errs = kw or {}, []
    for k, want in (("go_only", True), ("local_go_test", "off")):
        if kw.get(k) != want:
            errs.append("%s: adapter_kwargs.%s=%r, counted needs %r" % (name, k, kw.get(k), want))
    if not kw.get("protocols_md"):
        errs.append("%s: adapter_kwargs.protocols_md missing" % name)
    want_arm = M1_ARM.get(d.get("labels", "supplied"))
    for k, ok, want in (("go_only", m.get("go_only") is True, True),
                        ("local_verify", str(m.get("local_verify", "")).startswith("replay only"), "replay only ..."),
                        ("m1_vocabulary", m.get("m1_vocabulary") == "exact", "exact"),
                        ("protocols_md_sha256", m.get("protocols_md_sha256") == PROTOCOLS_SHA256, PROTOCOLS_SHA256),
                        ("m1_arm", m.get("m1_arm") == want_arm, want_arm)):
        if not ok:
            errs.append("%s: run_meta.%s=%r, counted needs %r" % (name, k, m.get(k), want))
    for g, pg in sorted((d.get("per_gap") or {}).items()):     # CF 05:07Z: no silent skip of the supplied-knowledge compare
        if not pg.get("supplied_knowledge_sha256"):
            errs.append("%s: per_gap[%s].supplied_knowledge_sha256 missing, counted needs it on every searched gap" % (name, g))
    return errs


DETECTOR_KEYS = ("tree_id", "knowledge_sha256_by_gap")   # end-of-run detector state and the adapter's own gap index (g01...)


def admitted_prefix(d):
    """Items observed before the run's first admission (None: the run admitted nothing). Up to there the detector is D0 in
    every arm; after an admission it differs per arm, so per-gap lists and knowledge are compared on that prefix only."""
    ev = ((d.get("ledger") or {}).get("events")) or []
    out = []
    for e in ev:
        if e.get("op") == "admit":
            return out
        if e.get("op") == "observe" and e.get("item") not in out:
            out.append(e.get("item"))
    return None


def compare_detail(runs):
    """runs: [(name, dict)]. Returns (differences, coverage). Per pair (first run vs each other run), per gap searched in both:
    - the supplied-knowledge sha is compared on every gap;
    - on the pre-admission prefix (gaps observed before the EARLIEST first admission of the two runs; all gaps when neither
      admitted) the detector is D0 in both, so tree_id and every PER_GAP_KEYS field are compared, with no exception;
    - after it, a gap is compared on every field only where both runs recorded the same tree_id; otherwise it is listed as
      not compared ("different detector tree", or "tree_id not recorded"), never skipped silently.
    A gap searched in one run only is listed as not compared too. coverage: [{pair, compared: [...], not_compared: [...]}]."""
    diffs, coverage = [], []
    (n0, d0), rest = runs[0], runs[1:]
    kw0, m0 = setup_of(d0)
    pre0 = admitted_prefix(d0)
    if m0 == {}:
        diffs.append("%s: no adapter_meta" % n0)
    for n, d in rest:
        kw, m = setup_of(d)
        if kw != kw0:
            diffs.append("adapter_kwargs %s=%r vs %s=%r" % (n0, kw0, n, kw))
        if m == {}:
            diffs.append("%s: no adapter_meta" % n)
        pre = admitted_prefix(d)
        moved = pre0 is not None or pre is not None
        for k in sorted(set(m0) | set(m)):
            if moved and k in DETECTOR_KEYS:          # end-of-run detector state; covered per gap below
                continue
            if k in RUN_KEYS:
                a, b = m0.get(k) or {}, m.get(k) or {}
                for g in sorted(set(a) & set(b)):
                    if a[g] != b[g]:
                        diffs.append("%s[%s]: %s=%s vs %s=%s" % (k, g, n0, a[g], n, b[g]))
            elif m0.get(k) != m.get(k):
                diffs.append("adapter_meta.%s: %s=%r vs %s=%r" % (k, n0, m0.get(k), n, m.get(k)))
        if "gap_ids" in d0 and "gap_ids" in d and d0["gap_ids"] != d["gap_ids"]:
            diffs.append("gap_ids: %s=%r vs %s=%r" % (n0, d0["gap_ids"], n, d["gap_ids"]))
        p0, p = d0.get("per_gap") or {}, d.get("per_gap") or {}
        prefix = None if not moved else set(pre0 if pre0 is not None else p0) & set(pre if pre is not None else p)
        cov = {"pair": [n0, n], "compared": [], "not_compared": []}
        for g in sorted(set(p0) ^ set(p)):
            cov["not_compared"].append({"gap": g, "why": "searched in one run only"})
        for g in sorted(set(p0) & set(p)):
            a, b = p0[g], p[g]
            if "supplied_knowledge_sha256" in a or "supplied_knowledge_sha256" in b:
                if a.get("supplied_knowledge_sha256") != b.get("supplied_knowledge_sha256"):
                    diffs.append("per_gap[%s].supplied_knowledge_sha256: %s=%s vs %s=%s" % (
                        g, n0, a.get("supplied_knowledge_sha256"), n, b.get("supplied_knowledge_sha256")))
            if prefix is None or g in prefix:
                where = "pre-admission"
            elif a.get("tree_id") is not None and a.get("tree_id") == b.get("tree_id"):
                where = "same detector tree"
            else:
                why = "tree_id not recorded" if a.get("tree_id") is None or b.get("tree_id") is None else "different detector tree"
                cov["not_compared"].append({"gap": g, "why": why})
                continue
            cov["compared"].append({"gap": g, "where": where})
            if a.get("tree_id") != b.get("tree_id"):
                diffs.append("per_gap[%s].tree_id: %s=%s vs %s=%s" % (g, n0, a.get("tree_id"), n, b.get("tree_id")))
            for f in PER_GAP_KEYS:
                if a.get(f) != b.get(f):
                    diffs.append("per_gap[%s].%s: %s=%s vs %s=%s" % (g, f, n0, a.get(f), n, b.get(f)))
        coverage.append(cov)
    return diffs, coverage


def compare(runs):
    """runs: [(name, dict)]. Returns a list of difference strings (empty: equal)."""
    return compare_detail(runs)[0]


def main(argv=None):
    paths = list(argv if argv is not None else sys.argv[1:])
    counted = "--counted" in paths
    paths = [p for p in paths if p != "--counted"]
    if len(paths) < (1 if counted else 2):
        raise SystemExit("give at least two run outputs (or --counted and one)")
    runs = [(p, json.load(open(p))) for p in paths]
    diffs, coverage = compare_detail(runs) if len(runs) > 1 else ([], [])
    if counted:
        for n, d in runs:
            diffs += counted_errors(n, d)
    nc = sum(len(c["compared"]) for c in coverage)
    nn = sum(len(c["not_compared"]) for c in coverage)
    for c in coverage:
        for x in c["not_compared"]:
            print("not compared: %s vs %s gap %s: %s" % (c["pair"][0], c["pair"][1], x["gap"], x["why"]))
    if diffs:
        print("\n".join(diffs))
        return 1
    print("setup equal: %d runs%s; per-gap pairs compared %d, not compared %d" % (
        len(paths), " (counted setting)" if counted else "", nc, nn))
    return 0


if __name__ == "__main__":
    sys.exit(main())
