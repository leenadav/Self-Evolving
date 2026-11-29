# Relation-type learner (non-decisive prototype, competing approach to A2)

Python 3.9, standard library only, no LLM, no host code read. Prereg: `PREREG_RELATION_LEARNER.md` (written before the first run). Lee's priority 3: can the engine acquire relation types that the host does not already hold? Every relation it reports is tagged `acquired_from: observation`, `host_extracted: false`; echo is labelled `echo-baseline`, every other type `acquired-new-type`. It touches no frozen hash (A0 rev 3 and A2 `52acf900…` are untouched) and imports `echo_learner` read-only for pcap reading in `adapters.py`.

## What it is
`relation_learner.py`: a typed relation algebra (affine incl. echo, xor, length, checksum over spans with 9 families incl. CRC-32 XOR constant, counter, constant-conditioned table), scored by description length against the best marginal model of the target, with a held-out lineage split and an informative cross-pair control. `synth.py` plants known relations; `evaluate_synth.py` runs H1 to H4; `h5_lab.py` runs H5; `run_open.py` scans M3 development tasks and open lab sessions; `adapters.py` loads them (open rows only, custody words refused). Tests: `python3 -B tests/test_relation_learner.py` (8 tests, about a minute).

## Results (all development data; `results/` holds the raw rows and `CODE_HASHES.txt` the code)
| Hypothesis | As registered | Verdict |
|---|---|---|
| H1 recall, 60 planted (10 per type) | 60 of 60 exact (echo baseline 10 of 10) | holds (needs 54) |
| H2 specificity, 60 null sets (30 random, 30 fully shuffled) | 0 admitted | holds (needs at most 1) |
| H3 relation valid only in the big lineage, 10 sets | 0 admitted | holds |
| H4 5 % noise, 10 per type | affine, xor, length, checksum 10 of 10; **counter 3 of 10, table 9 of 10** | **fails as registered** |
| H4 25 % noise, 30 sets | 0 admitted as matching | holds |

H4 failure, cause: one corrupted view breaks two counter deltas (about 10 % of deltas), which sits at the 0.9 support floor; the table at 5 % noise sometimes drops under 0.9 on a half of 80 views. **Post-hoc variant `posthoc1`** (labelled so; made after seeing the H4 result on seeds 500 to 509): a counter hit may skip one corrupted view (`t_i - t_{i-2} = 2k`), and the held-out support floor is 0.85. It passes H4 on the same seeds (all types 10 of 10) and on **fresh seeds 1500 and up** (xor 9, counter 9, the rest 10 of 10; 25 % noise: 0 admitted); H1 to H3 are unchanged under it (60 of 60, 0 and 0). The registered variant stays the default.

Two design revisions came from the first open-lab pass and apply to every number above, so H5 is a development result, not a blind one: (1) the cross-pair control now uses only mismatched pairs whose source feature differs (a length control on a corpus of equal-length messages is meaningless; STUN length was first rejected for this); fewer than 30 informative pairs means `unidentifiable`; (2) the held-out gain no longer charges the specification and constant, which were paid for on the learning half (DTLS length was first rejected because a held-out lineage with a constant length field cannot repay them).

H5 (specified relations; `results/h5_lab.json`):
| Item | Result |
|---|---|
| M3 L4 length byte (offset 0 = length - 1), 8 task lineages | recovered, exact |
| STUN length (offset 2, 2 bytes = length - 20), 4 lineages | recovered, exact (admitted from the unconditioned views) |
| IKE length (offset 24, 4 bytes = length) | recovered **only when the view set is limited to IKEv2 messages by hand** (byte 17 = 0x20); unconditioned it holds in 100 of 220 views and is not admitted, the rest are messages of another format |
| DTLS record length (offset 11 = length - 13) | recovered as a covering window (offset 9 to 12, support 0.964, includes constant neighbour bytes); the exact 2-byte window is not what the greedy overlap rule keeps |
| STUN fingerprint, CRC-32 XOR 0x5354554E over bytes 0 to len-8 | **found with the exact family, span and constant** on the 100 of 301 messages that carry it (conditioned by hand), but all of them are one lineage (coturn), so it is rejected as `single-lineage` and untestable under the prereg; the same on the server side |

So the algebra covers these types and the control and held-out machinery behaves, but **conditioning is not learned**: a relation that holds only in one message kind (IKE length, STUN fingerprint) is missed until a condition is handed in. That is the largest gap and the natural next step (condition by a selector byte or a tail pattern, with an MDL charge for the condition). M3 L2's TLV length is admitted with a 2-byte window that includes the constant tag byte (offset 10 to 11, constant 1012 = 4 * 256 + (-12)).

Unspecified admissions on open lab data are listed in `results/open_scan.json` and were not scored. Hand review of the DTLS server side: record length (offset 11) = handshake length (offset 15) + 12 is real structure (RFC 6347), the xor of the two version fields is the same version bytes twice, and every intra-message affine relation appears once per direction (A = B + k and B = A - k are one relation). Echo relations between request and response in IKE (initiator SPI) and STUN (transaction id) are admitted as echo-baseline, as they should be. Nothing else was reviewed.

## Limits and what this does not show
- Development and open-lab data only; no sealed or hidden data, no G-KO, no baseline prompts. Lineage count in the lab is small (2 to 4), so the held-out split is weak evidence.
- Conditioning (above), varints and TLV chains, nested or multi-span checksums, and relations across more than two messages are outside the algebra.
- Sub-window and super-window ambiguity: a field and its constant neighbour bytes can explain the same relation; the greedy overlap rule keeps the highest gain, so the reported window can be wider than the true field (DTLS, M3 L2).
- It says nothing yet about the downstream value: whether acquired relation types help the repair search (A2 versus this) is not measured; no M3 gate or M2 harness is wired to it.
- XOR with a constant is the same function in either endianness once the constant is byte-reversed, so the synthetic matcher accepts both.
