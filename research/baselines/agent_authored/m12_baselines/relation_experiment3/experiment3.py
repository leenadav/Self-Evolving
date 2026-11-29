#!/usr/bin/env python3
"""Relation experiment 3: can a search over composed byte-arithmetic primitives admit a new relation type, and does the admitted relation, used as a candidate generator,
repair a missing check? No LLM, standard library only (Python 3.9). See PREREG_RELATION_EXPERIMENT3.md.
Cost unit = one message evaluation: a local gate check = 540 (40 corrupted + 500 valid visible messages, charged in full), a sealed submit = 1200 (200 corrupted + 1000 valid),
the discovery search = its counted expression evaluations on traffic. Arms: A blind, B current learner, D primitive search, P placebo search, BS oracle; B, D, P, BS try their own
candidates first and then fall back to A's blind order (so every arm can finish). A: 2 seeds of the blind order."""
import argparse, hashlib, json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ENG = os.path.join(HERE, "..", "..", "..", "..", "engineering")
sys.path.insert(0, os.path.join(ENG, "m3_generator")); sys.path.insert(0, HERE)
import generate as G
import task3 as T3

LOCAL_COST, SUBMIT_COST = 540, 1200


def tup(x):
    return tuple(tup(i) for i in x) if isinstance(x, list) else x


class Gate:
    def __init__(self, t, kind, seed):
        rng = random.Random("g3|%d" % seed)
        wrap = lambda xs: [w for w in (T3.wrap(kind, x) for x in xs) if w is not None]
        cn = list(t.comp_neg)
        self.sym = [T3.corrupt(w, rng) for w in wrap(cn[:40])]
        self.vis = wrap(list(t.ordinary))
        self.cc = [T3.corrupt(w, rng) for w in wrap(cn[40:240])]
        self.cv = wrap(cn[240:1240])
        self.lab = {}
        for ws in (self.sym, self.vis, self.cc, self.cv):
            for w in ws:
                self.lab[w] = t.fE(w[:-1])
        self.memo = {}

    def _ok(self, cand, corrupt, valid):
        for w in corrupt:
            if T3.check_holds(cand, w) and self.lab[w] is not None:
                return False
        for w in valid:
            if not T3.check_holds(cand, w) and self.lab[w] is not None:
                return False
        return True

    def local(self, cand):
        k = ("l", repr(cand))
        if k not in self.memo:
            self.memo[k] = self._ok(cand, self.sym, self.vis)
        return self.memo[k]

    def sealed(self, cand):
        k = ("s", repr(cand))
        if k not in self.memo:
            self.memo[k] = self._ok(cand, self.cc, self.cv)
        return self.memo[k]

    def harm(self, cand):
        return sum(1 for w in self.cv if not T3.check_holds(cand, w) and self.lab[w] is not None) / float(len(self.cv))


def run_arm(gate, cands, disc_cost):
    total, checks, subs, seen, wrong = disc_cost, 0, 0, set(), None
    for c in cands:
        k = repr(c)
        if k in seen:
            continue
        seen.add(k)
        total += LOCAL_COST; checks += 1
        if not gate.local(c):
            continue
        total += SUBMIT_COST; subs += 1
        if gate.sealed(c):
            return {"accepted": True, "total_evals": total, "checks": checks, "submits": subs, "harm": gate.harm(wrong) if wrong else 0.0, "position": checks}
        if wrong is None:
            wrong = c
    return {"accepted": False, "total_evals": None, "checks": checks, "submits": subs, "harm": gate.harm(wrong) if wrong else 0.0, "position": None}


def learner_cands(rels):
    out = []
    for r in rels:
        if r.get("status") != "admitted":
            continue
        sp = r["spec"]
        if sp["type"] != "checksum" or sp["target"]["offset"] != -1 or sp["span"]["end"] not in ("field", "end-1") or sp["span"]["start"] not in (0, 1, 2, 3):
            continue
        k = {"sum8": "S", "xor8": "X"}.get(sp.get("family"))
        if k:
            out.append((-1, ("none", (k, sp["span"]["start"], "field"), None, None)))
    return out


def evaluate(idx, seed, kind, learned, disc, blind, aseeds=2):
    t = G.draw("E1", 1, idx, seed, "D")
    L = t.family[0]
    gate = Gate(t, kind, seed * 1000 + idx)
    key = kind + "|" + L
    truth = [T3.true_cand(kind)] if kind != "K9" else [(-1, "crc8")]
    d = disc[key]
    row = {"index": idx, "kind": kind, "layout": L, "key": t.key, "n_blind": len(blind), "arms": {}}
    orders = []
    for s in range(aseeds):
        o = list(blind); random.Random("A|%d|%d|%d" % (seed, idx, s)).shuffle(o); orders.append(o)
    row["arms"]["A"] = [run_arm(gate, o, 0) for o in orders]
    row["arms"]["B"] = [run_arm(gate, learner_cands(learned.get(key, [])) + o, 0) for o in orders]
    dfound = [(tt, tup(e)) for tt, e in d["found"]]
    pfound = [(tt, tup(e)) for tt, e in d["placebo_found"]]
    row["arms"]["D"] = [run_arm(gate, dfound + o, d["evals"]) for o in orders]
    row["arms"]["P"] = [run_arm(gate, pfound + o, d["placebo_evals"]) for o in orders]
    row["arms"]["BS"] = [run_arm(gate, truth + o, 0) for o in orders]
    row["discovered"] = [repr(c) for c in dfound[:2]]; row["n_discovered"] = d["n_found"]; row["placebo_n"] = d["placebo_n"]
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--learned", required=True); ap.add_argument("--discovered", required=True)
    ap.add_argument("--seed", type=int, default=11); ap.add_argument("--per-kind", type=int, default=15); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    learned = {k: v["relations"] for k, v in json.load(open(a.learned))["datasets"].items()}
    disc = json.load(open(a.discovered))
    blind = T3.blind_space()
    rows, idx, i = [], 0, 0
    need = a.per_kind * len(T3.KINDS)
    while len(rows) < need and idx < 6 * need:
        idx += 1
        kind = T3.KINDS[len(rows) % len(T3.KINDS)]
        try:
            rows.append(evaluate(idx, a.seed, kind, learned, disc, blind))
        except Exception as e:
            if "Infeasible" in type(e).__name__:
                continue
            raise
        r = rows[-1]
        print(idx, kind, r["layout"], {k: [x["total_evals"] for x in v] for k, v in r["arms"].items()}, flush=True)
    json.dump({"schema": "relation-experiment3/1", "seed": a.seed, "learned_sha256": hashlib.sha256(open(a.learned, "rb").read()).hexdigest(),
               "discovered_sha256": hashlib.sha256(open(a.discovered, "rb").read()).hexdigest(), "local_cost": LOCAL_COST, "submit_cost": SUBMIT_COST, "rows": rows},
              open(a.out, "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
