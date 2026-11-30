#!/usr/bin/env python3
"""Thin wrapper to score the V11 rev 2 draw (independently agent-authored, not human-authored). bv11_score.py is imported and run UNCHANGED (frozen, sha a02ac46f).
The only addition: the bundles were drawn in the independent kind-share mode (G.draw(..., kind_share_beta=0.01)), and the frozen scorer re-draws each task to rebuild its site list
without that argument, so this wrapper makes every G.draw the scorer calls carry kind_share_beta (same pattern as m3_generator/v12_placebo_ks.py).
The scorer's own assertion len(sites) == key["M"] checks that the rebuilt site list is the bundle's task.
  python3 -B bv11r2_score_ks.py --gen GEN --bundles BUNDLES --tasks tasks_v11r2.json --out OUT [--beta 0.01]"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[1:]; beta = 0.01
if "--beta" in argv:
    i = argv.index("--beta"); beta = float(argv[i + 1]); del argv[i:i + 2]
gen = argv[argv.index("--gen") + 1]
sys.path.insert(0, gen); sys.path.insert(0, HERE)
import generate as G
_draw = G.draw
G.draw = lambda *a, **kw: _draw(*a, kind_share_beta=beta, **kw)
import bv11_score as S
sys.argv = [sys.argv[0]] + argv
S.main()
