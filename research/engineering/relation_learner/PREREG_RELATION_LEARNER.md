# Relation-type learner: preregistration note (non-decisive prototype)

Author: Engineer thread. Written before the implementation was run on any data. Status: exploratory, a competing approach to A2 under Lee's priority 3 (acquire primitives that the host does not already have). Nothing here is a certificate, a gate or an acceptance path.

## Question
Can a learner that sees only observed messages (no host code, no LLM) discover relation types beyond byte-equality echo, score them by description length, and keep them out of the host-extracted knowledge?

## The relation algebra (fixed before running)
Each relation ties a target field (offset 0..48 or the last 1, 2, 4 bytes; width 1, 2, 4; big or little endian) to a source:
1. **affine**: target = source field + k (mod 2^(8w)), k learned. `k = 0` is echo, the baseline type.
2. **xor**: target = source field XOR c, c learned.
3. **length**: target = a * len(message) + b, a in {1, 2, 4}, b learned (a length field is a span length with the span running to the end).
4. **checksum**: target = F(span) XOR c, F in {sum8, xor8, sum16, internet checksum, Fletcher-16, CRC-16/CCITT-FALSE, CRC-16/ARC, Adler-32, CRC-32}, span = bytes [s, e) with s in 0..8 and e in {field start, end, end-1, end-2, end-4, end-8}, the target field zeroed if it lies inside the span; c learned (the STUN fingerprint is CRC-32 XOR a constant).
5. **counter**: target(i) = target(i-1) + k within a lineage, in capture order.
6. **table**: target = g(d), d one byte at a fixed offset with at most 8 distinct values, g learned (a constant-conditioned relation).

## Scoring and controls
- Score = description-length gain in bits over the **best marginal model of the target** (raw bytes, or empirical entropy plus a value table, whichever is shorter). The model pays for its specification as log2(number of specifications of its type that were examined), for the learned constant, and codes exceptions at 8w bits each. A relation needs support >= 0.9 over >= 30 views and a positive gain.
- **Held-out lineage split**: lineages are split in two halves by hash; the constants are learned on one half and scored on the other, both ways. Both directions must keep support >= 0.9 and a positive gain. Fewer than 2 lineages: reported as `single-lineage`, never admitted.
- **Cross-pair control** (the null): the source of view i is paired with the target of another view j (another session, or another lineage when there is one); support must be <= 0.05. For counter, the order inside the lineage is shuffled.
- Overlapping targets: the highest gain wins.
- **Provenance**: every relation carries `provenance.acquired_from = "observation"` and `host_extracted = false`. Echo is labelled `echo-baseline`; every other type is labelled `acquired-new-type`. The learner reads no host code, so nothing it reports can be host-extracted.

## Data (development only)
- Synthetic planted messages from `synth.py` (known truth for every type, with decoys).
- M3 development-split tasks (generator dev tables, public seeds): ordinary inputs of tasks of one layout, one lineage per task.
- Open lab sessions: manifest rows with `sealed: false` only; the loader refuses any path with `sealed`, `handoff`, `agent`, `baseline`, `custody` or `held_out`. No G-KO, no sealed or hidden data, nothing from the baseline prompts folder.
- Ground truth for the open lab data is written from public specifications (RFC 7296 IKE length, RFC 5389 STUN length and fingerprint, RFC 6347 DTLS record length) before the run; unexpected admissions are reviewed by hand and reported, not scored as false positives unless the specification contradicts them.

## Hypotheses and what falsifies them
- **H1 recall**: on 60 planted datasets (10 per type, mixed endianness, noise-free) at least 54 of 60 planted relations are recovered with the exact type and parameters. Falsified if fewer than 54.
- **H2 specificity**: on 60 null datasets (random bytes with the same lengths, and planted data with the source shuffled) at most 1 relation is admitted in total. Falsified if 2 or more.
- **H3 lineage control**: a relation planted in one lineage only (another lineage uses a different constant) is never admitted (0 of 10). Falsified by any admission.
- **H4 noise tolerance**: with 5 % of views corrupted the relation is still recovered in at least 8 of 10 datasets per type; with 25 % corrupted it is not admitted (support < 0.9) and is not reported as exact. Falsified otherwise.
- **H5 open data**: the learner recovers the specified relations in the open lab families (IKE length at offset 24 = len(message); STUN length at offset 2 = len - 20; STUN fingerprint = CRC-32 XOR 0x5354554E over the message up to the fingerprint; DTLS record length at offset 11 = len - 13) with exact parameters, and the M3 L4 length byte (offset 0 = len - 1). Falsified if any of these specified relations is missed or recovered with other parameters when its family has at least 2 lineages and 30 views. A miss on a family with a single lineage is reported as untestable.
- **H6 beats echo**: echo-only (type affine with k = 0) recovers none of the length, checksum, counter or table relations above. This is a sanity check of the comparison, not a result.

## Ablations (reported, not gated)
No checksum family; no held-out split; no cross-pair control; gain threshold 0 against 16 bits. The report states which controls remove which admissions.

## Out of scope
No use as a gate, no host-hash change (A0 rev 3, A2 hash 52acf900… untouched), no LLM, no sealed data, no NTP-specific code (priority 10). Variable-length encodings (varints, TLV chains), cross-message state beyond a counter, and nested checksums are not in the algebra; a miss there is expected and is reported.
