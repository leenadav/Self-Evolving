"""Canary for run_i1.live_judged (I1_RULE rev 2.24): one judged input held in exactly one place at a time; which places
does the scan catch? PYTHONPATH=. ../venv/bin/python canary_live_judged.py"""
import hashlib, os, sys
sys.argv = ['run_i1.py', '/tmp/unused']
import run_i1
N = 777; secret = os.urandom(N); FZ = frozenset([hashlib.sha256(secret).digest()]); L = frozenset([N])
def fresh(): return bytes(bytearray(secret))  # a new object equal to the judged input
def scan(): import gc; gc.collect(); return run_i1.live_judged(FZ, L)
base = scan()  # 'secret' itself is a module global (a dict value): the baseline
res = {}
held = [fresh()]; res['list'] = scan() - base; del held
class Holder: pass
h = Holder(); h.v = fresh(); res['instance attribute'] = scan() - base; del h
class Slotted:
    __slots__ = ('v',)
s = Slotted(); s.v = fresh(); res['__slots__ attribute'] = scan() - base; del s
def mk(v): return lambda: v
c = mk(fresh()); res['closure cell'] = scan() - base; del c
def frame_local():
    z = fresh()  # held only by this frame
    return scan() - base, len(z)
res['frame local'] = frame_local()[0]
import numpy as np
a = np.frombuffer(fresh(), dtype=np.uint8).copy(); res['numpy array (stated limit)'] = scan() - base; del a
print('baseline (module global)', base); print(res)
