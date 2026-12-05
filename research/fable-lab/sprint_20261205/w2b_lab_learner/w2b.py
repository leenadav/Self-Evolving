"""W2-B learner: B2-style enumeration+OE+CEGIS with typed claims, abstention rules,
closure certificate for language insufficiency, and capped-share concept reuse across C6 sequences.
Reads only the Task object. Deterministic (probe sample seeded via baselines.probe_inputs)."""
import math
from itertools import product
from lab.task_api import Result, ADMIT, ABSTAIN, REFUSED, evaluate, extend_library, ast_size
from lab.baselines import nodes, replace, ntype, _splits, probe_inputs

MAX_SIZE, BANK_CAP, CAND_CAP, K, EPS = 5, 4000, 8000, 24, 1.0 / 3
STATE = {}


def reset():
    STATE.clear()
    STATE.update(props=[], retained=set(), nid=0)


reset()


def uses(ast, names):
    if ast[0] in ('var', 'const'):
        return False
    return ast[0] in names or any(uses(c, names) for c in ast[1:])


def consts_of(task):
    ci, cs = set(task.constant_pool), set()
    for _, nd in nodes(task.program):
        if nd[0] == 'const':
            (cs if isinstance(nd[1], frozenset) else ci).add(nd[1])
    return ci, cs


def bank(task, inputs, lib):
    m = task.meter
    names = [v for v, _ in task.input_vars]
    vt = dict(task.input_vars)
    ci, cs = consts_of(task)
    by, seen = {}, {}

    def put(t, s, ast, sig):
        if sig in seen.setdefault(t, set()):
            return
        seen[t].add(sig)
        by.setdefault(t, {}).setdefault(s, []).append((ast, sig))
    for v in names:
        put(vt[v], 1, ('var', v), tuple(x[names.index(v)] for x in inputs))
    for c in sorted(ci):
        put('int', 1, ('const', c), tuple(c for _ in inputs))
    for c in sorted(cs, key=sorted):
        put('set', 1, ('const', c), tuple(c for _ in inputs))
    total = sum(len(l) for d in by.values() for l in d.values())
    for size in range(2, MAX_SIZE + 1):
        for pname in sorted(lib):
            p = lib[pname]
            for split in _splits(size - 1, len(p.arg_types)):
                pools = [by.get(t, {}).get(s, []) for t, s in zip(p.arg_types, split)]
                if any(not x for x in pools):
                    continue
                for combo in product(*pools):
                    if total >= BANK_CAP:
                        return by
                    m.candidates += 1
                    m.evals += len(inputs)
                    try:
                        sig = tuple(p.fn(*vals) for vals in zip(*[c[1] for c in combo]))
                    except Exception:
                        continue
                    if sig in seen.get(p.ret_type, set()):
                        continue
                    put(p.ret_type, size, (pname,) + tuple(c[0] for c in combo), sig)
                    total += 1
    return by


def concept_terms(task, by, lib, cnames, inputs, cap=3000):
    """Concept applications over base-bank arguments (depth-1 concept use)."""
    out, seen, n = {}, set(), 0
    for cn in cnames:
        p = lib[cn]
        for size in range(2, MAX_SIZE + 2):
            for split in _splits(size - 1, len(p.arg_types)):
                pools = [by.get(t, {}).get(s, []) for t, s in zip(p.arg_types, split)]
                if any(not x for x in pools):
                    continue
                for combo in product(*pools):
                    if n >= cap:
                        return out
                    task.meter.candidates += 1
                    task.meter.evals += len(inputs)
                    try:
                        sig = tuple(p.fn(*vals) for vals in zip(*[c[1] for c in combo]))
                    except Exception:
                        continue
                    if (p.ret_type, sig) in seen:
                        continue
                    seen.add((p.ret_type, sig))
                    out.setdefault(p.ret_type, {}).setdefault(size, []).append(((cn,) + tuple(c[0] for c in combo), sig))
                    n += 1
    return out


def stream(task, by, sites, ctx, ys, maxsize):
    for size in range(1, maxsize + 1):
        for path, t in sites:
            for term, sig in by.get(t, {}).get(size, []):
                task.meter.candidates += 1
                ok = all(ctx(path, i, sig[i]) == ys[i] for i in range(len(ys)))
                yield ok, path, term


def collect(task, evidence, probes, lib, cnames):
    inputs = [x for x, _ in evidence]
    ys = [y for _, y in evidence]
    vt = dict(task.input_vars)
    sites = [(p, ntype(nd, lib, vt)) for p, nd in nodes(task.program)]
    memo = {}

    def ctx(path, i, v):
        k = (path, i, v)
        if k not in memo:
            task.meter.evals += 1
            memo[k] = evaluate(replace(task.program, path, ('const', v)), lib, task.env(inputs[i]))
        return memo[k]
    base_by = bank(task, inputs, {k: v for k, v in lib.items() if k not in cnames})
    gens = [[stream(task, base_by, sites, ctx, ys, MAX_SIZE), 1 - EPS, 0]]
    if cnames:
        nb = sum(len(l) for d in base_by.values() for l in d.values())
        cby = concept_terms(task, base_by, lib, cnames, inputs, cap=max(50, min(1000, nb // 4)))
        gens.append([stream(task, cby, sites, ctx, ys, MAX_SIZE + 1), EPS, 0])
    groups, tried = {}, 0
    while gens and tried < CAND_CAP:
        g = min(gens, key=lambda g: (g[2] + 1) / g[1])  # earliest virtual deadline
        try:
            ok, path, term = next(g[0])
        except StopIteration:
            gens.remove(g)
            continue
        g[2] += 1
        tried += 1
        if not ok:
            continue
        cand = replace(task.program, path, term)
        task.meter.evals += len(probes)
        fp = tuple(evaluate(cand, lib, task.env(x)) for x in probes)
        grp = groups.setdefault(fp, [])
        if len(grp) < 12:
            grp.append((cand, path, term))
        if len(groups) >= K:
            break
    return groups


def closure_certificate(task, evidence, lib0):
    """Sound inexpressibility certificate for the WHOLE language L0 (any size), if the value closure at an
    example input is finite: every L0 program's value at x lies in the closure; bools over-approximated."""
    ci, cs = consts_of(task)
    for x, y in evidence:
        vals = {'int': set(ci) | set(x), 'bool': {True, False}, 'set': set(cs)}
        fix = False
        for _ in range(8):
            before = sum(len(v) for v in vals.values())
            for p in lib0.values():
                pools = [sorted(vals.get(t, ()), key=repr) for t in p.arg_types]
                if math.prod(len(q) for q in pools) > 200000:
                    return None
                for combo in product(*pools):
                    task.meter.evals += 1
                    try:
                        r = p.fn(*combo)
                    except Exception:
                        continue
                    vals.setdefault(p.ret_type, set()).add(r)
            if len(vals['int']) > 3000:
                return None
            if sum(len(v) for v in vals.values()) == before:
                fix = True
                break
        if fix and y not in vals.get(task.out_type, set()):
            return (x, y)
    return None


def solve(task):
    lib0 = task.library
    props = STATE['props']
    lib, _ = extend_library(lib0, [(n, d) for n, d in props])
    cnames = set(n for n, _ in props)
    evidence = list(task.examples)
    probes = list(probe_inputs(task, 512))
    pset = set(probes)
    refused, nref = set(), 0
    task.meter.extra.update(concepts_available=len(props))
    final = None
    for _ in range(60):
        groups = collect(task, evidence, probes, lib, cnames)
        if not groups:
            cert = closure_certificate(task, evidence, lib0)
            task.meter.extra['certificate'] = repr(cert)
            if cert:
                return Result(ABSTAIN, abstain_reason='language_insufficient', meter=task.meter)
            return Result(ABSTAIN, abstain_reason='insufficient_evidence', meter=task.meter)
        G = len(groups)
        task.meter.extra['groups_last'] = G
        if G == 1:
            members = list(groups.values())[0]
            fps = {}
            for c in members:
                task.meter.evals += len(task.input_space)
                fps.setdefault(tuple(evaluate(c[0], lib, task.env(x)) for x in task.input_space), c)
            if len(fps) > 1:  # split on the full space: add distinguishing inputs as probes
                vs = list(fps)
                added = False
                for j, x in enumerate(task.input_space):
                    if x not in pset and len(set(v[j] for v in vs)) > 1:
                        probes.append(x)
                        pset.add(x)
                        added = True
                        break
                if added:
                    continue
            need = math.ceil(math.log2(task.meter.candidates + 1))
            task.meter.extra['occam_need'] = need
            if len(evidence) < need:
                if task.remaining() - 1 < need - len(evidence):
                    return Result(ABSTAIN, abstain_reason='insufficient_evidence', meter=task.meter)
                c0 = members[0][0]
                ev_in = set(x for x, _ in evidence)
                mism = False
                for x in probes:
                    if len(evidence) >= need or task.remaining() <= 1:
                        break
                    if x in ev_in or x in refused:
                        continue
                    y = task.query(x)
                    if y is REFUSED:
                        refused.add(x)
                        nref += 1
                        continue
                    evidence.append((x, y))
                    ev_in.add(x)
                    task.meter.extra['verify_q'] = task.meter.extra.get('verify_q', 0) + 1
                    if task.run(c0, x, lib) != y:
                        mism = True
                        break
                if mism or len(evidence) < need:
                    if not mism:
                        return Result(ABSTAIN, abstain_reason='insufficient_evidence', meter=task.meter)
                    continue
            final = members[0]
            break
        Q = task.remaining() - 1
        if nref == 0 and Q < math.ceil(math.log2(G)):
            return Result(ABSTAIN, abstain_reason='insufficient_evidence', meter=task.meter)
        fpl = list(groups)
        known = [x for x, _ in evidence]
        lo = [min(x[j] for x in known) for j in range(len(known[0]))]
        hi = [max(x[j] for x in known) for j in range(len(known[0]))]
        best, bscore = None, None
        for i, x in enumerate(probes):
            if x in refused:
                continue
            outside = any(not (lo[j] <= x[j] <= hi[j]) for j in range(len(x)))
            if outside and nref >= 3:
                continue
            cnt = {}
            for fp in fpl:
                cnt[fp[i]] = cnt.get(fp[i], 0) + 1
            if len(cnt) < 2:
                continue
            sc = (outside, max(cnt.values()))
            if bscore is None or sc < bscore:
                best, bscore = x, sc
        if best is None or task.remaining() <= 1:
            if nref > 0:
                return Result(ABSTAIN, abstain_reason='unidentifiable_on_channel', meter=task.meter)
            return Result(ABSTAIN, abstain_reason='insufficient_evidence', meter=task.meter)
        y = task.query(best)
        if y is REFUSED:
            refused.add(best)
            nref += 1
            continue
        evidence.append((best, y))
    if final is None:
        r = 'unidentifiable_on_channel' if nref > 0 else 'insufficient_evidence'
        return Result(ABSTAIN, abstain_reason=r, meter=task.meter)
    cand, path, term = final
    used = [(n, d) for n, d in props if uses(cand, {n})]
    if task.remaining() <= 0:
        return Result(ABSTAIN, abstain_reason='insufficient_evidence', meter=task.meter)
    if not task.submit(cand, used):
        return Result(ABSTAIN, abstain_reason='insufficient_evidence', meter=task.meter)
    claim = 'exact' if nref == 0 else 'behavioural_on_channel'
    # concept bookkeeping (only matters inside a C6 sequence; reset() clears between cases)
    for n, _ in used:
        STATE['retained'].add(n)
    task.meter.extra['concepts_used'] = [n for n, _ in used]
    if not used and ast_size(term) >= 3 and not uses(term, cnames):
        STATE['props'] = [p for p in props if p[0] in STATE['retained']] + propose(task, term, lib)
    task.meter.extra['retained_total'] = len(STATE['retained'])
    return Result(ADMIT, cand, claim, new_concepts=used, meter=task.meter)


def propose(task, term, lib):
    """Abstract the inserted sub-term: (a) variables -> params, (b) variables and int constants -> params."""
    vt = dict(task.input_vars)
    out = []
    for abstract_consts in (False, True):
        params, types, mp = [], [], {}

        def ab(t):
            if t[0] == 'var' or (abstract_consts and t[0] == 'const' and type(t[1]) is int):
                key = t
                if key not in mp:
                    mp[key] = 'p%d' % len(params)
                    params.append(mp[key])
                    types.append(vt[t[1]] if t[0] == 'var' else 'int')
                return ('var', mp[key])
            if t[0] == 'const':
                return t
            return (t[0],) + tuple(ab(c) for c in t[1:])
        body = ab(term)
        if not params or len(params) > 3:
            continue
        STATE['nid'] += 1
        out.append(('k%d' % STATE['nid'], ('lambda', tuple(params), body, tuple(types), ntype(term, lib, vt))))
    return out
