# A1 M2 freeze

| item | value |
|---|---|
| system_id | `A1-M2` |
| pipeline_sha256 | `8246c7f9359051f1e60c7ad1c8359299f34af999bf0dbe4750956f787c905728` |
| program_sha256 (harness tree, `*.py` and `LOCK.txt`) | `84f59513867ed29d887ff6761601042e06169fa43d80cfbe647aa8a2c0d010ff` |
| imports (unchanged) | A0 M2 `62abaf5f0103e1f6735df526b2be9caf030fc87d2195bc77b32f199b306a2ddc` |
| M1 | A0 M1 rev 3 `4d17b18b…` (unchanged; A1's M1 is A0's) |

Rule: after this freeze A1 changes nothing until the decisive runs are done, and a change needs a new revision here. The delta audit (what A1 adds over A0: `a1.py`, the new a1.py) is to be requested from the contract falsifier before any M2 decisive result is unblinded; otherwise H-A2-2 is reported as not tested.
