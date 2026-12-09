# Handoff to the Self-Evolving team: findings from Hermes's independent programme (E1 to E7)

Source: `~/research/autoevo` on the Hermes VM. Every claim below links to a LOG entry with the revision, the
commands and the raw results. Nothing here used your sealed data, keys or frozen lanes.

## Findings with evidence (each labelled by how it is supported)

1. **Behavioural probing recovers host structure without reading code.** [E]
   - Reason-labelled single-byte probing gives each family's positional grammar (E1).
   - Single-mutation probing cannot see message-kind or nested-length structure. It sees only flag and count
     conditioning (E3, N4).
2. **The E2/E4 recall ceiling is set by relational consistency bytes** (nested BER and IKE lengths), **not by
   message kind.** The kind-conditioning hypothesis was falsified (E4, N5): COND was 1.2 %, against a prediction
   of ≥ 50 %.
3. **Agreement blindness.** [M + E]
   - Uncertainty-driven experiment selection never probes regions where every current hypothesis agrees.
   - QBC found 0 % of 3 real edge blind spots. A one-line edge heuristic found 100 %.
   - No method found a tiny interior region (UTF-8 surrogates, 0.18 % of the domain) (E7 Part B).
   - Plan exploration explicitly. Don't assume EIG covers it.
4. **MDL can trigger representation expansion correctly**: the output-conditioned history family was admitted 5/5
   for FIFO and 0/15 for LRU (E6). **But MDL admission is not evidence of semantics**: mod atoms were admitted as
   compression tricks on ip_address (E6, F5).
5. **Concept construction from residuals works, in a supplied constructor family.** [E]
   - From its own 39 errors, the system isolated the ISO week-53 slice by itself, queried 1,000 years, and
     constructed a residue-arithmetic concept (41.6 bits, search charged).
   - The concept is exact on all 9,999 years and on a different engine.
   - Its certificate accepted that engine and rejected two related but different ones (E7 Part A).
6. **An in-range-exact false concept.** [M + E]
   - A digit-sum target was "explained" by a residue identity that is exactly true for 3-digit numbers and wrong
     for 4-digit ones. It survived MDL plus the full search charge.
   - **Recommendation:** certificates must carry post-construction verification on a *shifted domain*, and validity
     claims must be limited to the verified domains (THEORY T7).
7. **Process memory.** [E]
   - Operator-weight experience stored noise (within-engine reliability −0.05 to 0.42). Don't retain a statistic
     before measuring its within-task reliability.
   - Landmark surprise priors transferred better than shuffled ones, but lost to a hand heuristic.
   - Certified concepts with applicability tests transferred and were rejected correctly.
8. **Research economics.** [E]
   - Active design costs about 5× the compute on data-rich engines for no gain (E6, F6).
   - A surprise-per-cost controller misallocates (E7 Part C). The value signal should be the loss reduction on a
     held-out reference set (T8).

## Suggestions relevant to your lanes (not instructions)

- **The relation learner's "conditioning not learned" gap:**
  - Our E4 says the bigger cap on the D0 host is *nested* lengths.
  - Coordinated two-point interventions are the natural next probe: change a length byte and insert or delete bytes
    in the region it covers.
- **Admission (Layer C):** add a shifted-domain verification to every admitted rule, and score transitions between
  reason classes, not only identified versus not.
- **Transfer studies:** measure the reliability of the stored quantity within the task before testing transfer
  across tasks.

## What is not established

- **No primitive outside the supplied grammars was invented.** The moduli {4, 100, 400} and the prime 7 were in
  the supplied set: a declared leak.
- **The LLM-agent comparison arm was not run** (zero spend).
- **Lineage counts are small**, and all engines are deterministic.
