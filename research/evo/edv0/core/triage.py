"""Five-way gap triage with an abstain path. Target-free: the evidence is a plain dict of features an adapter fills in.

Labels: missing_capability, intentional_limitation, insufficient_evidence, encrypted, ambiguous; plus "abstain" (no label is justified).
Evidence features (all optional, absent = unknown):
  n_samples            how many observations back the gap
  min_samples          the evidence floor (default 8)
  documented_exclusion True if the target's own documentation says this behaviour is out of scope
  high_entropy_share   share of payload bytes that look random (>= 0.9 means encrypted-looking)
  has_structure        True if repeated fixed structure (magic bytes, length fields) is visible in the observations
  encryption_indicator a non-empty string naming an explicit basis (the target's own encryption-layer answer, an outer
                       record type, a supplied objective). High entropy alone never labels a gap encrypted (Codex Phase IV).
  spec_supports        True if an external description says the target should handle it
  conflicting          True if two evidence sources disagree about what the observations are
Rules are applied in this fixed order; the first that fires decides. Each has one planted test."""

LABELS = ("missing_capability", "intentional_limitation", "insufficient_evidence", "encrypted", "ambiguous")
ABSTAIN = "abstain"
DEFAULT_MIN_SAMPLES = 8
ENTROPY_CUT = 0.9


def triage(ev):
    n = ev.get("n_samples")
    floor = ev.get("min_samples", DEFAULT_MIN_SAMPLES)
    if n is None:
        return ABSTAIN, "no sample count: nothing to judge"
    if n < floor:
        return "insufficient_evidence", "%d observations < floor %d" % (n, floor)
    if ev.get("conflicting"):
        return "ambiguous", "evidence sources disagree"
    if ev.get("high_entropy_share", 0.0) >= ENTROPY_CUT and not ev.get("has_structure") and ev.get("encryption_indicator"):
        return "encrypted", "random-looking payload, no visible structure, and an explicit indicator: %s" % ev["encryption_indicator"]
    if ev.get("documented_exclusion"):
        return "intentional_limitation", "the target documents this as out of scope"
    if ev.get("has_structure") and ev.get("spec_supports"):
        return "missing_capability", "visible structure that the specification says should be handled"
    return ABSTAIN, "no rule is justified by this evidence"
