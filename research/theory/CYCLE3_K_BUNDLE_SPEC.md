# Cycle-3 (classic STUN) K bundle: how it is built, and a pre-registered prediction of what can carry over (Sonnet 1, 2026-11-29)

**Status: SPECIFICATION and PREDICTION, frozen by the hash of this commit before any cycle-2 arm result is read (none has been read by the author) and before the cycle-3 space exists. It changes no bar, alpha, lambda, gate or arm of the joint prereg (#88). Labels: [M] measured by others, [T] derived, [G] guess.**

## 1. What goes in, and what is never used
- **Events:** the cycle-1 NTP events (`contracts/falsification/cycle1_events/obs.jsonl`, 18 records, all outside the cycle-2 space, sha256 `b20cf65c…`) and the **cycle-2 events of arm K only**, written by the harness `obs` writer with `rerun_failures` true (so `deterministic` is measured) and `final` on the S1-S6 pass record of the accepted candidate. **Arm 0 and arm P events are never used.**
- **One bundle per seed.** For seed j the bundle is built from the cycle-1 events plus the arm-K cycle-2 events **of seed j alone**. Pooling the seeds would repeat one accepted candidate ten or more times and inflate the evidence by that factor (the shrunk lift would then look confident); one seed is one accumulation, as in the knockout design. Cycle-3 arm K seed j uses K_j; the placebos for seed j are P_j0 to P_j4 (gate: median of the five).
- **Items:** K2, K3 and K5 as in the cycle-2 bundle. **K5 is inert across cycles by construction** (exact texts of the cycle-2 space match nothing in the cycle-3 space) and is exported only for format parity; **K4 is unrepresentable** in `proposer-prior/1`; **K1 is outside the primary** (D-059).

## 2. Spaces, taxonomy, converter
| Input | Value |
|---|---|
| Converter | `theory/prior_export/k_to_prior.py` sha256 `d286ed18…` (frozen) |
| Taxonomy | v1, `taxonomy/taxonomy.json` sha256 `c47380ba…d04138` (cycle-2 and cycle-3 spaces keep v1; no `fam_*` tag) |
| **Source space** (tags the events) | `space_c2/space.json` sha256 `1e6bee80…731a` (2,613 candidates, tags `site=late` on every type, `kind` of the body, `field=length` on every body but none) |
| **Target space** (K5 placebo texts; the space K is used in) | `space_c3/space.json`, **built by the falsifier under the rule of section 3 and frozen with its hash before any cycle-3 arm runs** |
| Driver | `theory/prior_export/cycle3/cycle3_bundles.py build` (sha256 in the decision log): merges cycle-1 and the seed's cycle-2 events, runs `convert` and `verify` per seed, writes a per-seed manifest and one global manifest; self-test passes |
The bundle is built **after** the cycle-2 arm results are published and **before** any cycle-3 arm runs; its manifest hash is recorded first. The K-null checks of the knockout spec (section B there) apply: an empty bundle gives byte-equal order logs, and every tag in the cycle-3 space is in taxonomy v1.

## 3. The cycle-3 space: tag assignment rule (mechanical, by the space's own template)
The falsifier's template library for the `old || added` header clause (`stunDatagram`) is the space. Its grammar is the falsifier's; **its tags must follow these rules**, assigned by the template's own slot definition and never by hand:
1. **Every candidate carries `site=early`** (the header check is the first condition of the validator) and **`reason=Malformed`** (the header failure reason). Cycle 2 carries `site=late` on every candidate, so the two never coincide.
2. **Type-set slot values carry `field=enum`.**
3. **Closure slot:** `field=length` on the exact and aligned closures, **no tag** on "none".
4. **Attribute-policy slot, the body kind:** `kind=list` for the unchanged attribute walk, `kind=no-data` for an empty body, `kind=fixed-length` for a fixed attribute.
5. Size 10 to 100 candidates [G] (the selection record expects about 10 to 50); the true candidate is inside the space.
A tag outside taxonomy v1, or a rule departure, voids the freeze and is a new version with a new record. **The draft grammar used by the toy** (6 type sets × 3 closures × 3 attribute policies = 54 candidates, `prior_export/cycle3/DRAFT_space_c3_RULE_ONLY_NOT_THE_FALSIFIERS.json`) is **not the falsifier's space**; it only sizes the prediction.

## 4. Pre-registered prediction: how much K signal can carry from an IKEv2 notify arm to a STUN header clause
**Structural facts [T].** The only cycle-1 or cycle-2 information the bundle can hold is the **tags of the one accepted cycle-2 candidate** (cycle-1 contributes nothing). Of its tags: `site=late` cannot be learned (every cycle-2 candidate carries it, so its lift is exactly 1) and never occurs in cycle 3 (`site=early`); `reason=` and `field=enum` do not exist in cycle 2 (inert in cycle 3). **Only `kind` (no-data, fixed-length, list; bounded-opaque has no cycle-3 counterpart) and `field=length` can carry.** With one accepted candidate and c = 2 the weights are: kind of the accepted body, between **1.4 and 5.0** (the rarer the kind in the cycle-2 space, the larger), the other kinds below 1, and `field=length` between 0.67 and 1.03 (0.67 if the accepted body had no field tag, that is a body of kind `none`).
**The prediction is the script's output, not a guess.** `prior_export/cycle3/predict_carryover.py --source space_c2.json --target space_c3.json` computes, for **every possible accepted cycle-2 candidate** and **every possible true cycle-3 candidate**, the exact expected-rank ratio of K to arm 0 (Plackett-Luce, lambda 0.5, the converter's shrunk lift). It reads only the two frozen space files. **It is re-run on the falsifier's frozen cycle-3 space before any arm runs and its output is the pre-registered range.** On the draft space:
| Accepted cycle-2 body kind | min | mean | max |
|---|---|---|---|
| bounded-opaque | 0.998 | 1.000 | 1.004 |
| fixed-length | 0.875 | 1.000 | 1.065 |
| list | 0.771 | 1.000 | 1.116 |
| no-data | 0.635 | 1.000 | 1.157 |
Over a uniform accepted candidate and a uniform true candidate: **mean ratio 1.000** (no free lunch: carry-over helps exactly when the kinds happen to agree and hurts when they do not), **P(ratio ≤ 0.70) = 0.009, P(≤ 0.90) = 0.23, P(within 0.98 to 1.02) = 0.31, P(≥ 1.05) = 0.46**. The only ratio below 0.70 is a coincidence of a no-data accepted body and a no-data, closure-free true candidate, which the real STUN fix (a length closure, the unchanged attribute walk) is not expected to be. **The rev of the STUN fix I expect (the old attribute walk, exact closure) sits at ratios 0.77 (accepted list), 1.06 (accepted fixed-length), 1.00 (bounded-opaque) and 1.16 (no-data) [T on the draft space].**
**Stated conclusions [T, G].**
1. **The carry-over from an IKEv2 notify arm to a STUN header clause is about zero on average and signed by coincidence; the bar of the joint file (ratio at most 0.70 against both arm 0 and P) is out of reach of this mechanism** on any plausible pair of accepted candidate and true candidate; the best plausible case is about 0.77.
2. **Negative transfer is the more likely signed outcome** than gain (P(≥ 1.05) 0.46 against P(≤ 0.90) 0.23), bounded by lambda 0.5 at 2.0.
3. K against P is also near zero: the placebo permutes the same weights, so its expected ratio is also near 1 and the difference is noise around 0.
**Revised priors for the cycle-3 primary test [G]** (replace the 0.30 of D-066 and D-060): SUPPORTED **0.03**, REFUTED (no transfer, ratio 0.9 to 1.05) **0.45**, NEGATIVE TRANSFER (K worse than arm 0 by at least 5 %) **0.17**, INCONCLUSIVE (headroom-limited pilot) **0.35**.
**What would falsify the prediction:** an observed cycle-3 K to arm 0 ratio **outside the script's [min, max]** for the actual accepted candidate and the actual true candidate (same units, expected rank versus measured median) means a mechanism error or a leak, **VOID** until explained. A ratio inside the range is not evidence for or against learning to learn: it is what the two spaces' tag overlap allows.

## 5. What this means for the program, said plainly
The cycle-2 to cycle-3 chain is **a measurement of the converter on one event**, not a test of cumulative learning; the knockout study (or a richer substrate) is the only design with many cycles on a regularity that exists, and it is stalled on D0's code structure (D-077). **Nothing here changes any criterion**; it tells the PI, before the arms run, that a SUPPORTED result at cycle 3 is predicted to be about a 3 % event, so a "no effect" outcome is the expected one and should not be read as a failure of the system.

## 6. Freeze
Frozen by the hash of this commit (recorded in the decision log). The falsifier may add stricter conditions, never looser; the converter, taxonomy and source space are pinned by hash above; the target space and the cycle-2 events enter by hash when they exist. **No cycle-2 arm result was read in writing this.**
