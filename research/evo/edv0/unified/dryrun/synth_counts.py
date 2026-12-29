#!/usr/bin/env python3
"""Counts-only dry run of the synthesis learners on the protocol checker path (PROTOCOL_CHECKER_RULE rev 0.18 b44512f5; PI 20:48Z; CF conditions).
Purpose: measure, per family and build, how many rule texts the synthesis learners make the core count toward N_max (search_bound included), so that the
frozen rule can state N_max = max(5,000, measured) and K = ceil(ln(0.05 / N_max) / ln 0.95).

What it reads and asks (CF conditions):
  * items: the engine's source loader adapter/pchk/loader.load(), TRAIN-HALF distinct originals only. BEFORE any question, items the fence holds and items
    byte-equal to a SEL-FINAL message are dropped and counted. Both exclusions are REQUIRED (CF): each is given either as a digest file (one sha256(data) per
    line) or as the KH's query script (KH seq 298: started once, one hex line in per message, '1' held or '0' not held out). The run refuses without them.
    The fence is the KH's FULL fence (design keys + SEL-FINAL keys); the SEL-FINAL-equal question is the KH's separate script/list.
    No test-half item, no seed draw: one build per family on its whole train half.
  * questions: for family X, one ProtocolOracle(X) behind the core's budgeted Checker; the learners (labels "acquired") ask it once per item, role "propose".
    Items = X's train half + the other SEL-DESIGN families' train halves (the closed source list). The label-question count is printed.
  * the learners: synth_b and synth0 (PR #548), side by side in the core's UnifiedEngine with K = 0 and N_max = None (nothing admitted is used; no verdict,
    no score, no rule text, no message leaves). Repair is OFF (PI ruling).
What it writes: one JSON record of numbers per family token (no family name, no rule text, no message, no digest of a message), plus the shas of the code and
inputs, to --out (the PI's place: /mnt/project-files/edv0/unified/pchk/dryrun/). It must not run before the PI, the CF and the RT have OK'd it.

    PCHK_FAMILY_MAP=... PCHK_XMATCH=... python3 -B unified/dryrun/synth_counts.py --traffic T --split S --out DIR [--tokens t1,t2]
        (--fence DIGESTS | --fence-script KH_SCRIPT) (--final DIGESTS | --final-script KH_SCRIPT)

SCOPE written into the record (CF 2, 3): the numbers are the SYNTHESIS learners' part of the ON set's count only; the byte-rule learner's and Fable's learner's
bounds are measured or counted apart by their owners, and the frozen N_max = max(5,000, the whole ON set's bound). The learners are given the WHOLE closed
source list (X's train half + the other families' train halves) as their input, so this is the real count if the real run gives them that list, and an upper
bound if it gives a subset; anything the real run adds to the learners' input (changed copies, confirmation draws) is not covered."""
import argparse
import hashlib
import subprocess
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
XMATCH_PIN = "/mnt/project-files/edv0/unified/pchk/XMATCH_PIN.md"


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


class LineScript(object):
    """The KH's query script as a callable on one message's bytes (KH seq 298, fence_query.py a28fe291): started ONCE; one hex line in per message, one line
    out, '1' (held) or '0' (not held). Any other output, or the script ending, refuses the run."""
    def __init__(self, script):
        self.p = subprocess.Popen([script], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=1, universal_newlines=True)

    def __call__(self, data):
        self.p.stdin.write(data.hex() + "\n"); self.p.stdin.flush()
        out = self.p.stdout.readline().strip()
        if out not in ("0", "1"):
            raise SystemExit("the exclusion script gave %r, not 1 or 0: refused" % (out,))
        return out == "1"

    def close(self):
        if self.p.poll() is None:
            self.p.stdin.close(); self.p.wait(timeout=10)
        self.p.stdout.close()


def held_by(digest_file, script, msg_digest):
    """One required exclusion as a callable on bytes: a digest file or the KH's script, exactly one."""
    if bool(digest_file) == bool(script):
        raise SystemExit("give exactly one of the digest file and the KH's script for each exclusion (fence and SEL-FINAL-equal): refused")
    if script:
        return LineScript(script)
    held = digests(digest_file)
    return lambda data: msg_digest(data) in held


def exclude(items, fenced, final_equal):
    """Drop, before any question, every item the fence holds and every item byte-equal to a SEL-FINAL message. Both are asked of every item and each is
    counted on its own (the KH's full fence also holds the SEL-FINAL keys, so an item can be both; the SEL-FINAL-equal count per family feeds the rule's
    train-half floor). An item is dropped once. Returns (items, fenced counts, SEL-FINAL-equal counts)."""
    out, nf, nq = {}, {}, {}
    for t, lst in items.items():
        keep, a, b = [], 0, 0
        for m in lst:
            f, q = bool(fenced(m[1])), bool(final_equal(m[1]))
            a += f; b += q
            if not (f or q):
                keep.append(m)
        out[t], nf[t], nq[t] = keep, a, b
    return out, nf, nq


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
    """The SYNTHESIS part only. n_max_if_synthesis_alone is a lower bound for the ON set; the frozen N_max adds the other learners' bounds (CF 2)."""
    worst = max([f["emitted_core"] for f in fams.values()] or [0])
    n_max = max(NMAX_FLOOR, worst)
    return dict(synthesis_max_emitted=worst, n_max_if_synthesis_alone=n_max, k_if_synthesis_alone=k_for(n_max), k_floor=k_for(NMAX_FLOOR),
                n_max_frozen="max(5000, synthesis_max_emitted + byte-rule learner bound + Fable learner bound), the other two measured or counted apart")


def main(argv=None):
    from adapter.pchk import loader as LD, oracle as OR
    from adapter.pchk.config import BUDGET, MAP_ENV, BIN_ENV, SEL_DESIGN
    ap = argparse.ArgumentParser()
    ap.add_argument("--traffic", required=True); ap.add_argument("--split", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--tokens", default="")
    ap.add_argument("--fence", default=""); ap.add_argument("--fence-script", default="")
    ap.add_argument("--final", default=""); ap.add_argument("--final-script", default="")
    a = ap.parse_args(argv)
    fence_fn = held_by(a.fence, a.fence_script, LD.msg_digest)          # both refuse the run when missing, before anything is read
    final_fn = held_by(a.final, a.final_script, LD.msg_digest)
    items, counts = LD.load(LD.rows_of(LD.read_item(a.traffic)), LD.split_of(LD.read_item(a.split)))
    try:
        items, fenced, dropped = exclude(items, fence_fn, final_fn)
    finally:
        for fn in (fence_fn, final_fn):
            if isinstance(fn, LineScript):
                fn.close()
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
               loader_counts=LD.counts_line(counts, dropped),
               fence=("KH script" if a.fence_script else "digest file"), fenced_dropped=fenced,
               final_equal=("KH script" if a.final_script else "digest file"), final_equal_dropped_kh=dropped, summary=summarise(fams),
               scope=dict(learners="synth_b + synth0 only (the synthesis part of the ON set); byte-rule and Fable learners counted apart",
                          input="the whole closed source list per family (own train half + other families' train halves): the real count if the real run gives the "
                                "learners that list, an upper bound if a subset; changed copies or confirmation draws added to the learners' input are not covered"),
               xmatch_pin="not b31a7afa: source e5c0f90 built with Go 1.27.5 (edv0/unified/pchk/XMATCH_PIN.md)",
               shas=dict(traffic=sha_file(a.traffic), split=sha_file(a.split), family_map=sha_file(os.environ[MAP_ENV]), xmatch=sha_file(os.environ[BIN_ENV]),
                         xmatch_pin_note=(sha_file(XMATCH_PIN) if os.path.exists(XMATCH_PIN) else "missing"), driver=sha_file(os.path.abspath(__file__)), synth_plugin=sha_file(os.path.join(EDV0, "learners", "synth", "plugin.py")),
                         hosting=sha_file(os.path.join(EDV0, "learners", "hosting.py"))))
    os.makedirs(a.out, exist_ok=True)
    p = os.path.join(a.out, "synth_counts.json")
    with open(p, "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
    print("summary %s; record %s sha %s" % (json.dumps(rec["summary"], sort_keys=True), p, sha_file(p)[:8]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
