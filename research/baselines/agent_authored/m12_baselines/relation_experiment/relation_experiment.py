#!/usr/bin/env python3
"""Do learned relations help repair? Paired comparison on public M3 development tasks. No LLM, standard library only (Python 3.9).

Conditions (same tasks, same budget, same probe-mutation draws):
  C0  base order, no probes                                  (descriptive reference only)
  A   neighbour probes from raw byte mutations of the visible symptom inputs
  B   the same mutations, then every learned relation of the task's layout is re-applied (the probe is kept well formed)
  P   placebo: the same mutations, then SHUFFLED relations are applied (same widths, wrong offset and constant)
Candidates: every text of the task's own space (m3 `space()`), compiled and checked with the task's local gates S1 to S5. Among the candidates that pass,
the order is by probe score (descending), ties by the space's own order. Probe score of a candidate = number of probes on which the patched engine returns the
label that the oracle gave the probe's parent symptom input (the visible symptom labels; the hidden companion and the key are never read by the program).
Analysis side only (after ordering): the sealed gate `submit` is queried in order until the first accepted candidate; harm is measured on the hidden companion.
  relation_experiment.py --relations results/learned_relations.json --seed 7 --tasks 60 --probe-seeds 3 --out results/rows.json
"""
import argparse, json, os, random, sys, time, hashlib, itertools
HERE = os.path.dirname(os.path.abspath(__file__))
ENG = os.path.join(HERE, "..", "..", "..", "..", "engineering")
sys.path.insert(0, os.path.join(ENG, "m3_generator"))
import generate as G, m3_engine as E, m3_task as T

PROBES_PER_SYMPTOM = 6
CONDS = ("C0", "A", "B", "P")


def mutate(x, rng):
    b = bytearray(x)
    op = rng.randrange(5)
    if op == 0 and len(b) > 1:
        i = rng.randrange(1, len(b)); b[i] = (b[i] + rng.choice((1, -1, 2, -2))) % 256
    elif op == 1 and len(b) > 1:
        i = rng.randrange(1, len(b)); b[i] = rng.randrange(256)
    elif op == 2:
        b.append(rng.randrange(256))
    elif op == 3 and len(b) > 7:
        b.pop()
    else:
        i = rng.randrange(1, len(b) + 1); b.insert(i, rng.randrange(256))
    return bytes(b)


def repair(msg, rels):
    """Re-apply length relations: target window = multiplier * len(msg) + constant (mod 2^(8*width)). Other relation types are not applied (counted by the caller)."""
    b = bytearray(msg)
    for r in rels:
        sp = r["spec"]
        if sp["type"] != "length":
            continue
        t = sp["target"]; w = t["width"]; off = t["offset"]
        if off < 0:
            off += len(b)
        if off < 0 or off + w > len(b):
            continue
        v = (sp["multiplier"] * len(b) + r["constant"]) % (1 << (8 * w))
        b[off:off + w] = v.to_bytes(w, "big" if t["endian"] == "be" else "little")
    return bytes(b)


def shuffled(rels, rng):
    out = []
    for r in rels:
        if r["spec"]["type"] != "length":
            continue
        sp = json.loads(json.dumps(r["spec"])); w = sp["target"]["width"]
        offs = [o for o in range(0, 8) if o != sp["target"]["offset"]]
        sp["target"]["offset"] = rng.choice(offs)
        out.append({"spec": sp, "constant": rng.randrange(-16, 17)})
    return out


def candidate_texts(sp):
    out = []
    for tp in sp["templates"]:
        for site in tp["slots"]["site"]:
            for vr in tp["slots"]["vrule"]:
                for off in tp["slots"]["off"]:
                    out.append("%s %s %s %s" % (site["v"], tp["text"].split()[1], vr["v"], off))
    return out


def evaluate(idx, seed, rel_by_layout, probe_seeds):
    t = G.draw("E1", 1, idx, seed, "D")
    sp = t.space(); texts = candidate_texts(sp)
    layout = t.family[0]
    rels = [r for r in rel_by_layout.get(layout, []) if r.get("status") == "admitted"]
    labels = [t.fE(x) for x in t.symptom]            # visible symptom labels (what the local gate S4 compares against)
    fns, ok = [], []
    for tx in texts:
        try:
            fns.append(E.compile_engine(E.render(t._candidate_model(tx))))
        except Exception:
            fns.append(None)
        ok.append(t.check(tx))                         # local gates S1 to S5, computed once; the order below decides how many are called
    true_fix = t.true_fix()
    row = {"index": idx, "layout": layout, "family": list(t.family), "key": t.key, "recipe": list(t.recipe), "N": len(texts), "n_pass": sum(ok),
           "n_relations": len(rels), "relation_types": sorted({r["spec"]["type"] for r in rels}), "true_fix": true_fix, "cond": {}}
    for c in CONDS:
        per_seed = []
        for ps in range(probe_seeds if c != "C0" else 1):
            evals = 0
            if c == "C0":
                score = [0] * len(texts)
            else:
                rng = random.Random("probes|%d|%d|%d" % (seed, idx, ps))
                probes = [(k, mutate(x, rng)) for k, x in enumerate(t.symptom) for _ in range(PROBES_PER_SYMPTOM)]
                if c == "B":
                    probes = [(k, repair(p, rels)) for k, p in probes]
                elif c == "P":
                    sh = shuffled(rels, random.Random("placebo|%d|%d|%d" % (seed, idx, ps)))
                    probes = [(k, repair(p, sh)) for k, p in probes]
                score = []
                for fn in fns:
                    if fn is None:
                        score.append(-1); continue
                    s_ = 0
                    for k, p in probes:
                        try:
                            s_ += (fn(p) == labels[k])
                        except Exception:
                            pass
                    score.append(s_)
                    evals += len(probes)
            order = sorted(range(len(texts)), key=lambda i: (-score[i], i))
            state = {}; checks = 0; subs = 0; first_pos = None; first_pass_pos = None; wrong_pass = None
            true_pos = order.index(texts.index(true_fix)) + 1 if true_fix in texts else None
            for pos, i in enumerate(order, 1):
                checks += 1
                if not ok[i]:
                    continue
                if first_pass_pos is None:
                    first_pass_pos = pos
                subs += 1
                if t.submit(texts[i], state):
                    first_pos = pos
                    break
                if wrong_pass is None:
                    wrong_pass = i
            harm = None
            if wrong_pass is not None and fns[wrong_pass] is not None:
                bad = 0
                for x in t.comp_neg:
                    try:
                        bad += (fns[wrong_pass](x) != t.fE(x))
                    except Exception:
                        bad += 1
                harm = bad / float(len(t.comp_neg))
            per_seed.append({"check_calls_to_accept": checks, "submits_to_accept": subs, "true_fix_position": true_pos,
                             "first_pass_position": first_pass_pos, "covered_in_Q": first_pos is not None, "harm_first_wrong_pass": harm,
                             "probe_evals": evals})
        row["cond"][c] = per_seed
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--relations", required=True); ap.add_argument("--seed", type=int, default=7); ap.add_argument("--tasks", type=int, default=60)
    ap.add_argument("--probe-seeds", type=int, default=3); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rl = json.load(open(a.relations))
    rel_by_layout = {L: v["relations"] for L, v in rl["layouts"].items()}
    rows, idx, fails = [], 0, 0
    t0 = time.time()
    while len(rows) < a.tasks and idx < 4 * a.tasks:
        idx += 1
        try:
            rows.append(evaluate(idx, a.seed, rel_by_layout, a.probe_seeds))
        except T.Infeasible:
            fails += 1; continue
        r = rows[-1]
        print(idx, r["layout"], r["key"], r["N"], r["n_pass"], {c: [x["check_calls_to_accept"] for x in r["cond"][c]] for c in CONDS}, round(time.time() - t0), flush=True)
    json.dump({"schema": "relation-experiment/1", "seed": a.seed, "relations_sha256": hashlib.sha256(open(a.relations, "rb").read()).hexdigest(),
               "probes_per_symptom": PROBES_PER_SYMPTOM, "failed_builds": fails, "rows": rows}, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
