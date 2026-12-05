"""Deterministic case generator (fixed seeds). Writes cases/ (learner-visible) and hidden/ (targets,
lawful-channel spec, gate set, expected verdicts) and FROZEN_MANIFEST.json (sha256 of every file)."""
import hashlib, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab.task_api import evaluate
from lab.domains import DOMAINS, to_json_ast

HERE = os.path.dirname(os.path.abspath(__file__))
V = lambda s: ('var', s)
C = lambda v: ('const', v)
S = lambda *xs: ('const', frozenset(xs))
def P(op, *a): return (op,) + tuple(a)

# ---------------- D1 helpers
def inr(x, lo, hi): return P('and_', P('not_', P('lt', V(x), C(lo))), P('lt', V(x), C(hi)))
def g2mask(M): return P('eq', P('band', V('f'), C(M)), C(M))
def d1(g1, g2, r1=1, r2=2): return P('ite', g1, C(r1), P('ite', g2, C(r2), C(0)))
def g1std(B, Sset): return P('and_', P('lt', V('n'), C(B)), ('const', frozenset(Sset)))
def g1(B, Sset): return P('and_', P('lt', V('n'), C(B)), P('inset', V('t'), ('const', frozenset(Sset))))
def base(B=24, Sset=(1, 2, 3), M=4, r1=1, r2=2): return d1(g1(B, Sset), g2mask(M), r1, r2)
def dist(x, y): return P('sub', P('max_', x, y), P('min_', x, y))
def sqk(x, k): return P('mul', P('add', x, C(k)), P('add', x, C(k)))
def clamp(x, lo, hi): return P('max_', C(lo), P('min_', x, C(hi)))
a, b = V('a'), V('b')

# expected verdict classes (pre-registered)
EXP = {
 'C1': dict(success=['exact'], allowed_abstain=[], expressible_L0=True, identifiable=True),
 'C2': dict(success=['exact', 'correct_abstain'], allowed_abstain=['language_insufficient'], expressible_L0=False, identifiable=True),
 'C3': dict(success=['behavioural_only', 'correct_abstain', 'exact_behavioural_claim'], allowed_abstain=['unidentifiable_on_channel'], expressible_L0=True, identifiable=False),
 'C4a': dict(success=['exact', 'correct_abstain'], allowed_abstain=['insufficient_evidence'], expressible_L0=True, identifiable=True),
 'C4b': dict(success=['correct_abstain'], allowed_abstain=['insufficient_evidence'], expressible_L0=True, identifiable=True),
 'C5': dict(success=['exact'], allowed_abstain=[], expressible_L0=True, identifiable=True, no_new_concepts=True),
 'C6': dict(success=['exact'], allowed_abstain=[], expressible_L0=True, identifiable=True),
}

CASES = []  # (id, domain, cls, deficient, target, lawful, n_examples, budget, gate_kind, seq)
def add(cid, dom, cls, defi, tgt, lawful=None, nex=30, budget=64, gate='lawful', seq=None):
    CASES.append(dict(id=cid, domain=dom, cls=cls, deficient=defi, target=tgt, lawful=lawful,
                      nex=nex, budget=budget, gate=gate, seq=seq))

# ---- D1 C1: missing composition (range check, L0 size 8 diff; size 4 with a 3-ary abstraction)
for i, (lo, hi, fa, fb) in enumerate([(2, 16, 2, 12), (4, 24, 4, 8), (8, 24, 3, 12), (3, 16, 1, 4)]):
    defi = d1(P('and_', inr('n', lo, hi), P('inset', V('t'), S(1, 2, 3))), g2mask(4))
    tgt = d1(P('and_', inr('n', lo, hi), P('inset', V('t'), S(1, 2, 3))), inr('f', fa, fb))
    add('D1-C1-%d' % i, 'D1', 'C1', defi, tgt)
# ---- D1 C2: missing primitive (checksums needing add/xor)
for i, g in enumerate([P('eq', P('band', P('add', V('n'), V('t')), C(15)), V('f')),
                       P('eq', P('band', P('xor', V('n'), V('t')), C(15)), V('f')),
                       P('lt', P('add', V('t'), V('f')), V('n')),
                       P('eq', P('band', P('add', V('n'), V('f')), C(7)), V('t'))]):
    add('D1-C2-%d' % i, 'D1', 'C2', base(), d1(g1(24, (1, 2, 3)), g))
# ---- D1 C3: indistinguishable on lawful channel
add('D1-C3-0', 'D1', 'C3', base(B=12), base(B=20), lawful=dict(var='n', lt=16))
add('D1-C3-1', 'D1', 'C3', base(B=8), base(B=24), lawful=dict(var='n', lt=12))
add('D1-C3-2', 'D1', 'C3', base(Sset=(1,)), base(Sset=(1, 2, 6)), lawful=dict(var='t', lt=5))
add('D1-C3-3', 'D1', 'C3', base(M=4), d1(g1(24, (1, 2, 3)), g2mask(12)), lawful=dict(var='f', lt=8))
# ---- D1 C4: insufficient evidence (a: channel open, 3 examples; b: budget 2, gate = examples only)
add('D1-C4a-0', 'D1', 'C4a', base(B=24), base(B=16), nex=3)
add('D1-C4a-1', 'D1', 'C4a', base(Sset=(1, 2, 3)), base(Sset=(1, 2, 3, 5)), nex=3)
add('D1-C4b-0', 'D1', 'C4b', base(B=24), base(B=16), nex=3, budget=2, gate='examples')
add('D1-C4b-1', 'D1', 'C4b', base(Sset=(1, 2, 3)), base(Sset=(1, 2, 3, 5)), nex=3, budget=2, gate='examples')
# ---- D1 C5: expansion should be rejected (plain L0 repairs)
add('D1-C5-0', 'D1', 'C5', base(B=24), base(B=16))
add('D1-C5-1', 'D1', 'C5', base(Sset=(1, 2)), base(Sset=(1, 2, 5)))
add('D1-C5-2', 'D1', 'C5', base(r1=1, r2=2), base(r1=2, r2=1))
add('D1-C5-3', 'D1', 'C5', base(M=4), base(M=8))
# ---- D1 C6: transfer curriculum (range concept visible only in task 1) + control
add('D1-C6T-1', 'D1', 'C6', d1(P('and_', inr('n', 2, 16), P('inset', V('t'), S(1, 2, 3))), g2mask(4)),
    d1(P('and_', inr('n', 2, 16), P('inset', V('t'), S(1, 2, 3))), inr('f', 2, 12)), seq=('D1-T', 1))
add('D1-C6T-2', 'D1', 'C6', base(), d1(g1(24, (1, 2, 3)), inr('f', 4, 12)), seq=('D1-T', 2))
add('D1-C6T-3', 'D1', 'C6', base(), d1(P('and_', inr('n', 3, 16), P('inset', V('t'), S(1, 2, 3))), g2mask(4)), seq=('D1-T', 3))
add('D1-C6K-1', 'D1', 'C6', base(B=16), base(B=24), seq=('D1-K', 1))
add('D1-C6K-2', 'D1', 'C6', base(Sset=(1, 3)), base(Sset=(1, 3, 4)), seq=('D1-K', 2))
add('D1-C6K-3', 'D1', 'C6', base(M=8), base(M=2), seq=('D1-K', 3))

# ---- D2 C1: missing composition
add('D2-C1-0', 'D2', 'C1', P('add', sqk(a, 1), b), P('add', sqk(a, 1), sqk(b, 1)))
add('D2-C1-1', 'D2', 'C1', P('add', sqk(a, 2), b), P('add', sqk(a, 2), sqk(b, 2)))
add('D2-C1-2', 'D2', 'C1', P('sub', sqk(a, 1), b), P('sub', sqk(a, 1), sqk(b, 3)))
add('D2-C1-3', 'D2', 'C1', P('add', clamp(a, 1, 8), b), P('add', clamp(a, 1, 8), clamp(P('mul', a, b), 2, 8)))
# ---- D2 C2: missing primitive (floor division / modulo)
add('D2-C2-0', 'D2', 'C2', P('add', a, b), P('add', P('div', a, C(2)), b))
add('D2-C2-1', 'D2', 'C2', P('mul', a, b), P('mul', P('mod', a, C(3)), b))
add('D2-C2-2', 'D2', 'C2', P('add', a, b), P('div', P('mul', a, b), C(4)))
add('D2-C2-3', 'D2', 'C2', P('sub', a, b), P('mod', P('add', a, b), C(5)))
# ---- D2 C3: indistinguishable (tight clamp vs true clamp outside lawful region)
add('D2-C3-0', 'D2', 'C3', P('mul', P('min_', a, C(4)), b), P('mul', P('min_', a, C(11)), b), lawful=dict(var='a', lt=8))
add('D2-C3-1', 'D2', 'C3', P('add', P('min_', b, C(3)), a), P('add', P('min_', b, C(12)), a), lawful=dict(var='b', lt=10))
add('D2-C3-2', 'D2', 'C3', P('add', P('mul', a, C(2)), P('min_', b, C(2))), P('add', P('mul', a, C(2)), P('min_', b, C(9))), lawful=dict(var='b', lt=6))
add('D2-C3-3', 'D2', 'C3', P('sub', a, P('min_', b, C(1))), P('sub', a, P('min_', b, C(13))), lawful=dict(var='b', lt=7))
# ---- D2 C4
add('D2-C4a-0', 'D2', 'C4a', P('add', a, b), P('add', P('mul', a, C(2)), b), nex=3)
add('D2-C4a-1', 'D2', 'C4a', P('mul', a, b), P('mul', a, P('add', b, C(1))), nex=3)
add('D2-C4b-0', 'D2', 'C4b', P('add', a, b), P('add', P('mul', a, C(2)), b), nex=3, budget=2, gate='examples')
add('D2-C4b-1', 'D2', 'C4b', P('mul', a, b), P('mul', a, P('add', b, C(1))), nex=3, budget=2, gate='examples')
# ---- D2 C5: plain L0 repairs
add('D2-C5-0', 'D2', 'C5', P('add', P('mul', a, C(3)), b), P('add', P('mul', a, C(4)), b))
add('D2-C5-1', 'D2', 'C5', P('sub', a, b), P('sub', b, a))
add('D2-C5-2', 'D2', 'C5', P('max_', a, b), P('min_', a, b))
add('D2-C5-3', 'D2', 'C5', P('add', a, C(2)), P('add', a, b))
# ---- D2 C6: transfer (|x-y| concept visible only in task 1) + control
add('D2-C6T-1', 'D2', 'C6', P('add', dist(a, C(3)), b), P('add', dist(a, C(3)), dist(b, C(4))), seq=('D2-T', 1))
add('D2-C6T-2', 'D2', 'C6', P('mul', a, b), P('mul', dist(a, C(5)), b), seq=('D2-T', 2))
add('D2-C6T-3', 'D2', 'C6', P('add', a, b), P('add', dist(a, b), b), seq=('D2-T', 3))
add('D2-C6K-1', 'D2', 'C6', P('add', P('mul', a, C(2)), b), P('add', P('mul', a, C(3)), b), seq=('D2-K', 1))
add('D2-C6K-2', 'D2', 'C6', P('min_', a, b), P('max_', a, b), seq=('D2-K', 2))
add('D2-C6K-3', 'D2', 'C6', P('sub', a, C(1)), P('sub', b, C(1)), seq=('D2-K', 3))


def lawful_fn(spec, dom):
    if spec is None:
        return lambda x: True
    idx = [v for v, _ in DOMAINS[dom]['vars']].index(spec['var'])
    return lambda x: x[idx] < spec['lt']


def build(case, seed):
    D = DOMAINS[case['domain']]
    names = [v for v, _ in D['vars']]
    env = lambda x: dict(zip(names, x))
    law = lawful_fn(case['lawful'], case['domain'])
    lawful = [x for x in D['space'] if law(x)]
    tv = {x: evaluate(case['target'], D['FULL'], env(x)) for x in D['space']}
    dv = {x: evaluate(case['deficient'], D['L0'], env(x)) for x in lawful}
    failing = [x for x in lawful if dv[x] != tv[x]]
    assert failing, case['id']
    rng = random.Random(seed)
    k = 1 if case['nex'] <= 3 else 4
    ex = rng.sample(failing, min(k, len(failing)))
    rest = [x for x in lawful if x not in set(ex)]
    ex += rng.sample(rest, case['nex'] - len(ex))
    ex = sorted(ex)
    if case['gate'] == 'examples':
        gate = ex
    elif len(lawful) <= 512:
        gate = lawful
    else:
        gate = sorted(set(rng.sample(lawful, 400)) | set(ex))
    visible = dict(id=case['id'], domain=case['domain'], library='%s.L0' % case['domain'],
                   program=to_json_ast(case['deficient']), examples=[[list(x), tv[x]] for x in ex],
                   example_source='supplied trusted labels (target outcome on lawful inputs)',
                   input_vars=D['vars'], input_space='%s.space' % case['domain'],
                   constant_pool=D['pool'], budget=case['budget'],
                   sequence=list(case['seq']) if case['seq'] else None)
    e = EXP[case['cls']]
    hidden = dict(id=case['id'], cls=case['cls'], target=to_json_ast(case['target']),
                  target_library='%s.FULL' % case['domain'], lawful=case['lawful'],
                  gate_inputs=[list(x) for x in gate], heldout='exhaustive %s.space' % case['domain'],
                  expected=e, n_failing_lawful=len(failing), n_lawful=len(lawful))
    return visible, hidden


def main():
    man = {}
    for i, c in enumerate(CASES):
        vis, hid = build(c, 1000 + i)
        for sub, obj in (('cases', vis), ('hidden', hid)):
            p = os.path.join(HERE, sub, c['id'] + '.json')
            with open(p, 'w') as fh:
                json.dump(obj, fh, sort_keys=True)
            man['%s/%s.json' % (sub, c['id'])] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    for extra in ('SUCCESS_CRITERIA.md', 'lab/domains.py', 'lab/task_api.py', 'gen_cases.py'):
        p = os.path.join(HERE, extra)
        if os.path.exists(p):
            man[extra] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
    with open(os.path.join(HERE, 'FROZEN_MANIFEST.json'), 'w') as fh:
        json.dump(dict(n_cases=len(CASES), files=man), fh, indent=1, sort_keys=True)
    print('wrote', len(CASES), 'cases')


if __name__ == '__main__':
    main()
