"""Non-learning baselines. B1: bottom-up enumerative repair with observational-equivalence pruning,
generate-and-validate via the gate. B2: B1 + CEGIS distinguishing queries on the lawful channel.
B3: fixed EDv0-like templates (constant/threshold replacement, value-set widening/narrowing, branch swap)."""
import random
from itertools import product
from .task_api import Result, ADMIT, ABSTAIN, REFUSED, evaluate

MAX_SIZE = 5
BANK_CAP = 4000
CAND_CAP = 6000


def ctype(v):
    return 'set' if isinstance(v, frozenset) else ('bool' if isinstance(v, bool) else 'int')


def nodes(ast, path=()):
    yield path, ast
    if ast[0] not in ('var', 'const'):
        for i, c in enumerate(ast[1:]):
            yield from nodes(c, path + (i + 1,))


def replace(ast, path, new):
    if not path:
        return new
    i = path[0]
    return ast[:i] + (replace(ast[i], path[1:], new),) + ast[i + 1:]


def ntype(node, lib, vt):
    if node[0] == 'var':
        return vt[node[1]]
    if node[0] == 'const':
        return ctype(node[1])
    return lib[node[0]].ret_type


def probe_inputs(task, k=512):
    sp = task.input_space
    if len(sp) <= k:
        return list(sp)
    return random.Random(7).sample(sp, k)


def bank(task, inputs, lib=None):
    """Bottom-up typed enumeration; children signatures combined elementwise; OE pruning per type."""
    lib = lib or task.library
    m = task.meter
    names = [v for v, _ in task.input_vars]
    vt = dict(task.input_vars)
    consts = set(task.constant_pool)
    sets = set()
    for _, nd in nodes(task.program):
        if nd[0] == 'const':
            (sets if isinstance(nd[1], frozenset) else consts).add(nd[1])
    by = {}  # type -> size -> list of (ast, sig)
    seen = {}
    def put(t, s, ast, sig):
        if sig in seen.setdefault(t, set()):
            return
        seen[t].add(sig)
        by.setdefault(t, {}).setdefault(s, []).append((ast, sig))
    for v in names:
        put(vt[v], 1, ('var', v), tuple(x[names.index(v)] for x in inputs))
    for c in sorted(consts):
        put('int', 1, ('const', c), tuple(c for _ in inputs))
    for c in sorted(sets, key=sorted):
        put('set', 1, ('const', c), tuple(c for _ in inputs))
    total = sum(len(l) for d in by.values() for l in d.values())
    for size in range(2, MAX_SIZE + 1):
        for pname in sorted(lib):
            p = lib[pname]
            k = len(p.arg_types)
            for split in _splits(size - 1, k):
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


def _splits(n, k):
    if k == 1:
        if n >= 1:
            yield (n,)
        return
    for i in range(1, n - k + 2):
        for rest in _splits(n - i, k - 1):
            yield (i,) + rest


def repairs(task, evidence, limit=CAND_CAP):
    """Yield single-subtree replacements of the deficient program consistent with evidence (size order)."""
    lib, vt = task.library, dict(task.input_vars)
    inputs = [x for x, _ in evidence]
    by = bank(task, inputs)
    sites = [(p, ntype(nd, lib, vt)) for p, nd in nodes(task.program)]
    tried = 0
    for size in range(1, MAX_SIZE + 1):
        for path, t in sites:
            for term, _ in by.get(t, {}).get(size, []):
                cand = replace(task.program, path, term)
                tried += 1
                task.meter.candidates += 1
                if tried > limit:
                    return
                if all(task.run(cand, x) == y for x, y in evidence):
                    yield cand


def fingerprint(task, prog, probes):
    task.meter.evals += len(probes)
    env = task.env
    return tuple(evaluate(prog, task.library, env(x)) for x in probes)


def b1(task):
    probes = probe_inputs(task, 128)
    seen = set()
    for cand in repairs(task, task.examples):
        fp = fingerprint(task, cand, probes)
        if fp in seen:
            continue
        seen.add(fp)
        if task.remaining() <= 0:
            break
        if task.submit(cand):
            return Result(ADMIT, cand, 'exact', meter=task.meter)
    return Result(ABSTAIN, abstain_reason='insufficient_evidence', meter=task.meter)


def b2(task, K=24, max_refused=6):
    probes = probe_inputs(task, 512)
    evidence = list(task.examples)
    refused, ambiguous = set(), False
    nref = 0
    for _ in range(40):
        groups = {}
        for cand in repairs(task, evidence):
            fp = fingerprint(task, cand, probes)
            groups.setdefault(fp, cand)
            if len(groups) >= K:
                break
        if not groups:
            return Result(ABSTAIN, abstain_reason='insufficient_evidence', meter=task.meter)
        fps = list(groups)
        if len(fps) == 1:
            ambiguous = False
            break
        best, bscore = None, None
        for i, x in enumerate(probes):
            if x in refused:
                continue
            cnt = {}
            for fp in fps:
                cnt[fp[i]] = cnt.get(fp[i], 0) + 1
            if len(cnt) < 2:
                continue
            sc = max(cnt.values())
            if bscore is None or sc < bscore:
                best, bscore = x, sc
        if best is None or task.remaining() <= 1:
            ambiguous = True
            break
        y = task.query(best)
        if y is REFUSED:
            refused.add(best)
            nref += 1
            if nref >= max_refused:
                ambiguous = True
                break
            continue
        evidence.append((best, y))
    claim = 'behavioural_on_channel' if ambiguous else 'exact'
    for cand in repairs(task, evidence):
        if task.remaining() <= 0:
            break
        if task.submit(cand):
            return Result(ADMIT, cand, claim, meter=task.meter)
        break
    return Result(ABSTAIN, abstain_reason='insufficient_evidence', meter=task.meter)


def b3(task):
    lib, prog = task.library, task.program
    names = [v for v, _ in task.input_vars]
    cands = []
    for path, nd in nodes(prog):
        if nd[0] == 'const' and isinstance(nd[1], int) and not isinstance(nd[1], bool):
            vals = set(task.constant_pool) | {0, 1, 2, 3}
            # threshold search: tightest constants from evidence values
            for x, _ in task.examples:
                for v in x:
                    vals.update((v, v + 1))
            for v in sorted(vals, key=lambda v: (abs(v - nd[1]), v)):
                if v != nd[1]:
                    cands.append(replace(prog, path, ('const', v)))
        elif nd[0] == 'const' and isinstance(nd[1], frozenset):
            pool = set()
            for x, _ in task.examples:
                pool.update(x)
            for v in sorted(pool | set(range(16))):
                s2 = nd[1] ^ frozenset([v])
                cands.append(replace(prog, path, ('const', s2)))
        elif nd[0] not in ('var', 'const'):
            if nd[0] == 'ite':
                cands.append(replace(prog, path, (nd[0], nd[1], nd[3], nd[2])))
            elif len(nd) == 3:
                cands.append(replace(prog, path, (nd[0], nd[2], nd[1])))
    for cand in cands:
        task.meter.candidates += 1
        if all(task.run(cand, x) == y for x, y in task.examples):
            if task.remaining() <= 0:
                break
            if task.submit(cand):
                return Result(ADMIT, cand, 'exact', meter=task.meter)
    return Result(ABSTAIN, abstain_reason='insufficient_evidence', meter=task.meter)
