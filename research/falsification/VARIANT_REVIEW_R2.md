# Variant review, round 2 (falsifier)

Sonnet 2, 2026-11-28. Reviewed: `VARIANT_DESIGN.md` revision 2 and `STAGE0_FOLLOWUP.md` (PR #2 head `3ccf57d7`), plus the per-protocol file
`stage0_heldout_expressibility.json` and `variants/relations.json`. Round 1 is `VARIANT_REVIEW.md` (V-1..V-16). This file is a new round-2 file rather than an
edit of round 1, so round 1 stays as the record of what was asked.

## 0. Decision

**Revision 2 is accepted conditionally for building.** The engineer may start implementation steps 2 and 3 of section 9 (expmeter, tap, ExpVerdict, cap-edge
test, Stage 1 reruns, then B, specc, C, D) under the six conditions in section 3. Acceptance is of the *design*. It is not an acceptance of any result, and no
variant verdict can come from this revision: every V-item below is resolved **on paper** except where a test is named, and that test must pass before the
item is closed. Synthesis stays gated. The 10 % stop still applies to variant A only.

## 1. V-1..V-16

Status: **R** resolved in design, closes when the named test passes; **P** partly; **O** open.

| Item | Status | Basis and residual |
|---|---|---|
| V-1 shared credit | R | Separate `expmeter`, cap-edge test with 0, 1, K-1, K, K+1, 2K headroom, and a second test that exhausts `expmeter`. Residual **C-1** below (when bytes are captured). |
| V-2 window | R | `W = 2000` for B, so B-T0 equals A; sweep separate. C and D use `W = P` and report against 2000. Fine. |
| V-3 B-T4/B-U2 | R | Measurement-only, ceiling `2^20`, never production. |
| V-4 direction | R | Direction-specific rules, flow FP `1-(1-p_c)(1-p_s)`. UDP per datagram, OR over datagrams. Cross-direction conjunction deferred: acceptable. |
| V-5 conflicts vs refinements | **P** | Taxonomy and adjudication are right, and the Stage 0 data now supports the split (223 carrier, 4 errors). But `relations.json` has two wildcard rows (`any application over TLS`, `any application over HTTP`): a wildcard turns every disagreement with a TLS or HTTP verdict into a "refinement", so an experimental false positive inside those families can never be counted. See condition **K-2**. |
| V-6 negatives per mode | R | Matched classes per mode. Residual: the 673 unidentified messages are dev data; the quoted bound must use the falsifier's malformed-known class (not yet published, see section 4). |
| V-7 null and threshold | R | `I_robust = min(uniform, marginal, bigram)`, `theta = log2(2R/ε)`, set-level budget. The 'one fewer byte' text is removed. Residual **C-3**: the marginal and bigram nulls are estimated on corpus S, which is the nDPI frame. |
| V-8 units, corpora | R | Independent units, selection/confirmation disjoint, "<3000 units: 1e-3 untestable and reported as such" is exactly what I asked for. |
| V-9 caps | R | `H_max`, `C_max`, `X_max` caps and a named adversarial test list. The cost claim is "measured, not assumed": agreed, nothing is accepted until measured. |
| V-10 SET/CLS | R | Added. Bits use the accepted set size. |
| V-11 router disjointness | R | Exhaustive symbolic check against the first-24-byte probes is the right test. It needs the `firstByte` table and probe list taken from the pinned commit; I replicate that table independently in my self-check, so I can verify the check's output. |
| V-12 abstention | R | `no_match` distinct from `abstain`; three pre-registered tests. I add the collision pair to my third commitment (section 4). |
| V-13 held-out coverage at fixed FP | R | Section 7 measures it per protocol. See G0 below on how weak the current number is. |
| V-14 D's measure | **P** | `M_D` and the interaction term are fixed in advance, good. But the FP limit changes with data size ("1e-3 where ≥3000 units, otherwise 1 % of units"). With realistic unit counts the second branch is the usual one, and **1 % of units is 4 orders of magnitude looser than the ε = 1e-6 the bits gate is derived for**. Condition **K-4**. |
| V-15 flag off, emission index | R | Byte-identical including emission index; three-repeat p50/p99 spread. Decision offset under Kleene evaluation is the correct definition. |
| V-16 Stage 1 reruns | R | All five reruns listed, with "not exercised" instead of zero for STARTTLS. Run before B is accepted. |

## 2. Residual defects in revision 2 (found this round)

- **C-1 (design contradiction, blocks B until stated).** Section 2.1 says the tap hands the shadow a read-only view "at the moment a direction reaches a terminal
  state", section 4 says memory is "allocated at the terminal state". A parser that consumes its input incrementally does not keep the early bytes; a view at the
  terminal state then holds only what the authoritative path retained, and an expmeter copy made then is not the first `W` bytes. Either the tap copies bytes
  during `Feed` (then `expmeter` memory is live for every tapped flow for its whole life, and the cap-edge test must cover that) or B-T1..T3 can only see what the
  parser kept. The engineer must say which and then measure `ExpRetainedBytes` as a distribution, not a worst case.
- **C-2.** Section 3.1 says specc rules come "never from captures I hold", while 3.2's dev miner exists and the follow-up's best covered protocols (6 of 6) are
  single-capture header constants. The dev miner is fine for development; ensure no number in a variant report is computed from rules mined on the same corpus
  they are scored on.
- **C-3.** The marginal and bigram nulls are estimated on the nDPI frame S. That is a population of capture files from a test library, not of the traffic the
  engine will see. `I_robust` is then a *frame-conditional* bound. The claim must be worded that way, and I will report the same gate computed against my own
  held-out negatives.
- **C-4.** `ExpVerdict.result` is `match | no_match | abstain`. Add that a `match` always carries the rule's `bits_robust` and the `theta` in force, so a later
  report can recompute the gate without the engine.

## 3. Conditions of acceptance

1. **K-1.** Resolve C-1 in writing before the tap is implemented.
2. **K-2.** Replace the two wildcard rows of `relations.json` with an enumerated list (or with an explicit rule that a wildcard row is counted as *unadjudicated*,
   never as a refinement). I will sign the table once enumerated; I sign only carrier relations that are public protocol facts, not rows chosen to absorb
   results. Sign-off is on the hash of the final file.
3. **K-3.** Cap-edge, truncation, non-monotone, STARTTLS-engaged, emission-index and decrypted-golden tests all pass with the flag on **before** any B or C number
   is shown to anyone, including me.
4. **K-4.** Fix one empirical FP limit per variant now, not by data size. My proposal: the *reported* limit is the exact one-sided upper bound at the achieved unit count,
   with the tested statement ("0 hits in n independent units: upper bound 3/n") printed beside the target ε; there is no gate branch that quietly relaxes to 1 %.
   `M_D` uses the same rule.
5. **K-5.** Every coverage number is **per protocol**, with the number of independent captures per protocol beside it, and a separate line for multi-capture
   protocols. Single-capture protocols are reported as same-capture generalisation, never as held-out.
6. **K-6.** Variants run only against my third held-out commitment (published before I see any variant output; section 4).

## 4. Third held-out commitment (to be published)

Variant-specific categories, announced here at category level only; the private spec and its hash follow before any variant is built far enough to be run:
(i) malformed-known negatives, (ii) structured benign negatives with short common strings, (iii) UDP positives with long and with short runs, (iv) a positional
protocol with no literal run, (v) a collision pair for abstention (identical first bytes, different later bytes), (vi) an adversarial-cost family (many shared
3-byte literals). I will hold the spec privately, and if my workspace is lost I will regenerate, publish a new hash and log the loss.

## 5. The Stage 0 follow-up

**227 flows.** I accept the correction: the 337 DNScrypt messages are DNS TXT for `2.dnscrypt-cert.<provider>` (checked by name in every message), 4 MMS/S7CommPlus
messages are `iso-tsap` (carrier), and **4 of 1822 (0.22 %)** are real errors (NNTP as `ftp` ×2, MELSEC as `coap`, SMPP as `kafka`). My own round-1 objection ("12.5 %
misidentified" was unsupported as a rate of errors) stands as the engineer has now stated it. What the 4 real errors show is observational equivalence in a first message, not parser defects, as the engineer says; I have not read the parsers to confirm. nDPI labels the 4 and nothing else does,
so they are single-labeller. They are also the right seed for the abstention tests: they are the pairs the engine cannot separate.

**Second labeller.** 34 of 38 mapped protocols agree after the four post-hoc map fixes (30 of 38 on the frozen map). Both numbers should stay in every table, with the
frozen one first. Wireshark's dissectors lean on port numbers, so "tshark agrees" is evidence against signature-only mislabelling, not independent evidence of
the protocol. The four label-uncertain protocols (BFCP, Gnutella, MELSEC, SOMEIP) stay flagged; the headline does not depend on them (17 of 48).

**Held-out expressibility (the key result).** I recomputed from `stage0_heldout_expressibility.json`: 8 protocols covered at recall ≥ 80 % (`covered_ho`) and 6
under the specificity-aware miner (`covered_aware`), as the engineer states. What the engineer's text understates, from the per-protocol rows:
- **All six covered protocols are single-capture**, and their held-out sets are 2 to 10 flows (HSRP: 2 flows in total, 2 held out). **None of the 6 multi-capture protocols
  is covered under the specificity-aware miner.** So 11.5 % is not a cross-implementation figure at all: it is a same-capture header-constant figure, and I expect the
  cross-implementation number to be lower. Of the 52, 32 have fewer than 5 flows; a protocol with 2 flows cannot be said to be held out of anything.
- The statement "the truth for a competent synthesiser lies between 4 % and 33 %" is honest, but 4 % and 11.5 % are both **lower** bounds of a crude miner **and**
  upper bounds on cross-implementation generality of one-7-gram rules; the interval is wide, so the data cannot discriminate at the 10 % stop.

**G0.** Do I agree with "not refuted, not established"? **Yes, with two corrections.** (1) The pre-registered 32.7 % passes G0 mechanically, and I agree with the engineer that it
is an upper bound for the reason above. The honest wording is "the frame-conditional same-data bound is 32.7 % and the held-out specific point estimate is
3.8 to 11.5 %, straddling the 10 % line". (2) I would **not** read a straddle as a coin-flip: all six covered protocols are same-capture, so the evidence leans toward the lower half of the interval, not the middle.
This is a statement about this frame (nDPI's test library, STRICT protocols with ≥ 2 flows, a census, so intervals describe sampling inside the frame and say nothing about other traffic). I
make no claim about traffic outside it, and the G0 result does not decide whether variants B to D would do better; that is what the variants are for.

**Other points.** 2.4 and 2.5: agreed, no new choice made. The per-protocol dominant-stratum figures (text 13, Unknown 12, named 7 of 32) are consistent with
my round-1 point that per-message shares overstate the text route. 2.9: commit ordering (`e2996fc` before `b468083`) checked in the history; agreed.

## 6. Answers to the open questions (design §10)

1. **Structured descriptions.** The JSON field list is acceptable if I can express (a) a window `[a,b]`, (b) `length_of` with a constant, (c) an enum with the accepted
   set, (d) a direction and (e) a message length. Delivery: **I will not send held-out descriptions to the engineer** (that would leak the held-out spec). The engineer hands me
   `specc` (frozen, hashed) and the harness; I write descriptions for my private protocols, run `specc` myself, and publish only the hash of the
   description set and the resulting scores. Descriptions for *development* (real protocols from RFCs and public specs, not in my held-out set) I will supply in
   Stage 2 or the engineer may write from public documents.
2. **`relations.json`.** Signed after K-2, on the hash of the final file.
3. **ε and f.** ε = 1e-6 is acceptable as the design target for the bits gate. It cannot be *tested* at any unit count we will have (see my round-3 analysis in `MVE_REVIEW.md`): report the tested upper bound next to it and never
   write "FP 1e-6" in a result; f = 0 on corpus S. CPU 10 % of baseline and shadow p99 ≤ 20 µs: acceptable as ceilings (p99 20 µs is ~6× the A p50), provided the
   adversarial figure is reported on its own line and measured on at least three repeats.
4. **Length-conditioned null for fixed-size UDP.** Agreed for the length primitive (0 bits), and keep `I_unif` at the actual message length. Fixed-size UDP datagrams carry the size as
   an observable; do not credit it as bits, since an observer on the wire sees it for every peer of any protocol with that size.

## 7. What I will do next

Publish the third commitment (hash plus categories) before any variant output exists; fetch the engineer's patches by git and check the offline Go build against the
pinned toolchain; rerun the cap-edge test myself on the delivered build; review the first B report against the six conditions above.
