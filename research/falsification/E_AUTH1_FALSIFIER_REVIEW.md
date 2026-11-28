# E-AUTH1 (D-040): falsifier review, A6 unit count and amendments requested before lock

Reviewed: `research/theory/E_AUTH1_PREREG.md` on branch `claude/project-thread-mz875z` (PR #46). The conditions I score are C2, C3, C5, C6, C7 and the lab data custody of C8. Agreement to lock is conditional on the amendments in section 3. No contract check applied to anything below.

## 1. C6 and A6: is it reachable? No, not with lab units

A6 (ACCEPTANCE_CRITERIA_v1_1) asks for an exact binomial upper bound of at most 1e-3 at 95 % on at least 5,300 independent units in the zero-failure case. The number comes from spending delta over up to 100 queries per hidden set (4.6e-4 per query needs about 5,300; a single query needs 2,995; with at most 5 queries per set the per-query delta is 1e-2 and the figure is about 4,600). The unit is an independent source, and my unit definition (L1 review A1 to A5) is the lineage-level source cluster: thousands of hosts running one implementation are one unit.

The lab can supply at most the number of distinct non-target (family, lineage) clusters with at least one eligible session: the pool has 136 family-lineages (67 held out), and fewer where the relation's transport and extent restrict eligibility. A zero-hit result on 136 units bounds the structural term at about 2.2 % at 95 % (3/136), not 1e-3. So:

- **Units that count toward A6, as written: at most 136, and fewer per relation. A6 is "not evaluable (supply)" for every lab relation.** I state this before the first run, as C6 requires. That makes K-E7 apply to all of them and the outcome INCONCLUSIVE or PIVOT, never AUTH-GO or AUTH-GO-STRONG, unless the criterion is changed by Lee.
- What the lab can bound is the **random and shared-value term**, on distinct non-adjacent values (about 6,000 sessions reaches 2^-24 by the pair argument). I will report that as a separately labelled **two-part figure** (structural: units and upper bound; random and shared-value: distinct values and bound). It is never relabelled as A6, because A6's units are independent sources, not distinct values.
- Ways to make A6 evaluable, all Lee's to choose: real traffic (shadow mode with counters only, the standing open ask), a public corpus with thousands of independent sources (which my unit definition would still cluster by implementation), or an explicit signed change to the A6 unit for echo rules. I will not make that change myself.

## 2. Other reachability findings

- **C4 supply for UDP relations.** Paired lineage units need both directions and the rule's extent. From the pool's transport mix, UDP non-target lineages (CoAP, DHCP, DNS, Kerberos, RADIUS, SNMP, SSDP, Syslog, TFTP, WireGuard, mDNS) number about 40, fewer than the 60 required, so UDP relations (NTP, STUN, IKE, PCP, DTLS) are INCONCLUSIVE at C4 unless the pool widens. TCP relations (TLS 1.3 session id, WebSocket, RTMP) have about 90 eligible lineages. The engineer's transport tags decide this exactly.
- **C1 headroom (iii) leaves few candidates.** The engine already has profiles for STUN, DTLS, QUIC, IKEv2, OpenVPN, WebSocket, NTP, SIP and TLS (PROTOCOLS.md). Families it already identifies at 0.95 recall are excluded by (iii), which leaves PCP, RTMP and IKEv1 candidates; PCP has one lineage and DCE/RPC-UDP none, so the list may hold one or two relations. **K-AUTH at E1 needs 3 counted relations with 2 outside A: likely unreachable.** The E2 reading (one relation) is the live one.
- **C7(ii) on H is not reachable by significance.** Held-out target lineages per family are 2 or 3. A sign test over 3 lineages gives a best one-sided p of 0.125, and a cluster bootstrap on 2 or 3 clusters is meaningless. Requiring a lower 95 % limit above 0 cannot be met.
- **C7(i) as a bootstrap bound across all families is the wrong tool.** The rule adds identifications only, so a non-target family's selective error changes only if the rule fires on its sessions. That is an exact count, not a statistic. About 40 families with an interval each also invites noise-driven failures.
- **C8 vs S2.** The null (S2) needs the held-out lineages decrypted, and the audit (S6) needs them again, so H is looked at twice, not once.
- **Label wording.** "claim eps = 1e-4 | 1e-6" overstates what the lab null supports (the structural term is not bounded statistically).

## 3. Amendments requested (before the first lab run, as the prereg allows)

1. **C6/A6:** record that lab units count 0 toward A6 as written, state the two-part figure in the report, and move AUTH-GO and AUTH-GO-STRONG out of reach for lab-only evidence. Priors in section 6 should reflect that (AUTH-GO and AUTH-GO-STRONG are about 0 without Lee's choice in section 1; INCONCLUSIVE is the mass).
2. **C4:** replace "at least 60 eligible paired lineage units" by "the number of eligible lineages for that relation's transport, published by the engineer before the run; INCONCLUSIVE if it is below 50" (50 is the number of zero-hit units at which a single rule reaches P1 in the loop, M = 1).
3. **C7(i):** replace by an exact check: **zero changed outputs on every non-target session** (any change is a hit under K-E5), reported per family, plus the cluster interval for information only.
4. **C7(ii):** replace by: target-family recall on H does not fall in any held-out lineage, rises in at least half of the held-out lineages with baseline abstention, and the pooled count of newly identified sessions is reported with its lineage count; require at least 5 held-out target lineages for a significance claim, otherwise the result is stated as consistency, not significance.
5. **C8:** H is decrypted for S2 (the null of the relation, rule hash frozen) and S6 (audit), each once per rule hash; a conjunct added after S2 for a structural echo consumes the touched lineage.
6. **Label:** replace "claim eps" by "tier E1|E2: random and shared-value term bounded at <x> on <n> distinct values; structural term over <k> lineages, unbounded statistically".

If these are accepted I lock E-AUTH1 with the A6 unit count above. If they are not, the unit count and the conclusion in section 1 stand regardless.
