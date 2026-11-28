# SOURCE POOL PROPOSAL (Sonnet 1, track X) — proposal only, nothing to be built yet

Problem: after removing the synthetic source pool (FX-13) the sources are 11 binary engine families (>= 10 distinct messages), so m <= 8 after leaving out the target's lineage, about 7-8
independent clusters (L-X-10). That cannot resolve an accumulation curve or a library-bloat effect. This proposes ways to grow the pool with **real, independent** protocols and **never**
with output from a target generator.

## Rules every source must meet
1. Not produced by any target generator (sealed sets, v2); not part of the falsifier's Tier-2 held-out data (that data belongs to the falsifier and is never a source).
2. Lineage-disjoint from the targets it will be used against, per the cluster map the falsifier commits *before* the KB is built; new sources are added to that map.
3. Certified before KB entry (A-X-03): a source model enters only if its template passes the same certification as a target module (support, ambiguity, leakage checks), so a bad source cannot poison the KB.
4. No capture of external or user traffic (AGENTS.md). Synthetic local IPv4 loopback traffic from real implementations, or already-published artefacts, only; anything else is Lee's decision.
5. Provenance recorded per source: origin, author, licence, date, how labels were obtained.

## Options, with what each costs and risks
| # | Source | Independence | Label quality | Size gain | Effort | Main risk |
|---|---|---|---|---|---|---|
| S1 | **More engine families**: lower the cut from >= 10 to >= 5 distinct messages (about 25-31 binary families depending on the text/printable rule; checked on counts only, no costs computed) | Low (the engine authors' fixtures, mutations of few seeds, L-X-05) | By the reference; not independent | about 2.5x | Near zero | Models of 5-9 messages are poorly identified and biased toward CONST; certification (rule 3) will reject some; no gain in independence |
| S2 | **Real implementations on loopback**: run independent clients and servers (for example OpenLDAP, Samba, PostgreSQL, Redis, Mosquitto, Kafka, memcached, an NTP and a DNS server) and record the first message per flow; protocols disjoint from Tier-2 targets | High (third-party code and conventions) | By construction (we start the client) | 20-40 protocols | Medium-high: containers, per-protocol client scripts | Needs Lee's approval for source use (Tier 2 approval covers targets, not necessarily sources); one-message-per-flow limits diversity; loopback-only artefacts |
| S3 | **Published byte vectors from independent codec test suites** (open-source protocol libraries and conformance suites; RFC test vectors) | High (independent authors) | Labelled by the test name or spec | 20-50 protocols, few vectors each | Medium: licence review, extraction by hand | Vectors are curated edge cases, not typical traffic; licences; small n per protocol |
| S4 | **Published public packet captures** (existing third-party sample captures) labelled by an independent dissector | High | Dissector labels (independent of the engine authors but fallible) | Many | Medium | Not synthetic loopback; whether using published captures is allowed under AGENTS.md is Lee's decision; privacy and licence; label noise |
| S5 | **Specification-derived models** (parse structure from the engine's own parsers or RFC grammars as a KB, without data) | Low (conventions of the authors) | n/a | up to 85 | Medium | Not learned from data; a different arm (spec-derived KB), reference only |

## Recommendation
- **Phase 1 (free, now):** S1 with certification gating, reported as a sensitivity analysis only, not as a source of independence (L-X-05 applies in full).
- **Phase 2 (if Lee approves source use of real daemons):** S2 for 15-25 protocols across at least 6 lineage clusters, engineer-owned, disjoint from the falsifier's Tier-2 targets and from every sealed set.
- **Phase 3:** S3 as a cross-check of the KB on independently authored vectors; S4 only on Lee's decision.
- S5 only as an extra reference arm.

## What growth buys, and what it cannot
With about 30 sources in 10+ clusters, m up to 16 after lineage exclusion allows a comparison of the accumulation forms (Gamma_inf minus c/m against linear and constant) and a first look at library bloat
(H-X-04 U-shape) that m <= 8 cannot give. It does **not** fix: author correlation (FX-12), the one-short-message limit, or macro-only transfer being small (RESULT_STRUCTURE_SHARE).
The extra sources raise poisoning exposure (A-X-03), hence the certification gate and the H-X-12 non-regression gate. The statistical unit stays the lineage cluster, so growth helps only through new **clusters**, not more families inside the existing ones.
