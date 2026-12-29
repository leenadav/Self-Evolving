"""Fence checks for run_i1 (I1_RULE rev 2.10): PYTHONPATH=. ../venv/bin/python tests_fence_i1.py"""
import random, sys
sys.argv = ['run.py', 'dev', 'none']
import run as R
from common import Oracle
sys.argv = ['run_i1.py', '/tmp/unused']
import run_i1
from trace_oracle import Traced
from engine_i1 import Guard
s = R.good('png', random.Random('fence test'), 3)
F = run_i1.fenced(Oracle)
o = F('png', 100, frozenset(run_i1.sha(x) for x in s[:1]))
assert o.many([s[0], s[1], s[0]]) == [False, True, False]
assert o.used == 2 and o.fenced == 1 and s[0] not in o.cache, 'judged file charged once, answered refused, not cached'
assert o(s[0]) is False and o.used == 2, 'a repeat is free, like a cached question'
g = Guard(o, 0); g.many([s[0], s[2]]); assert o.used == 3, 'the guard does not count a charged fenced file as new'
t = Traced(o); a = t(s[0]); assert a == (False, [], 0) and o.used == 3
o2 = F('png', 100, frozenset(run_i1.sha(x) for x in s[1:2])); t2 = Traced(o2); a = t2(s[1])
assert a == (False, [], 0) and o2.used == 1 and o2.fenced == 1 and s[1] not in o2.cache, 'traced: charged, refused, not cached'
assert t2(s[0])[0] is True and o2.used == 2
o3 = F('png', 1, frozenset(run_i1.sha(x) for x in s[:1])); o3(s[0])
try: o3(s[1]); raise SystemExit('budget not enforced')
except RuntimeError: pass
for x in (t, t2): x.close()
for x in (o, o2, o3): x.close()
print('fence tests: ok')
