# Domain independence assessment (Sonnet 1, Theorist, 2026-11-28)

**Status: theory and a preregistered test of the claim, for the PI and the falsifier (D-049). Deliverable `DOMAIN_INDEPENDENCE_ASSESSMENT.md` of Lee's directive, section 12. It claims nothing is domain-independent yet.** Lee's rule (section 9): *do not claim domain independence until it has been demonstrated across structurally different domains.* The programme has **one** domain (protocol detection). Everything below is therefore a **hypothesis with a stated way to fail**, ranked by how likely it is to survive, never a finding. Labels: **[T]** derived, **[R]** read from the repository, **[G]** guess.

## 0. Answer first
1. **Today's evidence for domain independence is zero domains beyond the first.** What exists is an *argument by abstraction*: some mechanisms are stated over objects (a decision, an evidence record, a hit probability) that do not mention bytes or protocols. That makes them *candidates* for reuse; it does not show they are.
2. **Sorted by how much domain it assumes** (most reusable first): governance (tiering, separation of authority, evidence binding, fail-closed admission, hash-chained log, mode labels); evolution mechanics (anchored comparison, query-budget accounting, e-process and FDR promotion, demotion monitor, ledger of false-positive budget); domain-specific evaluators and projections; knowledge representations; acceptance criteria and their numbers. **The first two groups contain no protocol concept in their statements; the third to fifth are protocol detection.**
3. **A second domain demonstrates independence only if it is structurally different in the three respects below and the core runs unchanged** (§4). A WAF rule engine is *close* to the first domain (a classifier over a byte stream with a benign majority); a load balancer is *far* (no classification, a performance objective). I propose a near domain first to test the engineering, a far domain second to test the theory, and I treat either alone as insufficient.
4. **The most likely failure points are not the mechanisms but their inputs**: what counts as an independent unit, what the "benign" or "negative" population is, and where a correctness oracle comes from. Those are domain-specific and carry the weight of every statistical claim here.

## 1. Component classification [R from the repository; classification is mine]
| Component | What it assumes about the domain | Class | Reuse prospect [G] |
|---|---|---|---|
| Contract tiers (Tier 0 protected, Tier 1 amendable, Tier 2 characterisation), monotone contract order (`contracts/theory/CONTRACT_THEORY.md` §6) | contracts are typed predicates over an observable projection | **domain-independent governance** | high |
| Separation of authority, TB1 to TB6, fail-closed admission R-adm, mode labels (`TRUST_BOUNDARY_MODEL.md`) | principals, write sets, evidence records | domain-independent governance | high; custody is organisational, not technical |
| Evidence binding (candidate, anchor, verifier, criteria, data hashes), hash-chained decision log, deterministic replay (`l1_loop` `log.go`, `Replay`) | a candidate is an artefact with a hash; decisions are discrete | domain-independent governance | high |
| Anchored comparison (Props 3.1, 3.2); stepwise versus anchor | a pseudometric on behaviour over a distribution | domain-independent evolution mechanism | high (needs a behaviour metric, which is domain-specific) |
| Query-budget accounting and error spending (Props 5.1, 5.2) | a held-out set, one verdict per query | domain-independent evolution mechanism | high |
| E-process promotion, e-BH over a fixed pool, floored demotion monitor, union FDR (`LOOP_L1_SPEC.md` rev 1 to 4, `l1_loop`) | a Bernoulli **hit** event per independent unit under a null of rate ≤ ε | evolution mechanism whose **event definition is domain-specific** | high where "false positive on a unit" is defined; **none** where the objective has no such event (scheduling, latency) |
| Aggregate FP budget ledger (P-budget, `TRUST_BOUNDARY_MODEL.md` §5), θ = log₂(2R/ε) law | a rule count R and a per-rule false-positive event | evolution mechanism, classifier-shaped | medium |
| Verified-bits law, bit accounting, cgate (`cgate-v2`), null models | first-message byte distributions, independent-source units, bit-rate of constants | **domain-specific evaluator** | low as code; the *shape* (credited information ≥ θ against an empirical null) may travel |
| Behavioural verifier (parity over 7,474 public and 4,898 hidden cases, mutation campaign) | answers are deterministic classifications with an `unknown` verdict; a frozen reference | domain-specific evaluator (the harness idea is generic) | medium: the harness is reusable, the comparator and corpora are not |
| Resource verifier (RSS, CPU ratios to a baseline) | a workload that exercises the engine | generic harness, **domain-specific workloads** | medium |
| Rule atoms and builders (`variant F`: lineage-constant atoms, `check`, `echo`), learner proposer P1 to P6 | protocol messages, offsets, checksums | **domain-specific knowledge representation** | low |
| Acceptance criteria v1.1 (A1 to A12), A6′, ANCHOR_D0, θ numbers | protocol corpus, source independence, collision freedom | **domain-specific acceptance criteria** | low as numbers; the *form* (retention, collision freedom, FP bound, resources, channel separation) is a template |
| Decision framework GO/PIVOT/NO-GO, hypothesis registry, falsifier custody | research governance | domain-independent process | high, and not engineering |

## 2. What a new domain must supply (the interface), in the order the evidence needs it
1. **An observable projection π and an executor Exec** that returns π(output) and a cost for any input (CONTRACT_THEORY Defs 1 to 3). Without π no contract is well posed.
2. **An anchor** D₀ (the existing engine) and the unit of "same behaviour" (equality, tolerance, ranking agreement).
3. **A correctness or utility reference that is not D₀.** This is the minimum external information the question to Fable asks for (§3).
4. **A population of independent units for the negative class** and the definition of independence (source, session, tenant, flow). The lineage-versus-host question of A6 is the protocol instance of this.
5. **A cost map** and a workload for resource contracts.
6. **An adversary model**: who can craft inputs (the protocol detector's labels say "benign traffic only; craftable by anyone who has seen the request").
7. **An owner-held amendment authority** (TB3) and a custody arrangement for held-out data (TB1, TB2).
Anything the core needs that is not in this list is a leak of the first domain into the core and counts against independence (§4).

## 3. What can be extracted from an engine, and the minimum external information [T]
- **From D₀ alone one can extract only a retention contract** (equivalence or conservative extension on the region probed): any predicate extracted from D₀'s own behaviour is satisfied by D₀, so it protects but cannot certify improvement. Query access gives behavioural contracts; code access adds structure (dispatch, budgets, resource counters), which is where cheaper, higher-rung contracts live (CONTRACT_THEORY §7).
- **New capability requires information not in D₀.** To certify a rule at false-positive level ε among R rules, the independent evidence must supply at least **θ = log₂(2R/ε) bits** (the verified-bits law), and by definition bits derived from D₀'s own answers are not independent of D₀. In the protocol domain that independent information is the **specification layer** (checksums, echoes, field relations) and the **independent negative corpus**; in another domain it is whatever plays that role.
- **Minimum external information, stated as a list:** the projection and incidental-field declaration; a reference for correctness of *new* behaviour (a specification, an independent labelling, an oracle engine, or a human); a negative or benign population with a unit definition; the owner's thresholds; a workload. **I cannot give a bound on its size; I can say it grows with the strength of the claim (θ bits per rule) and with the adversary's power.**
- **Conditions for acquiring capability while preserving protected properties:** conservative extension on a fixed protected region (Prop 3.1), anchored statistical retention under a spending budget (Props 3.2, 5.2), and a false-positive budget ledger (P-budget). These are sufficient for the *named* invariants and say nothing about unnamed ones (`TRUST_BOUNDARY_MODEL.md` §6).
- **How accumulated knowledge can help later cycles [G]:** as priors on which atoms and relations to propose (the learner's rarity ladder and rule templates), as reusable negative corpora with their independence structure, as a registry of previously falsified proposals (which lowers the per-cycle query cost), and as the ledger itself. **None of this is measured**; E-L1 and E-L1b are inconclusive on supply [M, falsifier].
- **How verification can stay independent while the system gets more capable:** a fixed-capacity verifier with a bounded query channel certifies an arbitrarily capable proposer only at a cost that grows with log T_total in sample size (Prop 5.2), and only for failure modes the verifier's data can express. A proposer that can create inputs outside the verifier's expressiveness (new classes of behaviour) defeats it silently. **I do not know a general answer; it is a question for the Fable lab** (the *verifier-capability-gap* problem, a cousin of scalable oversight and of adaptive data analysis).

## 4. How structurally different must the second domain be? [T]
A domain is **structurally different** from protocol detection if it differs in all three of:
- **(D1) Objective shape.** Protocol detection: classification with abstention, false-positive risk, retention of a frozen answer set. *Different:* a scheduler or load balancer (no classification; a utility such as latency or fairness; harm is distributional, not per-unit); a router (routing correctness plus stateful sequences).
- **(D2) Negative or benign population.** Protocol detection: first messages of independent sources. *Different:* requests whose benign class is open-ended and adversarially shaped (WAF), or no negative class at all (scheduler).
- **(D3) Input structure.** Protocol detection: a short prefix of a byte stream. *Different:* long stateful sequences, structured documents (HTTP with parsed fields), or numeric traces.
| Candidate | D1 | D2 | D3 | Assessment |
|---|---|---|---|---|
| WAF rule engine | near (block or allow with false positives) | partly different (benign is open-ended, attackers adapt) | partly different (parsed HTTP) | tests the engineering and the FP machinery; **a near domain**; adversarial adaptivity is a new threat to TB5 |
| L7 proxy router | different (routing correctness, stateful) | different (no "negative") | different (multi-message sessions) | tests contracts, anchors, governance; the e-process may not apply |
| Load balancer or scheduler | **far** (utility, no classifier) | none | different (traces) | tests the theory; the FP machinery and A6-type budgets **do not transfer**; resource and retention contracts do |
**Demonstration criterion (preregistered) for any claim of domain independence of component X** [T/G]:
1. **Unchanged core.** X runs in the second domain with **no change to its source** beyond configuration and the declared domain adapter; the change count (lines or interface changes in X) is reported, and a nonzero count in X is recorded against X.
2. **End-to-end cycle.** The eleven scenarios of Lee's section 8 (accept, regression, contract violation, resource, criteria weakening, missing verifier, verifier failure, tampering, build failure, replay, multiple valid improvements) run in the second domain with an **independently designed** mutation set and the falsifier's custody of that domain's held-out data.
3. **A third observation.** A claim on one pair of domains may be coincidence of similarity; **one near and one far domain** are required before a component is called domain-independent, and the far domain is allowed to falsify it.
4. **Statement of scope.** Independence is reported **per component**, with the interface items of §2 that the component actually needed.

## 5. Hypotheses, with predictions and how they fail [G priors]
| ID | Hypothesis | Prediction (registered before the second domain) | Falsified by | Prior |
|---|---|---|---|---|
| DI-1 | The governance group (§1 rows 1 to 3, mode labels, fail-closed admission) transfers with only an adapter | zero lines changed in these components for a WAF; at most an adapter for a scheduler | any core edit that encodes a protocol or classification concept | 0.75 |
| DI-2 | Anchored comparison and the query-budget accounting transfer | the same code with a different behaviour metric | the metric cannot be a pseudometric on the domain's behaviour | 0.65 |
| DI-3 | The e-process and e-BH promotion transfer **where a per-unit hit event exists** | transfers to the WAF; does not apply to the scheduler | it fails on the WAF because the unit independence assumption cannot be stated | 0.50 |
| DI-4 | The FP ledger and the θ law transfer | holds on the WAF with a different ε and R | the benign population has no usable unit definition (open-ended adaptive traffic) | 0.35 |
| DI-5 | The behavioural verifier's *harness* (build, run, compare, resource) transfers | a changed comparator, the same harness | the harness bakes in protocol-shaped answers (`unknown` verdict, first-message cases) | 0.45 |
| DI-6 | Learner, atoms and cgate transfer | they do not; reported as domain-specific | (a transfer would be a surprise) | 0.10 |
| DI-7 | Full cycle independence on a far domain | scenarios of section 8 pass on a scheduler with only its adapter and its own evaluators | A6-type claims have no analogue and the cycle needs a different admission statistic | 0.20 |
**Overall [G]:** the probability that the *governance and budgeting core* generalises across a near and a far domain with small adapters is about 0.4; the probability that the *whole* engine (learner, atoms, acceptance numbers) does is under 0.1. These are guesses about a future experiment, not evidence.

## 6. Risks to the claim itself
- **Abstraction without content.** A core stated over "decisions and evidence" is reusable only if every domain can supply its inputs honestly (the unit definition, the correctness reference); the *hard* parts of this research (independent sources, bit-accounting, echo structure) live in those inputs.
- **Overfitting the core to the first domain.** The core was designed while its only user was the protocol detector; reuse costs may appear exactly where defaults encode it (unit = distinct source, `unknown` as a verdict, first-message windows).
- **Adversarial domains change the threat model.** A WAF's inputs are chosen by attackers *after* seeing the engine's behaviour, which strengthens the case for TB5 and weakens anything resting on "benign traffic only".
- **Governance is not the bottleneck.** If the second domain's acceptance criteria cannot be written (no correctness reference), the architecture is blocked at §2 item 3 before any mechanism matters.

## 7. What I ask for
**PI:** keep the claim at "candidates for reuse" in every report until DI-1 and DI-2 have a second domain behind them; **do not generalise the implementation** before the protocol experiments justify it (Lee, 17:37). **Falsifier:** review §4's criterion and §5's predictions for loopholes; design the second domain's mutation set. **Engineer:** record the interface of §2 as it is actually used by the L1 loop and the verifier, so a second domain's cost can be measured against it. **Fable lab:** the questions of section 10 of the directive are sent separately (verifier-capability gap, minimum external information, extractable contracts).
