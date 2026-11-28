# Echo learner: frozen rule output on S_learn (open lab batches 1 to 5), v1

Frozen before the falsifier compares it with the author's spec-derived rules. The rules are what the learner (`echo_learner.py`, sha256 `5120ee6275c651610028e9e21d6015cda313059aea480070a43bc17eed0b3ebd`, config sha256 `5a73a7b0e985831d90102d736098b85c5883c2daea6eb4910e9a0a3eebeaa823`) wrote, unedited.

## Input (S_learn)
Open rows (`sealed:false`) of the five lab batches in `/mnt/project-files/e1_corpus/traffic_lab/` (the learner skips sealed rows and refuses sealed, handoff, agent, baseline, custody and held-out paths): 3,269 open sessions of 19 families. Batch 4 DHCP rows are left out (superseded by batch 5). The concatenated manifest has sha256 `c1d36c6d242c7c807ab6f75116e83cd6a492a23e19502921197db9c59a7d63ea`; batch manifests: b1 `ddd10229b54abf9ecb3145a68ba547076ffd332b849ad5388869592d55568bbf`, b2 `f6a631c85e6f432b2080ce98d6ffc6f3cb1f0bd21b154c6955f5f532b24b5493`, b3 `c867d2f08050e05ef810e1d48db1fbcab9e181bbcf87e583298342f801065331`, b4 `d36bc03620518b83d7c9b1389f1971eea7d8ca7aa62d409a1ebf3221d7a4e17e`, b5 `d9d38f0fa4c470f130497884a30f108b0518763b885725c174ec0717164b76af`. Seed `echo-learner-v1`. Command: `python3 -B echo_learner.py --manifest MANIFEST --base traffic_lab --out OUT`.

## Output hashes
| File | sha256 |
|---|---|
| rules.json (3 rules, M_e 3) | `0ca00ef6728c89bbbfc8bac7afc6f32ac67af3844e0fc54fdcfa3c2a787c2c30` |
| report.json | `1605a0b4b73797c47b3515c0fb4d3ff8bc56264fe5e0e5e63d672744fde7453a` |
| per_rule_sha256.json | `8eaa1540de6205892ae4984a2907eec8d3e05e824a62e9d067f03ed0af43b5a3` |

## The four families the falsifier asked for
| Family | Learner result | Hash (canonical JSON: sorted keys, no spaces) |
|---|---|---|
| NTP | rule `NTP/rr/echo`: client transmit timestamp at 40 (8 bytes) equals the server origin timestamp at 24; 1.54 bits; 2 client and 1 server lineages | `5c9e50aa41db292c95e526fe63454c511e77671097ebb150a01362e4ad270e92` |
| STUN/TURN (classic and others, all open STUN sessions) | rule `STUN/TURN/rr/echo`: bytes 4 to 20 (cookie and transaction id) echoed at the same offsets; 0.57 bits; 3 client lineages | `fa5fae0ee396728c4be2e6b46fe00a125a607ef9879881b4566449b9a3f08229` |
| IKEv2 | NO rule: the only relation (initiator SPI bytes 4 to 8, width 4) failed the cross-pair control (`control-failed`, cross-pair support 0.125) | report entry `e54348963999ae23135f0a99f72c4bc4dd3b3e9cf82c9aa067178dd95ec84102` |
| Memcached | NO rule: no relation reached the support threshold (10 pairs, below the 30 required) | report entry `017ccd84a8bcb0ca0c34f9a5c45536d9c91b4f62fc95ec6706744f43b6df2b1b` |

The third rule is `DTLS/dtls_cookie/echo` (`e809606f62d2b7b9047b6c47249fbbe6c8456af0f36d8a1efff8780ace93d277`).

## Custody statement (Engineer)
- The learner reads only the manifest and the open sessions it lists. It never reads the author's rules, the falsifier's custody files, the hidden companion or sealed data.
- I have not read or received the author's 13 rules or any content of `research/baselines/` (the repository checkout contains that folder; I opened none of its files).
- Open lab sessions are not blind: batches 1 and 2 were used in the earlier dev run, so the learner is not independent of them. The 5 batches were delivered to the falsifier only; I cannot say who else read the shared project-files folder, and I do not know how the author derived the rules.
- Caveats from the dev run still apply: constants include lab artefacts (unsynchronised ntpsec "INIT" reference id, capture-time bytes), NTP has one server lineage, and half B is a session split for families with fewer than 6 clusters.
