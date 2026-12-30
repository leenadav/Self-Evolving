"""The file-kind field's settings. Fixed by sha in the field's prereg before its first scored run; reported as SUPPLIED; not picked from the field's
own dev scores. Origin: PR #545 c8b5a0b5, adapter/filetype/code8/engine.py b3d7a25f (ASK, WEIGHT, LEVEL) and code10/run.py 4faec585 (CYCLES, BUILDS);
REPLAY_FILETYPE.md rev 2.1."""
CONFIG = dict(
    flags={"filetype_loop": True},  # the old FILETYPE engine (both halves, its cycles, "I don't know" in the engine arm), the one plug-in switched on
    combine="averaging",           # combine mode b: the two halves' scores are averaged by core scoring.combine, with WEIGHTS below
    K=0,                           # confirmation stage OFF (REPLAY_FILETYPE rev 2, CF 1): "replay mode: confirmation off"
    N_max=None,                    # no cap in the replay
    tolerance=0.0,                 # not used: nothing is admitted by the check (the loop answers through its own two halves)
    min_fire=1,                    # not used
    check="mostly_accepted",       # not used
)
WEIGHTS = (0.5, 1.0)               # (rules, guesser) for core scoring.combine(AVERAGING): engine.WEIGHT = 0.5 for the rules' share of yes votes, 1 for the guesser
ASK, CYCLES = 100, 8               # labels heard per cycle and arm; cycles
BUDGET = ASK * CYCLES              # questions per arm and build
