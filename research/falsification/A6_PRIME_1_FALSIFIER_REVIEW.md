# A6′.1 draft: falsifier review (D-047)

Reviewed: `research/theory/A6_PRIME_1_DRAFT.md` on the branch of PR #54 (head 7a17f6c). No contract check applied. All figures are ESTIMATED, not measured false-positive rates. Counts come from my own grep of the 1,721 dissector sources at the pinned Wireshark commit 2dead033 (the same sources as the registry audit, PR #62).

## 1. Does 300 hold per transport after collapse? No.
Method: files that register a port with `dissector_add_uint*("udp.port"|"tcp.port"|"sctp.port", …)` or the range and preference forms. Collapse: files with the same first name token (`packet-zbee-aps.c` and `packet-zbee-nwk.c` count once), trailing digits stripped. This is a mild collapse; a harder one gives fewer.

| Stratum | Direct registrations (files) | After collapse | Files that only mention the port string (preference, heuristic, table) added |
|---|---|---|---|
| UDP | 274 | 261 | 399 files, 372 collapsed |
| TCP | 257 | 251 | 363 files, 351 collapsed |
| SCTP | 33 | 33 | 38 files |
| UDP or TCP (union) | 434 | 415 | |

So the number of flow-capable designs itself is 261 (UDP) and 251 (TCP) on direct registrations, below 300 before the "decided" condition is applied. Counting every file that mentions the port string gets over 300 in each stratum, but those include files that only read a preference or call a table, so I do not count them as designs.

The decided count is lower. R-5 has 313 protocols with a both-direction sample, 151 on UDP and 205 on TCP (43 on both). The draft's sentence that the present counts "clear 300 narrowly (313 decided)" mixes strata: per stratum the decided counts are 151 and 205, both below 300. A UDP rule would sit at about half of the floor. These samples are synthetic dissector-test captures, so the counts are also upper bounds on what a rule can be tested on (a 16-byte relation needs a payload long enough at its placement).

## 2. Is M = 10 justified?
The derivation is N_min = 3·m₀·M/T-S. Two problems:
1. **The floor is linear in m₀, and m₀ = 10⁻² is a guess.** With m₀ = 5·10⁻² the same M = 10 needs 1,500 designs per stratum. The count floor cannot be set before m₀ is measured or bounded.
2. **M = 10 is built from 2.2 (the extractor's miss, sensitivity 0.45) times a safety factor of 4.5 that is a judgement.** The miss factor applies to the hidden-echo rate μ, which the D-045 sample measures; it does not need a count floor.
What the current counts give as margin, with the draft's own formula (m₀ = 10⁻², c = 0): UDP 151 decided gives 3·10⁻²/151 = 2.0·10⁻⁴, a margin of 5.0 against T-S = 10⁻³; TCP 205 gives 1.5·10⁻⁴, a margin of 6.8; the 313 union gives 9.6·10⁻⁵, a margin of 10, which is where "M = 10" comes from. A per-stratum floor of 300 therefore asks for something the data cannot give in the UDP stratum without about 150 more both-direction UDP designs.

## 3. Recommendation
1. State the requirement as a margin on the measured quantity, not as a count: ŝ_up/(1 − μ_up) ≤ T-S/M, with ŝ_up the rule-of-three or Clopper-Pearson upper bound over the decided designs of the rule's stratum, μ_up from the D-045 sample, and M declared before the run. Print N_flow, N_decided and stratum beside it.
2. If a count floor stays, set it per stratum with its own m₀ and say what m₀ is. Do not set it to the number today's union happens to reach.
3. The signed ceiling T-S is not at issue; a label stays "ESTIMATED".
4. Collapse rule: write it into the amendment (same file, same first token, versions, sub-dissectors), because my 261 and 251 move with the rule.

## 4. Not done
Hand check of the collapse (derivative families such as gtp/gtpv2 count as one here), the registry's per-transport IANA split, and the D-045 negative-validity sample.
