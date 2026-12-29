"""The sample-directory fields' settings (FILETYPE-10 and FILETYPE-11 replays). SUPPLIED: fixed by sha in the field's declaration before the run.
Origin: REPLAY_FILETYPE.md rev 2.1 (Baselines lane)."""
ROWS_SHA = {"filetype10": "9f3c5ff7", "filetype11": "8662fde1"}       # first 8 hex of the sha256 of the sample's rows.json
RESULT_SHA = {"filetype10": "16733643", "filetype11": "2165080d"}     # the stored old results (first 8 hex)
CONFIG = dict(
    flags={"filetype10": True, "filetype11": False},   # one old run hosted at a time; composition, repair, synthesis, I1, fallback are not wired
    combine="rules_first",                              # recorded so the sha covers it; the hosted run scores itself
    K=0, N_max=None, tolerance=0.0, min_fire=1, check="mostly_accepted",   # replay mode: confirmation off; the tolerance etc. are not used by the old run
)
