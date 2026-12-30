#!/usr/bin/env python3
"""One ARM of the protocol field's scored run (RULE rev 0.42): arm 1 (K=225), arm 7 (K=0), arm 2 (arm 1 minus one learner: --off NAME), arm 1a (ARM 1-ABLATED: the byte-rule learner's SUPPLIED menu kinds removed, ablated_menu(); K=225; the PRIMARY number), arm 3 (no questions), arm 5 (menu-only rival, K=0; learners/composition/menu_only.py).
Two phases in ONE process (Baselines/PI isolation): PHASE 1 trains every family-build and keeps the live engines in memory; it never opens stdin. It then writes STATE (per
family-build the sorted admitted rule texts, closed-list hash, confirmation draw sha, skipped, question counts) and its sha, and prints "TRAINING DONE state <sha8>".
PHASE 2 reads the items from STDIN only after that line: jsonl {x: family token sha8, transport, hex, item_sha}, no labels; for every build of that family it writes
{item_sha: bool} (accepted unless an admitted rule fires; rules first, no fallback) to OUT/verdicts_<arm>_<token>_<build>.json. The items never touch the mount or a learner.
Fable (learners/fable/rules_plugin.py, the per-item evaluator in server.py) is in the arm-1 set; arm 2 switches one learner off."""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EDV0 = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [EDV0, os.path.join(EDV0, "unified", "dryrun")]

LEARNERS = ("composition", "fable", "synth_b", "synth0")


def oracle_fence(script_fn):
    """The oracle's fence is a callable (transport, data) -> bool; the KH's script (and a digest set) answers on the message bytes alone and knows no transport (RULE: digests are sha256(data))."""
    return lambda transport, data: script_fn(data)


def arm_config(arm, off):
    if arm == "5":          # the menu-only rival: one learner, K = 0, same budget
        return {"menu_only"}, 0, False
    on = set(LEARNERS) - ({off} if off else set())
    if off and off not in LEARNERS:
        raise SystemExit("--off must be one of %s" % (LEARNERS,))
    K = {"1": 225, "1a": 225, "2": 225, "7": 0, "3": 0}[arm]
    return on, K, arm == "3"


def sha_state(state):
    return hashlib.sha256(json.dumps(state, sort_keys=True).encode()).hexdigest()


def train_arm(arm, off, tokens, items, make_oracle_for, as_message, learner_modules, N_max=5000, budget=20000, builds=3, say=lambda *a: None, counts_only=False):
    """Phase 1. items: token -> [(transport, bytes)] train-half originals (after the fence and SEL-FINAL-equal drops). make_oracle_for(token) -> a zero-argument factory of the
    family's fenced oracle. Never reads stdin. Returns (engines {(token, build): (engine, checker)}, state, skipped)."""
    from adapter.pchk import view as V
    from unified.scored import engine_run as ER
    from unified.dryrun import synth_counts as SCN
    on, K, silent = arm_config(arm, off)
    engines, state, skipped = {}, {}, {}
    for t in tokens:
        tr = V.primary_transport(items[t]); own = V.on_transport(items[t], tr) if tr else []
        if len(own) < 3:
            skipped[t] = "fewer than 3 train-half originals on the primary transport"; continue
        other = [b for u in sorted(items) if u != t for b in V.on_transport(items[u], tr)]
        source = SCN.family_items(items, t)
        for b in range(builds):
            tag = {"2": "off %s" % off, "1a": "ablated"}.get(arm, "")
            eng, ck, info = ER.run_build(t, b, tr, own, other, source, make_oracle_for(t), on, K, N_max, budget, learner_modules, silent=silent, say=say, ablated=(arm == "1a"), arm_tag=tag, counts_only=counts_only)
            info["admitted_texts"] = sorted(c.text for c in eng.admitted)
            info["exposure"] = "dev, selected-on; agreement with the reference detector"
            state["%s/%d" % (t, b)] = info; engines[(t, b)] = (eng, ck, tr)
    return engines, dict(arm=arm, off=off, counts_only=counts_only, K=K, N_max=N_max, budget=budget, learners=sorted(on), fable=("ON: Fable atoms learned without test bytes; evaluated per item (new evaluator)" if "fable" in on else "OFF"), family_builds=state, skipped=skipped), skipped


def bound_summary(state, tokens, floor=5000, budget=20000):
    """The counts-only bound (rule: N_max = max(5,000, synthesis + byte-rule + Fable bound), per learner the maximum over builds, worst family): numbers only."""
    from unified.dryrun.combined_counts import k_for
    over = sorted(k for k, i in state["family_builds"].items() if i.get("n_max_exceeded"))
    if over:        # a counts-only bound is never taken from a capped build
        raise SystemExit("FAILED: %d family-build(s) exceeded N_max in a counts-only run: no bound" % len(over))
    per = {}
    for key, info in state["family_builds"].items():
        t = key.split("/")[0]
        for name, n in info["emitted_by_learner"].items():
            per.setdefault(t, {}).setdefault(name, []).append(n)
    fam = {t: {n: max(v) for n, v in d.items()} for t, d in per.items()}
    sums = {t: sum(d.values()) for t, d in fam.items()}
    worst = max(sums.values()) if sums else 0
    n_max = max(floor, worst)
    return dict(per_family=fam, family_sums=sums, max_sum=worst, N_max=n_max, K=k_for(n_max), learner_budget=budget - k_for(n_max), floor=floor,
                per_learner_max={n: max([d.get(n, 0) for d in fam.values()] or [0]) for n in sorted({n for d in fam.values() for n in d})})


def predict(engines, lines, out_dir, arm):
    """Phase 2: lines = an iterable of jsonl strings (stdin). Returns {(token, build): {item_sha: bool}} and writes them."""
    res = {k: {} for k in engines}
    for ln in lines:
        ln = ln.strip()
        if not ln:
            continue
        r = json.loads(ln); item = (r["transport"], bytes.fromhex(r["hex"]))
        for (t, b), (eng, ck, tr) in engines.items():
            if t == r["x"]:
                v = eng.verdict(item); res[(t, b)][r["item_sha"]] = bool(v.p_yes() >= 0.5)
    os.makedirs(out_dir, exist_ok=True)
    for (t, b), d in res.items():
        with open(os.path.join(out_dir, "verdicts_%s_%s_%d.json" % (arm, t, b)), "w") as f:
            json.dump(dict(arm=arm, X=t, build=str(b), verdicts=d), f, sort_keys=True)     # "0", "1", "2" as strings (Baselines aggregator, rule 0.72)
    return res


def run(arm, off, tokens, items, make_oracle_for, as_message, learner_modules, out_dir, stdin, **kw):
    engines, state, skipped = train_arm(arm, off, tokens, items, make_oracle_for, as_message, learner_modules, **kw)
    os.makedirs(out_dir, exist_ok=True)
    if kw.get("counts_only"):           # the counts-only bound run: no items, stdin is never opened, no verdict
        state["bound"] = bound_summary(state, tokens)
        sh = sha_state(state)
        with open(os.path.join(out_dir, "counts_%s.json" % arm), "w") as f:
            json.dump(dict(state, state_sha256=sh), f, sort_keys=True, indent=1)
        for (eng, ck, tr) in engines.values():
            for ln in eng.learners:
                if hasattr(ln, "close"):
                    ln.close()
            ck.close()
        print("COUNTS DONE %s max_sum %d N_max %d K %d" % (sh[:8], state["bound"]["max_sum"], state["bound"]["N_max"], state["bound"]["K"]), flush=True)
        return state, {}
    sh = sha_state(state)
    with open(os.path.join(out_dir, "state_%s.json" % arm), "w") as f:
        json.dump(dict(state, state_sha256=sh), f, sort_keys=True, indent=1)
    print("TRAINING DONE state %s" % sh[:8], flush=True)      # the barrier: nothing below runs before it, nothing above reads stdin
    res = predict(engines, stdin, out_dir, arm)
    for (eng, ck, tr) in engines.values():
        for ln in eng.learners:
            if hasattr(ln, "close"):
                ln.close()
        ck.close()
    return state, res


PY_PIN, NP_PIN = "3.13.18", "2.6.0"   # the rule's pins for the engine arms (arm 6 has its own sklearn/numpy pins, checked in its own script)


def check_versions(py, np_version, sk_version=None, say=print):
    """Prints the interpreter and library versions and refuses (SystemExit) on a mismatch with the rule's pins. sklearn is only printed: the engine arms pin none."""
    say("versions: python %s numpy %s sklearn %s" % (py, np_version, sk_version or "not imported"))
    if py != PY_PIN or np_version != NP_PIN:
        raise SystemExit("python %s / numpy %s are not the pinned %s / %s: refused" % (py, np_version, PY_PIN, NP_PIN))


def versions():
    import numpy
    sk = sys.modules.get("sklearn")
    check_versions(sys.version.split()[0], numpy.__version__, getattr(sk, "__version__", None))


def main(argv=None):
    versions()
    from adapter.pchk import loader as LD, oracle as OR
    from adapter.pchk.config import BUDGET, MAP_ENV
    from unified.dryrun import combined_counts as CC, synth_counts as SCN
    from learners.synth import plugin as SP
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, choices=["1", "1a", "2", "3", "5", "7"]); ap.add_argument("--off", default="")
    ap.add_argument("--traffic", required=True); ap.add_argument("--split", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--counts-only", action="store_true", help="the bound run: real learner wiring, K reserved but no confirmation, no stdin, writes counts_<arm>.json")
    ap.add_argument("--tokens", required=True); ap.add_argument("--fence-script", required=True); ap.add_argument("--final-script", required=True)
    a = ap.parse_args(argv)
    if (a.arm == "2") != bool(a.off):
        raise SystemExit("--off goes with arm 2 and only with arm 2")
    fence_fn = CC.held_by("", a.fence_script, LD.msg_digest); final_fn = CC.held_by("", a.final_script, LD.msg_digest)
    items, counts = LD.load(LD.rows_of(LD.read_item(a.traffic)), LD.split_of(LD.read_item(a.split)))
    items, fenced, dropped = SCN.exclude(items, fence_fn, final_fn)
    final_fn.close()
    fmap = OR.load_map(LD.read_item(os.environ[MAP_ENV])); toks = [t for t in a.tokens.split(",") if t]
    for t in toks:
        if t not in fmap:
            raise SystemExit("token %s has no family in the map: not testable, do not list it" % t)

    def make_oracle_for(t):
        return lambda: OR.ProtocolOracle(fmap[t], set(fmap.values()), fence=oracle_fence(fence_fn))
    try:
        run(a.arm, a.off, toks, items, make_oracle_for, SCN.as_message, dict(synth=(SP.SynthBLearner, SP.Synth0Learner, SCN.as_message), fable=(os.path.join(EDV0, "fable_dev"), [(u, tr, b) for u in sorted(items) for tr, b in items[u]], {}, toks)), a.out, sys.stdin, budget=BUDGET, counts_only=a.counts_only)
    finally:
        fence_fn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
