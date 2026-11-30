# When host-only refit must succeed, and when borrowing is necessary (theorist, dated note)

**Record.** 2026-11-30 (UTC), written before the key holder releases any pool 11 or 12 total and committed with a prediction (section 5) beyond `predictions/LIB_PREDICTIONS_POOLS_11_12_D.md` (sha256 6f3871bd…). Inputs: Amendment D1 (demo: host mask refit 6 of 9, holdout 6/6; borrowed 5 of 9, holdout 5/7; placebo 0), the MF9 level definitions (L1 new values in known forms; L2 new instances of known relation types; L3 new compositions of known primitives; L4 new relation types), and my released-totals series. **Overlap rule with the math lane:** I give only the identifiability condition and the cost ordering. Sample complexity per refit type, and the p/cost schedule (M12 §4e), are theirs and are cited, not redone. I read no sealed data.

## 1. Setting
The host engine e has rules built from forms f(θ): a skeleton f with a parameter vector θ in a finite set Θ_f (constants, offsets, masks). Its **hypothesis family** is H_host = { f(θ) : f a skeleton occurring in e, θ ∈ Θ_f }, closed under the composition depth the refit operator allows (depth 1 for D3: the host's own blocking atom plus a constant and a low-bit mask). A gap is a target rule c* that disagrees with e on some inputs. The probes P (labelled) are the only evidence.

## 2. When host-only refit must succeed
**Proposition 1 (sufficiency).** Suppose c* ∈ H_host, so c* = f(θ*) for a skeleton at the broken site. Suppose the training probes are *identifying*: every θ ≠ θ* in Θ_f with a consistent-or-equivalent training fit is excluded by at least one training probe, and the operator abstains when it cannot identify one candidate (as D3 does with KMIN 4). Then the refit returns c* on training and, since c* is the only consistent candidate, it also passes any holdout drawn from the same distribution. **Failure then comes only from non-identification, which shows as abstention, not as a wrong fix.** The cost is at most |sites| · |Θ_f| candidate checks. How many probes make a given Θ_f identifying, per refit type, is the math lane's result.
**Proposition 2 (necessity of borrowing).** If c* ∉ H_host, no refit of the host's own skeleton fits the probes; any fix that passes the holdout has to bring a form that is absent from e. That form can come only from another source: another chain's library (borrowing), or invention. Borrowing helps iff some donor skeleton f' has c* ∈ {f'(θ)}. Its cost is at least |sites| · |library| checks, and the library dimension dominates it (RESULTS: the host site prior gave no gain, "the cost is in the library dimension").

## 3. Tie to the learning levels
| Level | Gap | Host-only refit | Borrowing | What else |
|---|---|---|---|---|
| L1 new value in a known form | c* = f(θ*), θ* new | succeeds if identifying (Prop. 1) | not needed | cheapest; constants read off probes |
| L2 new instance of a known relation type | c* = f'(θ) where f' occurs elsewhere IN THE HOST | succeeds, using a skeleton from another rule of the same engine ("host-internal borrowing") | not needed | still host knowledge |
| L3 new composition of known primitives | c* composes host primitives beyond depth 1 | succeeds only if the operator searches to that depth; D3 does not | succeeds if a donor has the composition | search space grows with depth |
| L4 new relation type | no host skeleton or composition fits | impossible (Prop. 2) | succeeds only if a donor holds it | otherwise invention (the M1 level), not covered by A to D |
Two conclusions follow. **(i) Host-only refit is a lower bound on what is knowable without external knowledge**, so D3's cover count is a measure of how much of the gap set lies inside H_host; it says nothing on L4. **(ii) D3 is not "discovery of a new kind of relation"** (Amendment D.7): L1 and L2 and part of L3 only. Mapping the MF9 label of each pool task to D3 cover needs per-task labels, which are not released; a monotone ordering "D3 cover rate L1 > L2 > L3 > L4 = 0" is a conjecture, not testable from totals.

## 4. Cost ordering (what the order of steps should be)
With p_h, c_h the cover probability and cost of the host refit and p_b, c_b those of borrowing, trying the host first has the lower expected cost iff c_h / p_h < c_b / p_b, the p/cost schedule of M12 §4e. Numbers on the released totals: the library step of rev 2.1 (the borrowing family, though not the replace-atom operator itself) evaluates about 4,400 to 5,000 candidates per open task (pools 5 and 6: 370,584 / 74 and 300,206 / 69), which I use as the order of magnitude of a library-dimension search; a host refit tries only the constants and masks of one site, hundreds. Even at p_h = p_b / 3 the host refit goes first. This is the quantitative reason to separate **host-knowledge extraction** from **external-knowledge borrowing** (Lee's priority list).

## 5. A falsifiable prediction for D, beyond the committed file (pools 11 and 12)
The identifiability condition says D3 attempts only tasks whose training false negatives identify one mask (KMIN 4), while the label-shuffled placebo D4 destroys that evidence, so it should abstain much more. Released fields: attempted counts per arm (D.5).
- **P1.** D3 attempted / |F| pooled: median 0.45, 90% interval 0.20 to 0.75 (D3 must abstain on some tasks; P(D3 attempted = |F|) = 0.03).
- **P2.** D4 attempted ≤ 0.5 × D3 attempted: probability 0.80 (demo: placebo attempted 0). Falsified if the placebo attempts more than half as many tasks as the real run, which would mean the masked field is shared across a stage's probes (the D.1 shared-field case), and then the placebo is a weak control.
- **P3.** D2 (borrowed arm) attempts every task of F by definition; D3's `all` / `train` (holdout rate) is at least D2's restricted to F: probability 0.55, as in the committed file.
Scoring in a later commit, with the same table style as for 7/8 and 9/10. If the key holder does not release attempted counts (they are in D.5), P1 and P2 are unscored.

## 6. What would make this wrong
A host family that is wider than assumed (D3 covers tasks I would call L4); non-identifying but unique-by-luck fits that abstain less than expected; KMIN 4 and the three-value limit failing out of sample (they were set on the demo); and counts so small that one task moves a share by 0.1 to 0.3.
