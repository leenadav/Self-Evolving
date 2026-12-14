# NEWPROTO-ARMS: no-engine baselines for adding a whole new family

Four baselines that turn labelled dev flows of one target into a `profile/1` detector, with no engine. They are the
contrast arms for the unfamiliar-protocol run (UP-1). Plan: `edv0/newproto_arms/PLAN_NEWPROTO_ARMS.md` (cb0dbed1),
accepted by the CF with rulings (a)-(c) and additions 1-5, listed below.

| Arm | What it emits | Charged checks |
|---|---|---|
| MEMORISE | one lookup entry per distinct dev positive payload, `near: 2` (Day 4 REV 5 section 1a NEAR: equal, or Levenshtein distance <= 2 on the first client payload; on TCP the compiler compares the first 24 bytes, see below) | 1 (its one compiled profile) |
| FIXED-PREFIX | per transport, the longest common prefix of the positives, tried longest first, until one is free of dev negatives | 1 per profile, stops at B |
| SIG-OFFSET | tokens of 1-4 bytes at offsets 0-15 with >= 90% support in P and 0 in N; single tokens by support, then 2-subsets | 1 per profile, stops at B |
| STRUCT0-ALONE | the STRUCT-0 `structure/1` conjunction converted to clauses (transport, const -> eq/in, len_min -> len_ge, len_max -> len_le) | 1 (its one compiled profile) |
| FIXED-PREFIX+M | FIXED-PREFIX over the shared transform menu rev 2 (see below); identity first, so it contains FIXED-PREFIX | 1 per profile, stops at the first pass or at B |
| SIG-OFFSET+M | SIG-OFFSET over the shared transform menu rev 2; identity first, so it contains SIG-OFFSET | 1 per profile, stops at the first pass or at B |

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

## MEMORISE on TCP targets: the compiler's 24-byte lookup frame

The compiler at #489 head 6a48e0b supports TCP lookup entries with one stated difference from Day 4 NEAR: a TCP entry
is cut to its first 24 bytes (the engine's dispatch lookahead), and it matches a stream whose first len(entry) bytes are
equal to it, or within Levenshtein 2 when near = 2. UDP entries are compared on the whole payload, exactly as NEAR.
So on TCP, MEMORISE is "NEAR on the first 24 bytes", which is wider than NEAR on the whole payload whenever a payload is
longer than 24 bytes. The arm uses the shared compiler's semantics, like every entrant, and does not work around them.
CF ruling (14 Dec 17:41Z), option (i) with conditions:
- Every table names the arm as "MEMORISE (TCP: NEAR on the first 24 bytes)" or "MEMORISE (UDP: whole payload)". The TCP
  form is NOT the Day 4 NEAR.
- The wider match can only help the arm's recall and hurt its FP, so it cannot flatter the engine. Both recall and FP are
  reported for it, with the note that 9 of the 18 TCP dev positives are longer than 24 bytes.
- The splits and the UNSEEN rule still use whole-payload NEAR (Day 4 REV 5 section 1a), unchanged.
- The arms freeze pins the compiler sha; any compiler change is a new arms freeze.

## The +M arms: the same supplied knowledge as the engine entrants

The engine entrants get the shared transform menu (rev 2, `transform_menu.json` sha a2fe8e2a). Without the menu, the
arms would differ from them in supplied knowledge as well as in algorithm. So FIXED-PREFIX+M and SIG-OFFSET+M run the
same search on menu decodings (plan PLAN_NEWPROTO_ARMS_M.md rev 2, 2c20a8f7, accepted by the CF).
- Menu exactly as rev 2. Transforms in menu order: id, xor (k 0..255), autokey (k 0..255), base64, zlib, deflate.
  Starts: 0, then the end of each start-anchored length field that holds on every positive. const_run is never used
  with xor or autokey.
- Selection follows the engine entrant's rule. For each validator (const_run, then json, then printable_balanced), take
  the FIRST setting (t, k, s) in menu order that holds on EVERY positive. For const_run, "holds" means the decoded
  positives yield at least one of the arm's own candidates. Decoding and validators are the compiler's own
  `tv_decode` and `tv_holds`.
- Identity with s = 0 is menu position 1. When it is selected, the const_run step is exactly the plain arm's candidate
  list, so the plain run is a prefix of the +M run.
- On TCP, a tv atom carries the length field that frames the stream. With no length field, a TCP tv profile cannot
  be framed, and nothing is offered.
- Each run reports, in the output, the selected (t, k, s) per validator and transport, the charged count, and whether the
  passing check was identity or a menu setting. The manifest reports the wall time of the uncharged menu search, which
  is bounded at 600 s.

## Which arms are competitive on set 1

FIXED-PREFIX and SIG-OFFSET abstain on all 3 set-1 targets, and so do their +M variants, so none of the four is
competitive there. A win over them means nothing. MEMORISE is the real floor, with STRUCT0-ALONE beside it.

## Dev numbers (dev set 1, in-sample)

Rule ('!'-labelled rows count as N for FP, for every entrant and arm; UP-1 prereg section B3, #479 at 65e0430; they
never count toward negative minimums): MEMORISE (UDP: whole payload) 37/37 FP 1 and 27/27 FP 2 (1 check each) on the two UDP
targets; MEMORISE (TCP: NEAR on the first 24 bytes) recall 18/18, FP 0 of 781 (1 check) on the TCP target, where 9 of
the 18 positives are longer than 24 bytes (it abstained under the earlier compiler, which refused TCP
lookup); FIXED-PREFIX and SIG-OFFSET abstain on all 3; STRUCT0-ALONE 27/27 FP 22 (1 check) on the one target with a
STRUCT-0 output. A sensitivity with '!' rows excluded from N is reported separately, as a labelled sensitivity only
(every dev FP above comes from a '!' row). The CF fixed the rule from the texts before any counted number. It is the stricter
direction, not chosen from the sensitivity, though the sensitivity was seen before the rule was written down. Outputs, manifests and the sensitivity: `edv0/newproto_arms/dev_runs_rev2/`
in the project folder (not in git).

The +M arms (outputs in `edv0/newproto_arms/dev_runs_m_rev0/`) abstain on all 3 targets with 0 checks: no menu setting
holds on every positive for any validator. On the second UDP target, the json validator under autokey holds on 26 of
the 27 positives, so the every-positive rule (the entrant's rule) selects nothing there. This is reported, not tuned.
The plain arms' outputs are byte-identical to rev 2 (cmp), and the refactor into `_offer` did not change them.

## Tests

```
cd research/baselines/agent_authored/newproto_arms
python3 -B -m unittest discover -s tests -t .      # NEWPROTO_COMPILER=DIR to use another compile.py
```

23 tests: each arm on a synthetic fixture, the budget, abstentions, NEAR against a reference Levenshtein (distance 2
matches, 3 does not), MEMORISE's TCP lookup entries, an uncharged abstention when the compiler refuses a profile, the allowlist refusal and the 3-key read, the permuted-label control, and a byte-equal run
with PYTHONHASHSEED varied, the +M arms included (CF addition 5, tier 2 determinism). The +M tests use synthetic
families only:
- identity first, so the plain run is a prefix of the +M run;
- json under xor, passing through the validator step;
- a base64 const_run;
- zlib after a length-field start;
- a TCP tv profile that carries its length field;
- no const_run with xor or autokey;
- a spent budget charges nothing more;
- abstention with the report when nothing holds.
