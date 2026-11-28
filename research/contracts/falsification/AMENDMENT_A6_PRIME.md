# Amendment A6' to ACCEPTANCE_CRITERIA_v1_1 (registry audit plus composition)

**Status: IN FORCE on merge of this file to main, by Lee's chat approval recorded in section 7.** Before that approval this file was a draft; the section 6 list is kept as history. Lee chose option (b) of `research/theory/A6_OPTIONS_NOTE.md` on the decision card of 2026-11-28 20:25 UTC; that tap chose the direction, and the signature of section 7 covers the wording and numbers. Label on every result under it: `custody: convention + hash commitments, falsifier-held`.

A6 is Tier 0. This amendment is therefore a signed change of the kind of evidence A6 accepts, as the options note says. The original A6 row stays in force unchanged as route A6-E (empirical route, see section 3); this amendment adds route A6' beside it and does not delete it.

## 1. Text

> **A6' (Tier 0). False-positive bound for new capability, by two parts.**
> A new rule or capability may carry an authoritative label under route A6' only if both parts hold and the label carries the scope sentence of 1.4.
>
> **1.1 Random and shared-value term (empirical, STATISTICAL).** Measured by the protocol falsifier on its held-out lab data: the exact binomial upper bound at 95% (error spent per query, as in A6) on the rule firing on lab traffic that is not its target, counted on distinct values, is at most the threshold fixed in section 4 (T-R). Units are distinct values, not flows. The falsifier also reports the same bound on a uniform-null stream.
>
> **1.2 Structural term (estimated, label `ESTIMATED`, never STATISTICAL or PROVED).** Estimated by registry audit plus composition:
> (i) *Registry audit R-1.* A registry of at least N_reg public dissector or standard entries (N_reg floor in section 4) is searched for any co-implementer of the rule's parameter tuple and placement. The audit lists the entries searched, the match criterion and every match found. Zero co-implementers is the condition for the estimate in (ii); a match means the rule fails A6' and is handled as a collision, not as a statistic.
> (ii) *Composition.* The estimate is q = (3 / N_reg) x q_c x m_0 (the structural bound of the theory file, with q_c the collision probability of the rule's other constants and m_0 the unseen-design mass), and it must not exceed the threshold of section 4 (T-S). The theory's parameter values are recorded with the result and are part of what the falsifier samples.
> (iii) *Assumptions.* The estimate holds only under both of the following, which are named on every label and are not testable on held-out data:
> **ASM-1 (exchangeability of unseen designs):** implementations the registry does not contain behave, for the purpose of colliding with this rule, like the implementations it does contain.
> **ASM-2 (design independence):** the rule's check and its constant are chosen independently of one another by the unseen designs, so a collision needs both.
> A violation of either assumption is a reason to withdraw the label, not a statistic.
>
> **1.3 Falsifier sampling of the registry audit (mandatory).** The protocol falsifier, not the author of the audit, samples the registry audit. It draws at least max(59, 10% of the audited entries) entries with a seed it holds privately (only the seed's hash is committed), re-audits each independently, and compares with the audit's verdict. One disagreement fails R-1 for this rule. With 59 clean samples the falsifier may state that the audit's disagreement rate is below 5% at 95%, and the report says exactly that and no more. The falsifier also checks that the registry lists its sources and dates and that N_reg is the count of distinct entries.
>
> **1.4 Mandatory label scope sentence.** Every label under A6' prints, verbatim and unabridged:
> *"Random term bounded at [x] on [n] distinct values (STATISTICAL). Structural term ESTIMATED at [y] by registry audit of [N_reg] public entries plus composition, under ASM-1 and ASM-2; it is an estimate, not an empirical bound over independent sources. Not a bound for proprietary or unseen implementations beyond those assumptions, not a deployment precision, and craftable by anyone who has seen the request."*
> A report that omits or shortens this sentence fails A12 (claim hygiene).
>
> **1.5 Tripwires (required, not part of the bound).** One-hit demotion and the L1 audit stay in force for every rule labelled under A6'; a single false positive on independent traffic demotes the rule and voids its label until re-evaluated.

## 2. What this changes in the criteria

| Item | Effect |
|---|---|
| A6 | Unchanged. Becomes route A6-E. A rule may take either route; the label names which. |
| A6' | New Tier 0 route, text above. |
| A12 | The scope sentence of 1.4 is a claim-hygiene requirement; `ESTIMATED` is a fourth evidence label, never upgraded to STATISTICAL or PROVED. |
| A7, A8, A1 | Unchanged. |
| Stage plan | Authoritative labels under A6' need the registry audit R-1 done and sampled; until then the advisory tiers stay as they are. |

## 3. What it does not do

- It does not claim 10^-3 over 5,300 independent sources. That claim is A6-E and stays reachable only through a deployment-population route.
- It does not settle the unit question (lineage versus host in a named population) that the options note leaves open; A6-E still depends on it.
- It does not make the structural term testable. The falsifier can sample the audit and recompute the composition; it cannot test ASM-1 or ASM-2 on held-out data.
- It does not protect against anyone who can craft the message.

## 4. Numbers (fixed by the signature of section 7)

These were proposals until Lee's approval of section 7; they are now the pre-registered values. Changing one is a signed amendment. I have not re-derived the theory's constants (`STRUCTURAL_COLLISION_BOUNDS`) and quote them as the Theorist's [T] estimates.

| Symbol | Meaning | Value | Basis |
|---|---|---|---|
| T-R | Random-term bound | 2^-20 on at least 6,000 distinct values | options note: about 6,000 distinct values reach 2^-24; one margin of 2^-4 for the one-sided bound and per-query error spending. Falsifier to confirm against its own data. |
| T-S | Structural estimate ceiling | 10^-3 (the A6 number) | keeps the A6 number; the Theorist's estimate is 10^-6 to 10^-8, so the margin is large |
| N_reg | Registry floor | 2,000 distinct entries | options note: about 2,000 to 3,000 |
| Sample | Falsifier audit sample | max(59, 10%) with zero disagreements | rule of three |
| m_0, q_c | Unseen-design mass, collision probability | as recorded with each result | recorded, sampled by the falsifier |

## 5. Risks the falsifier records

- **Goodhart on the audit:** the list of public dissectors is not the dark mass of unseen designs. ASM-1 is the whole weight of that gap and is the likeliest place for the estimate to be wrong.
- **Echo rules** carry no long constant, so the composition gain is small (options note: about 10^-6); the label must say so for them.
- **Assumption erosion:** two named assumptions can be quietly widened by wording. Any change to ASM-1 or ASM-2 is a signed amendment, not a report edit.
- **A label that reads stronger than it is.** The scope sentence is the mitigation; it is mandatory and verbatim.

## 6. For Lee (history: asked before the approval of section 7)

1. Confirm the direction is option (b) as worded here, or tell me which sentence to change.
2. Fix the numbers of section 4.
3. Sign the final text. (Done: section 7.)

## 7. Signature

- **Approved by:** Lee Nadav, via chat, 2026-11-28 20:31 UTC (23:31 Asia/Jerusalem), message id cmsg_01HZERQioAbRPPw53sBZVkWJ1Tz5S25cj5RLF5qiA37ajx, text: "כן, תאשר את הבקשות pr" ("yes, approve the PR requests").
- **In reply to:** the coordinator's message cmsg_01HZERQioAbRPPw53sBZVkWJKsMheSUJc1bnrShrY5qUnS, which put PR #51 to him with the numbers: random term at most 2^-20 on at least 6,000 distinct values, structural ceiling 10^-3, N_reg at least 2,000 entries, falsifier sample at least max(59, 10%) with zero disagreements, assumptions ASM-1 and ASM-2, label ESTIMATED.
- **Text signed:** this file as merged. The coordinator's message summarised the text in its own words (it called the registry "the Wireshark registry"; the text says public dissector or standard entries) and linked the PR; the wording in force is the file's, and the numbers are those of section 4.
- **Reading note:** the reply "approve the PR requests" is read as approval of PR #51's text and numbers, as the coordinator relayed. It does not approve any other PR, any merge by an agent, or any change to ASM-1 or ASM-2, which need a new signed amendment.
- **Custody label:** `custody: convention + hash commitments, falsifier-held`.
