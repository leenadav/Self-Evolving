"""The traffic (protocol) field's settings. Fixed by sha in the field's prereg before its first scored run; reported as SUPPLIED; not picked from the
field's own dev scores. Origin of the lists and sha: research/evo/edv0/fable_base/fable_b0.py 772bf462 (FABLE-BASE-1, SPLIT.md rev 2.1 aa441ff2)."""
SEL_FINAL = ("0fb4af4a", "31e14d41", "f718933d", "1f744acf", "30bc3e44", "a478b456", "d3793acf")
SEL_DESIGN = ("0a12656f", "14df4932", "27db8e2f", "5804d612", "5a7b3d41", "6609654b", "878b041a", "9a881b9b", "a0680e7d",
              "ba7bfb15", "cbe2275d", "d6f84577", "dcc94faf", "f07ca109", "fa10610a")
TRAFFIC_SHA256 = "a2e4836492fda525a33bb181e9f7a0b304e1cae35ae52d41b8d483821e45351f"
MENU = "conservative"
PROCS = 4

CONFIG = dict(
    flags={"fable": True},         # Fable's learner is the one plug-in switched on; composition, repair, synthesis, I1 and fallback are OFF (not wired here)
    combine="rules_first",         # not used by this learner (it scores itself); recorded so the config sha covers it
    K=0,                           # confirmation stage OFF for the replay
    N_max=None,                    # no cap in the replay
    tolerance=0.0,                 # not used by fable-b0 (it asks no checker)
    min_fire=1,                    # not used by fable-b0
    check="mostly_accepted",       # not used by fable-b0
)
