#!/usr/bin/env python3
"""W2-D tasks 2-4. (A) greedy conservative LGG (Plotkin anti-unification) with a rank cap, no signatures:
explicit sequence with unbounded mistakes; same sequence with signatures: bounded. (B) one wrong admission
poisons the halving version space forever; class-typed admission repairs it. (C) Duhem-Quine: two worlds with
identical transcripts but different failing assumptions; weighted dovetailing over relaxations; double fault
defeats single-assumption relaxations; attribution depends on weights when two relaxations both verify."""
import itertools, math, json
R = {}
# ---------------- (A) anti-unification ----------------
def is_var(t): return isinstance(t, tuple) and t[0] == '?'
def lgg(s, t, tab):
    if s == t: return s
    if isinstance(s, tuple) and isinstance(t, tuple) and not is_var(s) and not is_var(t) and s[0] == t[0] and len(s) == len(t):
        return (s[0],) + tuple(lgg(a, b, tab) for a, b in zip(s[1:], t[1:]))
    if (s, t) not in tab: tab[(s, t)] = ('?', len(tab))
    return tab[(s, t)]
def match(p, g, b):
    if is_var(p):
        if p in b: return b[p] == g
        b[p] = g; return True
    if isinstance(p, tuple):
        return isinstance(g, tuple) and p[0] == g[0] and len(p) == len(g) and all(match(x, y, b) for x, y in zip(p[1:], g[1:]))
    return p == g
def vars_of(t):
    if is_var(t): return {t}
    if isinstance(t, tuple): return set().union(*[vars_of(x) for x in t[1:]]) if len(t) > 1 else set()
    return set()
def rank(p):  # targets per context: 1 if target determined by context, else infinite
    ctx, tgt = p[1], p[2]
    return 1 if vars_of(tgt) <= vars_of(ctx) else math.inf
def run_greedy(seq, cap, use_sig):
    libs = {}; mistakes = 0; max_cheap = 0
    for sig, ctx, tgt in seq:
        lib = libs.setdefault(sig if use_sig else 0, [])
        cheap = set()
        for p in lib:
            if rank(p) <= cap:
                b = {}
                if match(p[1], ctx, b):
                    cheap.add(tgt if match(p[2], tgt, dict(b)) else ('other', str(p)))
        max_cheap = max(max_cheap, sum(len(l) for l in libs.values()))
        if any(match(p, ('pair', ctx, tgt), {}) for p in lib): continue
        mistakes += 1; a = ('pair', ctx, tgt)
        for i, p in enumerate(lib):
            g = lgg(p, a, {})
            if rank(g) <= cap: lib[i] = g; break
        else: lib.append(a)
    return mistakes, sum(len(l) for l in libs.values()), [str(p) for l in libs.values() for p in l][:4]
seq = []
for i in range(50):
    a, b = f'a{i}', f'b{i}'
    seq.append((1, ('f', a, b), a))   # mechanism M1: target = first argument
    seq.append((2, ('f', b, a), a))   # mechanism M2: target = second argument
R['A_greedy_no_signature_cap1'] = [dict(N_pairs=n, **dict(zip(('mistakes', 'library_size', 'library_head'), run_greedy(seq[:2 * n], 1, False)))) for n in (1, 5, 25, 50)]
R['A_greedy_with_signature_cap1'] = [dict(N_pairs=n, **dict(zip(('mistakes', 'library_size', 'library_head'), run_greedy(seq[:2 * n], 1, True)))) for n in (1, 5, 25, 50)]
R['A_greedy_no_signature_nocap'] = [dict(N_pairs=n, **dict(zip(('mistakes', 'library_size', 'library_head'), run_greedy(seq[:2 * n], math.inf, False)))) for n in (5, 50)]
# ---------------- (B) poisoning of the halving version space ----------------
# contexts 0..T; schemas s1,s2 (K=1,r=1). context 0: s1->x, s2->y, and x,y pass the same checks (one class).
T = 40
s1 = [frozenset({('x', c)}) for c in range(T)]
s2 = [frozenset({('y', c) if c == 0 else ('z', c)}) for c in range(T)]
cls0 = {('x', 0), ('y', 0)}  # check-equivalence class at context 0
def run_halving(admit):
    VS = {'s1': s1, 's2': s2}; mistakes = 0
    for c in range(T):
        cnt = {}
        for h in VS.values():
            for x in h[c]: cnt[x] = cnt.get(x, 0) + 1
        W = {x for x in cnt if 2 * cnt[x] >= len(VS)}
        target = ('x', c)  # D* = s1
        passing = cls0 if c == 0 else {target}
        hit = sorted(W & passing, reverse=True)   # cheap tests in a fixed order; y0 is tried before x0
        if not hit: mistakes += 1
        found = hit[0] if hit else sorted(passing, reverse=True)[0]  # SOME passing candidate is admitted
        if admit == 'exact_wrong': VS = {k: h for k, h in VS.items() if found in h[c]}
        else: VS = {k: h for k, h in VS.items() if h[c] & passing}
    return mistakes, sorted(VS)
# make context 0 a mistake for both: force it by putting the class outside W -> use an empty start variant
R['B_poison'] = {'exact_typed_wrong_admission': run_halving('exact_wrong'), 'class_typed_admission': run_halving('class')}
# ---------------- (C) Duhem-Quine ----------------
U = list(range(64))  # candidates; assumption predicates over candidates
loc = lambda x: x < 32          # localisation: fault in region [0,32)
lang = lambda x: x % 2 == 0      # language: even candidates are expressible
def transcript(target):  # base engine searches loc AND lang; verifier = (x == target)
    return tuple((x, x == target) for x in U if loc(x) and lang(x))
w1, w2 = 33 * 0 + 40, 7  # world1: target 40 violates loc only; world2: target 7 violates lang only
R['C_identical_transcripts'] = transcript(40) == transcript(7)
gens = {'relax_loc': [x for x in U if lang(x) and not loc(x)], 'relax_lang': [x for x in U if loc(x) and not lang(x)],
        'relax_both': [x for x in U if not loc(x) and not lang(x)]}
def dovetail(weights, verified, horizon=500):
    jobs = sorted((k / w, g, k) for g, w in weights.items() for k in range(1, len(gens[g]) + 1))
    for step, (_, g, k) in enumerate(jobs[:horizon], 1):
        if verified(gens[g][k - 1]): return dict(cost=step, relaxation=g, rank=k)
    return None
wts1 = {'relax_loc': 0.5, 'relax_lang': 0.5}
R['C_world1_single'] = dovetail(wts1, lambda x: x == 40)
R['C_world2_single'] = dovetail(wts1, lambda x: x == 7)
R['C_double_fault_single_only'] = dovetail(wts1, lambda x: x == 41)     # 41 violates both -> never found
wts2 = {'relax_loc': 0.4, 'relax_lang': 0.4, 'relax_both': 0.2}
R['C_double_fault_subset_generators'] = dovetail(wts2, lambda x: x == 41)
amb = lambda x: x in (34, 9)  # two verified solutions, one per relaxation
R['C_attribution_weights_A'] = dovetail({'relax_loc': 0.8, 'relax_lang': 0.2}, amb)
R['C_attribution_weights_B'] = dovetail({'relax_loc': 0.2, 'relax_lang': 0.8}, amb)
for g, wt in wts1.items():
    pass
# check the dovetail bound cost <= floor(rank/w) exhaustively over all targets in the relaxations
viol = 0
for g in ('relax_loc', 'relax_lang'):
    for k, x in enumerate(gens[g], 1):
        for w in (0.5, 0.3, 0.7):
            wts = {'relax_loc': w, 'relax_lang': 1 - w}
            res = dovetail(wts, lambda y, x=x: y == x, horizon=10 ** 6)
            if res['cost'] > math.floor(k / wts[g] + 1e-9): viol += 1
R['C_dovetail_bound_violations'] = viol
json.dump(R, open('/home/user/Self-Evolving/research/fable-lab/sprint_20261205/w2d_math_attack/out_lgg_poison_dq.json', 'w'), indent=1, default=str)
for k, v in R.items(): print(k, v)
