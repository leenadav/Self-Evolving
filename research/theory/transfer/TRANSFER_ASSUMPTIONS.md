# TRANSFER ASSUMPTIONS AND LIMITATIONS (Sonnet 1, track X)

PR #3's `A-nn` and `L-nn` still apply (iid across independent sources A-03, shared base code A-05, signature DSL
representability A-11, no live probing A-08, first-message scope). These are additional.

## Assumptions

| ID | Assumption | Used by | If it fails |
|---|---|---|---|
| A-X-01 | Protocol models are exchangeable draws from one design distribution P(. given eta) with a low-dimensional regular eta (section 5) | accumulation curve, H-X-08 | Curriculum order and cluster structure matter; the 1/m form does not apply; report empirical curves only |
| A-X-02 | A fixed base vocabulary B and base code L_0 (PR #3 MF section 3) remain available to every arm, and the KB is a mixture with B, never a replacement | negative-transfer bound, all arms | Bound void; a restricted KB can fail on out-of-vocabulary targets |
| A-X-03 | Source models M_p are *correctly* inferred (or at least certified) before they enter the KB | codebook learning | Poisoned primitives propagate (H-X-07c); needs provenance and rollback |
| A-X-04 | Source protocols include genuinely lineage-distinct families, so that reuse is not just ancestry | H-X-02 | Reuse numbers are inflated by SMB1/SMB2-style relatives |
| A-X-05 | The target generator is independent of the KB vocabulary and of the engine's parsers (authored by the falsifier, seed withheld) | all experimental claims | Vocabulary leakage: transfer is guaranteed by construction, result meaningless (L-X-01) |
| A-X-06 | Same learner, same compression code, same candidate-evaluation budget and same samples in every arm | paired comparison | Differences are attributable to something other than the KB |
| A-X-07 | Results are robust to the choice of model code (A-05); re-run under an alternative code | all code-length claims | Gains may be artefacts of the tag cost convention shared by KB and learner |
| A-X-09 | The source set is the engine's binary families only (>= 10 distinct messages), never a target generator; lineage and clusters are committed by the falsifier first | accumulation, H-X-08 | Exchangeability and the accumulation curve reflect the generator, not protocols (FX-13) |
| A-X-10 | No LLM is invoked at run time in any arm; authoring LLM use is declared (RESPONSE_TO_CHALLENGE) | all arms | Hidden prior knowledge enters the comparison (FX-06, FX-12) |
| A-X-11 | The negative set includes structured and look-alike traffic; certified FP means uniform-null certified | H-X-06 | Safety claim unsupported (FX-19) |
| A-X-08 | Per-target gains are independent enough across targets for the sign test and a clustered bootstrap with target as the unit | statistics | Effective sample size is smaller than the target count |

## Limitations

- **L-X-01 Vocabulary leakage.** If the synthetic target is built from the primitives the KB contains, transfer is
  tautological. Mitigation: independent author, overlap fraction phi and out-of-vocabulary rate controlled and
  reported, decoys, dose-response (EXPERIMENT_DESIGN 5).
- **L-X-02 Ancestry is not abstraction.** Families related by lineage share content; count as retrieval, report
  related and unrelated targets separately.
- **L-X-03 Observational equivalence.** No prior resolves equivalent models; the benefit ceiling is the ambiguity set.
- **L-X-04 Effective sample size is the number of target protocols T, not the number of messages.** With about 13
  plausible binary families in the engine fixtures (FEASIBILITY_ASSESSMENT section 4), T is small; claims about
  *distributions* of transfer gain are weak, claims about *direction* (sign test) are feasible.
- **L-X-05 Fixtures were written by the engine's authors**, are one short message per flow, mutations of few seeds
  (e.g. LDAP: 219 cases, 64 distinct). Design conventions shared across the authors' parsers will inflate cross-family
  similarity. Source families from the engine are fine as KB inputs; they are not independent evidence of how
  protocols in the wild resemble each other.
- **L-X-06 Landing format.** The signature DSL (literal runs >= 7 bytes, no offsets or lengths) cannot express most
  structural primitives. Transfer gains are measured at the **model level** (templates, code length, held-out
  acceptance); the landed-signature level will usually show less. This is a reporting rule, not a scope change.
- **L-X-07 Macro-only transfer is predicted to be small** (THEORY section 3); a null on macro-only KBs is the
  expected result and is informative, not a failure of the track.
- **L-X-08 No claim about multi-message or stateful protocols**; transfer of automaton fragments is out of scope for
  Phase A.
- **L-X-09 Greedy library learning is order-dependent and has no optimality guarantee** (NP-hard underlying problem).
- **L-X-10 Few clusters.** About 7-8 independent lineage clusters among 11 usable families; the sign test is limited (7 of 8 gives p = 0.035) and m <= 8 (FX-13, FX-21).
- **L-X-11 Author-side LLM correlation** between theory, learner, A2 and the falsifier's generator cannot be removed, only measured through phi, tier 2 and v2 (FX-12).
