#!/usr/bin/env python3
"""Opus 4 vs opus3 ident.py solve(): (a) in the refused-band demo, every exact admission is an instance with NO band
(gap == 0: the tight bound already is the true bound); (b) the 'lawful_band' oracle evaluates the hidden target on any
synthesized input (an Angluin membership oracle = the answer key); (c) supplied-law sources (W, S) produce confident
'exact' admissions that are wrong at the rate the generator makes the law false. Snapshot import; writes nothing."""
import importlib.util, os, sys, json
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("ident", os.path.join(here, "copied", "ident_opus3_snapshot.py"))
I3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(I3)
res = {"refused_exact_gap0": 0, "refused_exact_gap_pos": 0, "refused_abstain_gap0": 0, "refused_abstain_gap_pos": 0,
       "lawful_exact_gap_pos": 0}
for seed in range(60):
    I = I3.make_instance(seed)
    r = I3.solve(I3.DemoTask(I, False)); g = I["gap"] > 0
    if r["kind"] == "ADMIT" and r["program"][1][1][2] == I["K"]:
        res["refused_exact_gap_pos" if g else "refused_exact_gap0"] += 1
    elif r["kind"] != "ADMIT":
        res["refused_abstain_gap_pos" if g else "refused_abstain_gap0"] += 1
    r2 = I3.solve(I3.DemoTask(I, True))
    if g and r2["kind"] == "ADMIT" and r2["program"][1][1][2] == I["K"]:
        res["lawful_exact_gap_pos"] += 1
# (c) wrong 'exact' admissions vs instances where the supplied law is false
law = {"W_wrong_and_padded": 0, "W_wrong_not_padded": 0, "S_wrong_and_divergent": 0, "S_wrong_other": 0, "padded": 0,
       "divergent": 0}
for seed in range(200):
    I = I3.make_instance(seed)
    law["padded"] += I["padded"]; law["divergent"] += I["sib_kind"] == "divergent"
    for c, key, cond in (("LNW", "W", I["padded"]), ("LS", "S", I["sib_kind"] == "divergent")):
        r = I3.learn(I, c)
        if r["kind"] == "ADMIT" and r["K"] != I["K"]:
            if key == "W": law["W_wrong_and_padded" if cond else "W_wrong_not_padded"] += 1
            else: law["S_wrong_and_divergent" if cond else "S_wrong_other"] += 1
print(json.dumps({"solve_demo": res, "supplied_law_failures": law}))
