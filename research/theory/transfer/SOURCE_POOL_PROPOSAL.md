# SOURCE POOL PLAN (Sonnet 1, track X) — revision 2: Lee's approvals applied; nothing built yet

**Status (2026-11-28, Lee via the coordinator):** S2 (real client/server software in an isolated loopback environment) and S4 (public sample captures, including Wireshark's sample library) are **approved** as sources for the
transfer track, subject to the rules below; Lee prefers diverse, independently generated real traffic to synthetic fixtures. The approvals do not bypass any research gate: the design freeze, the falsifier's exclusive control of held-out data and the
cluster-map commitment still apply. S3 and S5 are unchanged. Nothing is built or downloaded until the PI approves the harness work.

Problem: after removing the synthetic source pool (FX-13) the sources are 11 binary engine families (>= 10 distinct messages), so m <= 8 after leaving out the target's lineage, about 7-8
independent clusters (L-X-10). That cannot resolve an accumulation curve or a library-bloat effect. This proposes ways to grow the pool with **real, independent** protocols and **never**
with output from a target generator.

## Rules every source must meet (revision 2 additions marked +)
1. Not produced by any target generator (sealed sets, v2); not part of the falsifier's Tier-2 held-out data (that data belongs to the falsifier and is never a source).
2. Lineage-disjoint from the targets it will be used against, per the cluster map the falsifier commits *before* the KB is built; new sources are added to that map.
3. Certified before KB entry (A-X-03): a source model enters only if its template passes the same certification as a target module (support, ambiguity, leakage checks), so a bad source cannot poison the KB.
4. No capture of external or user traffic (AGENTS.md). Synthetic local IPv4 loopback traffic from real implementations, or already-published artefacts, only; anything else is Lee's decision.
5. Provenance recorded per source: origin, author, licence, date, retrieval URL or image digest, how labels were obtained.
6. + **Strict separation of four things between training and held-out:** protocol **families** (and lineage clusters), **implementations** (product and version), **capture sessions** (a session or file used for training never appears in held-out, and
   vice versa), and **evaluation sources** (the dataset or generator an evaluation item comes from). A family used as a source is never a target; a held-out implementation of a target family is never in training.
7. + **The falsifier has exclusive control of held-out data.** Training-side agents never see held-out content; leakage checks against held-out are run by the falsifier, who returns pass/fail and counts, not content.
8. + **Duplicate and leakage checks across datasets** (below) before any source enters the KB.
9. + **Captures are untrusted input** (below).

## Options, with what each costs and risks
| # | Source | Independence | Label quality | Size gain | Effort | Main risk |
|---|---|---|---|---|---|---|
| S1 | **More engine families**: lower the cut from >= 10 to >= 5 distinct messages (about 25-31 binary families depending on the text/printable rule; checked on counts only, no costs computed) | Low (the engine authors' fixtures, mutations of few seeds, L-X-05) | By the reference; not independent | about 2.5x | Near zero | Models of 5-9 messages are poorly identified and biased toward CONST; certification (rule 3) will reject some; no gain in independence |
| S2 (**approved**) | **Real implementations on loopback**: run independent clients and servers (for example OpenLDAP, Samba, PostgreSQL, Redis, Mosquitto, Kafka, memcached, an NTP and a DNS server) and record the first message per flow; protocols disjoint from Tier-2 targets | High (third-party code and conventions) | By construction (we start the client) | 20-40 protocols | Medium-high: containers, per-protocol client scripts | Isolated loopback only; one-message-per-flow limits diversity; loopback-only artefacts |
| S3 | **Published byte vectors from independent codec test suites** (open-source protocol libraries and conformance suites; RFC test vectors) | High (independent authors) | Labelled by the test name or spec | 20-50 protocols, few vectors each | Medium: licence review, extraction by hand | Vectors are curated edge cases, not typical traffic; licences; small n per protocol |
| S4 (**approved with checks**) | **Published public packet captures** (Wireshark's sample library and similar) (existing third-party sample captures) labelled by an independent dissector | High | Dissector labels (independent of the engine authors but fallible) | Many | Medium | Licence, privacy and provenance must be verified per capture; label noise; duplicates across the library |
| S5 | **Specification-derived models** (parse structure from the engine's own parsers or RFC grammars as a KB, without data) | Low (conventions of the authors) | n/a | up to 85 | Medium | Not learned from data; a different arm (spec-derived KB), reference only |

## Checks required before a source enters the KB (S2 and S4)
**Provenance and licence (S4):** record origin URL, retrieval date, file digest, stated licence and any usage terms; skip a capture whose licence or provenance cannot be established; no redistribution of raw captures in this repository (store digests and extracted first-message
features only, unless the licence allows more).
**Privacy (S4):** strip or hash addresses, hostnames and credentials; keep only what the first-message template needs; drop captures that contain real user data.
**Untrusted input (S4, and S2 output):** parse in an isolated process with size, time and memory limits; no execution of anything from a capture; a fixed safe reader; never pipe capture content into a shell or a tool that follows embedded references.
**Labels:** a capture's protocol label comes from an independent dissector and port/heuristics, with the disagreement rate recorded per protocol as a label-noise estimate (fallible; not ground truth).
**Duplicates and leakage across datasets** (all pairs of: S1 engine fixtures, S2 loopback sessions, S3 vectors, S4 captures, and every earlier KB source), reported as an overlap matrix:
1. exact duplicates of the first message (digest of the bytes) and of the first 16 bytes;
2. near-duplicates: equal after masking fields that vary per session (lengths, counters, timestamps, random IDs) in a pre-registered way, and n-gram Jaccard similarity above a pre-registered threshold;
3. same session or flow (5-tuple and time, or capture file) appearing in two datasets, and the same file mirrored under different names;
4. same implementation and version across a training/held-out boundary (product and version fingerprint from banners or server strings);
5. identical protocol family or lineage cluster across the boundary.
Any hit is resolved by dropping the later item from training, never from held-out. The falsifier runs the same checks against held-out data and returns counts only.

## Recommendation (revision 2)
- **Phase 1 (approved):** S2 for 15-25 protocols across at least 6 lineage clusters, in an isolated loopback environment, engineer-owned; and S4 for the protocols they cover and for protocols loopback cannot reach (industrial, legacy). Prefer independently generated real traffic to
  synthetic fixtures. Disjoint from the falsifier's targets (v1, v2, Tier 2) by family, implementation, session and source.
- **Phase 2:** S3 as a cross-check on independently authored vectors.
- **S1** (engine families at >= 5 distinct messages) only as a labelled sensitivity analysis, since it adds no independence.
- S5 only as an extra reference arm.
- Everything above needs the falsifier's lineage and cluster map extended to the new sources **before** the KB is built, and PI approval before any harness work starts.

## What growth buys, and what it cannot
With about 30 sources in 10+ clusters, m up to 16 after lineage exclusion allows a comparison of the accumulation forms (Gamma_inf minus c/m against linear and constant) and a first look at library bloat
(H-X-04 U-shape) that m <= 8 cannot give. It does **not** fix: author correlation (FX-12), the one-short-message limit, or macro-only transfer being small (RESULT_STRUCTURE_SHARE).
The extra sources raise poisoning exposure (A-X-03), hence the certification gate and the H-X-12 non-regression gate. The statistical unit stays the lineage cluster, so growth helps only through new **clusters**, not more families inside the existing ones.
