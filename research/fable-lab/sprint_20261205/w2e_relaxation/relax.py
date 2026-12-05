#!/usr/bin/env python3
"""W2-E: which assumption failed? Relaxation scheduling as an experiment.
Deterministic, stdlib only. Mini guard/dispatch language: ordered rules (field, op, const, route) + default.
Gap kinds: a ordinary, b mislocalised, c outside templates (inside generic grammar), d one dev label flipped.
E1 = top-2 sites x templates, admit first dev-passer. E2 = earliest-virtual-deadline dovetail over
(site tier x language tier) generators, survivors collected to 2t, distinguishing queries on a fixed lawful
pool (charged as queries), SUSPECT_LABEL detector. E2p = E2 + probe (dev-signature dedup, uncharged evals counted)."""
import random, json, math, sys
from fractions import Fraction
from collections import Counter

K, V, R = 3, 16, 4
OPS = ('<', '>=', '==', '!=')
DOMAIN = [(a, b, c) for a in range(V) for b in range(V) for c in range(V)]
NDEV, NPOOL, NRULES, BUDGET, NPER = 24, 64, 5, 64, 12
WINDOW = 2
DELTA = False

def gd(op, x, c):
    if op == '<': return x < c
    if op == '>=': return x >= c
    if op == '==': return x == c
    return x != c

def run(p, x):
    for f, op, c, r in p[0]:
        if gd(op, x[f], c): return r
    return p[1]

def fire(p, x):
    for i, (f, op, c, r) in enumerate(p[0]):
        if gd(op, x[f], c): return i
    return len(p[0])

def passes(p, ex):
    return all(run(p, x) == y for x, y in ex)

def sig(p, ex):
    return tuple(run(p, x) for x, _ in ex)

def rand_target(rng):
    while True:
        rules = tuple((rng.randrange(K), rng.choice(('<', '>=', '<', '>=', '==')), rng.randrange(3, V - 3), rng.randrange(R))
                      for _ in range(NRULES))
        p = (rules, rng.randrange(R))
        cnt = Counter(fire(p, x) for x in DOMAIN)
        if all(cnt[i] >= 60 for i in range(NRULES + 1)):
            return p

def rep(p, s, rule):
    rl = list(p[0]); rl[s] = rule; return (tuple(rl), p[1])

def templates(p, s):
    rules, d = p; n = len(rules); out = []
    if s == n:
        return [((rules, r2), ('T', s, 'route', r2)) for r2 in range(R) if r2 != d]
    f, op, c, r = rules[s]
    for r2 in range(R):
        if r2 != r: out.append((rep(p, s, (f, op, c, r2)), ('T', s, 'route', r2)))
    for c2 in sorted((v for v in range(V + 1) if v != c), key=lambda v: (abs(v - c), v)):
        out.append((rep(p, s, (f, op, c2, r)), ('T', s, 'const', c2)))
    return out

def generic(p, s):
    rules, d = p; n = len(rules); out = []
    if s < n:
        f, op, c, r = rules[s]
        out.append(((rules[:s] + rules[s + 1:], d), ('G', s, 'delete')))
        if s + 1 < n:
            rl = list(rules); rl[s], rl[s + 1] = rl[s + 1], rl[s]; out.append(((tuple(rl), d), ('G', s, 'swap')))
        cs = sorted(range(V + 1), key=lambda v: (abs(v - c), v))
        for op2 in OPS:
            if op2 != op:
                for c2 in cs: out.append((rep(p, s, (f, op2, c2, r)), ('G', s, 'op', op2, c2)))
        for f2 in range(K):
            if f2 != f:
                for c2 in cs: out.append((rep(p, s, (f2, op, c2, r)), ('G', s, 'field', f2, c2)))
    for f2 in range(K):
        for op2 in OPS:
            for c2 in range(V + 1):
                for r2 in range(R):
                    out.append(((rules[:s] + ((f2, op2, c2, r2),) + rules[s:], d), ('G', s, 'insert', f2, op2, c2, r2)))
    return out

def localize(p, ex):
    n = len(p[0]); fail = Counter(); pas = Counter(); totf = 0
    for x, y in ex:
        s = fire(p, x)
        if run(p, x) != y: fail[s] += 1; totf += 1
        else: pas[s] += 1
    sc = {s: (fail[s] / math.sqrt(totf * (fail[s] + pas[s])) if fail[s] else 0.0) for s in range(n + 1)}
    return sorted(range(n + 1), key=lambda s: (-sc[s], s)), sc

EQC = {}
def equiv(p, t):
    key = (p, t)
    if key not in EQC:
        EQC[key] = all(run(p, x) == run(t, x) for x in DOMAIN)
    return EQC[key]

def make_gap(kind, seed):
    rng = random.Random(seed)
    for attempt in range(5000):
        tgt = rand_target(rng)
        rules = list(tgt[0]); n = len(rules)
        i = rng.randrange(n); f, op, c, r = rules[i]
        if kind in ('a', 'b', 'd'):
            if rng.random() < 0.5:
                rules[i] = (f, op, rng.choice([v for v in range(V + 1) if v != c]), r); mt = 'const'
            else:
                rules[i] = (f, op, c, rng.choice([v for v in range(R) if v != r])); mt = 'route'
            fs = i
        else:
            mt = rng.choice(('op', 'field', 'delete', 'swap'))
            if mt == 'op': rules[i] = (f, rng.choice([o for o in OPS if o != op]), c, r); fs = i
            elif mt == 'field': rules[i] = (rng.choice([v for v in range(K) if v != f]), op, c, r); fs = i
            elif mt == 'delete': del rules[i]; fs = i
            else:
                if i == n - 1: i -= 1
                rules[i], rules[i + 1] = rules[i + 1], rules[i]; fs = i
        par = (tuple(rules), tgt[1])
        xs = rng.sample(DOMAIN, NDEV + NPOOL)
        dev = [(x, run(tgt, x)) for x in xs[:NDEV]]; pool = xs[NDEV:]
        nfail = sum(1 for x, y in dev if run(par, x) != y)
        if nfail < 2: continue
        ranked, sc = localize(par, dev)
        rk = ranked.index(fs)
        if kind in ('a', 'd', 'c') and rk != 0: continue
        if kind == 'b' and rk < 2: continue
        if kind == 'c':
            ok = True
            for s in range(len(par[0]) + 1):
                for q, _ in templates(par, s):
                    if passes(q, dev) and equiv(q, tgt): ok = False; break
                if not ok: break
            if not ok: continue
        flip = None
        if kind == 'd':
            flip = rng.randrange(NDEV); x, y = dev[flip]
            dev[flip] = (x, (y + 1 + rng.randrange(R - 1)) % R)
            ranked, sc = localize(par, dev)
            if ranked[0] != fs: continue
        return dict(kind=kind, seed=seed, attempt=attempt, tgt=tgt, par=par, mt=mt, fix_site=fs, fix_rank=rk,
                    dev=dev, pool=pool, flip=flip, ranked=ranked, nfail=nfail)
    raise RuntimeError('no gap')

def gens_for(par, ranked):
    top, rest = ranked[0], ranked[1:]
    return [templates(par, top), generic(par, top),
            [c for s in rest for c in templates(par, s)], [c for s in rest for c in generic(par, s)]]

GNAME = ['T@top', 'G@top', 'T@rest', 'G@rest']
ATTR = {0: 'a', 1: 'c', 2: 'b', 3: 'b+c'}

def ranks(gens, dev, par, tgt):
    out = []
    psig = sig(par, dev)
    for g in gens:
        rs = rc = rp = None; seen = {psig}
        for k, (prog, tag) in enumerate(g, 1):
            s = sig(prog, dev)
            if s not in seen:
                seen.add(s)
            ok = all(a == y for a, (_, y) in zip(s, dev))
            if ok and rs is None: rs = k; rp = len(seen) - 1
            if ok and equiv(prog, tgt): rc = k; break
        out.append(dict(surv=rs, corr=rc, probe_surv=rp, size=len(g)))
    return out

def e1(gap):
    par, dev, ranked = gap['par'], gap['dev'], gap['ranked']
    cands = templates(par, ranked[0]) + templates(par, ranked[1])
    checks = 0; seen = set()
    for prog, tag in cands:
        if prog in seen: continue
        seen.add(prog)
        if checks >= BUDGET: break
        checks += 1
        if passes(prog, dev): return dict(admitted=prog, tag=tag, checks=checks, queries=0)
    return dict(admitted=None, tag=None, checks=checks, queries=0)

def e2(gap, gens, w, probe=False):
    par, ex0, tgt, pool = gap['par'], gap['dev'], gap['tgt'], gap['pool']
    G = len(gens); idx = [0] * G; tested = set(); checks = queries = unch = 0
    examples = list(ex0); surv = []; first = stop_at = first0 = None; near = Counter(); phase = 0
    seen = {sig(par, examples)} if probe else set()
    members = {}
    while True:
        best = None
        for g in range(G):
            if w[g] > 0 and idx[g] < len(gens[g]):
                dl = Fraction(idx[g] + 1) / w[g]
                if best is None or dl < best[0]: best = (dl, g)
        if best is not None and checks < BUDGET and not (stop_at is not None and checks >= stop_at):
            g = best[1]; prog, tag = gens[g][idx[g]]; idx[g] += 1
            if prog in tested: continue
            if probe:
                s = sig(prog, examples); unch += len(examples)
                if s in seen:
                    members.setdefault(s, []).append((prog, tag, g)); continue
                seen.add(s)
            tested.add(prog); checks += 1
            nf = [j for j, (x, y) in enumerate(examples) if run(prog, x) != y]
            if not nf:
                surv.append((prog, tag, g))
                if first is None:
                    first = checks; stop_at = min(BUDGET, WINDOW * checks)
                    if phase == 0: first0 = checks
            elif len(nf) == 1 and nf[0] < len(ex0): near[nf[0]] += 1
            continue
        if surv:
            alive = list(surv); newex = []
            if probe == 'class':
                for sv in surv: alive += members.get(sig(sv[0], examples), [])
            for q in pool:
                outs = set(run(s[0], q) for s in alive)
                if DELTA and alive: outs.add(run(par, q))   # variant: also query where survivors differ from the parent
                if len(outs) > 1:
                    y = run(tgt, q); queries += 1; newex.append((q, y))   # lawful pool channel, charged
                    alive = [s for s in alive if run(s[0], q) == y]
            if alive:
                return dict(admitted=alive[0][0], tag=alive[0][1], gen=alive[0][2], checks=checks, queries=queries,
                            unch=unch, first0=first0, nsurv=len(surv), verdict='ADMIT', suspect=None)
            examples += newex; surv = []; first = stop_at = None; phase += 1; idx = [0] * G
            seen = {sig(par, examples)} if probe else set(); members = {}
            if checks >= BUDGET: break
            continue
        break
    suspect = None; verdict = 'ABSTAIN'
    if near:
        suspect = sorted(near.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]; verdict = 'SUSPECT_LABEL'
    return dict(admitted=None, tag=None, gen=None, checks=checks, queries=queries, unch=unch, first0=first0,
                nsurv=0, verdict=verdict, suspect=suspect)

WEIGHTS = {'W_half': (Fraction(1, 2), Fraction(1, 4), Fraction(1, 8), Fraction(1, 8)),
           'W_unif': (Fraction(1, 4),) * 4}

def main():
    res = []
    for ki, kind in enumerate('abcd'):
        for j in range(NPER):
            gap = make_gap(kind, 1000 * (ki + 1) + j)
            gens = gens_for(gap['par'], gap['ranked'])
            rk = ranks(gens, gap['dev'], gap['par'], gap['tgt'])
            row = dict(kind=kind, seed=gap['seed'], mt=gap['mt'], fix_site=gap['fix_site'], fix_rank=gap['fix_rank'],
                       nfail=gap['nfail'], flip=gap['flip'], ranks=rk, gsizes=[len(g) for g in gens])
            r1 = e1(gap)
            row['E1'] = dict(checks=r1['checks'], admitted=r1['admitted'] is not None,
                             correct=(r1['admitted'] is not None and kind != 'd' and equiv(r1['admitted'], gap['tgt'])),
                             tag=r1['tag'])
            for wn, w in WEIGHTS.items():
                bound = min((math.ceil(Fraction(x['surv']) / w[g]) for g, x in enumerate(rk) if x['surv']), default=None)
                for probe in (False, True, 'class'):
                    r2 = e2(gap, gens, w, probe)
                    adm = r2['admitted'] is not None
                    corr = adm and kind != 'd' and equiv(r2['admitted'], gap['tgt'])
                    viol = None
                    if bound is not None and bound <= BUDGET:
                        viol = (r2['first0'] is None) or (r2['first0'] > bound)
                    elif bound is not None and r2['first0'] is not None:
                        viol = r2['first0'] > bound
                    row[wn + {False: '', True: '_probe', 'class': '_probeclass'}[probe]] = dict(
                        checks=r2['checks'], queries=r2['queries'], unch=r2['unch'], admitted=adm, correct=corr,
                        verdict=r2['verdict'], gen=r2['gen'], attr=(ATTR[r2['gen']] if adm else ('d' if r2['verdict'] == 'SUSPECT_LABEL' else 'none')),
                        suspect=r2['suspect'], suspect_ok=(r2['suspect'] == gap['flip'] if gap['flip'] is not None else None),
                        first0=r2['first0'], bound=bound, viol=viol, tag=r2['tag'])
            res.append(row)
            print(kind, j, row['mt'], 'fixrank', row['fix_rank'], 'E1', row['E1']['correct'], row['E1']['admitted'],
                  'E2', row['W_half']['verdict'], row['W_half']['correct'], row['W_half']['attr'], row['W_half']['checks'],
                  'min_corr_rank', min((x['corr'] for x in rk if x['corr']), default=None), flush=True)
            with open('results.json', 'w') as fh:
                json.dump(res, fh, default=str)
    summarize(res)

def summarize(res):
    out = []
    P = out.append
    for kind in 'abcd':
        rows = [r for r in res if r['kind'] == kind]
        P('KIND %s n=%d mutation types %s' % (kind, len(rows), dict(Counter(r['mt'] for r in rows))))
        e = [r['E1'] for r in rows]
        P('  E1: correct %d, admitted %d, false_adm %d, no_adm %d, checks sum %d max %d' % (
            sum(x['correct'] for x in e), sum(x['admitted'] for x in e), sum(x['admitted'] and not x['correct'] for x in e),
            sum(not x['admitted'] for x in e), sum(x['checks'] for x in e), max(x['checks'] for x in e)))
        for key in ('W_half', 'W_half_probe', 'W_half_probeclass', 'W_unif', 'W_unif_probe', 'W_unif_probeclass'):
            e = [r[key] for r in rows]
            P('  %s: correct %d, false_adm %d, abstain %d (SUSPECT_LABEL %d, suspect==flip %d), checks sum %d max %d, queries sum %d, uncharged evals %d, attr %s, bound viol %d, bound>64 %d' % (
                key, sum(x['correct'] for x in e), sum(x['admitted'] and not x['correct'] for x in e),
                sum(not x['admitted'] for x in e), sum(x['verdict'] == 'SUSPECT_LABEL' for x in e),
                sum(bool(x['suspect_ok']) for x in e), sum(x['checks'] for x in e), max(x['checks'] for x in e),
                sum(x['queries'] for x in e), sum(x['unch'] for x in e), dict(Counter(x['attr'] for x in e)),
                sum(bool(x['viol']) for x in e), sum(1 for x in e if x['bound'] is None or x['bound'] > BUDGET)))
        mins = [min((x['corr'] for x in r['ranks'] if x['corr']), default=None) for r in rows]
        P('  min_g rank_corr per gap: %s ; fits<=64 under some weights: %d/%d' % (mins, sum(1 for m in mins if m and m <= 64), len(rows)))
        P('  per-generator rank_corr: %s' % [[x['corr'] for x in r['ranks']] for r in rows])
        P('  per-generator rank_surv: %s' % [[x['surv'] for x in r['ranks']] for r in rows])
        P('  per-generator probe rank_surv (distinct dev signatures): %s' % [[x['probe_surv'] for x in r['ranks']] for r in rows])
    P('generator sizes (first gap): %s' % res[0]['gsizes'])
    txt = '\n'.join(out)
    print(txt)
    with open('summary.txt', 'w') as fh: fh.write(txt + '\n')

if __name__ == '__main__':
    main()
