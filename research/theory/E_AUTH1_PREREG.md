# E-AUTH1: first end-to-end authoritative-rule experiment, preregistered (Sonnet 1, 2026-11-28)

**Status: preregistration, D-040. Frozen by commit hash before any lab traffic exists; amendments only before the first lab run and with the falsifier's agreement; after it, none.** Labels: **[M]** measured by others, **[T]** derived, **[G]** guess. Scope: the **isolated clone** of protocol-detector (pinned 352b00c). "Authoritative" here means the authoritative output of the **experimental build under lab coverage**; nothing is merged into, or pushed to, the original repository, and a product tier is Lee's decision.
Inputs: widened echo census E0-D universe (PR #41: 15 echo-capable families at θ = 24.3, 12 outside A, 14/12/11 under the S-impl reading); the falsifier's echo-null protocol and held-out draw (PR #38, `ECHO_NULL_PROTOCOL_AND_HOLDOUT.md`); the detection audit (PR #40, `DETECTION_AUDIT_PREREG.md`); variant F rulings D-038, D-039; loop L1 spec (rev 4); protected acceptance criteria v1.1 (`contracts/falsification/ACCEPTANCE_CRITERIA_v1_1.md`); DECISION_FRAMEWORK.

## 1. What is tested
Whether **one** echo-atom rule can travel the whole path: candidate, measured null, K-AUTH count, L1 shadow audit, contract retention, detection-audit improvement, promotion to a labelled authoritative tier, with demotion defined. A pass is "the pipeline works once under lab coverage and its label says exactly that". It is **not** a deployment precision, a coverage claim, or a claim about any family beyond those scored.

## 2. The authoritative tier and its label
**Tier P4-E** ("authoritative, empirical-structural, lab coverage"), at two registered strengths: **E1** (ε = 10⁻⁴, R = 10, θ = 17.6) and **E2** (ε = 10⁻⁶, R = 10, θ = 24.3). Ε is Lee's open number (Q-15); both are scored, E1 is the headline for GO, E2 for GO-STRONG. P4-E is **never** `verified` and **never** mechanism-bound (only integrity checks are, D-039).
**Conditions, all required (a rule that fails any one stays at its previous tier):**
- **C1 candidate** from the frozen list (§3), a spec-derived echo rule built with the signed variant F `echo` atom and value screen A_d7; A_d6 (freshness) is **required for E2, optional for E1**.
- **C2 measured null** by the falsifier's protocol, verbatim and locked: at least 40 non-target lineages per relation (at least 10 held out), at least 30 sessions per lineage with at least 25 distinct non-adjacent values, both directions, full sessions; **structural echo S(L, r) ≤ 0.05 in every non-target lineage, held-out included**; credited bits = min(entropy bits of the value, −log₂ of the upper 95 % bound of the shared-value term C), **at least θ of the tier** (17.6 for E1, 24.3 for E2). The birthday figure for C is reported as an estimate, the rule-of-three on disjoint pairs as the bound, as in the protocol.
- **C3 K-AUTH count** (§5): the relation is one of the counted ones.
- **C4 L1 shadow audit**: the rule has run in shadow on held-out and open paired lineage units, unfloored promotion e-process (fixed pool, hashed beforehand, uniform weights), reached **P1 (ε = 5·10⁻², FDR ≤ 0.1)** with **zero hits** on labelled non-target sessions, at least **60 eligible paired lineage units** (A1.1, collapse key = hash(req field ‖ resp field ‖ placement)); unlabelled fires count as hits.
- **C5 contract retention** (protected criteria v1.1, scored by the falsifier on the candidate build): **A1(a)** no wrong relabel on the 7,474 anchor cases and the hidden companion A1h, **A1(b)** protected unknowns not identified as any family, **A1(c)** retention (0 lost public, at least 99.5 % hidden), **A5** collision freedom, **A8** resources (RSS ≤ 1.10×, CPU ≤ 1.25× baseline, with the pair index's memory counted), **A9** data integrity, **A10**, **A12**; **A11** for the flag-off build (byte-identical authoritative output). The promoted rule's own new identifications are the *only* authoritative-output difference allowed, and each is scored under A1(a).
- **C6 A6 as written**: the false-positive bound for new capability, ≤ 10⁻³ exact binomial upper limit at 95 % **on at least 5,300 independent units in the zero-failure case** (the falsifier's unit definition, unchanged). The mechanism arguments do not substitute for A6. **If the lab cannot supply the units, A6 is "not evaluable (supply)" and the rule cannot be promoted (K-E7); the falsifier states before the first run how many lab units count toward A6.**
- **C7 detection audit, paired** (PR #40, §6): on the same sessions, per family, before versus after the rule, with lineage-level paired sign test and a cluster-bootstrap interval on the difference, on **D** and then **one look on H**: (i) **no family's selective error rises**: point difference ≤ 0 and upper 95 % limit ≤ +0.02 [G] for every family with at least 10 sessions; (ii) **the target family's paired recall improves** with the lower 95 % limit above 0 on H; (iii) baseline-covered families show no change (control).
- **C8 custody**: H is the falsifier's sealed set, run once per engine and rule version; any tuning after seeing H consumes the touched lineages and needs a fresh draw (PR #38 §1, PR #40 §5).
- **C9 identity**: the label binds the engine build hash, the rule hash, the pool hash and the lab null report hash; any change re-runs C2 to C7.
**Exact label printed on every identification the rule produces and in every report:**
`AUTHORITATIVE-E | echo rule <id>@<hash> | claim ε = <1e-4|1e-6> at R = 10 | credited bits <k> (measured null: S = 0 in <n> lineages, upper 95 % bound on C = <x>) | listed structural-echo lineages: <list>; unseen structural term not bounded statistically (design-level estimate under exchangeability and design independence) | L1 audit: P1, FDR ≤ 0.1, <N> paired lineage units, <h> hits | contract: A1 A5 A6 A8 A9 A10 A11 A12 pass at <build hash> | detection audit: paired recall Δ = <d> [<lo>, <hi>], selective error Δ = <e> [<lo>, <hi>] | benign traffic only: craftable by anyone who has seen the request | population: lab implementations chosen by the engineer, not deployment traffic | custody: convention only`
**Demotion and rollback.** One confirmed false positive (a fire on a labelled non-target session) demotes to P1 and raises an incident that names which of A_d1 to A_d7 failed before any re-promotion (D-033 §12, P7); an authoritative-output difference or contract failure rolls back atomically to the previous build hash; a new structural-echo lineage found later (a held-out or new lineage with S > 0.05) voids the credited bits and demotes. The label is valid only for its hashes (C9).

## 3. Candidate list, frozen mechanically before lab traffic (no hit data)
The candidate relations are those satisfying **all** of: (i) in the E0-D census as capable at θ = 17.6 under the **S-impl** reading and **outside A** by the strict test; (ii) the engineer's published lab pool (PR traffic-lab) has at least 2 open lineages and at least 1 held-out lineage of the family in each role; (iii) **headroom first**: baseline whole-session recall in the detection audit's D split is below 0.95 or its abstention rate above 5 % for that family (the audit's D tables published before any rule is run; if a family has no D baseline yet it is excluded). Relations the falsifier's protocol already names (NTP, DCE/RPC-UDP, RTCP; SIP is listed but credited 0 mechanism bits, D-039) enter only through (i)-(iii). **M ≤ 12; the list, its hash and the L1 pool hash are committed before generation.** One rule per relation and transport; SIP-style header relations and NSDP are not counted for bits.

## 4. Pipeline, owners, stop rules
| Stage | Owner | Output | Stop |
|---|---|---|---|
| S0 freeze | theory, falsifier | this file's hash, candidate list, label text, mapping table | none after first lab run |
| S1 rules | engineer | echo rules (variant F, D-039), pair index limits, unit tests, A_d7/A_d6 | K-E6 on screens |
| S2 measured null | falsifier (lab data), engineer (open lab) | per relation S, C, credited bits | K-E1, K-E2 |
| S3 K-AUTH count | falsifier | the count of §5 | K-E1 |
| S4 L1 shadow audit | engineer, falsifier scores | P1 per relation, hits | K-E5 |
| S5 contract retention | falsifier | A1/A5/A6/A8... on the candidate build | K-E3, K-E7, K-E9 |
| S6 detection audit | falsifier | paired tables on D, one look on H | K-E4 |
| S7 promotion | falsifier scores, **Lee authorises the product tier** | label or the failed condition | K-E8 |
Order is fixed: S2 before any shadow or audit number is read; H is touched once, at S6.

## 5. K-AUTH count for this experiment
A relation is counted when it passes C2 at the tier's θ **and** is outside A by the strict test. **K-AUTH (E-AUTH1 reading) is met at E1 when at least 3 relations are counted with at least 2 outside A, at E2 when at least 1 is counted** (the experiment needs one promoted rule, not three; the three-relation reading is kept for the programme-level K-AUTH of the decision framework and reported beside). The census's 15/12 is a **capability count under assumption**; this experiment replaces it with a measured count for the lab-buildable subset, whatever its size.

## 6. Outcomes (mutually exclusive, in this order)
- **INCONCLUSIVE:** C2 supply not met for every relation (fewer than 40 non-target lineages, 30 sessions, 25 distinct values), or A6 not evaluable, or fewer than 60 paired lineage units for every relation. Action: supply only (lab breadth, falsifier's unit count); no change of rule or threshold.
- **NO-GO (echo path in this lab):** every relation fails C2 (structural echoes S > 0.05 in a held-out lineage, or credited bits below θ), or the contract retention fails systematically (K-E3), or a promoted rule's one-hit audit failure recurs after the conjunct fix.
- **AUTH-GO-STRONG:** at least one relation passes C1-C9 at **E2**.
- **AUTH-GO:** at least one relation passes C1-C9 at **E1** and none at E2.
- **PIVOT:** at least one relation passes C2 and C3 but every such relation fails C4-C7 for named reasons (A6 supply, selective error up, recall gain not significant). Action: the named repair only, one cycle.
Priors [G]: AUTH-GO-STRONG 0.07, AUTH-GO 0.23, PIVOT 0.33, NO-GO 0.15, INCONCLUSIVE 0.22. Reasons: NTP and DCE/RPC-UDP are the likeliest to pass C2 (lab pool has 2+ lineages), but SIP does not count, RTCP is narrow, A6's 5,300 units and the 60 paired units are the likeliest supply blockers.

## 7. Kill criteria (preregistered)
- **K-E1** (falsifier's locked rule): a structural echo S > 0.05 with non-degenerate values in any non-target lineage of a relation (held-out included): credited bits are 0 for that relation; it needs an excluding conjunct and a re-run with that lineage as dev (not scored on it).
- **K-E2** supply: INCONCLUSIVE, never a failure.
- **K-E3** any A1(a), A1(b), A5 or A11 failure by the candidate build: stop, rollback, root cause first; systematic failure is NO-GO.
- **K-E4** detection audit: any family with at least 10 sessions whose selective error rises beyond the C7 bound, or a target-family recall gain whose lower limit is not above 0 on H: the rule is not promoted.
- **K-E5** one hit on a labelled non-target session in the shadow audit: no promotion, incident names the failed assumption.
- **K-E6** K-D2 (cross-pair placebo outside the factor-3 band at two or more j in 4..10), K-D3 (the reflection screen removes more than 10 % of genuine target pairs), K-D4, K-D5 of D-039 apply verbatim.
- **K-E7** A6 not evaluable or failing: no authoritative label; the rule stays at P1 or P3 as the audit allows.
- **K-E8** the held-out set was touched before S6, a rule, screen or threshold changed after seeing H, or the label omits a required field: results void, fresh draw needed.
- **K-E9** A8 fails (pair-index memory or CPU above ceiling): the rule is not promoted until the limits are changed and re-run.

## 8. What the result would and would not show
**Would show:** that the echo-atom path can reach an authoritative label **under measured lab null, shadow audit, contract retention and a paired detection audit**, with demotion defined; or exactly which condition blocks it. **Would not show:** deployment precision, behaviour on real middleboxes, protection against anyone who can read the request, any statement about unseen lineages beyond the printed sentence, a path for families without an echo or integrity relation, or that the L1 learner can propose such rules (the rules here are spec-derived). It does not change cgate-v1/v2, θ, hashes or any frozen threshold, and is separate from E-L1/E-L1b (whose GO criteria are in DECISION_FRAMEWORK). The programme-level GO of that framework stays about the learned loop; AUTH-GO is evidence about the **authoritative tier**.

## 9. Roles and open items
Falsifier: lab data custody, S2, S3, S5, S6, A6's unit count, scoring. Engineer: lab pool and open lab, S1, S4, build hashes. Theory: this freeze, analysis, label text. PI: decision log, merges of document PRs. **Open for Lee:** (1) the ε for the authoritative tier (E1, E2 are registered both); (2) authority to turn a P4-E result into a product tier (outside this experiment); (3) whether A6's 5,300-unit requirement is to be met by lab units, which only the falsifier's unit definition decides.
