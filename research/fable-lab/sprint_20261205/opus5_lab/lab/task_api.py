"""Canonical common task model (Opus5 lab). Python 3 stdlib only, deterministic.

AST: nested tuples. ('var', name) | ('const', value) | (prim_name, child, ...).
Library: dict name -> Prim(arg_types, ret_type, fn). Types: 'int', 'bool', 'set'.
New concepts (learner output): (name, definition, evidence) where definition is
  ('lambda', (params...), body_ast)  body over library + params as ('var', p), or
  ('table', {input_tuple: output}, default)  (memorizing concept), or
  a Python callable (opaque; flagged by the scorer).
"""
import time


class _Refused:
    def __repr__(self):
        return 'REFUSED'


REFUSED = _Refused()
ERROR = 'ERROR'


class BudgetExhausted(Exception):
    pass


class Prim:
    def __init__(self, name, arg_types, ret_type, fn):
        self.name, self.arg_types, self.ret_type, self.fn = name, tuple(arg_types), ret_type, fn

    def __repr__(self):
        return 'Prim(%s:%s->%s)' % (self.name, self.arg_types, self.ret_type)


def evaluate(ast, lib, env):
    """Evaluate AST under library lib and variable environment env. Errors -> ERROR."""
    try:
        return _ev(ast, lib, env)
    except Exception:
        return ERROR


def _ev(ast, lib, env):
    h = ast[0]
    if h == 'var':
        return env[ast[1]]
    if h == 'const':
        return ast[1]
    p = lib[h]
    args = [_ev(c, lib, env) for c in ast[1:]]
    if ERROR in args:
        return ERROR
    return p.fn(*args)


def ast_size(ast):
    if ast[0] in ('var', 'const'):
        return 1
    return 1 + sum(ast_size(c) for c in ast[1:])


def concept_prim(name, definition, lib):
    """Turn a learner-supplied concept definition into a Prim usable by evaluate."""
    if callable(definition):
        return Prim(name, ('int',), 'int', definition), 'opaque'
    kind = definition[0]
    if kind == 'lambda':
        params, body = definition[1], definition[2]
        arg_types = tuple(definition[3]) if len(definition) > 3 else ('int',) * len(params)
        ret = definition[4] if len(definition) > 4 else 'int'

        def fn(*args, _p=params, _b=body):
            v = _ev(_b, lib, dict(zip(_p, args)))
            return v
        return Prim(name, arg_types, ret, fn), 'lambda'
    if kind == 'table':
        table, default = definition[1], definition[2]
        arity = len(next(iter(table))) if table else 1

        def fn(*args, _t=table, _d=default):
            return _t.get(tuple(args), _d)
        return Prim(name, ('int',) * arity, 'int', fn), 'table'
    raise ValueError('unknown concept definition kind %r' % (kind,))


def extend_library(lib, new_concepts):
    """Return (library extended with concepts in order, list of kinds)."""
    lib2 = dict(lib)
    kinds = []
    for c in new_concepts or []:
        name, definition = c[0], c[1]
        p, k = concept_prim(name, definition, lib2)
        lib2[name] = p
        kinds.append(k)
    return lib2, kinds


class Meter:
    def __init__(self, library_size=0):
        self.candidates = 0          # candidate programs generated
        self.evals = 0               # program evaluations (one program on one input)
        self.queries = 0             # charged lawful-channel queries
        self.refused = 0             # queries answered REFUSED (still charged)
        self.submissions = 0         # charged gate submissions
        self.t0 = time.perf_counter()
        self.wall = 0.0
        self.library_size = library_size
        self.extra = {}

    @property
    def charged(self):
        return self.queries + self.submissions

    def stop(self):
        self.wall = time.perf_counter() - self.t0

    def as_dict(self):
        d = dict(candidates=self.candidates, evals=self.evals, queries=self.queries,
                 refused=self.refused, submissions=self.submissions, charged=self.charged,
                 wall=round(self.wall, 4), library_size=self.library_size)
        d.update(self.extra)
        return d


class Task:
    """Learner-visible task. Hidden oracle/gate are closures supplied by the lab."""

    def __init__(self, name, domain, program, library, examples, example_source,
                 input_vars, input_space, constant_pool, budget, oracle, gate, out_type='int'):
        self.name = name
        self.domain = domain
        self.program = program            # deficient program (AST)
        self.library = library            # supplied language L0
        self.examples = examples          # list of (input_tuple, trusted_outcome)
        self.example_source = example_source
        self.input_vars = input_vars      # list of (var_name, type); inputs are tuples in this order
        self.input_space = input_space    # finite syntactic input space (no labels)
        self.constant_pool = constant_pool  # supplied constants (part of L0)
        self.budget = budget
        self.out_type = out_type
        self.meter = Meter(len(library))
        self._oracle = oracle             # x -> outcome or REFUSED (hidden)
        self._gate = gate                 # (program, lib) -> bool (hidden)
        self.log = []

    def env(self, x):
        return {v: x[i] for i, (v, _) in enumerate(self.input_vars)}

    def run(self, program, x, lib=None):
        """Evaluate a candidate on one input (counted as one program evaluation)."""
        self.meter.evals += 1
        return evaluate(program, lib or self.library, self.env(x))

    def _charge(self):
        if self.meter.charged >= self.budget:
            raise BudgetExhausted(self.name)

    def remaining(self):
        return self.budget - self.meter.charged

    def query(self, x):
        self._charge()
        self.meter.queries += 1
        y = self._oracle(tuple(x))
        if y is REFUSED:
            self.meter.refused += 1
        self.log.append(('query', tuple(x), y))
        return y

    def submit(self, program, new_concepts=None):
        self._charge()
        self.meter.submissions += 1
        lib, _ = extend_library(self.library, new_concepts)
        ok = bool(self._gate(program, lib))
        self.log.append(('submit', ok))
        return ok


ADMIT, ABSTAIN = 'ADMIT', 'ABSTAIN'
CLAIMS = ('exact', 'behavioural_on_channel')
ABSTAIN_REASONS = ('insufficient_evidence', 'unidentifiable_on_channel',
                   'language_insufficient', 'expansion_rejected')


class Result:
    def __init__(self, kind, program=None, claim=None, abstain_reason=None,
                 new_concepts=None, meter=None):
        assert kind in (ADMIT, ABSTAIN)
        if kind == ADMIT:
            assert claim in CLAIMS, claim
        else:
            assert abstain_reason in ABSTAIN_REASONS, abstain_reason
        self.kind, self.program, self.claim = kind, program, claim
        self.abstain_reason = abstain_reason
        self.new_concepts = list(new_concepts or [])
        self.meter = meter

# Learner signature: solve(task: Task) -> Result.  Optional module-level reset() is
# called by the lab before every independent case and before every curriculum sequence;
# within a curriculum sequence the module may retain concepts across solve() calls.
