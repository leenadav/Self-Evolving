# B-V11T ledger heads (independently agent-authored, not human-authored)

Ledger: `ledger.jsonl` (live copy `/mnt/project-files/bv11t_ledger/ledger.jsonl`), hash-chained by `engineering/v12_ledger/v12_ledger.py`, genesis argument `5296a529e4c39210ab066a001866ff9f8e16f815caa615ce75c4202309a534d0` (sha256 of `B-V11T-v1|ledger genesis`). Verify: `python3 -B ../v12_ledger/v12_ledger.py verify --ledger ledger.jsonl --genesis 5296a529e4c39210ab066a001866ff9f8e16f815caa615ce75c4202309a534d0`.

| seq | at (UTC) | event | entry_sha256 |
|---|---|---|---|
| 1 | 2026-11-30T18:21:04Z | bv11t_seeds_registered (seeds 50001-50240 main, 60001-60240 control; plan a1c88f33) | b7fb17e952f541ced410025b93be8c4a212a7db90925adf7916199440b513d6b |

| 2 | 2026-11-30T18:25:55Z | bv11t_shas_registered (constants v7 dfaafbf5; b_v11t.py 5b6916e2 = scorer; chance 25859433; marker 92581aa0; marker_verify 56c76018; collisions 498aea13; Engineer commit acd6487) | 5b6f873dc4f171ea19e39ff848ebaac9174baf81c2ecfa8e308454f4f8ae4201 |

Entry 2 (the shas the CF gives me for the constants file, `b_v11t.py`, the scorer, the chance script and the marker spec) is appended BEFORE any draw; the main result and the control result follow as entries 3 and 4.
