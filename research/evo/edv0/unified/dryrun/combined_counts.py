#!/usr/bin/env python3
"""ONE combined counts-only dry run for the protocol checker path (PROTOCOL_CHECKER_RULE rev 0.18; PI 22:25Z): measures the bound of the whole ON set, so that the
frozen rule can state N_max = max(5,000, synthesis + byte-rule + Fable) and K = ceil(ln(0.05 / N_max) / ln 0.95), each learner's bound printed.

Learners (all behind the one engine's closed list or, for Fable, its wired fit; each measured on its own checker at the FULL budget of 20,000, K = 0, repair OFF):
  synthesis  SYNTH-B's count_family (unified/dryrun/synth_counts.py, #548): synth_b + synth0 over the closed source list (own train half + other families' train halves).
  byte-rule  the FORMAT rule learner (ByteRuleLearner, the format menu UNCHANGED, SUPPLIED) on one fixed transport (adapter/pchk/view.py: the transport that holds most of the
             family's train-half originals), 3 builds; seeds as the rule: 5 draws with replacement from the train-half originals by rng label 'protocol-checker seeds <X> <build>',
             each asked (charged, propose), kept if accepted, replaced up to 20 draws. Its checker is the family's isolated matcher behind the core Checker.
  Fable      fable_dev UNCHANGED (pinned), fitting the family on the TRAIN-HALF labelled rows (KH labels SUPPLIED, 0 questions, the other families' train halves as the
             negatives), every text it builds counted (learners/fable/bound.py, own process). Its builds are not charged to the question budget: it asks nothing.
What is read: train-half originals of the SEL-DESIGN families from adapter/pchk/loader.load() only; BEFORE any question the fence and the SEL-FINAL-equal exclusions are applied
(both REQUIRED, each a digest file or the KH's yes/no script). No test-half item, no confirmation draw, no seed draw outside the train half.
Reserve: reserve families are protected by input provenance (15 design families only), not by a fence; no reserve list exists to check against (PI 22:36Z; the fence holds the design and SEL-FINAL keys only).
What is written: numbers per family token (no name, no rule text, no message, no message digest) and the shas of code and inputs. It must not run before the PI, the CF and the RT have OK'd it.
    PCHK_FAMILY_MAP=... PCHK_XMATCH=... python3 -B unified/dryrun/combined_counts.py --traffic T --split S --out DIR --tokens t1,... (--fence D | --fence-script S) (--final D | --final-script S)
Upper bound: texts are added across learners (duplicates across learners count once in the real list), and Fable's final fit counts every configuration of its grid."""
import argparse
import hashlib
import json
import math
import os
import random
import subprocess
import shutil
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
EDV0 = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [EDV0, HERE]

NMAX_FLOOR = 5000
SEEDS, DRAWS, BUILDS = 5, 20, 3


def k_for(n):
    return int(math.ceil(math.log(0.05 / n) / math.log(0.95)))


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class CountingFence(object):
    """A fence that fences NOTHING and counts the questions the real fence WOULD have held (RT N3): an oracle fence callable (transport, data) -> False, with n += 1 on a match."""
    def __init__(self, held):
        self.held, self.n = held, 0

    def __call__(self, transport, data):
        if self.held(data):
            self.n += 1
        return False


def draw_seeds(token, pool, build, ck):
    """The rule's seed draw: 5 draws with replacement, each asked (charged, propose) and kept if accepted; at most 20 draws. -> (seeds, draws)."""
    r = random.Random("protocol-checker seeds %s %d" % (token, build)); seeds, draws = [], 0
    while len(seeds) < SEEDS and draws < DRAWS:
        s = r.choice(pool); draws += 1
        if ck.many([s])[0]:
            seeds.append(s)
    return seeds, draws


def byte_rule_counts(token, items, make_oracle, budget, builds=BUILDS):
    """Numbers for the byte-rule learner on one family: per build the emitted/closed counts and the questions. items = train-half originals of ALL families (token -> [(transport, bytes)])."""
    from adapter.format.adapter import mutate
    from adapter.format.menu import build_menu
    from adapter.pchk import view as V
    from core.engine import Config, UnifiedEngine
    from core.questions import Checker
    from unified.wire import composition_spec
    tr = V.primary_transport(items[token])
    pool = V.on_transport(items[token], tr)
    if len(pool) < 3:
        return dict(skipped="fewer than 3 train-half originals on the primary transport", transport=tr, pool=len(pool))
    ad = types.SimpleNamespace(menu=build_menu(), mutate=mutate)
    out = []
    for b in range(builds):
        raw = make_oracle(); fence = raw.fence; ck = Checker(V.FixedTransport(raw, tr), budget, lambda x: hashlib.sha256(x).hexdigest()[:16])
        rec = dict(build=b)
        try:
            seeds, draws = draw_seeds(token, pool, b, ck)
            rec.update(seeds=len(seeds), distinct_seeds=len(set(seeds)), draws=draws)
            if len(seeds) < 3:
                rec["skipped"] = "fewer than 3 accepted seeds"
            else:
                eng = UnifiedEngine([composition_spec(ad)], Config({"composition": True}, K=0, N_max=None), ck, make_changed=mutate)
                eng.run(seeds, random.Random("protocol-checker engine %s %d" % (token, b)))
                rec.update(emitted=len(eng.emitted), closed=len(eng.closed))
        except Exception as x:   # recorded, never hidden: the bound of this build is then a lower bound
            rec["error"] = type(x).__name__
        roles = ck.ledger.by_role()
        rec.update(would_be_fenced=getattr(fence, "n", None), questions=ck.used, by_role={r: v["questions"] for r, v in roles.items()}, budget=budget)
        ck.close(); out.append(rec)
    return dict(transport=tr, pool=len(pool), builds=out, emitted_max=max([r.get("emitted", 0) for r in out] or [0]))


def fable_counts(items, tokens, scratch):
    """Fable's bound: one process of learners/fable/bound.py over the train-half rows of every family (the testable ones are the targets)."""
    from learners.fable import plugin as FP
    fable_dev = os.path.join(EDV0, "fable_dev")
    bad = FP.pinned_ok(fable_dev)
    if bad:
        raise SystemExit("fable_dev files differ from the pin: %s" % bad)
    before = FP.listing(fable_dev)
    os.makedirs(scratch, exist_ok=True)
    tr = os.path.join(scratch, "fable_train_half.jsonl"); n = 0
    with open(tr, "w") as f:
        for t in sorted(items):
            for i, (transport, data) in enumerate(items[t]):
                f.write(json.dumps(dict(hex=data.hex(), transport=transport, label=t, source="%s-%d" % (t, i))) + "\n"); n += 1
    targets = [hashlib.sha256(t.encode()).hexdigest()[:8] for t in tokens]
    outj = os.path.join(scratch, "fable_bound.json")
    try:
        r = subprocess.run([sys.executable, "-B", os.path.join(EDV0, "learners", "fable", "bound.py"), fable_dev, tr, outj] + targets, cwd=fable_dev, stdout=subprocess.DEVNULL)
        if r.returncode != 0:
            raise SystemExit("fable bound run failed, rc %d" % r.returncode)
        if FP.listing(fable_dev) != before:
            raise SystemExit("fable_dev changed during the run")
        with open(outj) as f:
            res = json.load(f)
    finally:
        if os.path.exists(tr):
            os.remove(tr)     # the scratch rows hold messages: removed on every exit path
    if res.pop("_mismatch", None):
        raise SystemExit("Fable text count: the builds and the returned lists disagree (%s): refused" % sorted(res))
    back = {hashlib.sha256(t.encode()).hexdigest()[:8]: t for t in tokens}
    return {back[k]: v for k, v in res.items()}, n


class KhScript(object):
    """The KH's fence_query.py / sel_query.py as a callable on one message's bytes. Interface as the KH gave it (22:26Z): hex per line on stdin, no transport, one line per input
    line, exactly '1' (held) or '0'; flushed per line; exit 0 at EOF; no error exit codes. A reply other than 1 or 0, or an ended process, refuses the run."""
    def __init__(self, argv):
        self.p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True, bufsize=1)

    def __call__(self, data):
        self.p.stdin.write(data.hex() + "\n"); self.p.stdin.flush()
        r = self.p.stdout.readline().strip()
        if r not in ("0", "1"):
            raise SystemExit("the exclusion script gave no 1/0 answer (%r): refused" % (r,))
        return r == "1"

    def close(self):
        """End of the run: close stdin, wait, and require exit code 0 (the KH's scripts exit 0 at EOF)."""
        self.p.stdin.close()
        if self.p.wait(timeout=30) != 0:
            raise SystemExit("an exclusion script ended with a non-zero exit code: refused")
        self.p.stdout.close()


def held_by(digest_file, script, msg_digest):
    """One required exclusion as a callable on bytes: a digest file (one sha256(data) per line) or the KH's script (1/0 interface above); exactly one."""
    if bool(digest_file) == bool(script):
        raise SystemExit("give exactly one of the digest file and the KH's script for each exclusion (fence and SEL-FINAL-equal): refused")
    if script:
        return KhScript([sys.executable, script] if script.endswith(".py") else [script])
    with open(digest_file) as f:
        held = {ln.strip() for ln in f if ln.strip()}
    return lambda data: msg_digest(data) in held


def main(argv=None):
    import synth_counts as SCN
    from adapter.pchk import loader as LD, oracle as OR
    from adapter.pchk.config import BUDGET, MAP_ENV, BIN_ENV
    ap = argparse.ArgumentParser()
    ap.add_argument("--traffic", required=True); ap.add_argument("--split", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--tokens", required=True); ap.add_argument("--scratch", default="", help="default: a fresh directory under /tmp, removed on every exit path")
    ap.add_argument("--rule", required=True, help="path of the RULE file this run is for; its sha256 is recorded")
    ap.add_argument("--fence", default=""); ap.add_argument("--fence-script", default="")
    ap.add_argument("--final", default=""); ap.add_argument("--final-script", default="")
    a = ap.parse_args(argv)
    fence_fn = held_by(a.fence, a.fence_script, LD.msg_digest)       # both refuse the run when missing, before anything is read
    final_fn = held_by(a.final, a.final_script, LD.msg_digest)
    items, counts = LD.load(LD.rows_of(LD.read_item(a.traffic)), LD.split_of(LD.read_item(a.split)))
    items, fenced, dropped = SCN.exclude(items, fence_fn, final_fn)
    if hasattr(final_fn, "close"):
        final_fn.close()      # the SEL-FINAL-equal script is not needed after the exclusion; the fence script stays open for the would-be-fenced count
    fmap = OR.load_map(LD.read_item(os.environ[MAP_ENV]))
    toks = [t for t in a.tokens.split(",") if t]
    fams = {}
    for t in toks:
        if t not in fmap:
            raise SystemExit("token %s has no family in the map: not testable, do not list it" % t)
        make = (lambda t=t: OR.ProtocolOracle(fmap[t], set(fmap.values()), fence=CountingFence(fence_fn)))
        raw = make()
        try:
            syn = SCN.count_family(t, items, raw, BUDGET)
        finally:
            raw.close()
        syn["would_be_fenced"] = raw.fence.n
        byt = byte_rule_counts(t, items, make, BUDGET)
        fams[t] = dict(synthesis=syn, byte_rule=byt)
        print("%s synthesis emitted %d, byte-rule emitted_max %s" % (t, syn["emitted_core"], byt.get("emitted_max")), flush=True)
    if hasattr(fence_fn, "close"):
        fence_fn.close()
    scratch = a.scratch or tempfile.mkdtemp(prefix="pchk_fable_")
    if os.path.realpath(scratch).startswith(os.path.realpath(a.out) + os.sep) or os.path.realpath(scratch).startswith("/mnt/project-files"):
        raise SystemExit("the scratch must not be under --out or the mount: refused")
    try:
        fab, nrows = fable_counts(items, toks, scratch)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    bad = {t: [r.get("error") for r in fams[t]["byte_rule"].get("builds", []) if r.get("error")] for t in toks}
    bad = {t: v for t, v in bad.items() if v}
    if bad:
        print("REFUSED: byte-rule build(s) raised an exception, so the bound would be a lower bound; no N_max, no K: %s" % json.dumps(bad, sort_keys=True))
        return 2
    skipped = {}
    for t in toks:
        b = fams[t]["byte_rule"]
        if "skipped" in b:
            skipped[t] = b["skipped"]
        for r in b.get("builds", []):
            if "skipped" in r:
                skipped.setdefault(t, []); skipped[t] = (skipped[t] if isinstance(skipped[t], list) else [skipped[t]]) + ["build %d: %s" % (r["build"], r["skipped"])]
    bound = {}
    for t in toks:
        s = fams[t]["synthesis"]["emitted_core"]; b = fams[t]["byte_rule"].get("emitted_max", 0); f = fab[t]["distinct_texts_with_final"]
        bound[t] = dict(synthesis=s, byte_rule=b, fable=f, sum=s + b + f)
        fams[t]["fable"] = fab[t]
    would = dict(synthesis=sum(fams[t]["synthesis"]["would_be_fenced"] for t in toks),
                 byte_rule=sum(r.get("would_be_fenced") or 0 for t in toks for r in fams[t]["byte_rule"].get("builds", [])))
    worst = max(v["sum"] for v in bound.values())
    n_max = max(NMAX_FLOOR, worst)
    rec = dict(kind="combined counts-only dry run", rule_file_sha256=sha_file(a.rule), families=fams, bound=bound, byte_rule_skipped=skipped,
               declared=dict(byte_rule_transport="ONE per family: the transport holding most train-half originals; the real run must use the same choice or this bound does not cover it",
                             byte_rule_skip="a family or build with fewer than 3 train-half originals on that transport or fewer than 3 accepted seeds gets no byte-rule rules (the learner needs 3 seeds); the real run applies the same skip",
                             fable_units="near-groups only (the loader keeps no case-id stem)",
                             reserve="reserve families are protected by input provenance (15 design families only), not by a fence; no reserve list exists to check against. Inputs are read only from the train halves of the 15 design families' files, questions are derived only from those inputs, nothing persists, and mutated questions are not checked against any reserve list"),
               would_be_fenced=dict(would, note="questions whose message the fence WOULD have held (digest match); nothing was fenced in this run, so the counts above are for unfenced questions; Fable asks none"),
               summary=dict(max_sum=worst, N_max=n_max, K=k_for(n_max), learner_budget=BUDGET - k_for(n_max), floor=NMAX_FLOOR, k_floor=k_for(NMAX_FLOOR),
                            per_learner_max=dict(synthesis=max(v["synthesis"] for v in bound.values()), byte_rule=max(v["byte_rule"] for v in bound.values()), fable=max(v["fable"] for v in bound.values())),
                            note="upper bound: texts are summed over learners; duplicates across learners count once in the real list; Fable counts the final fit of every configuration"),
               loader_counts=LD.counts_line(counts, dropped), fenced_dropped=fenced, final_equal_dropped=dropped, fable_rows=nrows,
               fence=("KH script" if a.fence_script else "digest file"), final_equal=("KH script" if a.final_script else "digest file"),
               shas=dict(traffic=sha_file(a.traffic), split=sha_file(a.split), family_map=sha_file(os.environ[MAP_ENV]), xmatch=sha_file(os.environ[BIN_ENV]),
                         driver=sha_file(os.path.abspath(__file__)), synth_driver=sha_file(os.path.join(HERE, "synth_counts.py")), oracle=sha_file(os.path.join(EDV0, "adapter", "pchk", "oracle.py")),
                         loader=sha_file(os.path.join(EDV0, "adapter", "pchk", "loader.py")), view=sha_file(os.path.join(EDV0, "adapter", "pchk", "view.py")),
                         fable_bound=sha_file(os.path.join(EDV0, "learners", "fable", "bound.py")), byte_rules=sha_file(os.path.join(EDV0, "learners", "composition", "byte_rules.py"))))
    os.makedirs(a.out, exist_ok=True)
    p = os.path.join(a.out, "combined_counts.json")
    with open(p, "w") as f:
        json.dump(rec, f, indent=1, sort_keys=True)
    print("summary %s; record %s sha %s" % (json.dumps(rec["summary"], sort_keys=True), p, sha_file(p)[:8]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
