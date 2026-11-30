"""Checker verdicts. A checker returns VALID, INVALID or UNKNOWN. UNKNOWN never authorizes a change: the caller chooses a fallback, asks for more evidence, or abstains."""
VALID, INVALID, UNKNOWN = "VALID", "INVALID", "UNKNOWN"
VERDICTS = (VALID, INVALID, UNKNOWN)
UNKNOWN_ACTIONS = ("fallback", "more_evidence", "abstain")


def authorizes(verdict):
    """True only for VALID. Anything else, including an unrecognised value, authorizes nothing."""
    return verdict == VALID


def combine(verdicts):
    """All must hold: any INVALID wins, else any UNKNOWN (or an unrecognised value) gives UNKNOWN, else VALID (an empty list is UNKNOWN: nothing was checked)."""
    vs = list(verdicts)
    if not vs:
        return UNKNOWN
    if INVALID in vs:
        return INVALID
    if all(v == VALID for v in vs):
        return VALID
    return UNKNOWN
