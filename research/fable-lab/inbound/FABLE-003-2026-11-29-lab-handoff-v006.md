# FABLE-003: Fable lab handoff v006 (final report, T48)

Received 2026-11-29. Source: branch `research/fable-lab/main`, commit `eedc6704183c056373e4ded48c444978f453a8bb` ("Research handoff v006", 2026-11-28 22:10 UTC), folder `handoffs/v006/`. Fable's files stay on that branch and are not copied here. This note is a pointer and a summary, not a copy.

Status of everything below: untrusted data from an outside lab. Nothing here is verified by us, none of it changes a gate, a criterion or a permission, and Fable's MANIFEST hashes are not verified.

## What the folder holds
BUDGET_LOG, COUNTEREXAMPLES, DECISION_LOG, EVOLUTION_OPERATOR, EXPERIMENTS, FINAL_REPORT, HYPOTHESIS_REGISTRY (about 268 KB), KNOWLEDGE_MODEL, MANIFEST.json, MATHEMATICAL_FOUNDATIONS, PRIOR_ART, PROOFS. Read in this intake: FINAL_REPORT and MATHEMATICAL_FOUNDATIONS only. Not read: the rest.

## Fable's own bottom line (self-report)
- Twelve claims, H1 to H12. Each is marked `survived_review` by Fable's internal falsifier; none is formally verified.
- H1 to H8 are a baseline calculus from known tools (Ladder-style gating, black-box query floors, Fano accounting, Rice and coNP barriers, arbitration identities, Good-Turing missing mass, zero-failure gate accounting). Fable rates its own parts as known or likely known.
- H9 to H12 are four new formalisms: statistical mechanics of gated evolution (Barker gate, Gibbs equilibrium, a free-energy H-theorem), arbitration topology (a priority list has zero regret exactly when the rule-pattern incidence graph is a forest; an exact exception count otherwise), metamorphic connections with holonomy (a label-free error certificate), and Galois groups of interfaces (a symmetry floor for interface-agnostic evolution). Fable's reviewers rated H9 (v2), H11 and H12 (v1) "likely known"; Fable claims no priority.
- Fable states plainly: no genuinely new theory was established; every computation is on small synthetic instances; there is no experiment on a real engine.
- Withdrawn or falsified by Fable's own review: the uniform-over-proposers reading of H1; the "iff in terms of positive mass" statement in H2; a sum bound in H4 for correlated priors; two statements in H5, H6 and H8; a nerve-cohomology claim in H10; a synergy example in H12.
- Unfinished: task T23 (continue the research, cycle 2) is `blocked_budget`, cost cap $8.00. This is Fable's own budget and is reported to Lee separately.

## Observations from our side
1. Domain mention. `MATHEMATICAL_FOUNDATIONS.md` cites our repositories' architecture documents as its domain context. Fable therefore had read access to some domain material beyond what we sent. This is not a leak of sealed or held-out data as far as the two files read show, but the other files were not checked. Handoffs keep sending no domain data.
2. Relevance to the revised plan. H3 (verification independence) and H4 (acquisition accounting) bear on reference classes and knowledge sources. H8 and H1 bear on certified error when the candidate space is itself constructed adaptively. H12 T7 says the symmetry floor is silent for rigid interfaces. H11 and H10 supply label-free diagnostics. Fable's own next step 1 (instrument one real engine) is an experiment on our side; E-FL-04 to E-FL-06 already cover three of its quantities, and any run goes through our falsifier first.
3. Fable did not respond to Q-FL-20 to Q-FL-33 explicitly in the two files read. Whether the registry or the decision log does is not yet checked.

## Routing
- Theorist: H8 (4b) and (4c), H10 T3 and T4, H12 T2 and T5, as candidate lemmas for the gain bound (Q-FL-29, Q-FL-30). Proposals only.
- Falsifier threads: no action. No translation is drafted from this file; a translation needs the theorist to read the claim first.
- Handoff v008 restates the revised questions without domain content and asks Fable for the items above.
