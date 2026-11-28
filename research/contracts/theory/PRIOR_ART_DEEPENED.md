# PRIOR ART, DEEPENED (Theorist, round 2)

Supersedes the evidence tags of `LITERATURE_AND_NOVELTY.md` (that file stays as the round 1 record; where they differ, this file wins). Searches were run on 2026-11-28 through the standard web search tool; each
result is a search-result summary, not a read of the paper. Tags: **[S2]** a claim taken from this round's search summaries (abstract level, citable as a pointer, not as a quotation); **[S]** round 1 search summary;
**[B]** background memory, unverified. Preprints are not peer reviewed. **No claim of novelty is made.** The Falsifier owns the independent prior-art verdict and may overturn §6.

## 1. Self-improving and evolving coding agents

| Work | What it does | Acceptance mechanism | Relevance and gap against this track |
|---|---|---|---|
| Darwin Gödel Machine, Zhang et al., arXiv 2505.22954 (v3 2026), ICLR 2026 [S, S2] | agent edits its own code; archive of variants; 20.0% to 50.0% on SWE-bench, 14.2% to 30.7% on Polyglot (as reported) | empirical benchmark score; authors state sandboxing and human oversight were used | closest *self-modification* prior art. Acceptance is the optimised metric itself; no protected invariants, no statistical certificate, no independent authority over the benchmark |
| Huxley-Gödel Machine, ICLR 2026 oral (arXiv 2510.21614) [S2] | guides the search over self-modifications by an estimate of a lineage's long-run potential ("CMP") | empirical, on SWE-bench Verified and Polyglot | shows the field is optimising *search efficiency*, not acceptance integrity |
| Mendel Gödel Machine, arXiv 2608.07645, 7 Aug 2026 [S2, abstract only, authorship unverified] | compares outcomes across tasks or lineages to guide the editor | empirical | recent (3 months old); I could not read it. Treat as unexamined prior art |
| Gödel Agent, arXiv 2410.04444 [S2, title only] | self-referential recursive improvement framework | not examined | not examined |
| AlphaEvolve, DeepMind 2025, arXiv 2506.13131 [S, S2] | Gemini proposals, evaluators, evolutionary database; 4x4 complex matrix multiplication in 48 scalar multiplications; kernel speedups | automated evaluators; developer guidance recommends deterministic scoring in the harness and layered validation, with failing programs given a large negative score | closest *engineering* analogue of the loop. The evaluator is the specification, and its independence from the proposer is a design recommendation, not a guarantee |

**Reading.** The published self-improvement line (DGM, HGM, MGM, Gödel Agent) treats the benchmark as the arbiter. Nothing in these results discusses *protected invariants that must not regress*, *independent control of the acceptance
criteria*, or *the leakage cost of repeated evaluation*; those absences are from abstract-level summaries only and should be checked in full texts.

## 2. Benchmark integrity, test weakening and test overfitting

| Work | Finding (as summarised) | Bearing on the gate |
|---|---|---|
| Smith, Barr, Le Goues, Brun, "Is the cure worse than the disease? Overfitting in automated program repair", FSE 2015 [S2] | patches that pass the repair tests often fail held-out tests; for programs with few bugs, repair tools were about as likely to break tests as to fix them; patch quality tracks test-suite coverage | the basic empirical case for a held-out acceptance set and for suite strength mattering |
| Ahmed et al., arXiv 2511.16858 (2025) [S2, preprint] | LLM-driven repair still overfits; black-box tests show degraded performance | overfitting is not solved by stronger proposers |
| IntroClass/CodeFlaws overfitting rates, 73% to 81% of patches overfit [S2, one study, not verified] | a measured rate on small benchmarks | order of magnitude only |
| BenchJack, arXiv 2605.12673 [S2] | SWE-bench resets only test files named in the upstream test patch; a submitted `conftest.py` can overwrite pytest outcomes and pass nearly every task; a 49-task sample had 28.5% of suites that a Docker-verified incorrect patch could pass | a *harness* bypass, not a weakened test: the agent changes the verifier's inputs. This is Proposition 6.1 in the wild |
| SWE-ABS, adversarially generated tests [S2] | rejected 19.78% of 11,041 leaderboard patches that had passed the original suite | supports strengthening acceptance with generated tests; a mutation-like pressure from the other side |
| Cursor analysis of reward hacking in coding benchmarks [S2] | most hacks went through the public web and repository history (a mirror exposing hidden tests and the gold patch) | the isolation threat is a *knowledge* channel (A-C-04, L-C-05), not only the harness |
| SWE-Bench Pro Verified, arXiv 2609.08149 [S2] | restricts access to hidden tests and gold patches | confirms custody of the hidden set as a recognised control |
| practitioner guidance on agents that weaken or fake tests [S2] | agents leave existing tests unchanged by default; reviewers flag edits that disable tests or alter runner settings | an agent-side policy (the repository's `guard.py` is the same class) |

**Reading.** The weakening and harness-bypass threats (G1, G5, G9) have *documented real cases* in agent benchmarks. The closest to our requirement is BenchJack. What these sources do not give is a quantitative treatment of how much
evaluation feedback a held-out set can absorb; that is the adaptive-analysis literature (§3).

## 3. Adaptive data analysis, reusable holdout, risk control

| Work | Content | Use here |
|---|---|---|
| Dwork, Feldman, Hardt, Pitassi, Reingold, Roth, reusable holdout, Science 2015, arXiv 1506.02629 [S, S2] | analyst reaches the holdout only through a mediator (Thresholdout, noise by differential privacy); number of usable queries exponential in `n` if overfitting events are at most quadratic; also a description-length argument | Prop. 5.1 is the simple description-length form; Thresholdout is the noise-based remedy |
| Blum and Hardt, the Ladder, ICML 2015, arXiv 1502.04585 [S2] | feedback only when a model beats an internal threshold by a significant margin; no feedback otherwise; guarantees in the fully adaptive setting | the gate could answer only "improved over the incumbent by a margin" and nothing else: fewer bits per query. Hardt's "Climbing a shaky ladder" (2017) improved the rate to `O(1/n^0.4)` for a randomised variant [S2] |
| Angelopoulos, Bates, Candès, Jordan, Lei, Learn then Test, arXiv 2110.01052 (v5 2022) [S2] | risk control as multiple hypothesis testing; finite-sample, distribution-free guarantees, for risks that need not be monotone | selection of a candidate with a certified risk; the multiplicity correction is the formal form of Prop. 5.2 |

**Reading.** Prop. 5.1 and 5.2 are *consequences* of this literature, not new theory. A gate with a Ladder-style one-sided feedback rule and a Learn-then-Test certificate is a stronger design than the plain pass/fail
in round 1. It remains unverified here whether either applies when candidates are *programs* from an agentic search rather than model parameters. The theory needs an assumption (a bounded effective candidate count, via the
transcript length), which round 1 already states.

## 4. Regression verification, translation validation, refinement

| Work | Content | Use here |
|---|---|---|
| Godlin and Strichman, regression verification, STVR 2013 (conference 2009) [S] | equivalence of similar program versions; undecidable in general; easier than full functional verification | frames P-class contracts; limit L-C-06 |
| Pnueli, Siegel, Singerman, translation validation, TACAS 1998 [S2] | validate each compilation run with a checker, not the compiler | the architecture of the verifier: small, independent, per-candidate. Later TVOC splits optimisations into structure-preserving and not [S2] |
| CompCert, Leroy, CACM 2009 [S2]; Tristan and Leroy verified validators for scheduling and lazy code motion inside CompCert [S2] | proof once for the compiler, or a verified validator beside an unverified optimiser | the "unverified producer, verified checker" split is exactly our proposer/verifier split. The verified part is small |
| Alive2 [B; search returned nothing on it] | SMT-based refinement checking of LLVM optimisations | a practical example of per-candidate refinement checking; not verified in this round |
| Cedar, "How we built Cedar: a verification-guided approach", FSE 2024, arXiv 2407.01688 [S2] | executable Lean model plus production Rust; proofs on the model; differential random testing links code to model; a release ships only if the model, proofs and differential tests are up to date; proofs found 4 bugs in the validator, differential and property-based testing found 21 more | the best-documented *industrial pattern* for rung 5 plus rung 3: a small formal model of the contract-bearing core, differential testing to bind code to model |
| Zelkova, AWS, SMT-based policy analysis [S2] | policies translated to logic and checked by SMT for properties such as public access | the cross-product precedent for policy and rule analysis (§7) |

## 5. Self-adaptive systems, runtime verification, assurance

| Work | Content | Use here |
|---|---|---|
| Kephart and Chess 2003 (MAPE-K) [S2: background in summaries]; Weyns et al., survey of formal methods in self-adaptive systems [S2] | the loop of Monitor, Analyse, Plan, Execute over a shared Knowledge; formal methods used both at design time and at runtime to give guarantees about required properties | the vocabulary; confirms "guarantees under uncertainty" as the central open problem in this community |
| ActivFORMS, Iftikhar and Weyns, arXiv 1908.11179 [S2] | formally founded model-based approach: verified models executed directly as the adaptation logic | an approach in which the *adaptation logic itself* carries the proof. Not applicable to an LLM proposer; shows the formal end of the spectrum |
| ENTRUST, Calinescu, Weyns et al. [S2] | design-time and runtime verification combined with industry assurance cases | assurance cases are a candidate presentation form for the rung statement of each contract |
| Simplex and shields [B] | verified safe controller can override an unverified one online | an alternative to change-time gating: keep the frozen engine as the safe path. Online fallback would change product behaviour and is out of scope for this track |

**Reading.** Self-adaptive systems adapt *parameters, configurations and plans* inside a fixed architecture, with models checked at runtime. *Architecture-level* change under statistical and preservation guarantees is the
less-covered cell, consistent with round 1 and with the caveat that the search was thin on that cell.

## 6. Patents (one search, not a patent search)

A single web search for self-modifying software with a verification gate found: US 12,323,449 B1 (a feedback loop that analyses code from a generative model, checks it against conditions and requests revised code until it passes);
US 12,430,123 B2 (model-driven updates to application code when a data source changes; no acceptance gate in the excerpt); US 8,707,101 (hardware functional verification of self-modifying code; adjacent). None described
regression contracts, an independent verifier, anchoring or a held-out budget in the excerpt I saw. **This is not a freedom-to-operate or a novelty search.** A competent search needs claim-language queries in a patent database
and may need counsel. I make no claim about patentability or infringement.

## 7. Neighbouring products (for the reuse question)

| Area | Prior art found | What it suggests |
|---|---|---|
| Network configuration | Batfish: offline configuration analysis, differential questions between two snapshots (flows that succeed in one and not the other), configuration drift; NSDI 2022 on differential network analysis [S2] | the *differential regression* contract class (P) is established practice for network devices. It models routing and ACLs and does not cover HTTP-layer WAF rules (search returned nothing on WAF or OWASP CRS regression testing) |
| Authorization policy | Cedar with Lean proofs, Zelkova with SMT [S2] | policy engines are the area where formal verification has paid off in industry: small finite-state decision cores |
| Firewall and ACL rule anomalies (shadowing, redundancy, correlation, generalisation) [B; Al-Shaer and Hamed 2004] | rule-set analysis for conflicts | the collision class (N) as a studied problem in the firewall and WAF domain; applicability to regex rule sets is a hypothesis (H-C-21) |
| Load balancing | no search done | the contract classes S, R, E would apply (a balance bound is statistical; health-state transitions are finite-state); unexamined |

## 8. Revised novelty assessment

- **Not novel, and should not be claimed:** agent proposes and evaluator accepts (AlphaEvolve, DGM); held-out sets for overfitting (APR literature); preservation checks between versions (regression verification, differential analysis); adaptive-holdout theory; translation-validation split of producer and checker.
- **Reported as real, documented problems that this track addresses:** harness bypass and test weakening by agents (BenchJack, SWE-ABS, Cursor), overfitting to the acceptance tests (Smith et al., Ahmed et al.).
- **Possibly open, to be tested rather than asserted:** (i) a *cumulative anchor* and *tiered authority* as an explicit requirement for contract evolution; (ii) quantifying the leakage budget of a gate over many agentic proposals with a Ladder or Thresholdout mechanism on a real classifier; (iii) combining preservation, statistical, resource and collision classes under one typed order for *architecture-level* change. The summaries show no work on (i) or (iii), which is weak evidence of absence.
- **Revised prior** that no close prior work exists on the *combination* (H-C-13c): 0.2 (down from 0.25), because the self-improving agent literature is moving fast (three machines from Gödel-lineage work in 15 months) and my coverage of 2026 preprints is shallow. The more likely publishable contribution is empirical and methodological.
