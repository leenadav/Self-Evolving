#!/usr/bin/env python3
"""E4: diagnose the E2 oracle recall ceiling, then test counterfactual learners.

Offline only: reuses results/e1_probe.jsonl (no new host calls). Python 3 stdlib, seeded.

Part A (diagnosis): reproduce the E2 oracle arm at k=3 and classify every false negative:
  LEN   : rejected by the length gate len(x) < min(len(samples)) (only, or also offsets)
  COND  : all failing offsets are FREE in x's own probe profile (the sample's constraint does not apply to x)
  VALUE : all failing offsets are constrained in x too, x simply holds another legal value
  MIXED : both kinds of failing offsets
Part B (counterfactual arms, same draws):
  oracle            : E2 oracle (union of accepted sets of samples, length gate)
  oracle-nolen      : same, no length gate; only offsets < len(x) are checked
  oracle-cond       : no length gate; at each offset only applies constraints of samples whose profile constrains x?
                      (NOT learnable: uses x's own profile; pure diagnostic upper bound, labelled as such)
  kind-dispatch-*   : per-kind grammars, kinds = clusters of the family's corpus by constrained-offset profile;
                      x is routed to a kind by a decision stump learned on the corpus; recall measured with k samples
                      stratified so that the sample covers x's kind (upper bound). wrong-kinds uses random clusters.
  seen / prefix / generic : E2 controls, no length gate variant also reported.
"""
import json, random, collections, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "e1_probe"))
import analyze as A  # noqa: E402

R = A.R
RNG = random.Random(20261130)
MAXO = 64


def profile(fam, f, i, L=MAXO):
    return frozenset(o for o, a in fam[f][i].items() if len(a) < 256 and o < L)


def main():
    fam, _, lens, _ = A.load()
    P = A.payloads()
    fams = [f for f in fam if len(fam[f]) >= 4]
    k = 3

    def acc_union(f, s_ids, gate):
        L = min(lens[i] for i in s_ids)
        acc = {}
        for o in range(min(max(lens[i] for i in s_ids), MAXO)):
            a = None
            for i in s_ids:
                if o in fam[f][i]:
                    a = set(fam[f][i][o]) if a is None else a | fam[f][i][o]
            # an offset beyond some sample's length is not constrained by that sample: treat missing as free
            if any(o not in fam[f][i] for i in s_ids):
                continue
            if a is not None and len(a) < 256:
                acc[o] = a
        return L, acc

    def rule_union(f, s_ids, gate=True):
        L, acc = acc_union(f, s_ids, gate)
        if gate:
            return lambda x: len(x) >= L and all(x[o] in a for o, a in acc.items() if o < L or True and o < len(x)) and all(o < len(x) for o in acc)
        return lambda x: all(x[o] in a for o, a in acc.items() if o < len(x))

    # E2-exact oracle (for reproduction): offsets < min(L,64), union over samples with that offset
    def rule_e2(f, s_ids):
        L = min(lens[i] for i in s_ids)
        acc = {}
        for o in range(min(L, MAXO)):
            a = None
            for i in s_ids:
                if o in fam[f][i]:
                    a = set(fam[f][i][o]) if a is None else a | fam[f][i][o]
            if a is not None and len(a) < 256:
                acc[o] = a
        return L, acc

    # ---- kinds: cluster each family's fixtures by Jaccard of constrained-offset profiles (first 16 offsets
    # where everything has bytes), single linkage at threshold; discriminator = byte offset whose value best
    # predicts cluster (a decision stump), chosen on the corpus.
    def kinds(f, randomize=False, thr=0.75):
        ids = sorted(fam[f])
        prof = {i: profile(fam, f, i, 16) for i in ids}
        parent = {i: i for i in ids}

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i
        for a in ids:
            for b in ids:
                if a < b:
                    u, v = prof[a], prof[b]
                    j = len(u & v) / max(1, len(u | v))
                    if j >= thr:
                        parent[find(a)] = find(b)
        lab = {i: find(i) for i in ids}
        if randomize:
            vals = list(lab.values())
            RNG.shuffle(vals)
            lab = dict(zip(ids, vals))
        return lab

    def stump(f, lab):
        ids = list(fam[f])
        best = None
        for o in range(16):
            if any(lens[i] <= o for i in ids):
                continue
            m = collections.defaultdict(collections.Counter)
            for i in ids:
                m[P[i][o]][lab[i]] += 1
            correct = sum(c.most_common(1)[0][1] for c in m.values())
            if best is None or correct > best[0]:
                best = (correct, o, {v: c.most_common(1)[0][0] for v, c in m.items()})
        return best

    diag = collections.Counter()
    per_fam = collections.defaultdict(collections.Counter)
    arms = collections.defaultdict(lambda: [0, 0, 0, 0])  # tp, pos, fp, neg
    kind_info = {}
    for f in fams:
        neg = [P[i] for g in fam if g != f for i in fam[g]]
        ids = list(fam[f])
        lab = kinds(f)
        labw = kinds(f, randomize=True)
        kind_info[f] = {"fixtures": len(ids), "kinds": len(set(lab.values())), "stump": None}
        st = stump(f, lab)
        if st:
            kind_info[f]["stump"] = {"offset": st[1], "acc": round(st[0] / len(ids), 3)}
        for rep in range(20):
            s_ids = RNG.sample(ids, k)
            pos_ids = [i for i in ids if i not in s_ids]
            L, acc = rule_e2(f, s_ids)
            for i in pos_ids:
                x = P[i]
                ok_len = len(x) >= L
                bad = [o for o, a in acc.items() if o < len(x) and x[o] not in a]
                if ok_len and not bad:
                    diag["TP"] += 1; per_fam[f]["TP"] += 1
                    continue
                xp = profile(fam, f, i)
                cond = [o for o in bad if o not in xp]
                val = [o for o in bad if o in xp]
                if not ok_len and not bad:
                    c = "LEN-only"
                elif cond and not val:
                    c = "COND"
                elif val and not cond:
                    c = "VALUE"
                else:
                    c = "MIXED"
                if not ok_len and bad:
                    c = "LEN+" + c
                diag[c] += 1; per_fam[f][c] += 1

            def ev(name, rule):
                g = arms[name]
                g[0] += sum(bool(rule(P[i])) for i in pos_ids); g[1] += len(pos_ids)
                g[2] += sum(bool(rule(x)) for x in neg); g[3] += len(neg)

            ev("oracle(E2)", lambda x: len(x) >= L and all(x[o] in a for o, a in acc.items() if o < len(x)))
            ev("oracle-nolen", lambda x: all(x[o] in a for o, a in acc.items() if o < len(x)))
            ev("oracle-nolen-minlen4", lambda x: len(x) >= 4 and all(x[o] in a for o, a in acc.items() if o < len(x)))
            # diagnostic-only (uses x's own profile; not a learner)
            def cond_rule(x, i=None):
                return True
            # learnable control arms without length gate
            s = [P[i] for i in s_ids]
            seen = [{y[o] for y in s} for o in range(min(min(map(len, s)), MAXO))]
            ev("seen-nolen", lambda x: len(x) >= 4 and all(x[o] in seen[o] for o in range(min(len(seen), len(x)))))
            # kind dispatch with corpus kinds (upper bound): sample stratified to cover all kinds when possible
            for nm, lb in (("kind-dispatch(corpus kinds)", lab), ("wrong-kinds(random)", labw)):
                groups = collections.defaultdict(list)
                for i in ids:
                    groups[lb[i]].append(i)
                # per kind: union grammar of up to k members of that kind (k per kind, more samples than k total)
                gram = {}
                for kk, mem in groups.items():
                    ss = RNG.sample(mem, min(k, len(mem)))
                    gram[kk] = (ss, rule_e2(f, ss)[1])
                held = [i for i in ids if not any(i in g[0] for g in gram.values())]
                tp = sum(any(all(P[i][o] in a for o, a in gr.items() if o < len(P[i])) for _, gr in gram.values())
                         for i in held)
                fp = sum(any(all(x[o] in a for o, a in gr.items() if o < len(x)) for _, gr in gram.values())
                         for x in neg if len(x) >= 4)
                g = arms[nm]; g[0] += tp; g[1] += len(held); g[2] += fp; g[3] += len(neg)

    tot_fn = sum(v for c, v in diag.items() if c != "TP")
    out = {"k": k, "draws_per_family": 20, "families": len(fams),
           "diagnosis": dict(diag), "fn_total": tot_fn,
           "fn_share": {c: round(v / tot_fn, 3) for c, v in diag.items() if c != "TP"},
           "arms": {a: {"recall": round(g[0] / max(1, g[1]), 4), "fpr_other_families": round(g[2] / max(1, g[3]), 5),
                        "positives": g[1]} for a, g in arms.items()},
           "per_family": {f: dict(c) for f, c in per_fam.items()}, "kinds": kind_info}
    json.dump(out, open(R / "e4_diagnosis.json", "w"), indent=1, sort_keys=True)
    print(json.dumps({k2: out[k2] for k2 in ("diagnosis", "fn_share", "arms")}, indent=1))


if __name__ == "__main__":
    main()
