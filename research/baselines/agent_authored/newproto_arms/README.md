# NEWPROTO-ARMS: no-engine baselines for adding a whole new family

Four baselines that turn labelled dev flows of one target into a `profile/1` detector, with no engine. They are the
contrast arms for the unfamiliar-protocol run (UP-1). Plan: `edv0/newproto_arms/PLAN_NEWPROTO_ARMS.md` (cb0dbed1),
accepted by the CF with rulings (a)-(c) and additions 1-5, listed below.

| Arm | What it emits | Charged checks |
|---|---|---|
| MEMORISE | one lookup entry per distinct dev positive payload, `near: 2` (Day 4 REV 5 section 1a NEAR: equal, or Levenshtein distance <= 2 on the first client payload) | 1 (its one compiled profile) |
| FIXED-PREFIX | per transport, the longest common prefix of the positives, tried longest first, until one is free of dev negatives | 1 per profile, stops at B |
| SIG-OFFSET | tokens of 1-4 bytes at offsets 0-15 with >= 90% support in P and 0 in N; single tokens by support, then 2-subsets | 1 per profile, stops at B |
| STRUCT0-ALONE | the STRUCT-0 `structure/1` conjunction converted to clauses (transport, const -> eq/in, len_min -> len_ge, len_max -> len_le) | 1 (its one compiled profile) |

A profile passes the dev check when FP = 0 on N and recall >= 0.80 on P. Recall on P is IN-SAMPLE (CF ruling b).
B = 64 charged checks per gap; 1 check = 1 compiled profile (CF ruling c), for every arm, so all arms use the same
counter; a profile the compiler refuses is not compiled and not charged. Thresholds are fixed; any change is a new
revision, never a tweak after a result (CF addition 4).

The dev check is in-sample and is NOT the comparison with the engine entrants. MEMORISE and STRUCT0-ALONE in particular
pass it almost by construction on their own positives. Any comparison uses the same held-out scoring for every entrant
and arm (Day 4 REV 5 section 4 at Day 4, the UP-1 prereg in the counted run), never the dev check.

## Inputs and exposure

- Traffic: only the dev set 1 file, refused by content sha otherwise (`ALLOWED_TRAFFIC_SHA256`, with a test). Only the
  keys `hex`, `transport` and `label` are read.
- Targets: only the 3 public set-1 labels (Day 4 REV 5 section 1b exposure rule). N = every other dev set 1 row.
- Every run writes a manifest: files read with shas and keys, code shas (arms.py, compile.py), the positive and
  negative id shas recorded separately (CF addition 3), and the output sha.
- STRUCT-0 input: the version the engine entrant uses, frozen by sha; re-frozen before the engine freeze if it changes
  (CF addition 1). The converter refuses any predicate it does not map, and the arm abstains with the reason (test
  `test_a_planted_unmapped_predicate_abstains_with_the_reason`, CF addition 2).
- The dev check is the shared compiler's `compile.matches` (SYNTH-B, `research/evo/edv0/profile1/compile.py`), so the
  arms and the engine entrants are judged by the same semantics. A profile the compiler refuses is an abstention with
  the compiler's reason, never a silent fallback.

## Recorded limitation: MEMORISE abstains on TCP targets

The frozen compiler refuses TCP lookup entries ("TCP lookup entries are not supported (no frame length)"). MEMORISE
therefore abstains on the TCP set-1 target. This is recorded, not worked around: MEMORISE keeps abstaining there until
the compiler supports TCP lookup (objection sent to the compiler's owner, 14 Dec), and any such support is a new
compiler sha and a new arms freeze.

## Dev numbers (rev 0, dev set 1, in-sample)

Rule ('!'-labelled rows count as N for FP, for every entrant and arm; UP-1 prereg section B3, #479 at 65e0430; they
never count toward negative minimums): MEMORISE 37/37 FP 1 and 27/27 FP 2 (1 check each) on the two UDP targets, abstains
on the TCP target; FIXED-PREFIX and SIG-OFFSET abstain on all 3; STRUCT0-ALONE 27/27 FP 22 (1 check) on the one target with a
STRUCT-0 output. A sensitivity with '!' rows excluded from N is reported separately, as a labelled sensitivity only
(every dev FP above comes from a '!' row). The CF fixed the rule from the texts before any counted number. It is the stricter
direction, not chosen from the sensitivity, though the sensitivity was seen before the rule was written down. Outputs, manifests and the sensitivity: `edv0/newproto_arms/dev_runs_rev0/`
in the project folder (not in git).

## Tests

```
cd research/baselines/agent_authored/newproto_arms
python3 -B -m unittest discover -s tests -t .      # NEWPROTO_COMPILER=DIR to use another compile.py
```

14 tests: each arm on a synthetic fixture, the budget, abstentions, NEAR against a reference Levenshtein (distance 2
matches, 3 does not), MEMORISE's uncharged abstention on a TCP target, the allowlist refusal and the 3-key read, the permuted-label control, and a byte-equal run
with PYTHONHASHSEED varied (CF addition 5, tier 2 determinism).
