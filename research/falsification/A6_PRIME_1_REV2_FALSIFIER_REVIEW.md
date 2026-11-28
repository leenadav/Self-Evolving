# A6′.1 rev 2: falsifier review

Reviewed: `research/theory/A6_PRIME_1_DRAFT_REV2.md` at head 72fe433 of PR #66. No contract check applied. Figures are ESTIMATED, not measured false-positive rates. I did not sign or approve anything.

## Verdict
The change of form (drop the count floor, require a margin on measured quantities) is right. **Do not send it to Lee yet**: one of the three measured quantities cannot be measured as written, one correction is applied to the wrong population, and the collapse rule is not complete. Each has a small fix.

## 1. Arithmetic checked
The Clopper–Pearson upper limits for c = 0 are right: 1 − 0.05^(1/151) = 1.96·10⁻² (UDP) and 1 − 0.05^(1/205) = 1.45·10⁻² (TCP). The margins in the c = 0 rows reproduce (for example UDP at μ_up = 0.05: 1.0·10⁻³ · 0.95 / 1.96·10⁻⁴ = 4.8). I did not recompute the c = 1 and c = 2 rows. The decided counts 151 and 205 are R-5's, from synthetic dissector-test captures.

## 2. m₀,up is not measurable at 95 % on 179 clusters (blocking)
The text asks for "the falsifier's measured 95 % upper limit of the unseen-design mass (Good–Turing on the stratum's lineage clusters)". Good–Turing gives a point estimate of the unseen mass (singletons over N). A one-sided 95 % high-probability bound on it (McAllester–Schapire) adds a slack of (2√2+√3)·√(ln(3/δ)/N), which is 0.69 at N = 179 and δ = 0.05. That is vacuous against 10⁻². The 5·10⁻³ to 10⁻² range quoted is a point-estimate spread, not a 95 % limit. So "m₀,up" as an upper limit cannot be issued by me, and every margin in §4 of the draft that rests on it is a point-estimate margin.
Fix, either: (a) define m₀,up as a point estimate with a bootstrap interval over lineage clusters and label the result "ESTIMATED, m₀ not bounded"; or (b) make m₀ an assumption of the amendment (a cap Lee signs, like ASM-2), stated in the label and not called measured. I recommend (b) with (a) printed beside it; a cap I can only support by a point estimate should not carry the word "limit".

## 3. The 1/(1 − μ_up) factor and which hidden rate it is (blocking)
The condition divides ŝ_up, which is a bound over **decided** designs, by 1 − μ_up, where μ_up is the hidden-echo rate among **undecided** entries (the D-045 sample). Those are different populations. The decided designs were tested; their miss rate is the test's sensitivity (0.45 on recalled echoes), not μ. The hidden mass from undecided designs is c_und ≤ μ_pl,up · N_und, which the draft's own §7 computes and finds no better than decided-only. Two things follow:
- The condition should say which correction it applies: a sensitivity correction on the decided c (needs a measured sensitivity at the rule's placement), or a hidden-mass term from undecided designs (needs μ at the **placement and width**, not "an echo exists"). It currently mixes them.
- μ must be measured at the rule's placement and width (4, 8 and 16 B), as the PI asked for D-045. A presence-level μ overstates the placement-level rate, and the provisional value 0.55 comes from famous recalled protocols, which is where echoes are.

## 4. Collapse rule (4) is not complete
Rule (a) merges by first name token, which also merges unrelated designs (`bt`, `ieee`, `gsm`): that direction is safe, it only lowers N. The unsafe direction is derivatives with different names that stay separate and inflate N: classicstun, stun and turn; ssl, tls and dtls; krb5 and kerberos; the ONC RPC programs that ride one parent (nfs, mount, portmap). Rule (b) names dcerpc only. Since c counts independent families sharing a placement, the merge that matters is among the designs that share it, and that is checkable by hand. I propose: the falsifier reviews the merges for every design that shares a rule's placement and for 59 hash-chosen other designs per stratum, and reports the count under the automatic rule, the harder rule and the reviewed list. The label already takes the larger q̂_up of the two counts; add the reviewed count to that comparison.

## 5. M and preregistration timing
M_min = 3 is defensible as a declared floor but it was chosen after the registry counts and the m₀ range were known, so it is not a blind preregistration. Say so in the text. A rule's own M is blind only if declared before its μ, its q_c and its lab null are read. Also, with m₀ as an assumption (item 2), M covers less than the draft says; I would not go below 3.

## 6. Smaller points
- §4's statement "any rule that reaches E1 or E2 passes A6′.1" uses q_c,up from rev 4 (10⁻¹ to 10⁻³), which are not yet measured on the lab pool. Mark it provisional.
- The v3.1 figures (892 flow-capable, 68 resolved, 27 placed) are the registry author's counts; I have not audited v3 or v3.1. The 800-odd undecided designs have not been sampled by me.
- Per-stratum N_flow for v3.1 is not recomputed; I will do that under rule (4) when the collapse list is agreed.

## 7. Measurable as written (my commitment)
q̂_up and c (by hand-checked relation tests), q_c,up on the lab non-target pool once the lab has it, the collapse report, and μ at placement and width from the D-045 sample. Not measurable as a 95 % limit: m₀,up (item 2).
