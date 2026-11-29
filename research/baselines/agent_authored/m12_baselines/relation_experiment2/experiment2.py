#!/usr/bin/env python3
"""Relation experiment 2: tasks where relations have room to matter. No LLM, standard library only (Python 3.9). See PREREG_RELATION_EXPERIMENT2.md.
Task = an M3 development task (E1, part D, seed 11) whose messages are wrapped with a structural dependency (family.py). Arms (same tasks, space, gates, probes):
  C0 no probes (space order); A raw mutations of wire messages; B learned relations re-applied; BS oracle relations (wrapper plus inner layout); P shuffled learned relations.
Each candidate is scored on the first NP probes (probe budget NP x N engine evaluations, same for every arm); order = score descending, ties by space order.
Cost = probe evaluations + check calls x (visible symptom + ordinary inputs): every engine evaluation is charged.
  experiment2.py --relations results/learned_wrapped.json --seed 11 --tasks 120 --probe-seeds 3 --out results/rows.json"""
import argparse, hashlib, json, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ENG = os.path.join(HERE, "..", "..", "..", "..", "engineering")
sys.path.insert(0, os.path.join(ENG, "m3_generator")); sys.path.insert(0, HERE)
import generate as G, m3_engine as E, m3_task as T
import family as F

NPS = (6, 12, 24)
CONDS = ("C0", "A", "B", "BS", "P")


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


def shuffled(rels, rng):
    out = []
    for r in rels:
        sp = json.loads(json.dumps(r["spec"]))
        if sp["type"] == "length":
            sp["target"]["offset"] = rng.choice([o for o in range(0, 8) if o != sp["target"]["offset"]])
            out.append({"spec": sp, "constant": rng.randrange(-16, 17), "status": "admitted"})
        elif sp["type"] == "checksum":
            sp["target"]["offset"] = rng.choice(range(0, 6))
            sp["span"]["start"] = rng.choice([s for s in range(0, 4) if s != sp["span"]["start"]])
            out.append({"spec": sp, "constant": 0, "status": "admitted"})
    return out


def supported(rels):
    ok = [r for r in rels if r.get("status") == "admitted" and (r["spec"]["type"] == "length" or (r["spec"]["type"] == "checksum" and r["spec"].get("family") in ("sum8", "xor8")))]
    return ok, sum(1 for r in rels if r.get("status") == "admitted") - len(ok)


def candidate_texts(sp):
    return ["%s %s %s %s" % (site["v"], tp["text"].split()[1], vr["v"], off)
            for tp in sp["templates"] for site in tp["slots"]["site"] for vr in tp["slots"]["vrule"] for off in tp["slots"]["off"]]


def evaluate(idx, seed, kind, rel_by, probe_seeds):
    t = G.draw("E1", 1, idx, seed, "D")
    layout = t.family[0]
    wsym = [F.wrap(kind, x) for x in t.symptom]; word = [F.wrap(kind, x) for x in t.ordinary]
    if None in wsym or None in word:
        raise T.Infeasible("wrapped message too long")
    sp = t.space(); texts = candidate_texts(sp)
    labels = [t.fE(x) for x in t.symptom]
    fns, ok = [], []
    for tx in texts:
        try:
            fns.append(F.wrapped_engine(kind, E.compile_engine(E.render(t._candidate_model(tx)))))
        except Exception:
            fns.append(None)
        ok.append(t.check(tx))
    true_fix = t.true_fix()
    learned, unsup = supported(rel_by.get(kind + "|" + layout, []))
    oracle = F.wrapper_relations(kind) + F.inner_relations(layout, kind)
    ident = sum(F.repair(w, oracle) == w for w in word) / float(len(word))
    ident_learned = sum(F.repair(w, learned) == w for w in word) / float(len(word)) if learned else None
    row = {"index": idx, "kind": kind, "layout": layout, "key": t.key, "recipe": list(t.recipe), "N": len(texts), "n_pass": sum(ok),
           "learned": [{"type": r["spec"]["type"], "target": r["spec"]["target"], "family": r["spec"].get("family")} for r in learned], "unsupported_admitted": unsup,
           "oracle_identity": ident, "learned_identity": ident_learned, "true_fix": true_fix, "malformed": {"A": [], "B": [], "BS": [], "P": []}, "cond": {}}
    n_check_inputs = len(t.symptom) + len(t.ordinary)
    res = {c: [] for c in CONDS}
    for ps in range(probe_seeds):
        rng = random.Random("p2|%d|%d|%d" % (seed, idx, ps))
        ks = rng.sample(range(len(wsym)), max(NPS))
        raw = [(k, mutate(wsym[k], rng)) for k in ks]
        shr = shuffled(learned, random.Random("p2sh|%d|%d|%d" % (seed, idx, ps)))
        sets = {"A": [], "B": learned, "BS": oracle, "P": shr}
        for c in ("A", "B", "BS", "P"):
            pr = [(k, F.repair(p, sets[c]) if sets[c] else p) for k, p in raw]
            row["malformed"][c].append(sum(not F.valid(kind, p) for _, p in pr) / float(len(pr)))
            match = []
            for fn in fns:
                match.append(None if fn is None else [1 if fn(p) == labels[k] else 0 for k, p in pr])
            for npb in NPS:
                score = [-1 if m is None else sum(m[:npb]) for m in match]
                res[c].append(("np%d" % npb, ps, score, npb))
    def walk(order, np_cost):
        state = {}; checks = 0; subs = 0; first = None; wrong = None
        tpos = order.index(texts.index(true_fix)) + 1 if true_fix in texts else None
        for pos, i in enumerate(order, 1):
            checks += 1
            if not ok[i]:
                continue
            subs += 1
            if t.submit(texts[i], state):
                first = pos; break
            if wrong is None:
                wrong = i
        harm = None
        if wrong is not None and fns[wrong] is not None:
            f0 = E.compile_engine(E.render(t._candidate_model(texts[wrong])))
            harm = sum(1 for x in t.comp_neg if f0(x) != t.fE(x)) / float(len(t.comp_neg))
        return {"check_calls": checks, "submits": subs, "covered": first is not None, "true_fix_position": tpos, "harm": harm,
                "probe_evals": np_cost * len(texts), "total_evals": np_cost * len(texts) + checks * n_check_inputs}
    row["cond"]["C0"] = {"np0": [walk(list(range(len(texts))), 0)]}
    for c in ("A", "B", "BS", "P"):
        row["cond"][c] = {}
        for name, ps, score, npb in res[c]:
            order = sorted(range(len(texts)), key=lambda i: (-score[i], i))
            row["cond"][c].setdefault(name, []).append(walk(order, npb))
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--relations", required=True); ap.add_argument("--seed", type=int, default=11); ap.add_argument("--tasks", type=int, default=120)
    ap.add_argument("--probe-seeds", type=int, default=3); ap.add_argument("--out", required=True)
    ap.add_argument("--posthoc-field-end", action="store_true", help="NOT registered: apply a checksum span that ends at the target field")
    a = ap.parse_args()
    F.FIELD_END = a.posthoc_field_end
    rl = json.load(open(a.relations))
    rel_by = {k: v["relations"] for k, v in rl["datasets"].items()}
    rows, idx, fails, t0 = [], 0, 0, time.time()
    while len(rows) < a.tasks and idx < 4 * a.tasks:
        idx += 1
        kind = F.KINDS[len(rows) % 4]
        try:
            rows.append(evaluate(idx, a.seed, kind, rel_by, a.probe_seeds))
        except T.Infeasible:
            fails += 1; continue
        r = rows[-1]
        print(idx, kind, r["layout"], r["N"], r["n_pass"], {c: round(sum(x["check_calls"] for x in r["cond"][c].get("np12", r["cond"][c].get("np0"))) / float(len(r["cond"][c].get("np12", r["cond"][c].get("np0")))), 1) for c in CONDS}, round(time.time() - t0), flush=True)
    json.dump({"schema": "relation-experiment2/1", "seed": a.seed, "relations_sha256": hashlib.sha256(open(a.relations, "rb").read()).hexdigest(), "nps": NPS,
               "failed_builds": fails, "rows": rows}, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
