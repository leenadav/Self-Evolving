"""The adapter interface every E2E-1 arm calls (spec E2E1_BASELINES_SPEC v2.1, section 0: same move space, same
verification path as SYSTEM). The arms never see gap lists, labels, held-out traffic or counterexamples: only what
these calls return.

An adapter is any object with these methods (duck-typed; Python 3.9, standard library only):

  items()                -> list of {"id": str, "evidence": dict, "cluster": str}
                            Gaps and decoys in the ONE fixed presentation order. "evidence" is the triage feature dict
                            of core/triage.py (n_samples, has_structure, spec_supports, ...). "cluster" is the M1
                            gap-cluster kind, the first observation o_0 of the conditional solvers.
  candidates(item)       -> list of {"edit": str, "kind": str, "atoms": int, "site": str, "constants": [str]}
                            The M2 generator's candidate set for this item on the CURRENT (as-admitted) detector.
                            "edit" is the canonical edit string (unique key), "kind" the M2 operator kind,
                            "atoms" the number of atoms edited (structural distance), "site" the parser site edited,
                            "constants" the replacement values the edit writes (hex or decimal strings).
  spec_constants(item)   -> set of str: constants the SUPPLIED knowledge set gives for this item's family
                            (empty set if none). Only arms with supplied knowledge call it.
  layout_ok(item, cand)  -> bool: the supplied spec's field-layout check (a check call: charged).
  build(cand)            -> bool: hermetic rebuild of the detector with cand applied (a check call: charged).
  submit(item, cand)     -> {"accept": bool, "reason_class": str}: one verifier submission through the gate; the arm
                            receives only the learner view (accept bit, coarse reason class). A check call: charged.
  admit(item, cand)      -> None: the accepted candidate becomes part of the detector the next item is searched in.
  rerun_witness(w)       -> bool: True if stored failure witness w still fails on the CURRENT detector (a check call).

Every call is metered by the runner (process CPU of this process and its children, and elapsed time); an adapter
need not meter itself.
"""

REQUIRED = ("items", "candidates", "spec_constants", "layout_ok", "build", "submit", "admit", "rerun_witness")
CAND_FIELDS = ("edit", "kind", "atoms", "site", "constants")


class AdapterError(Exception):
    pass


def check_adapter(a):
    missing = [m for m in REQUIRED if not callable(getattr(a, m, None))]
    if missing:
        raise AdapterError("adapter lacks %s" % ", ".join(missing))
    return a


def check_candidates(cands):
    seen = set()
    for c in cands:
        if set(c) < set(CAND_FIELDS):
            raise AdapterError("candidate lacks %s" % sorted(set(CAND_FIELDS) - set(c)))
        if not isinstance(c["atoms"], int) or c["atoms"] < 0:
            raise AdapterError("atoms must be a non-negative int: %r" % (c,))
        if c["edit"] in seen:
            raise AdapterError("duplicate canonical edit %r" % c["edit"])
        seen.add(c["edit"])
    return cands
