# NEWPROTO-ARMS: no-engine baselines for adding a whole new family

Four baselines that turn labelled dev flows of one target into a `profile/1` detector, with no engine. They are the
contrast arms for the unfamiliar-protocol run (UP-1). Plan: `edv0/newproto_arms/PLAN_NEWPROTO_ARMS.md` (cb0dbed1),
accepted by the CF with rulings (a)-(c) and additions 1-5, listed below.

| Arm | What it emits | Charged checks |
|---|---|---|
| MEMORISE | one lookup entry per distinct dev positive payload, `near: 2` (Day 4 REV 5 section 1a NEAR: equal, or Levenshtein distance <= 2 on the first client payload; on TCP the compiler compares the first 24 bytes, see below) | 1 (its one compiled profile) |
| FIXED-PREFIX | per transport, the longest common prefix of the positives, tried longest first, until one is free of dev negatives | 1 per profile, stops at B |
| SIG-OFFSET | tokens of 1-4 bytes at offsets 0-15 with >= 90% support in P and 0 in N; single tokens by support, then 2-subsets | 1 per profile, stops at B |
| STRUCT0-ALONE | the STRUCT-0 `structure/1` records, one clause per record (ORed), each predicate mapped by the engine entrant's own `synth.atoms()` + `merge_const_runs()` (see below) | 1 (its one compiled profile) |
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
  the FIRST setting (t, k, s) in menu order that holds on EVERY positive. For const_run, "holds" is judged on P only:
  for FIXED-PREFIX+M, the decoded positives share a prefix of at least 1 byte; for SIG-OFFSET+M, some token meets
  the support rule on P. The first setting that holds is taken even when N then leaves it no candidate, as the
  entrant does (CF 21:32Z). Decoding and validators are the compiler's own
  `tv_decode` and `tv_holds`.
- Identity with s = 0 is menu position 1. When it is selected, the const_run step is exactly the plain arm's candidate
  list, so the plain run is a prefix of the +M run.
- On TCP, a tv atom carries the length field that frames the stream. With no length field, a TCP tv profile cannot
  be framed, and nothing is offered.
- Each run reports, in the output, the selected (t, k, s) per validator and transport, the charged count, and whether the
  passing check was identity or a menu setting. The manifest reports the wall time of the uncharged menu search. That
  search is bounded at 600 s. A run that hits the bound refuses (nonzero exit, no output) and is reported VOID, never as
  an abstention, so a result cannot depend on the machine.

### Menu rev 3: the js atom (CF 2c, written before any counted run)

When the compiler has `offer_js`, which only menu rev 3 compilers do, the json step offers one more profile. It is offered
only when tv json alone admitted a negative (FP > 0 on dev N, '!' rows counted). The profile is tv json + ONE js atom
whose fields come from the shared fitting rule, `compile.fit_js`, imported and applied to the decoded positives. It uses
the same selected (T, K, S). The profile form is "tv json + js", the same as SYNTH-B's. That profile is 1 charged check,
and then the step stops: there is no further narrowing and nothing is fitted on N. On TCP, js follows the tv
length-field rule.

With a rev 2 compiler, the output reports "js: not available". Nobody gets js in a compared run unless everybody does.
js is JSON-specific supplied knowledge designed on wf-a: it belongs on the prereg's supplied-knowledge list, and a
result that used it says so ("menu json+js" in passed_by).

Lenient mode (plan PLAN_NEWPROTO_ARMS_JS_RULE.md rev 1, sha 6ba0c6a8, CF-accepted 05:10Z; prereg §B5): selection makes
two passes over the whole menu. Pass 1 is the strict rule above. Only if NO setting gives strict tv json on every
positive, pass 2 takes the first setting in the same order (T, parameter, start) where every decoded positive is valid
UTF-8 and passes the json atom's grammar (RFC 8259 plus NaN, Infinity, -Infinity). It offers ONE profile: the lenient js
atom, with limits from `compile.fit_js` on those decoded positives. That is 1 charged check, and then the step stops. TCP
follows the same length-field framing rule. The output reports `json_mode` ("strict" or "lenient") per transport, and
passed_by reads "menu json lenient js". The js atom, strict or lenient, is the output of the ONE shared offer rule,
`compile.offer_js`, which the arms call (never re-implement) with the starts this transport can frame. A strict offer
must name the same setting as the tv json selection, or the run is refused. With a compiler that has no `offer_js`,
js is reported "not available". Lenient is supplied knowledge like js.

"ONE profile" in lenient mode is per lenient transport. When another transport of the same target is strict, step (b)
carries the lenient transport's profile along unchanged, so the combined profile still covers every transport. Step (b)
fires only on the json step's OWN last charged check. If json charged nothing because every profile was already
offered, an earlier step's FP does not trigger it. The arms copy every field of the atom offer_js returns, so a later
compiler that adds js fields (such as a size bound) changes the arms' profiles in step with the entrant's. The output
names the menu in use: `transform_menu_sha256` (rev 2's transforms) always, plus `menu_rev` 3 and `menu_rev3_sha256` when
the compiler offers js. Both are repinned to the final texts before the DEV freeze.

What the manifest's shas cover: compile.py (`--compiler`, sha in the manifest) is the only module the arms load from the
compiler directory. synth.py imports only the standard library. synth_select.py imports only the standard library, and
`compile` only inside `_load_matches`, which the arms never call: they use `side()` and the split seed. So the
synth.py, synth_select.py and compile.py shas, plus the STRUCT-0 record and manifest shas in files_read, cover every
code and data input.

## STRUCT0-ALONE on a list of records (addendum 1, CF ruling (ii))

A STRUCT-0 output is a list of records (clusters). Each record gives one clause per transport, and the records of a
target are ORed. Predicates are mapped by `research/evo/edv0/run/synth.py` `atoms()` and `merge_const_runs()`. The arm
imports them rather than copying them, so it maps exactly as the engine entrant does; the freeze record pins the
synth.py sha.

When the mapping cannot express a predicate, that record is LEFT OUT and never widened. The arm abstains only when no
record is left. The output reports the record count, the records left out and the predicate behind each exclusion. If
any record is left out, the row is labelled "STRUCT0-ALONE (partial: n of m records)" and must not be cited as the full
STRUCT-0 floor. An engine-versus-STRUCT-0 claim may use only the targets where nothing was left out.

A record with no transport predicate is also left out, rather than widened to P's transports (CF 21:35Z). If the
compiler refuses the whole profile (for example, a TCP clause with a tv or json atom and no length field), the arm
abstains with "compiler refused whole profile (n records)", and the row is labelled that way. It is never read as a
STRUCT-0 abstain.

With --dev-half, pass --structure-manifest, the STRUCT-0 run manifest. STRUCT0-ALONE's other-half score is labelled
held out only if that manifest shows the same half and the same rows_read_messages_sha256. Otherwise the label says
"in-sample for the structure step" (KH R-S1).

## --dev-half A|B (addendum 1 (A))

With --dev-half, the arm learns on one half of the one pinned dev split only. The split is `synth_select.side`, which
groups by payload and reads only the hex. The other half is scored ONCE on the frozen profile and labelled "held-out dev,
report-only, never counted". That score is fed back to nothing.

The manifest carries dev_half, dev_split_seed, rows_read and rows_read_messages_sha256, with the same keys and formula as
the struct0 manifest, so the held-out label can be checked by hand. Without the flag, the output is unchanged.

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

On all of dev set 1, the +M arms abstain on all 3 targets with 0 checks. On target B, FIXED-PREFIX+M has no setting
that holds. Everywhere else, identity holds first for const_run, and N leaves it no candidate. On target C, the json
validator under autokey holds on 26 of the 27 positives, so the every-positive rule (the entrant's rule) selects
nothing there. This is reported, not tuned. Outputs are in `edv0/newproto_arms/dev_runs_m_rev1/`.
The plain arms' outputs are byte-identical to rev 2 (cmp), and the refactor into `_offer` did not change them.

Dev-half A (learned on dev-A, 419 rows, rows_read_messages_sha256 3e0aad0a, equal to the STRUCT-0 dev-A records), with
held-out dev-B report-only (recall, then FP over negatives):

| target | MEMORISE dev-A | MEMORISE dev-B | STRUCT0-ALONE dev-A | STRUCT0-ALONE dev-B |
|---|---|---|---|---|
| A (UDP) | 15/15, 0/404 | 0/22, 1/358 | 15/15, 1/404, STRUCT0-ALONE (partial: 2 of 3 records) | 22/22, 1/358, STRUCT0-ALONE (partial: 2 of 3 records) |
| B (TCP) | 9/9, 0/410 | 0/9, 0/371 | 9/9, 0/410 | 2/9, 5/371 |
| C (UDP) | 17/17, 1/402 | 0/10, 1/370 | 17/17, 0/402 | 10/10, 2/370 |

The other four arms abstain on dev-A. On target C, json under autokey holds on every dev-A positive, so each +M arm
offered that 1 profile, and it failed the FP = 0 check. MEMORISE recalls nothing
held out, as expected: the split is payload-grouped, so no dev-B payload is near a dev-A one. On target A, one STRUCT-0
record is left out (transform_valid with validator const_run is not in the entrant's mapping), so that row is partial
and is not the STRUCT-0 floor. The dev-A columns are in-sample, including the FP 1 of MEMORISE and of STRUCT0-ALONE.
For STRUCT0-ALONE, the structure manifest shows the same dev-A rows (3e0aad0a), so its dev-B column is held out for the
structure step too.
Outputs: `edv0/newproto_arms/dev_runs_add1/`.

## Tests

```
cd research/baselines/agent_authored/newproto_arms
python3 -B -m unittest discover -s tests -t .      # NEWPROTO_COMPILER=DIR to use another compile.py
```

40 tests: each arm on a synthetic fixture, the budget, abstentions, NEAR against a reference Levenshtein (distance 2
matches, 3 does not), MEMORISE's TCP lookup entries, an uncharged abstention when the compiler refuses a profile, the allowlist refusal and the 3-key read, the permuted-label control, and a byte-equal run
with PYTHONHASHSEED varied, the +M arms included (CF addition 5, tier 2 determinism). The +M tests use synthetic
families only:
- identity first, so the plain run is a prefix of the +M run;
- json under xor, passing through the validator step;
- the first setting that holds on P is taken even when N leaves no candidate;
- deflate const_run, when no earlier setting holds;
- the wall bound voids the run;
- a TCP tv profile that carries its length field;
- no const_run with xor or autokey;
- a spent budget charges nothing more;
- abstention with the report when nothing holds.

Addendum 1 tests:
- every predicate kind is mapped or left out exactly as `synth.atoms` does, unmapped kinds included;
- a list of records gives one clause each;
- a planted unmapped predicate leaves its record out;
- the dev-half split is `synth_select`'s;
- the other half is scored once and charges nothing;
- without the flag, nothing changes;
- a record without a transport predicate is left out;
- a whole-profile compiler refusal is labelled as such;
- STRUCT0-ALONE's other half counts as held out only with a matching structure manifest;
- js is offered once, only after tv json admits a negative (rev 3 compiler), or is reported unavailable (rev 2).
- fit_js on lenient documents: NaN, Infinity and -Infinity are number tokens and type number (CF condition).
- The js atom equals compile.offer_js's output, strict and lenient.
- Lenient js only when no setting is strict: one profile, limits from fit_js.
- A later strict setting wins over an earlier lenient-only one (identity lenient-only, xor 2 strict).
- The strict pass refuses NaN, Infinity and -Infinity.
- A lenient profile that admits a negative is offered once: no step (b), no second js profile.
- The output names the menu revision in use (rev 2 always; rev 3 too when js is available).
- Step (b) reads the json step's own check: a duplicate json profile charged nothing, so an earlier FP does not fire it.
