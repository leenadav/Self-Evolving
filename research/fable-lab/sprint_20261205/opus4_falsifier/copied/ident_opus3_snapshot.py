#!/usr/bin/env python3
"""Opus 3: deterministic experiment invention and identifiability (stdlib only, no unseeded randomness in the learner).

Model. Input x = (n, v, t): message length n in [0, NMAX], byte0 v, byte1 t in [0, 8). Reading byte i needs i < n, else
CRASH. Program = ('seq', stmt...), stmt in ('guard', cond, OUT) | ('read', i) | ('route', fld, table, default) |
('sibling', offset, K) (another entry point's guard on the same field, text only). Coarse verdict: POS if outcome in
{A,B,C} else NEG. Version space H = programs differing from the deficient program only in the localised guard constant.
Experiment = (x, expected-outcome predicate, SOURCE, cost). Sources: label (supplied), law:memory-safety (supplied law,
program-internal necessity: no input may CRASH), law:truncation (supplied metamorphic law: removing the unread suffix of
an identified message keeps it identified), sibling (program text + supplied same-field law), prior (supplied fault model
of the knockout), oracle (charged query, lawful only on the public frozen corpus inputs), gate (charged accept bit).
Channel classes: h ~ h' iff equal predictions on every lawful experiment of the channel.
Reproduce: python3 ident.py all   (writes results_*.json next to this file)."""
import itertools
import json
import math
import os
import random
import sys
import time

NMAX = 96
VR = 8
POS = ('A', 'B', 'C')
ROUTES = ((1, 'A'), (2, 'B'), (3, 'C'))
MUT_D = (1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 16)  # supplied fault model: K -> K+d or K -> 2K
HERE = os.path.dirname(os.path.abspath(__file__))


class Meter:
    def __init__(self):
        self.evals = self.candidates = self.queries = self.refused = self.submissions = self.law_exps = 0
        self.t0 = time.time()

    def d(self):
        return dict(evals=self.evals, candidates=self.candidates, charged_queries=self.queries, refused=self.refused,
                    submissions=self.submissions, charged_total=self.queries + self.submissions,
                    law_experiments=self.law_exps, wall_s=round(time.time() - self.t0, 4))


def fld(f, x):
    n, v, t = x
    if f == 'len':
        return n
    if f == 'v':
        return v if n >= 1 else None
    return t if n >= 2 else None


def cond(c, x):
    op = c[0]
    if op in ('lt', 'ne'):
        a = fld(c[1], x)
        if a is None:
            return None
        return a < c[2] if op == 'lt' else a != c[2]
    r1 = cond(c[1], x)
    if r1 is None:
        return None
    if op == 'and' and not r1:
        return False
    if op == 'or' and r1:
        return True
    return cond(c[2], x)


def run(prog, x, m=None):
    if m is not None:
        m.evals += 1
    for st in prog[1:]:
        if st[0] == 'guard':
            r = cond(st[1], x)
            if r is None:
                return 'CRASH'
            if r:
                return st[2]
        elif st[0] == 'read':
            if st[1] >= x[0]:
                return 'CRASH'
        elif st[0] == 'route':
            a = fld(st[1], x)
            if a is None:
                return 'CRASH'
            return dict(st[2]).get(a, st[3])
    return 'ACCEPT'


def coarse(o):
    return 'POS' if o in POS else 'NEG'


def mk(K, R, vals, sib):
    p = [('guard', ('lt', 'len', K), 'MALFORMED'), ('read', R),
         ('guard', ('and', ('ne', 'v', vals[0]), ('ne', 'v', vals[1])), 'UNSUPPORTED'), ('route', 't', ROUTES, 'UNKNOWN')]
    if sib is not None:
        p.append(('sibling', 4, sib))
    return tuple(['seq'] + p)


def with_K(prog, K):
    return tuple([prog[0], ('guard', ('lt', 'len', K), 'MALFORMED')] + list(prog[2:]))


# ---------------------------------------------------------------- generated family (i): tight vs true bound
def make_instance(seed):
    rng = random.Random(seed)  # seeded: testbed generation only
    R = rng.randint(8, 30)
    padded = (seed % 4 == 3)  # spec minimum beyond the read set: WP-exact / truncation law FALSE here
    K = R + 1 + (rng.randint(1, 6) if padded else 0)
    vals = tuple(sorted(rng.sample(range(VR), 2)))
    sk = ('faithful', 'faithful', 'absent', 'divergent')[(seed // 4) % 4]
    sib = None if sk == 'absent' else (K + 4 if sk == 'faithful' else K + 4 + rng.choice((-3, -2, 2, 3)))
    mut = rng.choice(MUT_D + ('x2',))
    K_obs = 2 * K if mut == 'x2' else K + mut
    gap = rng.choice((0, 0, 1, 2, 3, 5, 8, 12))
    gap = min(gap, K_obs - K - 1)
    target = mk(K, R, vals, sib)
    covered = (seed % 5 == 0)  # frozen corpus holds band inputs

    def pos_input(lo):
        return (rng.randint(lo, min(NMAX, lo + 40)), rng.choice(vals), rng.choice((1, 2, 3)))
    ex = [(K + gap, vals[0], 1)] + [pos_input(K + gap) for _ in range(11)]
    ex += [(rng.randint(0, NMAX), rng.randrange(VR), rng.randrange(VR)) for _ in range(6)]
    examples = [(x, coarse(run(target, x))) for x in ex]
    corpus = [pos_input(K + gap) for _ in range(24)] + [(rng.randint(0, NMAX), rng.randrange(VR), rng.randrange(VR))
                                                          for _ in range(12)]
    if covered and gap > 0:
        corpus += [(K + rng.randint(0, gap - 1), vals[1], 2), (K + rng.randint(0, gap - 1), vals[0], 3)]
    return dict(seed=seed, R=R, K=K, K_obs=K_obs, mut=mut, gap=gap, padded=padded, sib_kind=sk, covered=covered,
                target=target, program=with_K(target, K_obs), examples=examples, corpus=sorted(set(corpus)))


def inv_prior(K_obs):
    s = {K_obs - d for d in MUT_D if K_obs - d >= 0}
    if K_obs % 2 == 0:
        s.add(K_obs // 2)
    return s


def program_facts(prog):
    R = max(st[1] for st in prog[1:] if st[0] == 'read')
    K_obs = prog[1][1][2]
    sib = [st for st in prog[1:] if st[0] == 'sibling']
    return R, K_obs, (sib[0][2] - sib[0][1] if sib else None)


def learn(pub, sources, policy='strict', budget=64, query=None, submit=None):
    """pub: program, examples, corpus (public inputs of the frozen set; outcomes hidden). Deterministic."""
    m = Meter()
    prog, examples, corpus = pub['program'], pub['examples'], pub['corpus']
    R, K_obs, sibK = program_facts(prog)
    H = list(range(0, K_obs + 1))
    m.candidates += len(H)
    P = {k: with_K(prog, k) for k in H}
    log = []
    surv = [k for k in H if all(coarse(run(P[k], x, m)) == y for x, y in examples)]
    log.append(dict(stage='labels', source='supplied labels', n_examples=len(examples), survivors=[min(surv), max(surv)]
                    if surv else []))
    pos = [x for x, y in examples if y == 'POS']
    lawful = [x for x, _ in examples]  # inputs with an expected outcome on this channel
    if 'N' in sources:  # program-internal necessity: witness synthesis by boundary analysis
        keep = []
        for k in surv:
            wit = None
            for n in sorted({k, max(k - 1, 0), k + 1, R, R + 1}):
                for (_, v, t) in pos[:1]:
                    x = (n, v, t)
                    m.law_exps += 1
                    if run(P[k], x, m) == 'CRASH':
                        wit = x
                        break
                if wit:
                    break
            if wit:
                log.append(dict(input=wit, predictions={k: 'CRASH'}, expected='not CRASH',
                                source='law:memory-safety (supplied law; program-internal necessity)', cost='1 eval'))
            else:
                keep.append(k)
        surv = keep
    if 'W' in sources and pos:  # metamorphic truncation law: unread suffix removal keeps POS
        x = (R + 1, pos[0][1], pos[0][2])
        m.law_exps += 1
        pred = {k: coarse(run(P[k], x, m)) for k in surv}
        log.append(dict(input=x, predictions=pred, expected='POS', source='law:truncation (supplied metamorphic law)',
                        cost='%d evals' % len(surv)))
        surv = [k for k in surv if pred[k] == 'POS']
        lawful.append(x)
    if 'S' in sources:
        if sibK is None:
            log.append(dict(stage='sibling', source='sibling evidence', note='ABSENT in program text'))
        else:
            log.append(dict(stage='sibling', source='sibling guard (program text) + supplied same-field law',
                            expected_K=sibK))
            surv = [k for k in surv if k == sibK]
    if 'P' in sources:
        inv = inv_prior(K_obs)
        log.append(dict(stage='prior', source='SUPPLIED fault model (K->K+d, d in %s, or 2K)' % (MUT_D,),
                        inverse_set=sorted(inv)))
        surv = [k for k in surv if k in inv]
    if 'Q' in sources and surv:  # adaptive minimax over lawful (public corpus) inputs, 1 charged check each
        lawful += list(corpus)
        while len(surv) > 1 and m.queries < budget:
            best = None
            for x in corpus:
                parts = {}
                for k in surv:
                    parts.setdefault(coarse(run(P[k], x, m)), []).append(k)
                if len(parts) > 1:
                    worst = max(len(p) for p in parts.values())
                    if best is None or worst < best[0]:
                        best = (worst, x, parts)
            if best is None:
                break
            _, x, parts = best
            y = query(x)
            m.queries += 1
            log.append(dict(input=x, predictions={k: coarse(run(P[k], x)) for k in surv}, expected=y,
                            source='charged oracle (frozen corpus)', cost='1 check'))
            surv = parts.get(y, [])
    if 'G' in sources and surv:  # gate: submit tightest first (EDv0 order), 1 check each, accept bit only
        lawful += list(corpus)
        for k in sorted(surv, reverse=True):
            if m.submissions >= budget:
                break
            m.submissions += 1
            ok = submit(P[k])
            log.append(dict(input='submission K=%d' % k, predictions=None, expected=ok, source='gate accept bit',
                            cost='1 check'))
            if ok:
                surv = [k]
                break
            surv = [j for j in surv if j != k]
    # decision
    if not surv:
        return dict(kind='ABSTAIN', reason='language_insufficient_or_assumption_contradiction', K=None, log=log,
                    meter=m.d())
    if len(surv) == 1:
        return dict(kind='ADMIT', claim='exact', K=surv[0], log=log, meter=m.d(), sources=sources)
    sig = {}
    for k in surv:
        sig.setdefault(tuple(coarse(run(P[k], x, m)) for x in lawful), []).append(k)
    if len(sig) == 1:  # certified non-identifiable on this channel
        band = (min(surv), max(surv))
        cert = dict(members=[min(surv), max(surv)], band='n in [%d, %d) with valid v,t' % band,
                    statement='no lawful experiment exists on this channel (all %d lawful inputs agree)' % len(lawful))
        if policy == 'class':
            return dict(kind='ADMIT', claim='behavioural_on_channel', K=max(surv), cert=cert, log=log, meter=m.d())
        return dict(kind='ABSTAIN', reason='unidentifiable_on_channel', K=None, cert=cert, log=log, meter=m.d())
    return dict(kind='ABSTAIN', reason='insufficient_evidence', K=None, log=log, meter=m.d())


def run_family(n_inst=200):
    combos = ['L', 'LG', 'LQ', 'LN', 'LNQ', 'LNPQ', 'LNW', 'LS', 'LP', 'LNP', 'LNS', 'LNSP', 'LNWSP']
    rows = {c: dict(admit_exact=0, admit_wrong=0, abstain_cert=0, abstain_other=0, checks=0, evals=0) for c in combos}
    base = dict(admit_exact=0, admit_wrong=0)
    samples = []
    for seed in range(n_inst):
        I = make_instance(seed)
        tgt = I['target']
        q = lambda x, t=tgt: coarse(run(t, x))
        sub = lambda p, t=tgt, c=I['corpus']: all(coarse(run(p, x)) == coarse(run(t, x)) for x in c)
        # EDv0-like baseline: labels only, admit tightest consistent constant with claim exact
        r0 = learn(I, 'L', policy='class')
        kt = r0['K']
        base['admit_exact' if kt == I['K'] else 'admit_wrong'] += 1
        for c in combos:
            nq = [0]
            def qc(x, q=q, nq=nq):
                nq[0] += 1
                return q(x)
            r = learn(I, c, query=qc, submit=sub)
            assert nq[0] == r['meter']['charged_queries']
            row = rows[c]
            if r['kind'] == 'ADMIT':
                row['admit_exact' if r['K'] == I['K'] else 'admit_wrong'] += 1
            elif r['reason'] == 'unidentifiable_on_channel':
                row['abstain_cert'] += 1
            else:
                row['abstain_other'] += 1
            row['checks'] += r['meter']['charged_total']
            row['evals'] += r['meter']['evals']
            if seed < 3 and c in ('L', 'LQ', 'LNW', 'LNSP'):
                samples.append(dict(seed=seed, combo=c, inst={k: I[k] for k in ('R', 'K', 'K_obs', 'gap', 'padded',
                                                                                   'sib_kind', 'covered')},
                                    result={k: r.get(k) for k in ('kind', 'claim', 'reason', 'K', 'cert', 'meter')},
                                    log=r['log'][:6]))
    return dict(n=n_inst, edv0_like_baseline=base, by_sources=rows, samples=samples,
                legend=dict(L='labels', G='gate bit', Q='charged oracle on public frozen corpus',
                            N='memory-safety necessity', W='truncation law (WP-exact)', S='sibling', P='fault prior'))


# ---------------------------------------------------------------- (ii) abstract finite-class testbed
def classes_of(S, M):
    d = {}
    for h in S:
        d.setdefault(M[h], []).append(h)
    return list(d.values())


def opt_depth(M, n_tests):
    memo = {}

    def f(S):
        if S in memo:
            return memo[S]
        if len({M[h] for h in S}) <= 1:
            memo[S] = 0
            return 0
        best = None
        for t in range(n_tests):
            parts = {}
            for h in S:
                parts.setdefault(M[h][t], []).append(h)
            if len(parts) < 2:
                continue
            v = 1 + max(f(frozenset(p)) for p in parts.values())
            if best is None or v < best:
                best = v
        memo[S] = best
        return best
    return f(frozenset(range(len(M)))), len(memo)


def strat_depths(M, n_tests, strategy):
    out = []
    for target in range(len(M)):
        S, used, q = list(range(len(M))), set(), 0
        while len({M[h] for h in S}) > 1:
            if strategy == 'naive':
                t = next(t for t in range(n_tests) if t not in used)
            else:
                best = None
                for t in range(n_tests):
                    if t in used:
                        continue
                    parts = {}
                    for h in S:
                        parts.setdefault(M[h][t], 0)
                        parts[M[h][t]] += 1
                    if len(parts) < 2:
                        continue
                    w = max(parts.values())
                    if best is None or w < best[0]:
                        best = (w, t)
                t = best[1]
            used.add(t)
            q += 1
            S = [h for h in S if M[h][t] == M[target][t]]
        out.append(q)
    return max(out), sum(out) / len(out)


def run_testbed():
    rows = []
    for m_h in (4, 6, 8, 10, 12):
        for n_t in (4, 8, 12):
            for seed in range(6):
                rng = random.Random(1000 * m_h + 10 * n_t + seed)
                M = [tuple(rng.randint(0, 1) for _ in range(n_t)) for _ in range(m_h)]
                ncls = len(set(M))
                od, states = opt_depth(M, n_t)
                gw, ga = strat_depths(M, n_t, 'greedy')
                nw, na = strat_depths(M, n_t, 'naive')
                rows.append(dict(kind='random', m=m_h, n=n_t, seed=seed, classes=ncls, lb_log2=math.ceil(math.log2(ncls))
                                 if ncls > 1 else 0, opt_worst=od, greedy_worst=gw, greedy_avg=round(ga, 3),
                                 naive_worst=nw, naive_avg=round(na, 3), opt_states=states))
    for m_h in (4, 8, 12):  # singleton-like: test i separates hypothesis i only (needle); class 0 = all-zero
        M = [tuple(1 if (h == i + 1) else 0 for i in range(m_h - 1)) for h in range(m_h)]
        od, states = opt_depth(M, m_h - 1)
        gw, ga = strat_depths(M, m_h - 1, 'greedy')
        nw, na = strat_depths(M, m_h - 1, 'naive')
        rows.append(dict(kind='singleton', m=m_h, n=m_h - 1, classes=m_h, lb_log2=math.ceil(math.log2(m_h)),
                         opt_worst=od, greedy_worst=gw, greedy_avg=round(ga, 3), naive_worst=nw, naive_avg=round(na, 3),
                         opt_states=states))
    for m_h in (8, 16, 32):  # thresholds: binary search optimal
        M = [tuple(1 if x >= h else 0 for x in range(m_h)) for h in range(m_h)]
        od, states = opt_depth(M, m_h) if m_h <= 16 else (None, 0)
        gw, ga = strat_depths(M, m_h, 'greedy')
        nw, na = strat_depths(M, m_h, 'naive')
        rows.append(dict(kind='threshold', m=m_h, n=m_h, classes=m_h, lb_log2=math.ceil(math.log2(m_h)),
                         opt_worst=od, greedy_worst=gw, greedy_avg=round(ga, 3), naive_worst=nw, naive_avg=round(na, 3),
                         opt_states=states))
    rnd = [r for r in rows if r['kind'] == 'random']
    summ = dict(n_random=len(rnd), greedy_eq_opt=sum(r['greedy_worst'] == r['opt_worst'] for r in rnd),
                greedy_minus_opt_max=max(r['greedy_worst'] - r['opt_worst'] for r in rnd),
                opt_eq_lb=sum(r['opt_worst'] == r['lb_log2'] for r in rnd),
                sum_opt=sum(r['opt_worst'] for r in rnd), sum_greedy=sum(r['greedy_worst'] for r in rnd),
                sum_naive=sum(r['naive_worst'] for r in rnd), sum_lb=sum(r['lb_log2'] for r in rnd))
    return dict(rows=rows, summary=summ)


# ---------------------------------------------------------------- common task model
def solve(task):
    """Duck-typed common task model: task.program (deficient AST of this mini-language), task.examples [(x, label)],
    task.query(x) -> outcome or REFUSED (1 check), task.submit(p) -> bit, task.budget. Sources used: labels,
    memory-safety necessity (supplied law, labelled), adaptive charged queries on synthesized band witnesses."""
    m = Meter()
    prog, ex = task.program, list(task.examples)
    R, K_obs, _ = program_facts(prog)
    H = list(range(K_obs + 1))
    m.candidates += len(H)
    surv = [k for k in H if all(coarse(run(with_K(prog, k), x, m)) == y for x, y in ex)]
    surv = [k for k in surv if run(with_K(prog, k), (k, ex[0][0][1], ex[0][0][2]), m) != 'CRASH' and k >= R + 1]
    pos = [x for x, y in ex if y == 'POS']
    log, refused_lengths = [], set()
    while len(surv) > 1 and m.queries < task.budget - 1 and pos:
        lo, hi = min(surv), max(surv)
        cands = [n for n in range(lo, hi) if n not in refused_lengths]
        if not cands:
            break
        n = cands[len(cands) // 2]  # binary split of the band
        x = (n, pos[0][1], pos[0][2])
        y = task.query(x)
        m.queries += 1
        if str(y) == 'REFUSED':
            m.refused += 1
            refused_lengths.add(n)
            log.append(dict(input=x, predictions=None, expected='REFUSED', source='oracle', cost='1 check'))
            continue
        y = coarse(y) if y not in ('POS', 'NEG') else y
        log.append(dict(input=x, predictions={k: coarse(run(with_K(prog, k), x)) for k in (lo, hi)}, expected=y,
                        source='charged oracle', cost='1 check'))
        surv = [k for k in surv if coarse(run(with_K(prog, k), x, m)) == y]
    if not surv:
        return dict(kind='ABSTAIN', abstain_reason='language_insufficient', program=None, meter=m.d(), log=log)
    if len(surv) == 1:
        return dict(kind='ADMIT', claim='exact', program=with_K(prog, surv[0]), meter=m.d(), log=log, new_concepts=[])
    return dict(kind='ABSTAIN', abstain_reason='unidentifiable_on_channel', program=None, meter=m.d(), log=log,
                cert=dict(band=(min(surv), max(surv)), refused=sorted(refused_lengths)))


class DemoTask:
    def __init__(self, I, lawful_band):
        self.program, self.examples, self.budget, self._I, self._lb = I['program'], I['examples'], 64, I, lawful_band

    def query(self, x):
        if not self._lb and self._I['K'] <= x[0] < self._I['K'] + self._I['gap']:
            return 'REFUSED'
        return coarse(run(self._I['target'], x))

    def submit(self, p):
        return all(coarse(run(p, x)) == coarse(run(self._I['target'], x)) for x in self._I['corpus'])


def run_solve_demo(n=60):
    out = dict(lawful_band=dict(exact=0, wrong=0, abstain=0, checks=0), refused_band=dict(exact=0, wrong=0, abstain=0,
                                                                                          checks=0))
    for seed in range(n):
        I = make_instance(seed)
        for key, lb in (('lawful_band', True), ('refused_band', False)):
            r = solve(DemoTask(I, lb))
            o = out[key]
            o['checks'] += r['meter']['charged_total']
            if r['kind'] == 'ADMIT':
                o['exact' if r['program'][1][1][2] == I['K'] else 'wrong'] += 1
            else:
                o['abstain'] += 1
    return out


# ---------------------------------------------------------------- (i-b) value-set and route version spaces (generic)
def generic_ident(H, target, examples, corpus, obs):
    """H: list of programs; obs: outcome granularity. Returns survivor/class counts and greedy query cost on corpus."""
    m = Meter()
    surv = [h for h in H if all(obs(run(h, x, m)) == obs(run(target, x)) for x in examples)]
    tgt_in = target in surv
    rowsL = {}
    for h in surv:
        rowsL.setdefault(tuple(obs(run(h, x, m)) for x in examples), []).append(h)
    M = [tuple(obs(run(h, x, m)) for x in corpus) for h in surv]
    cls_c = len(set(M))
    tgt_cls = [h for h, r in zip(surv, M) if r == tuple(obs(run(target, x)) for x in corpus)]
    if len(set(M)) > 1:
        idx = {r: i for i, r in enumerate(sorted(set(M)))}
        uniq = sorted(set(M))
        gw, ga = strat_depths(uniq, len(corpus), 'greedy')
    else:
        gw, ga = 0, 0
    return dict(H=len(H), survivors_labels=len(surv), target_survives=tgt_in, classes_after_labels=len(rowsL),
                classes_on_corpus=cls_c, target_class_size=len(tgt_cls), greedy_worst_queries=gw,
                greedy_avg_queries=round(ga, 3), evals=m.evals)


def run_vs_route(n_inst=40):
    out = dict(value_set=[], route_coarse=[], route_fine=[])
    for seed in range(n_inst):
        rng = random.Random(7000 + seed)
        R = rng.randint(8, 20)
        K = R + 1
        vals = tuple(sorted(rng.sample(range(VR), 2)))
        target = mk(K, R, vals, None)
        dev_v = vals[:1] if seed % 2 == 0 else vals  # half the instances: dev shows one accepted value only
        ex = [(rng.randint(K, K + 30), rng.choice(dev_v), rng.choice((1, 2, 3))) for _ in range(12)]
        ex += [(rng.randint(0, NMAX), rng.randrange(VR), rng.randrange(VR)) for _ in range(6)]
        covered = seed % 3 == 0
        cv = vals if covered else dev_v
        corpus = sorted(set([(rng.randint(K, K + 30), rng.choice(cv), rng.choice((1, 2, 3))) for _ in range(24)] +
                            [(rng.randint(0, NMAX), rng.randrange(VR), rng.randrange(VR)) for _ in range(12)]))
        # value-set hypotheses: accepted set S, 1 <= |S| <= 3 (L0: `!=` chains)
        Hs = []
        for k in (1, 2, 3):
            for S in itertools.combinations(range(VR), k):
                c = ('ne', 'v', S[0])
                for a in S[1:]:
                    c = ('and', c, ('ne', 'v', a))
                Hs.append(tuple([target[0], target[1], target[2], ('guard', c, 'UNSUPPORTED'), target[4]]))
        tv = tuple([target[0], target[1], target[2], ('guard', ('and', ('ne', 'v', vals[0]), ('ne', 'v', vals[1])),
                                                      'UNSUPPORTED'), target[4]])
        r = generic_ident(Hs, tv, ex, corpus, coarse)
        r.update(seed=seed, dev_values=len(dev_v), covered=covered)
        out['value_set'].append(r)
        # route hypotheses: table over t in [0,8) differing from target in <= 1 entry, outcomes A,B,C,UNKNOWN
        Hr = []
        base = dict(ROUTES)
        for t in range(VR):
            for o in ('A', 'B', 'C', 'UNKNOWN'):
                tb = dict(base)
                if o == 'UNKNOWN':
                    tb.pop(t, None)
                else:
                    tb[t] = o
                Hr.append(tuple(list(target[:4]) + [('route', 't', tuple(sorted(tb.items())), 'UNKNOWN')]))
        Hr = list(dict.fromkeys(Hr))
        for key, obs in (('route_coarse', coarse), ('route_fine', lambda o: o)):
            r = generic_ident(Hr, target, ex, corpus, obs)
            r.update(seed=seed, covered=covered)
            out[key].append(r)
    summ = {}
    for k, rows in out.items():
        summ[k] = dict(n=len(rows), target_unique_on_corpus=sum(r['target_class_size'] == 1 for r in rows),
                       mean_target_class=round(sum(r['target_class_size'] for r in rows) / len(rows), 2),
                       mean_survivors_labels=round(sum(r['survivors_labels'] for r in rows) / len(rows), 2),
                       sum_greedy_worst=sum(r['greedy_worst_queries'] for r in rows))
    return dict(rows=out, summary=summ)


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('all', 'family'):
        fam = run_family()
        json.dump(fam, open(os.path.join(HERE, 'results_family.json'), 'w'), indent=1, default=str)
        print(json.dumps(dict(baseline=fam['edv0_like_baseline'], by_sources=fam['by_sources']), indent=0))
    if what in ('all', 'testbed'):
        tb = run_testbed()
        json.dump(tb, open(os.path.join(HERE, 'results_testbed.json'), 'w'), indent=1)
        print(json.dumps(tb['summary']))
        for r in tb['rows']:
            if r['kind'] != 'random':
                print(r)
    if what in ('all', 'vsroute'):
        vr = run_vs_route()
        json.dump(vr, open(os.path.join(HERE, 'results_vs_route.json'), 'w'), indent=1)
        print(json.dumps(vr['summary']))
    if what in ('all', 'solve'):
        sd = run_solve_demo()
        json.dump(sd, open(os.path.join(HERE, 'results_solve.json'), 'w'), indent=1)
        print(json.dumps(sd))
