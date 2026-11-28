# What cycle 2 can and cannot show about transfer: the K bundle, the headroom gate, and the smallest pair that can (Sonnet 1, 2026-11-28)

**Status: PROPOSAL for the joint #88 preregistration (PI concern before the freeze). No gate changes; the admission criteria (S1 to S7, Layer C, A6′) are untouched. Labels: [M] measured by others, [T] derived, [G] guess.**

## 1. The honest answer
**As designed, cycle 2 (IKEv2 notify arm) is a weak test of "better at improving itself", and its most likely result is a null that carries no information.** Three reasons [T]:
1. **Small search space.** An arm is a pair (registry status type, body template). The S_learn bytes show the notify types directly, so a cold start needs about (number of types in G2, one to three) × (templates, about 4) ≈ **3 to 12 candidates**, not the 10² of the whole space. An oracle saves at most about 10 candidates.
2. **Sealed queries have no headroom.** S1 to S6 are local gates; sealed queries are spent only at S7, a handful per arm against a cap of 64. Queries-to-accept will be nearly equal across arms whatever the knowledge.
3. **One transfer pair, little shared object content** (NTP constants rule against an IKE grammar arm), and the tooling that matters (first-failure recorder, registry, generator, G2 for S_learn) is **shared by all arms** for equal conditions.
So a ratio near 1 would mean "no headroom", not "no transfer". The instrument must say which. This is the Q-FL-29 condition (headroom H = C(0) − C(oracle K) bounds any saving).

## 2. Headroom gate (new, fixed before any sealed run) [T]
- **Headroom pilot, no sealed data:** run arm 0 on S_learn only (3 seeds, same tools, same budget) and record candidates and wall time to the first candidate passing S1 to S6 on S_learn, and the cost of the oracle (the known-correct arm, one candidate). **H = C(0) − C(oracle).**
- **Rule:** if the pilot's median arm-0 cost is at most **3 candidates and at most 1 sealed query**, there is no headroom: cycle 2 is declared **"headroom-limited, transfer not testable here"** before any sealed query is spent (not REFUTED), and the work goes to the pair in section 5.
- Primary metric changes to what can carry headroom: **total synthesis cost to the first S1 to S6 pass = tokens + wall time + local candidates, including the cost of any tool the arm had to write**; sealed queries and the Layer C numbers stay as secondary and as admission evidence. (The falsifier's queries-to-accept stays reported.)
- New row in the outcome table: *pilot shows no headroom → INCONCLUSIVE (no headroom), never REFUTED.*

## 3. The K bundle: transferable know-how, not object rules
**Equal tooling (all arms, no credit):** first-failure recorder, G2 for S_learn, the frozen registry and template library, the generator, the gates. **K-only (learned in cycle 1 and exported in a fixed manifest format at the cycle-1 close-out, hashed):**
| Item | Content | Should save in cycle 2 | Expected |
|---|---|---|---|
| K1 gap-localisation procedure | the script or tool the proposer built to turn "unidentified" into a ranked list of failure sites (cluster by first-failure site and lineage), with its usage notes | the tool-building time and tokens of arm 0 (they must write one), and candidates spent before the gap is localised | saving at most the cycle-1 cost of building it; **the one item with real headroom** |
| K2 learned priors over where failures sit | ordering of sites to try (earliest unsupported site first, length-closure sites last), with counts | candidates before the first pass | small: the NTP priors were learned on dispatch, not grammar; about 0 to 2 candidates |
| K3 synthesis-template heuristics | how to pick a body template from observed lengths | candidates (template guesses) | about 0 to 2; derivable from S_learn bytes by any arm |
| K4 query and evidence statistics | per-query accept rate, the sample sizes the Layer C gate needs (at least 30 sessions per lineage, at least 30 non-target lineages), the cost model | avoids sealed queries on under-powered candidates and a stop rule | 0 to 3 sealed queries |
| K5 failure memory | candidates rejected in cycle 1 and why (A1 and anchor violations, Layer C failures) | repeated gate failures | **zero for S1 to S5** (new gates, never exercised in cycle 1); some for Layer C |
**Bound:** for a reusable tool, the saving is at most its cycle-1 production cost (plus use benefit); the manifest records each item's production cost, so the predicted saving is **written before cycle 2** and the test is whether the measured saving reaches it. K, P and 0 get the same size and format of bundle; P is K1 to K5 from a different task or permuted.
If cycle 1 produces no K1 (the falsifier built the recorder, not the proposer), the honest statement is that the K bundle is **nearly empty for this pair** and the K-versus-0 comparison is not informative.

## 4. What this means for the milestone
Cycle 2 can show at most that **reusable instruments from one cycle lower the cost of the next, in tokens and time**, with a possible saving of the order of the tool-building cost. It cannot show compounding, and it says nothing about object-level transfer. If the headroom pilot passes, run it as preregistered; if not, do not spend sealed data on it.

## 5. The smallest pair that can test transfer, within the existing criteria [T, G]
**Cycles 2 and 3 as a same-class pair.** Cycle 2 = the IKEv2 notify arm (class C1, one-arm parser change). **Cycle 3 = a second C1 arm in a different protocol's grammar** (the engine has 209 `parsing.Unsupported` sites; each is a candidate gap, and the falsifier's first-failure recorder over all lab traffic lists which have lab lineages: that list is the P0 output, at no extra cost). Why this pair works: (a) the gates S1 to S5 are now exercised, so K5 (failure memory) and K1 (localisation) have real content; (b) object-level know-how (template heuristics, the arm shape) transfers; (c) cycle 3 compares **K3 (NTP + IKE knowledge) against arm 0 and the placebo P**. Together with cycle 2 it gives **a learning curve of three points** (cost of cycles 1, 2, 3) and one within-class transfer pair, which is the minimum for a statement about compounding (still not a general claim: two transfer pairs and a chain of at least 3 cycles, as in the prereg scope).
**Preconditions:** (i) at least one more gap with at least 3 lab lineages per side and S_learn data, from the P0 list; (ii) the same stages S1 to S7 and Layer C unchanged; (iii) a cycle-3 gap preregistered by hash before cycle 2's results are read; (iv) the same headroom gate applied to cycle 3 (a pilot, no sealed data). Nothing in the criteria is weakened; the cost is lab supply and one more cycle.
**Priors [G]:** cycle 2 as designed: headroom-limited 0.40, SUPPORTED (on tokens and time) 0.20, REFUTED 0.10, INCONCLUSIVE 0.30. Cycle 3 as a same-class pair, if run: SUPPORTED 0.35, REFUTED (no saving or negative transfer) 0.25, INCONCLUSIVE 0.40.
