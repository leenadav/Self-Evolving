"""Evaluator-side validity check (NOT a learner): is each C1 / C6-T case solvable by B1's enumerative repair
once ONE hand-supplied abstraction (of the pattern visible in the case or its curriculum) is in the library?"""
import json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from run_lab import load, make_task, score
from lab.task_api import Prim, extend_library
from lab import baselines
V = lambda s: ('var', s)
CON = {
 'D1': ('inrange', ('lambda', ('x', 'lo', 'hi'), ('and_', ('not_', ('lt', V('x'), V('lo'))), ('lt', V('x'), V('hi'))), ('int', 'int', 'int'), 'bool')),
 'D2sq': ('sqk', ('lambda', ('x', 'k'), ('mul', ('add', V('x'), V('k')), ('add', V('x'), V('k'))))),
 'D2cl': ('clamp', ('lambda', ('x', 'lo', 'hi'), ('max_', V('lo'), ('min_', V('x'), V('hi'))))),
 'D2di': ('dist', ('lambda', ('x', 'y'), ('sub', ('max_', V('x'), V('y')), ('min_', V('x'), V('y'))))),
}
PICK = {'D1-C1-0': 'D1', 'D1-C1-1': 'D1', 'D1-C1-2': 'D1', 'D1-C1-3': 'D1', 'D1-C6T-1': 'D1', 'D1-C6T-2': 'D1', 'D1-C6T-3': 'D1',
        'D2-C1-0': 'D2sq', 'D2-C1-1': 'D2sq', 'D2-C1-2': 'D2sq', 'D2-C1-3': 'D2cl', 'D2-C6T-1': 'D2di', 'D2-C6T-2': 'D2di', 'D2-C6T-3': 'D2di'}
out = []
for cid, key in PICK.items():
    vis, hid = load(cid)
    task, tv, lawful, env = make_task(vis, hid)
    lib, _ = extend_library(task.library, [CON[key]])
    task.library = lib
    res = baselines.b1(task)
    task.meter.stop()
    if res.kind == 'ADMIT':
        res.new_concepts = [CON[key]]
    o = score(res, None, task, hid, tv, lawful, env)
    out.append(dict(id=cid, concept=CON[key][0], outcome=o['outcome'], charged=o['meter']['charged'], candidates=o['meter']['candidates']))
    print(cid, CON[key][0], o['outcome'], o['meter']['charged'], o['meter']['candidates'])
json.dump(out, open(os.path.join(HERE, 'results', 'solvability_check.json'), 'w'), indent=1)
