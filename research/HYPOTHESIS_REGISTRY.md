# Hypothesis registry

Source of truth for statements: the owning file (`theory/RESEARCH_HYPOTHESES.md`, as amended by
`theory/RESPONSE_TO_CHALLENGE.md`). Status: proposed / open / weakened / restated / withdrawn / deferred / supported / refuted.
Updated after Phase B (falsifier challenge C-01..C-14). No hypothesis has experimental support yet.

| ID | Current statement (short) | Prior | Status | Notes |
|---|---|---|---|---|
| H-T-01 | split: (a) false-alarm check is a unit test; (b) nuisance-structure discrimination ≥ 90 % vs ≤ 1 % FA | 0.5 synth / 0.3 transfer | restated (C-01) | gap detection already near-free in the engine (906/906) |
| H-T-02 | MDL ≈ CV/BIC within ±2 pp by TOST, power ≥ 0.8; else no equivalence claim | 0.35 testable & equivalent | restated (C-02) | DSL ≈ Autograph/Polygraph space; MDL has little room |
| H-T-03 | uniform-null calibration only; AUROC claim dropped | n/a | restated (C-03) | unit test, not hypothesis |
| H-T-04 | recall ≤ Good-Turing ceiling; report n_eff | 0.8 | open, analysis only (C-04) | needs ≥ 3 implementations per protocol |
| H-T-05 | specificity budget; for pattern rules ≥ 2^-45 floor from the 7-byte literal rule | 0.95 | restated (C-05) | TCP flow FP = single final-buffer evaluation; 1-(1-p)^k only for UDP |
| H-T-06 | deployability per system in S_A ∪ S_B (spec-assigned); supported only at n_units ≥ 300 unknown-path negatives (FP bound ≤ 1 %); no credit to learning in S_A | 0.6 | restated twice (C-06, T3/T4) | below n_units 300 → inconclusive |
| H-T-07 | first message ≥ 80 % of information | 0.65 | deferred (C-07) | test bed only; not in MVE |
| H-T-08 | drift as codelength change | n/a | withdrawn for signature landing (C-08) | channel unreachable; no family likelihood |
| H-T-09 | noise tolerance vs Hamsa-style B2; consistent poison accepted | 0.8 / 0.9 | restated, optional (C-09) | threat replication |
| H-T-10 | H-T-10′ (rev 2): outer-phase dispatched flows identical (final + events); inner-phase, End/Wait and residual effects enumerated | 0.7 (i); 0.9 (ii expected change) | restated twice (C-10, T1/T2) | MVE Stage 1; inner `SetSignatures` at inspector.go:344,788,1080 |
| H-T-11 | H-T-11′ exact vs independent exact + χ² on relaxed patterns (code check); H-T-11b′ ≥ 10 % of B1g rules with certified FP ≤ 1e-9 still fail empirically on unknown-path negatives | 0.85 / 0.6 | restated twice (C-11, T7/T8) | |
| H-T-12 | conformal adds nothing | 0.7 | dropped (C-12) | |
| H-T-13 | contribution claim withdrawn; open prior-art question | 0.3 | withdrawn / open (C-13) | falsifier owns |
| H-COV | coverage of reach ∧ expr_spec among a pre-registered real-protocol sample (|T| ≥ 30) ≥ 30 % | 0.2 (stop prior 0.3) | **measured, inconclusive: not refuted, not established** | Stage 0: G0 passes (32.7 %, 20.3-47.1 %); held-out specific coverage 3.8-11.5 % (Stage 0 follow-up); H4 (variants, real T of 40, 16 described): point 2.5-5 %, exact upper limit 11.3-14.9 %, so neither stop (upper > 10 %) nor proceed. The 24 undescribed headings must not count as uncovered for a stop (POC_PHASE_F_REVIEW §4) |
| H-B1 | learning value in S_B: lower limit of (M − best baseline) ≥ 0 and point ≥ 5 pp; "no value" only if upper limit < 5 pp; else inconclusive | 0.1 shown | proposed, rev 2 (Stage 2, blocked) | baselines incl. B1o, B2 full form, BM, BH |
| V1-V19 | Variant predictions (MVE_PROPOSAL §10.4): reach (B), matching (C), combination (D), loss attribution, bits-predict-collisions, cost/memory/latency, isolation, abstention | see §10.4 | **scored after H3 and H4** (VARIANT_SCORING_H3.md; POC_PHASE_F_REVIEW §2.2) | V6 not supported; V10 mixed; V3, V4 untestable on H4; V1 inconclusive; V7, V11, V18, V19 hold weakly; G-V2 not met; Stage 2 blocked |
| F1-F10 | Fundamental limits (LIMITATION_CLASSIFICATION §2) | n/a | classification | F1 (bits floor) and F2 (tail of null unvalidatable) are the load-bearing ones |
| V1,V3,V4,V5,V6 | priors rebased after Stage 0 follow-up (D-010): 0.5 / 0.4 / 0.3 / 0.4 / 0.3; new: any variant > 50 % held-out 0.05 | see VARIANT_DESIGN_REVIEW_R2 §5 | amended before any variant run | |

| H-X / FX | Cross-protocol transfer and compositional learning (own registry) | see that registry | **concluded as an instrument limit**, not a negative result on transfer | `theory/transfer/` (PR #5), `falsification/transfer/` (PR #4), harness in `experiments/transfer_harness/` (PR #7); Phase F review |
| H-C / FC | Contract-governed architecture evolution (own registry) | see that registry | in progress, own lanes | `contracts/theory` (PR #10), `contracts/falsification` (PR #8), `contracts/engineering` and `contracts/baseline` (PR #9) |
| H-N0 | Structural census: ≥ 3 of 40 real protocols are C-only (no 7-byte run) and `verified`-capable at some N ≤ 190; median needed N of the non-A-covered ones ≤ 909 | 0.35 [G] | proposed (NEXT_STEP_PLAN_NEGATIVES §4 E0) | kill: < 3 C-only at N ≤ 909 → structure-limited, redirect |
| H-N1 | Feasibility: ≥ 72 TCP c2s and ≥ 40 UDP c2s family-units from licence-clear loopback software | 0.35 / 0.3 [G] | proposed (E1) | a miss is "data-limited", not a protocol result |
| H-N2 | Scaling: `verified` count follows m_fresh·log₂(N/1.609) ≥ θ; (a) none above the formula, (b) ≥ 80 % of the formula's rules verified | (b) 0.6 [G] | proposed (E2) | |
| H-N3 | Calibration of the verification procedure: ≤ 25 % of ~300 short calibration rules exceed `p_cert` on held-out families | 0.6 [G] | proposed (E2) | failure → gate v3 |
| H-R1 | Extended census (E0b): ≥ 3 of 40 protocols C-only `verified`-capable at N ≤ 190 at κ = 0.5 once relations, server first-turn and echo/seq components are counted | 0.4 [G] | proposed (REDIRECT_PROPOSAL §6) | kill K-E1 |
| H-R2 | Dependence: ≥ 70 % of component pairs have joint / cross-flow-shuffle ratio ≤ 2 on negative flows | 0.5 [G] | proposed | kill K-E2 |
| H-R3 | Variant E-a passes isolation and bounds (zero authoritative difference, ≤ 512 B + 64 B per flow, work ≤ X_flow) | 0.9 [G] | proposed | K-E3, K-E4 |
| H-R4 | After the E1 corpus, E-a has ≥ 3 more `verified` protocols than D (new falsifier commitment, one look) | 0.25 [G] | proposed | K-E5 |
| H-DI-1 | Governance group (tiers, separation of authority, fail-closed admission, evidence binding, hash-chained log, mode labels) transfers to a second domain with only an adapter | 0.75 [G] | proposed | any core edit encoding a protocol or classification concept (DOMAIN_INDEPENDENCE_ASSESSMENT §5) |
| H-DI-2 | Anchored comparison and query-budget accounting transfer (different behaviour metric) | 0.65 [G] | proposed | metric not a pseudometric on the domain |
| H-DI-3 | E-process / e-BH promotion transfers where a per-unit hit event exists (WAF yes, scheduler no) | 0.50 [G] | proposed | unit independence cannot be stated on the WAF |
| H-DI-4 | FP ledger and the θ law transfer | 0.35 [G] | proposed | no usable benign unit definition |
| H-DI-5 | Behavioural verifier harness transfers (comparator changes) | 0.45 [G] | proposed | harness bakes in protocol-shaped answers |
| H-DI-6 | Learner, atoms, cgate transfer | 0.10 [G] | proposed | (a transfer would be a surprise) |
| H-DI-7 | Full cycle independence on a far domain (scheduler) with only an adapter | 0.20 [G] | proposed | A6-type claims have no analogue |
| H-TB-1 | Authoritative admission R-adm (conjunction over complete bound evidence, absent or error = reject) is exhaustively testable (768 cases) and no experimental result can print the authoritative label | 0.9 [G] | proposed | TM-1 to TM-3 (TRUST_BOUNDARY_MODEL §8) |
| H-TB-2 | The K-step scenario with an FP-budget ledger stops admission at the budget; without a ledger K valid rules can exceed it | 0.9 [G] | proposed | TM-6 |
| H-TB-3 | Fable H8 ownership: for disjoint-region rules, installed FP error over T retries is at most g·ln(1+0.582T)/k independent of the rule count, valid only with fresh k-samples per try (our lab null is reused), random term only | 0.3 [G] | proposed, not adopted | E-FL-04 |
