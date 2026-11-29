# A1 M2 freeze

| item | value |
|---|---|
| system_id | `A1-M2` |
| pipeline_sha256 | `5cc9568946e7053370dc7bb3e6516cc6ccf938142d9c5e61344a3d848987c5e5` |
| program_sha256 (harness tree, `*.py` and `LOCK.txt`) | `b1c5e524067b249b2a59bf6cc01bff387ca8450ffac322c3a8cabf6cebb92f76` |
| imports (unchanged) | A0 M2 `62abaf5f0103e1f6735df526b2be9caf030fc87d2195bc77b32f199b306a2ddc` |
| M1 | A0 M1 rev 3 `4d17b18b…` (unchanged; A1's M1 is A0's) |

Rule: after this freeze A1 changes nothing until the decisive runs are done, and a change needs a new revision here. The delta audit (what A1 adds over A0: `a1.py`, 164 lines) is to be requested from the contract falsifier before any M2 decisive result is unblinded; otherwise H-A2-2 is reported as not tested.
