# Opus 6 - Insufficiency detection, capability diagnosis, conflict-guided feature invention

Status: FINAL (11:28 UTC). v1 = first run (results.json); v2 = with minimal-pair + CEGAR-refit fixes (results_v2.json). Headline numbers are v2. Everything deterministic; stdlib only; seeded task generation only (learner/engine has no randomness except a seeded verification-input generator).
Reproduce: `python3 insuff.py > run_log.txt; python3 analyze.py > analysis.txt` (21 s) and `python3 gametree.py 40 > gametree_log.txt` (~2 min, writes gametree_results.json).

## Definitions (what is implemented in insuff.py)
- Input substrate: domain A = byte strings, length 4..8, bytes 0..255; domain B = rows of 6 ints in 0..15.
- Language L: A = {len, at0, at1}; B = {at0, at1}. Rule grammar: decision lists (DL) over single-feature guards `f<c`, `f==c`; constants restricted to sample cut points / values occurring >=2 times (this restriction is part of the grammar; certificates are relative to it).
- SUPPLIED substrate meta-grammar (log2 size of slice: A 252 features = 7.98 bits, B 135 = 7.08 bits): at(o), last (length-relative x[len-1]), be16(o), mask(o,c), shr(o,s), fsum, fxor, binary lt/xor/add/sub/eq over position pairs. Not in substrate: weighted checksum `wsum`, `prodmix` (memorization traps).
- Classifier verdicts and exactly what each certificate proves:
  - EXPRESSIVE (conflict certificate): two inputs with identical L-vector and different trusted outcomes (supplied labels or charged oracle answers). PROVES: no function of the L-features in ANY rule grammar fits (bound-free), given outcomes are trusted.
  - EXPRESSIVE (greedy-UNSAT certificate): Rivest's greedy DL procedure fails. PROVES (Rivest 1987 completeness): no DL of any length over the L-guard set fits; relative to the guard set only.
  - BUDGET: no DL of length <= 2 (the enumeration bound) fits, no conflict found within the probe budget (28 queries), but greedy finds a longer DL. PROVES a consistent L-rule exists beyond the bound. Distinguished from EXPRESSIVE because DL-existence is decidable in polynomial time; CANNOT be told apart when (i) the grammar has no polynomial existence test (conjunctions/arithmetic guards: existence is NP-hard) or (ii) the hidden dependence is invisible to the probe budget (game-tree lower bound below: an adversary can hide it until 2^(k+1) queries).
  - NON_IDENTIFICATION: >=2 minimal-length consistent DLs disagree on a fixed 200-input unlabeled probe pool; resolved by charged queries on the maximally splitting input.
  - SUFFICIENT: unique minimal consistent DL on the pool.
- Diagnosis: difference sets of conflict pairs, in absolute and length-relative coordinates; minimum hitting set H; candidate features from the meta-grammar restricted to H (atoms, masks, shifts, be16, pairs inside H, pairs H x other, folds) in size order; candidate must (1) remove all conflicts on all labeled data, (2) admit a DL of length <= 2 that uses it.
- Verification (lawful charged queries): fresh seeded inputs; vary ONLY the positions read by f (L-vector held fixed) until the rule predicts a 0/1 split; query both; one failed prediction refutes; retain after 3 confirmed pairs.
- Rejection rule: no feature retained unless it makes >=3 confirmed fresh predicted label flips with 0 failures. A `shared_witness` flag (all conflict pairs share one input) marks single exceptions.
- Budget: <= 64 charged queries per task (EDv0 budget); observed max 36.

## Results (48 tasks: 24 per domain; 24 hidden targets use a feature outside L, 24 inside L)
Confusion (truth -> verdict), results.json / analysis.txt:
| truth | verdict | n |
|---|---|---|
| EXPRESSIVE (out-L, 24) | EXPRESSIVE | 24 |
| SUFFICIENT/NON_ID (in-L depth<=2, 14) | SUFFICIENT | 14 |
| BUDGET (in-L depth-3 DL, 6) | BUDGET | 5 |
| BUDGET | SUFFICIENT | 1 (a length-<=2 DL fits the 64-sample; sample does not force depth 3) |
| EXCEPTION (in-L + 1 flipped label, 4) | EXPRESSIVE | 4 (correct at data level: labels truly conflict) |
- EXPERIMENTALLY SUPPORTED: classifier 47/48 matches the designed truth class; 0 false EXPRESSIVE on in-L tasks without exceptions.
- NON_IDENTIFICATION never fired (minimal rules agreed on the probe pool in all tasks): class not exercised (OPEN).
- Feature reconstruction on 20 non-trap out-L tasks: exact canonical equality to hidden feature 12/20 (EXPERIMENTALLY SUPPORTED); feature equal on 3000 test inputs 12/20; 5 more retained features are behaviourally near-equivalent reformulations (mask(3,0x80)==0 vs at3<128; be16(4) vs at4; at2 vs be16(2)); rule test accuracy mean 0.940 (10/20 exactly 1.000). Baselines on the same 20: B2 lookup 0.616, B3 decision tree over L 0.609.
- Includes: length-relative feature `last` reconstructed exactly (1/1) from the relative-coordinate hitting set; relational lt(2,3) (A,B) and add(2,4) (B) reconstructed exactly (3/4 relational); xor(2,4) refuted (see failures).
- Rejection rule: 0/4 traps and 0/4 exception tasks retained a feature (8/8 correct rejections). In 2 A-exception tasks the fitting candidate fsum was REFUTED by verification (0 confirmed); in the rest no candidate fitted. shared_witness = True in 4/4 exception tasks, False in 24/24 out-L tasks (EXPERIMENTALLY SUPPORTED as a separating signal on this suite). 5 retained features out of 17 are not the hidden feature (spurious-but-behaviourally-close).
- Costs: total charged queries 532 over 48 tasks (out-L mean 15.5, of which probe 10.5; max 36 <= 64). Guided diagnosis fit-checked 454 candidate features over 24 out-L tasks, 21 reached verification. Rule-grammar candidates evaluated 3.82M, feature evaluations 26.6M (all tasks, including baselines' fit checks are separate).
- B1 blind size-ordered enumeration: with the same candidate budget as guided fit-checks: 9/24 correct; with unlimited enumeration (first fitting feature, passive sample only, 0 queries): 17/24 correct after 1143 fit-checks (per task up to 252 = whole slice). FALSIFIED (on this small substrate): "conflict guidance beats blind enumeration at identification". Guided used 454 fit-checks (2.5x fewer) and queries, but blind-unlimited identified more exact features (17 vs 12) because our verification step refutes correct features whose fitted threshold is wrong. The advantage of guidance scales with log2|slice| (7-8 bits here); not demonstrated at scale.


## v2 (fixes for failures 1 and 2 implemented and rerun: `python3 insuff.py --v2 > run_log_v2.txt; python3 analyze.py results_v2.json > analysis_v2.txt`)
- Added (i) delta-debugging minimal pairs: each conflict pair is reduced by binary search along the monotone path x -> x' (intermediate inputs keep the L-vector; ceil(log2|diff|) charged queries per pair) so the hitting set is computed over single-position differences; (ii) CEGAR inner loop: a refuting verification query is added to the labeled data and the constant is refit (max 2 refits; 3 fresh confirmations required after each refit) before the feature is discarded.
- Confusion matrix unchanged (47/48).
- Feature reconstruction, 20 non-trap out-L tasks: exact canonical equality 17/20 (v1 12/20) - EXPERIMENTALLY SUPPORTED. out_atom 10/10, relational 4/4 (lt(2,3) x2, xor(2,4), add(2,4)), length-relative `last` 1/1, mixed 2/2. Misses: be16(2) -> at(2) (high byte dominates threshold; acc 0.982), mask(3,0x80)==0 -> at(3)<128 and mask(3,8)==0 -> at(3)<8 (semantically equivalent RULES, different feature; tie broken by size order).
- Rule test accuracy (3000 lawful inputs, labels never shown to learner) mean 0.992 (12/20 exactly 1.000) vs B2 lookup 0.616, B3 tree over L 0.609, B1 blind-with-same-budget 7/20 correct features (B1 unlimited 17/24 counting first fit over the whole slice, up to 252 fit-checks per task).
- Retained 20 features, 17 exact, 3 equivalent/near-equivalent reformulations; 0 retained on 4 exception + 4 trap tasks (8/8 rejections hold).
- Costs v2: queries out-L mean 19.1, max 36 (<= 64); total 623 over 48 tasks; guided fit-checks 434 (vs 1143 blind-unlimited), 20 candidates reached verification, 3 refits used.
- Guided vs blind (honest): blind size-ordered enumeration reaches the same features on this tiny slice (7-8 bits) with 0 queries; guided uses 2.6x fewer fit-checks but spends ~19 queries; the gap should grow with log2|slice| (CONJECTURED, not tested at scale).
- Failure 5 (found in v2 first pass, FIXED in final v2): after a rejected expansion the fallback was the greedy long DL (exception-task acc 0.60-0.68). Final v2 fallback = minimum-violation length-1 L-rule + explicit exception patch: exception tasks acc 0.994/0.982/1.000/1.000 (= B3). The min-violation count is a clean separator: exactly 1 violation in 4/4 exception tasks vs 10/18/29/28 in the 4 trap tasks (EXPERIMENTALLY SUPPORTED, n=8); combined with shared_witness it identifies single exceptions without inventing a feature.
- Open: on BUDGET tasks the greedy long DL generalizes poorly (acc 0.69-0.90 vs B3 0.79-1.00): the verdict is right, the fallback learner is weak (no Occam pressure in Rivest greedy).

## Failures with exact diagnosis (v1; 1 and 2 fixed in v2)
1. Refutation attaches to (feature, constant) not feature (tasks 14, 20, 21): correct at(4), xor(2,4), at(3) got 1-2 confirmed predictions then one failure, because the DL threshold fitted on the sample is a tight bound (the same tight-vs-true bound problem as EDv0's 249 repairs). Fix (not implemented): CEGAR inner loop - add the refuting query as a labeled example and refit the constant before discarding the feature.
2. Passive conflict pairs are non-minimal (tasks 37, 39, B domain): B has 256 L-vectors so the 64-sample already has >=4 passive conflicts; their difference sets are nearly all hidden positions, the minimum hitting set is not unique ({2} chosen by index), and active minimal-pair probing was skipped. Fix: delta-debugging between the two conflicting inputs (binary search over the difference set, ~log2|diff| charged queries) to obtain minimal distinguishing projections before the hitting set.
3. Two-simultaneous-component features: xor(2,4) needs both positions; conflicts implicated both and candidate was generated, but failure 1 killed it. Features needing a component never moved by single-position probes (e.g., a constant mask) are found only via the H x other-position pass.
4. BUDGET vs SUFFICIENT: 1/6 depth-3 tasks fit by a depth-2 rule on the sample (a sample-size issue, not a classifier bug).

## (e) Exact game-tree results (gametree_results.json), adaptive lawful queries, worst case
Class: f(x)=g(v, z) with v = k visible bits, z = h_j ('bit') or h_i xor h_j ('par') over m=n-k hidden bits, g essential in z.
| n,k,m kind | certify | identify | both |
|---|---|---|---|
| 2,1,1 bit | 4 | 0 | 4 |
| 3,1,2 bit | 4 | 4 | 5 |
| 3,2,1 bit | 8 | 0 | 8 |
| 4,1,3 bit | 4 | 5 | 5 |
| 4,2,2 bit | 8 | 8 | 9 |
| 5,1,4 bit | 4 | 5 | 6 |
| 3,1,2 par | 4 | 0 | 4 |
| 4,1,3 par | 6 | 5 | 6 |
| 4,2,2 par | 8 | 0 | 8 |
| 5,1,4 par | 6 | 6 | 7 |
| 5,2,3 par | 12 | 9 | 12 |
(4,3,1 bit timed out at 40 s.)
- PROVED: certify(bit) = 2^(k+1) for all m >= 1. Upper: query (v,0^m),(v,1^m) for each v (if f depends on h_j at v these differ). Lower: adversary answers 0 everywhere; while some v has <= 1 query it can still declare f(v,.) = h_j or not-h_j matching that answer, so no conflict is forced before every v has 2 queries.
- PROVED (matches all 5 exhaustive parity cases): certify(par) = 2^k (1 + ceil(log2 m)) for m >= 2. Upper: at each v query h_0 = 0^m and, for t = 1..ceil(log2 m), h_t with h_t[i] = bit t of a distinct code c_i; pair {i,j} has c_i != c_j so some h_t flips exactly one of them -> parity differs. Lower: if at some v two columns i,j of the difference matrix (h_t xor h_0) coincide, all queried patterns at v have equal h_i xor h_j, so the adversary can answer 0 everywhere and still realise f(v,h) = h_i xor h_j xor a (essential, consistent); distinct columns need q-1 >= ceil(log2 m) at every v.
- CONJECTURED (fits all 6 bit cases): both(bit) = 2^(k+1) + floor(log2 m).
- Consequence: certification cost is exponential in the number of L-visible bits k when the hidden dependence may be confined to one visible context; this is why passive samples + random probes are the practical regime and why BUDGET vs EXPRESSIVE is not decidable within a fixed probe budget in the worst case.

## Supplied vs acquired knowledge
| item | status |
|---|---|
| substrate meta-grammar (feature constructors, 135-252 features) | SUPPLIED |
| rule grammar (DL over single-feature guards), bounds (len<=2) | SUPPLIED |
| labels on 64 samples; oracle answers | SUPPLIED (trusted labels) / charged queries |
| conflict pairs, implicated positions, coordinate system (abs vs length-relative) | ACQUIRED (from data + queries) |
| the new feature and its rule | ACQUIRED (selected from supplied grammar: 12/20 exact) |
| decision to retain / reject | ACQUIRED via verification queries |
Information budget: guided search used log2(27..137)=4.8..7.1 bits of slice vs blind 7.1..8.0 bits; conflicts used per task 4-8, queries 0-36.

## Prior art and novelty
Closest: CEGAR / Craig-interpolation predicate discovery (Clarke et al. 2000; Henzinger-Jhala-Majumdar-McMillan 2004) - our conflict set is the spurious-counterexample analogue and the hitting set a crude interpolant; constructive induction (Michalski; Matheus & Rendell 1989); Utgoff's shift of bias (1986); ILP predicate invention (Muggleton & Buntine 1988 CIGOL; Kramer 1995; Cropper & Muggleton Metagol); Rivest decision lists (1987); delta debugging (Zeller 2002) for minimal pairs. No novelty claimed beyond the specific combination and the exact small-case query complexities (not verified against literature; related to junta-learning and relevant-variable identification query bounds).

## Files
insuff.py, analyze.py, gametree.py, results.json, run_log.txt, analysis.txt, results_v2.json, run_log_v2.txt, analysis_v2.txt, gametree_log.txt, gametree_results.json, REPORT.md
