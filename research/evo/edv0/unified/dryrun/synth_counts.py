#!/usr/bin/env python3
"""Counts-only dry run of the synthesis learners on the protocol checker path (PROTOCOL_CHECKER_RULE rev 0.18 b44512f5; PI 20:48Z; CF conditions).
Purpose: measure, per family and build, how many rule texts the synthesis learners make the core count toward N_max (search_bound included), so that the
frozen rule can state N_max = max(5,000, measured) and K = ceil(ln(0.05 / N_max) / ln 0.95).

What it reads and asks (CF conditions):
  * items: the engine's source loader adapter/pchk/loader.load(), TRAIN-HALF distinct originals only; items the fence holds are dropped and counted, and so are
    items byte-equal to a SEL-FINAL message when the KH's digest list is given (drop_final_equal). No test-half item, no seed draw: one build per family on its
    whole train half.
  * questions: for family X, one ProtocolOracle(X) behind the core's budgeted Checker; the learners (labels "acquired") ask it once per item, role "propose".
    Items = X's train half + the other SEL-DESIGN families' train halves (the closed source list). The label-question count is printed.
  * the learners: synth_b and synth0 (PR #548), side by side in the core's UnifiedEngine with K = 0 and N_max = None (nothing admitted is used; no verdict,
    no score, no rule text, no message leaves). Repair is OFF (PI ruling).
What it writes: one JSON record of numbers per family token (no family name, no rule text, no message, no digest of a message), plus the shas of the code and
inputs, to --out (the PI's place: /mnt/project-files/edv0/unified/pchk/dryrun/). It must not run before the PI, the CF and the RT have OK'd it.

    PCHK_FAMILY_MAP=... PCHK_XMATCH=... python3 -B unified/dryrun/synth_counts.py --traffic T --split S --out DIR [--tokens t1,t2] [--fence F] [--final F]
F files: one sha256(data) hex digest per line."""
import argparse
import hashlib
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EDV0 = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, EDV0)

from core.engine import Config, LearnerSpec, UnifiedEngine   # noqa: E402
from core.questions import Checker   # noqa: E402
from learners.synth import plugin as SP   # noqa: E402

NMAX_FLOOR = 5000


def k_for(n_max):
    return int(math.ceil(math.log(0.05 / n_max) / math.log(0.95)))


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def digests(path):
    if not path:
        return None
    with open(path) as f:
        return {ln.strip() for ln in f if ln.strip()}


def family_items(items, token):
    """X's train half first, then the other families' train halves (closed source list); distinct by (transport, bytes), order kept."""
    out, seen = [], set()
    for t in [token] + [u for u in sorted(items) if u != token]:
        for m in items[t]:
            if m not in seen:
                seen.add(m); out.append(m)
    return out


def as_message(item):
    return item[0], item[1]


def count_family(token, items, raw, budget):
    """Numbers only for one family: the learners' counts and the core's emitted count. raw = the family's oracle (answer(items) -> [bool])."""
    xs = family_items(items, token)
    ck = Checker(raw, budget=budget)
    specs = [LearnerSpec("synth_b", lambda c, s, rng, say: SP.SynthBLearner(c, xs, token, as_message)),
             LearnerSpec("synth0", lambda c, s, rng, say: SP.Synth0Learner(c, xs, token, as_message))]
    eng = UnifiedEngine(specs, Config({"synth_b": True, "synth0": True}, K=0, N_max=None), ck).run([], random.Random(0))
    per = {}
    for ln in eng.learners:
        keep = ("rows", "positives", "label_questions_charged", "search_bound", "select_calls", "select_returned", "greedy_calls", "built", "abstain")
        per[ln.name] = dict({k: ln.info[k] for k in keep if k in ln.info}, emitted=len(ln.emitted()), candidates=len(ln.candidates()),
                            refused=("refused" in ln.info))
    roles = ck.ledger.by_role()
    return dict(items=len(xs), own=len(items[token]), questions=ck.used, by_role={r: v["questions"] for r, v in roles.items()},
                budget=budget, emitted_core=len(eng.emitted), closed=len(eng.closed), learners=per)


def summarise(fams):
    worst = max([f["emitted_core"] for f in fams.values()] or [0])
    n_max = max(NMAX_FLOOR, worst)
    return dict(max_emitted_core=worst, n_max=n_max, k=k_for(n_max), k_floor=k_for(NMAX_FLOOR))


def main(argv=None):
    from adapter.pchk import loader as LD, oracle as OR
    from adapter.pchk.config import BUDGET, MAP_ENV, BIN_ENV, SEL_DESIGN
    ap = argparse.ArgumentParser()
    ap.add_argument("--traffic", required=True); ap.add_argument("--split", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--tokens", default=""); ap.add_argument("--fence", default=""); ap.add_argument("--final", default="")
    a = ap.parse_args(argv)
    items, counts = LD.load(LD.rows_of(LD.read_item(a.traffic)), LD.split_of(LD.read_item(a.split)))
    fence, final = digests(a.fence), digests(a.final)
    fenced = {}
    if fence is not None:
        for t in items:
            keep = [m for m in items[t] if LD.msg_digest(m[1]) not in fence]
            fenced[t], items[t] = len(items[t]) - len(keep), keep
    dropped = {}
    if final is not None:
        items, dropped = LD.drop_final_equal(items, final)
    fmap = OR.load_map(LD.read_item(os.environ[MAP_ENV]))
    toks = [t for t in (a.tokens.split(",") if a.tokens else SEL_DESIGN) if t]
    fams, skipped = {}, {}
    for t in toks:
        if t not in fmap:
            skipped[t] = "no family in the map"; continue
        raw = OR.ProtocolOracle(fmap[t], set(fmap.values()))
        try:
            fams[t] = count_family(t, items, raw, BUDGET)
        finally:
            raw.close()
        print("%s items %d own %d questions %d emitted_core %d" % (t, fams[t]["items"], fams[t]["own"], fams[t]["questions"], fams[t]["emitted_core"]), flush=True)
    rec = dict(kind="synth counts-only dry run", rule="PROTOCOL_CHECKER_RULE rev 0.18 b44512f5", families=fams, skipped=skipped,
               loader_counts=LD.counts_line(counts, dropped), fence=("given" if fence is not None else "none given"), fenced_dropped=fenced,
               final_equal=("given" if final is not None else "none given"), final_dropped=dropped, summary=summarise(fams),
               shas=dict(traffic=sha_file(a.traffic), split=sha_file(a.split), family_map=sha_file(os.environ[MAP_ENV]), xmatch=sha_file(os.environ[BIN_ENV]),
                         driver=sha_file(os.path.abspath(__file__)), synth_plugin=sha_file(os.path.join(EDV0, "learners", "synth", "plugin.py")),
                         hosting=sha_file(os.path.join(EDV0, "learners", "hosting.py"))))
    os.makedirs(a.out, exist_ok=True)
    p = os.path.join(a.out, "synth_counts.json")
    with open(p, "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
    print("summary %s; record %s sha %s" % (json.dumps(rec["summary"], sort_keys=True), p, sha_file(p)[:8]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
