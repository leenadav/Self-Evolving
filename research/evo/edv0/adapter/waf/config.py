"""The WAF field's settings. Fixed by sha in the field's prereg before its first scored run; reported as SUPPLIED; not picked from the field's
own dev scores. Origin: newhost/waf8/run.py c0cdc9df (unchanged in waf10/run.py 12b82309 and waf12/run.py e2d891e1), REPLAY_WAF.md rev 2 c519a2c7."""
CONFIG = dict(
    flags={"waf_loop": True},      # the WAF loop's learner, the one plug-in switched on; composition, Fable, I1 and every rule learner are OFF here
    combine="rules_first",         # no rule learner is on, so no rule decides and the fallback (the WAF loop) decides every item
    K=0,                           # confirmation stage OFF (REPLAY_WAF rev 2, CF 1): "replay mode: confirmation off"
    N_max=None,                    # no cap in the replay (no rule texts are emitted: the loop is an ordinary learner)
    tolerance=0.0,                 # not used: nothing is admitted by the check
    min_fire=1,                    # not used
    check="mostly_accepted",       # not used: the loop has no contradiction check of its own
)

# The loop's own settings, as the old script's top level fixed them (WAF-8 line `STEP, ROUNDS, FPR, CAP, EPS = 100, 2, .005, 10, 1e-5`).
# STEP x ROUNDS = 200 questions per job (the "all" arm asks every stream value instead). FPR: the line is set at the (1 - FPR) quantile of the
# learner's top score on ordinary fold-1 requests, plus EPS. CAP: at most 10 stream attacks per attack group (used by the split, not the learner).
LOOP = dict(STEP=100, ROUNDS=2, FPR=.005, CAP=10, EPS=1e-5)
BUDGET = 200                       # questions per job = STEP * ROUNDS; None for the "all" arm
