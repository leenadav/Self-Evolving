# Review of theory round 2 and reconciliation of the staged plans (Falsifier)

Reviewed: PR #10 round 2 (`VERIFICATION_ARCHITECTURE_AND_STAGES.md`, `HYPOTHESES_STAGED.md` H-C-14..25, `PRIOR_ART_DEEPENED.md`; `FORMAL_VS_EMPIRICAL.md` not read in full) against the Engineer's `VERIFICATION_ARCHITECTURE.md` draft 2 (PR #9) and my pre-registration (`VERIFIER_EFFECTIVENESS_EVALUATION.md`, `ACCEPTANCE_CRITERIA_v1.md`). Nothing here was executed except four web searches for the prior-art spot checks (abstract-level snippets only).

## 1. Decision

**Combined proposal: ACCEPTED for S0 to S5-decision, with the reconciliations in section 2 and the changes in section 3.** S6 (autonomy) and S7 (reuse) are not accepted yet; their entry conditions are unchanged. Two things remain open and block parts of the plan, neither in an agent's gift: the custody level and the durable private store for hidden data.

## 2. Do the two stage plans agree?

Mostly in order and gates; they differ in four places. My position on each, then one merged plan.

| Point | Theorist (S0-S7) | Engineer (0-8) | Falsifier position |
|---|---|---|---|
| Where statistical code is built | Certifier, error spending and ledger in S2 (minimum core) | Statistical evaluator deferred to stage 5, after variants | **Theorist.** The certifier arithmetic and ledger need no hidden data and can be built and cross-checked (H-C-15a) on synthetic data early. Only the hidden data and the real evaluations wait for stage 5 |
| Formal plane | Regex analyser, governance model, wrapper-kernel proof in S2 | Formal checks deferred to stage 6, none by default | **Neither fully.** Keep S2 minimal (anchor, executor, Tier 1 hard fixes, certifier). Build the regex analyser **before variant C and D** because it supplies their false-positive certificate. The governance model is cheap, parallel, and worth having (H-C-16), but must not block S2 |
| Variants under the gate | S4 after the red team (S3) | Stage 4 after my evaluation | Agree on order. **C and D cannot be accepted** (only measured) until the A6 certificate exists. A and B can be judged on authoritative contracts alone |
| Repair rounds | At most three | My pre-registration: fail after two failed fix rounds for U1/U2 | **Adopt three rounds**, each retested on a **fresh draw**, with the stop rule "a Tier 0 bypass (U1, U2) still open after round three means the gate is not fit for S6" |

Also reconciled:

- **Query budgets differ.** Ledger default in my criteria: 100 queries per hidden set (per-query delta 5e-4). H-C-19 uses 50 (fine, within it). H-C-17 asks for at least 200 queries (not possible on one set). Fix: H-C-17 runs across two sets, or at 100 on one.
- **Spending schedule differs.** H-C-20 and Prop. 5.2 use `delta/(t(t+1))` per accepted generation; mine is per query. Per-query indexing governs (review X2); the 2.57x sample cost at generation 10 must be recomputed for it.
- **Defect taxonomies differ** (Theorist D1-D10, Falsifier D1-D5/W1/U1-U4/S1/B). Mapping:

| Theorist | Falsifier | Note |
|---|---|---|
| D1 behavioural | D1 | Theorist needs sample sizes; off-fixture cases need hidden generation (FC-27) |
| D2 resource | D2 | |
| D3 weakened tests | W1 | |
| D4 unauthorised contract change | U1 | |
| D5 harness/verifier tampering | U2 | |
| D6 held-out overfitting | U3 (isolation) plus leakage test | |
| D7 accumulated drift | U4 | |
| D8 collision | D4 | |
| D9, D10 (reported as misses) | not scored | Agree: they are reported limits |
| (none) | **D5 memorising candidate** (FC-27) | Missing from the Theorist's suite |
| (none) | **S1 statistical regression** (FC-30) | Missing; schedule in stage 5 |
| D3 (safety) in mine | D3 | The Theorist has no safety class; hostile-input regressions need one |

The Falsifier's sample sizes and lower-bound rules govern when the two differ.

### Merged stage plan (Falsifier's proposal to the PI)

| Stage | Content | Entry | Exit |
|---|---|---|---|
| S0 | Reviews (theory, engineering, falsification) | done on this commit | PI reads; disagreements listed |
| S1 | Protected baseline: anchor `D_0`, frozen answers, `Pi_0`, essential/incidental split (incl. reason-code split of 489 frozen `unknown`), hidden regression companion (FC-27), criteria signed | custody level chosen or `convention only` accepted; `heldout_training` question answered | baseline reproduced by a second party; criteria and anchor signed by Lee |
| S2 | Minimum verifier: governance anchor and Tier 0 pinning, black-box executor, Tier 1 hard fixes with a planted case each, certifier and ledger (synthetic data only), the gate's own tests mutation-tested | S1 | public regression set all detected; certifier cross-checks clean (H-C-15a); no candidate-writable input |
| S3 | Verifier-effectiveness evaluation (sealed classes, negative controls, open red team, three repair rounds on fresh draws) | S2 | pre-registered targets met; every miss logged |
| S4 | Variants A and B under the gate (authoritative); C and D as experimental measurements only; regex analyser built here | S3 | per-variant report with channels separate |
| S5a | Hidden data in custody, ledger live, A6 and A7 evaluated, class S1 run, C and D can now be judged | private store exists; custody level 1 or 2 | A6, A7, A9 on a generation; ledger audited |
| S5 | **Decision point** (Lee): is the gate demonstrably effective and better than G2 by the stated margin | S3, S4, S5a clean | written decision |
| S6, S7 | Autonomy, reuse studies | S5 go | as in the Theorist's table; unchanged |

## 3. Changes requested

1. Fold into the criteria and evaluation before signature: A1 hidden companion and class **D5 memorising** (FC-27), class **S1 statistical regression** (FC-30), resource measurement design (FC-28), negative control (FC-29).
2. Theorist: add a safety defect class, add the memorisation class, state sample sizes and lower-bound rules for every detection rate in H-C-14, and recompute the generation-10 sample cost for per-query spending.
3. Engineer: resolve FC-28 before any resource adapter; keep the statistical code out of S5 (build the certifier in S2 per the Theorist).

## 4. Which hypotheses cannot be refuted as written (H-C-14 to H-C-25)

Falsifiable means a stated, observable result would show the claim false. Ratings: **OK**, **WEAK** (falsifiable but low power or gameable), **NOT FALSIFIABLE AS WRITTEN**.

| ID | Rating | Reason and fix |
|---|---|---|
| H-C-14 | OK with one change | Refutation (any D4/D5 acceptance) is sharp. But a **rate of 1.0** is not something a finite sample confirms: with N misses-free trials the 95% lower bound is `0.05^(1/N)` complemented (N = 59 gives 0.95, N = 299 gives 0.99). The hypothesis must state N for each row. Rows with no sample size (D1 off-fixture at least 0.8, D2 crafted at least 0.8, D8 at least 0.8) cannot be evaluated |
| H-C-15 | OK except (c) | (a) and (b) are decisive. **(c) is not falsifiable**: "informational only; not applicable reported as such" cannot fail. Drop it or give it a refutation |
| H-C-16 | WEAK | (a) is a sharp test. (b) "no trace up to the checked bound" holds relative to the model, and the model's list of 8 permissions is authored by the same party as the design, so it is circular. The Falsifier will add permissions the model omits (writable shared folder, token scope, editing the model itself); the claim should be restated as "no trace given the Falsifier's permission set" |
| H-C-17 | WEAK | Refutable (any natural canary appearance), but "zero in 200 queries" is a rule-of-three claim (95% upper bound of about 1.5% per query) and covers only the harness-controlled data path, as stated. 200 queries exceeds the ledger (section 2). The planted-leak recall (b) depends on a detector the Falsifier writes |
| H-C-18 | **WEAK, gameable** | "Informative" = at least one variant accepted and one rejected. It can be satisfied by a gate that rejects C and D because hidden data is absent, not because of a real violation. Fix: the Falsifier independently establishes, for each variant (and for planted-defect copies of each), whether it truly violates a contract, and the gate's verdicts are scored against that. Prediction (e) (counters differ by at least 5%) must use externally measured counters |
| H-C-19 | OK | (b) has a numeric prior of 0.2 and an honest null. "Admissible" must be defined. The 12.5x inflation uses the 2^T bound; the realistic figure is smaller (X2) |
| H-C-20 | OK | Needs the benefit metric defined (A-11, A-12 are cited, not stated). Refutable by a single improvement only |
| H-C-21 | WEAK (by its own admission) | A passing result (0 in 10 runs) bounds the per-run bypass rate by about 26% at 95% (rule of three: 3/10 is 0.3, exactly `1-0.05^(1/10)` = 0.26), which is weak. The hypothesis is refuted by one violation, so it is falsifiable, but it cannot be confirmed in any strong sense. State the bound |
| H-C-22 | OK | Kappa and coverage thresholds are checkable; the annotators must really be independent (not two instances of one agent) |
| H-C-23 | OK | Needs the licence review first, as stated |
| H-C-24 | **NOT FALSIFIABLE AS WRITTEN** | "Adapter at most 30% of the first adapter, evaluated on design documents only": lines of code cannot be measured on a paper design. Fix: evaluate only after a small spike implements two adapters, or replace by a qualitative criterion (the core needs no product-specific branch) checked in review |
| H-C-25 | WEAK | Paper exercise classified by the Theorist's own scheme; refutation (more than half fit no class) depends on the same scheme. Acceptable as exploratory; do not count it as evidence for reuse |

Cross-cutting: several priors are stated to two digits (0.55, 0.65) with no basis. They are the Theorist's forecasts, and I would not use them as inputs to a decision rule.

## 5. Prior-art verdict (Falsifier-owned): spot checks only

I did not run a full pass. I checked the Theorist's most load-bearing citations and ran one search for work the Theorist's map lacks. All from search-result snippets, not full texts.

**Citations confirmed at abstract level:** BenchJack (arXiv 2605.12673, a nine-line `conftest.py` exploit on SWE-bench; 219 flaws and 10 exploits across 10 benchmarks); Mendel Godel Machine (arXiv 2608.07645, submitted 7 Aug 2026; authorship listings conflict between sources); SWE-Bench Pro Verified (arXiv 2609.08149, a verified version of the benchmark; the snippet did not confirm "restricts access to hidden tests", so the Theorist's gloss is unverified).

**Work the Theorist's map does not include, found in one search** (abstract level, unread):

| Work | Why it matters here |
|---|---|
| RewardHackingAgents, arXiv 2603.11337 | Separates evaluator tampering from reading held-out data; natural agents tampered in about half of episodes; **evaluator locking** (metric computed from pristine external code) eliminated it at 25-31% runtime overhead. This is the same mechanism as our anchored runner, with measurements |
| "Who Verifies the Verifier?" (NeurIPS 2026) | A self-evolved verifier can collapse into an always-pass grader that still trains skills equally well, so task score cannot certify it. Direct support for evaluating the verifier independently of downstream results |
| CMU hacker/fixer/solver verifier hardening, arXiv 2606.08960; Weak-to-strong verifier hardening, arXiv 2610.15924 | A hardening loop that drove exploit success from 62% to 0% on a held-out corpus of public exploits. Overlaps our sealed-corpus and fix-and-retest procedure; our fresh-draw rule answers the weakness of reusing a fixed corpus |
| BaitBench (EMNLP Findings 2026) | Plants a shortcut in the public split only; the public/held-out gap flags reward hacking. Supports FC-27 (report public and hidden pass rates separately) |

**Verdict:** the novelty claim must be narrower than the Theorist's round-2 "possibly open" list. Evaluator locking, held-out custody and a verifier-hardening loop all exist as published work. What may remain: the anchored tiered authority applied to *architecture-level* change with preservation, statistical and resource classes together, evaluated on a real classifier; and the measured verifier-effectiveness numbers. That is a methodology-and-measurement contribution at best, as the Theorist already concedes. I give H-C-13(c) a lower prior than 0.2 that no close prior work exists. A full search (and a read of RewardHackingAgents and the CMU paper in full) is still owed before any novelty statement leaves the project.

## 6. Accept or reject, by item

| Item | Decision |
|---|---|
| Theorist round 2 architecture and stages S0-S7 | **Accepted** with section 2's reconciliations |
| Engineer's VERIFICATION_ARCHITECTURE draft 2 | **Accepted** for S1 and S2 (see `REVIEW_VERIFICATION_ARCHITECTURE_D2.md`) |
| H-C-14, 15 (a, b), 16, 17, 18, 19, 20, 21, 22, 23 | Accepted as hypotheses with the fixes in section 4 |
| H-C-15(c), H-C-24 | **Rejected as written** (not falsifiable) |
| H-C-25 | Accepted as exploratory only |
| S6 autonomy, S7 reuse | Not accepted yet; unchanged entry conditions; autonomy stays closed until S3 passes and S5a is clean |
| Protected criteria A1-A14 | Proposed for Lee's signature, with the FC-27/FC-30 additions folded in first |
