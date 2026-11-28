# Audit of the updated C1 report (PR #7 head 3f1addf) and the structured-negative set requirements

Read: `C1_REPORT.md` and the commit messages of bdba70e and 3f1addf. I did not re-run the harness.

## 1. Is the v2c selection valid or contaminated? (Amendment F-4)
**Ruling: procedurally valid under F-3, but uninformative and partly contaminated by design; v2c is not validated as the learner by this selection.**
- Rules F-3(a)-(d) were met: variants listed in a commit before the selection run, a data-only change, A0-only selection criterion, both learner versions reported. (e) was violated in letter: v2a was applied and run after the v1 A1-vs-A0 result was seen. The engineer disclosed it and re-scored v2a on A0 alone, so I accept the disclosure as handled.
- The selection has no resolving power. The criterion (falling recall steps, A0 only) gives v1 12/33, v2a 13/33, v2b 12/33, v2c 10/33. A difference of two steps out of 33 is within the noise the report itself describes (resampling with different splits per n: 30% of steps still fall under v2c, which has no SET). The second criterion, A0 AULC, is 0.591 for v2c against 0.579 for v2b: also a tie.
- Contamination: the candidate set was designed after seeing the v1 A1 failure and after a v2a run that showed A1 equal to A0. All three variants curtail SET, and v2c is the extreme that removes the channel through which a KB could act. A choice that was nearly arbitrary among near-equals, from a menu built with knowledge of A1's failure, cannot be called independent of the A1 outcome.
- What the selection did: it removed the one KB-dependent path the learner had. Under v2c every KB arm equals A0 to within 0.001 (6.7% of models differ). The instrument is insensitive, so a null result under v2c says nothing about transfer.

**F-4 consequences.**
1. v2c stays the registered confirmatory learner under the freeze (F-3(d)), but **the positive control (design section 6) must be run on dev before any target**: a KB built from the target family's own models must produce a clear gain over A0 under v2c. The freeze already says to stop if it fails; I expect it to fail, in which case the confirmatory family on this harness is recorded as **not run: instrument insensitive to the KB**.
2. **Vacuity guard:** non-inferiority (H-X-10) and any "equivalent" or "no harm" statement are void unless the positive control passed. With all arms equal to A0, A1 vs A2 would pass non-inferiority trivially; that must not be reported as evidence that learned is as good as authored.
3. The v1 negative-transfer finding (A1 below A0 in 8 of 8 clusters, A3 only about -0.016, so the harm is specific to the learned content prior) is reported as a finding about the content channel, with the ablation, regardless of the v2c outcome. It is descriptive on dev, not a hypothesis test.
4. A0-only resolution (allowed under F-3's spirit, not required): use nested training subsets (n=2 within 3 within 4 within 6 on the same draw) when computing monotonicity so that resampling noise does not decide the selection. This applies to all arms and does not change the primary metric.

## 2. A5 retrieval passes the certificate on a length-prefix-only model
This is FX-19 confirmed in the harness. The uniform-null certificate credits a w-byte length field with 8w bits (32 bits for w = 4), which clears the 19.93-bit gate, but natural traffic is full of length-prefixed first messages. A5 then behaves as a generic length-prefix detector that the certificate cannot penalise. Only the structured-negative gate can. Until it exists, **no A5, A2 or any permissive-arm recall figure is a result**; it is labelled "gate pending".

## 3. What the untouched structured negative set needs (Amendment F-5)
Required before H-X-06 and H-X-12 can be built.

**H-X-06 negatives (Falsifier-held).**
1. *Provenance:* real first client messages from loopback runs of real software, outside every KB source, dev family, tuning set and the current target's cluster and adjacency. The Tier 2 pool is the natural source: for target X the negatives are the other Tier 2 protocols plus extra non-target protocols; a Tier 2 protocol used as a negative for X is not used to train or tune anything.
2. *Look-alike coverage:* at least 10 protocol-by-implementation sources, and per framing class at least 300 messages for each of: 2-byte and 4-byte big-endian length prefix at offset 0, 3-byte and varint lengths, little-endian lengths, fixed magic plus type header, and TLV-like starts. Include DNS-TCP, Thrift framed, ZooKeeper, Kafka, MQTT, HTTP/2 preface frames and memcached binary.
3. *Size and resolution:* at least 3000 first messages in total (zero hits then gives a 95% Clopper-Pearson upper bound of about 0.001); counts are in messages, but the **independent unit is the source** (a protocol-by-implementation-by-session group), so the upper bound is also computed with a source-level block bootstrap and the gate uses the larger of the two.
4. *Gate limit (registered now; PI to acknowledge):* every emitted module, and the union of an arm's modules, must have a 95% upper bound on acceptance of the negatives of at most 0.01 (that is, 1%) and must accept zero of the look-alike classes it was not trained on, except a documented false positive reaching at most the limit. A generic length-prefix detector accepts every length-prefixed class and fails by a large margin; a specific module such as an MQTT header accepts nothing. The limit is deliberately looser than the certificate's 1e-3 per flow, which is a per-flow bound under a uniform null; the 1% limit is for structured natural traffic and I will report the 1e-3 resolution where the sample allows it.
5. *Fresh per round (T8):* each round gets a newly generated set (new sessions, new seeds), committed by salted hash before the round and revealed after; no negative is reused to tune.
6. *Adversarial supplement, reported separately:* messages constructed to satisfy a module's length fields and magic bytes (to stress A5/E-type templates). Not part of the gate.
7. *Touched negatives* (non-target engine fixtures, decoys) stay informational and labelled.
8. *Audit:* `tools/leakage_audit.py` with source, implementation and session fields must report no finding.

**H-X-12 (non-regression) needs, in addition:** per source family a frozen recall test set of messages not used to build the KB (split by session or seed, with the same audit); the sequence of KB updates; and a pre-registered tolerance. I propose: after each update, recall on every earlier source must not fall by more than 0.02 absolute (mean over its test resamples), and its negative-set acceptance must not rise above its previous value plus the limit above; an update that violates it is rolled back and logged. The harness engineer defines the update order list before running.

**What the negatives cannot do:** they certify only against the protocols present. A module that accepts an unseen protocol's first message is not caught. The gate is evidence of precision on a diverse set, not a guarantee, and the report says so.
