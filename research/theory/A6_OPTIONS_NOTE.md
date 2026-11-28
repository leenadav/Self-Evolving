# A6 and authoritative labels: options for Lee (Sonnet 1, 2026-11-28)

**For Lee's decision; nothing here changes a signed criterion.** A6 is Tier 0 in the protected criteria v1.1 (`ACCEPTANCE_CRITERIA_v1_1.md`): the false-positive bound for new capability must be ≤ 10⁻³ (exact binomial, 95 %) on **at least 5,300 independent units** in the zero-failure case. Only a signed amendment can change it. Labels: **[T]** derived, **[G]** guess.

## The problem in three lines
- The falsifier's unit is the **lineage-level independent source** (implementations that share code are one unit). The traffic lab has at most **136** non-target (family, lineage) clusters, so a zero-hit result bounds the **structural** term at about 3/136 ≈ **2.2 %**, not 10⁻³ [M, falsifier's review of E-AUTH1].
- What the lab **can** bound is the **random and shared-value term** on distinct values (about 6,000 distinct values reach 2⁻²⁴); that is a different quantity, not A6.
- A hard question hides under the numbers: **if "unit" means lineage everywhere, 5,300 independent units may not exist in a stratum at all**, even in real traffic (the number of distinct implementations emitting a given kind of first message is limited). Real traffic would then help only if A6's unit is read as the **distinct source (host)** in a **named deployment population**. Which reading A6 intends is for Lee and the falsifier to fix; the options below depend on it.

## Option (a): keep A6 unchanged
- **Buys:** the strongest claim: "≤ 10⁻³ per independent benign source on ≥ 5,300 sources", independent of any mechanism argument; the contract stays intact; no precedent of weakening a protected criterion.
- **Costs:** **no authoritative label until a large independent-source corpus exists.** The lab cannot supply it. Routes that could: shadow counters in a deployment (hosts as units, counters only; at 100 new sources per day about 53 days, at 1,000 per day about 5 days [T]) or a very large public corpus, both subject to the unit reading above and to Lee's data-access decision. Until then the pipeline stops at the advisory tier (P1/P3) and the lab continues to produce the measured two-part null.
- **What the claim would mean:** "this rule has fired on at most 1 in 1,000 independent benign sources, at 95 %, in the evaluated population." **Would not mean:** a bound for unseen populations, or a guarantee against crafted input.

## Option (b): A6′ = bound the structural term by registry audit plus composition (argument B)
- **What it is:** replace the empirical 5,300-source count by two certified parts: (1) the **random and shared-value term** from the falsifier's measured lab null, and (2) the **structural term** from the registry audit R-1 (no co-implementer of the same parameter tuple and placement among at least about 2,000-3,000 public dissector or standard entries) **composed** with the rule's other constants (a collision needs both), giving a **design-level estimate** about q̄ ≤ 3/N_reg × q_c and, times the unseen mass m₀ ≈ 10⁻², of order 10⁻⁶ to 10⁻⁸ for rules with a real constant, but only about 10⁻⁶ for echo rules that are **outside A** (they carry no long constant) [T from STRUCTURAL_COLLISION_BOUNDS §2].
- **Buys:** a numeric structural bound far below 10⁻³ that does not need thousands of sources; the pipeline can reach an authoritative label with lab evidence plus the registry audit; one-hit demotion and the L1 audit remain as tripwires.
- **Costs:** the structural term is a **design-level estimate under two stated assumptions** (exchangeability of unseen designs, design independence of the check and the constant), **not an empirical bound**; the falsifier cannot test it on held-out data; it needs the registry audit to be done and sampled by the falsifier; it is **a change of the kind of evidence** A6 accepts, so it needs a signed amendment of a Tier 0 criterion; for echo rules the composition gain is small. Risk: Goodhart on the audit (the list of public dissectors is not the dark mass).
- **What the claim would mean:** "no co-implementer found among N_reg public entries; random term bounded at x on n distinct values; structural term estimated at ≤ y under named assumptions." **Would not mean:** an empirical bound over independent sources, a statement about proprietary lineages beyond the assumption, or protection against anyone who can craft the message.

## Option (c): A6 scoped to "lab-attested lineages", the label naming the scope
- **What it is:** evaluate A6 on the lab's lineages only, **lower the numeric threshold to what the lab supports** (zero hits over k lineages, structural bound 3/k, about 2.2 % at 136), and print the scope on the label.
- **Buys:** a label soonest, with no new evidence kind and no assumption about unseen designs; honest about its scope.
- **Costs:** the numeric claim is **two orders of magnitude weaker** than A6 (2.2 % versus 10⁻³ per lineage): a rule certified this way could, within the bound, mislabel about 1 in 45 unseen implementations. Calling that **authoritative** invites misreading; it also changes A6's threshold, not only its scope, so it also needs a signed amendment.
- **What the claim would mean:** "no false positive on k lab-attested lineages; unseen lineages bounded at ≤ 3/k only." **Would not mean:** the 10⁻³ of A6, ε = 10⁻⁴, or any deployment precision.

## Comparison
| | (a) keep A6 | (b) A6′ registry + composition | (c) lab-attested scope |
|---|---|---|---|
| Authoritative label reachable with the lab alone | no | yes, if the registry audit is done and signed | yes, at a weak scope |
| Structural claim | ≤ 10⁻³ over ≥ 5,300 sources (empirical) | ≲ 10⁻⁶ to 10⁻⁸ (estimate under assumptions) | ≤ 2.2 % per lineage (empirical, small N) |
| Evidence kind | empirical | empirical (random term) + argument (structural) | empirical, small N |
| Needs a signed amendment | no | yes (kind of evidence) | yes (threshold and scope) |
| Main risk | no label for a long time | assumptions untestable on held-out data | label overstates meaning |
| Time to a first label | needs real-traffic route (days to weeks after access) | after the registry audit | immediately after E-AUTH1 |

## Recommendation [G]
1. **Keep A6 unchanged** and settle the unit question with the falsifier (lineage versus host in a named population), because that decides whether option (a) is reachable at all.
2. Use (c) **only under another name**: a tier called "lab-attested (not authoritative)" that carries the weak numbers openly, so the pipeline is exercised end to end without calling the result authoritative.
3. Treat (b) as the **argument-based route to an authoritative tier**, to be chosen only after the registry audit R-1 exists and the falsifier has sampled it, and only if Lee accepts a design-level estimate for the structural term; pair it with the L1 audit and one-hit demotion.
4. Pursue the **deployment-population route** (hosts as units, counters only) in parallel, which is the only way A6 can be met as written and the only one that measures rather than argues.
Every label under any option prints the scope sentence and "craftable by anyone who has seen the request".
