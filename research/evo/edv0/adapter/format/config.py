"""The format field's settings (rev 1.2 point 3). Fixed by sha in the field's prereg before its first scored run; reported as SUPPLIED; not picked from the
field's own dev scores. Origin: UNI-1 design rev 1.5 and the FORMAT-2 replay declaration."""
CONFIG = dict(
    flags={"composition": True},   # engine 2's composition search, the one plug-in in UNI-1
    combine="rules_first",         # the format field is rules-only: no fallback, so combined = rules
    K=0,                           # confirmation stage OFF for the FORMAT-2 replay (it reproduces RESULT2); a field test sets K in its prereg
    N_max=None,                    # no cap in the replay: the number of distinct rule texts is only reported
    tolerance=0.0,                 # confirmation: accepted share allowed among a rule's firings
    min_fire=1,                    # confirmation: a rule must fire on at least this many fresh items
    check="mostly_accepted",       # engine 2's own contradiction check; probe-and-prune is a hook only
)
