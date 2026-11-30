# V12 ledger heads (tamper-evident record, CF/PI 30 Nov)

Genesis: sha256 of the old registry results/v12_seeds_used.jsonl at e489b26 (c358c044d1566768e80f960456c268e3189fe6618399347d5f412712ab4d8ae8), which is not append-only for 4102 and 4103.
The live ledger is /mnt/project-files/v12_ledger/ledger.jsonl; this directory carries a copy and each head committed so far.

| time (UTC) | entries | head entry_sha256 |
|---|---|---|
| 2026-11-30 09:20:30 | 3 | faba6d886599473315257550c9eb35957400c4de8dfd64c7c42101cdac94a68d |
(entry 2, 4202 start, head 0e6511c1e7b170b39dca968a9a4d7d1356bc5e68f6ddb4b7da29d1a6ff4adbb7, at 09:12:06)
| 2026-11-30 10:45:41 | 8 | 29e88c3237660704356d9765c9ff1efda8d077721a72bec38e3ddf4f903390c8 |
| 2026-11-30 11:21:07 | 9 | 53b77d434121ce5108a7e57bd92dc582650b728e8bf0b4b3c4c7fce70ae2cb37 |
| 2026-11-30 11:24:29 | 10 | 3e9ebe0638af3642a45d61af701734831d01d26c417b75edb3c3925a0f216be2 |
| 2026-11-30 11:24:43 | 11 | e660393d9cdcd172bdd4eae10b1ad2b69660a21fcce40cb4f364003e6349a274 |
| 2026-11-30 14:24:09 | 12 | 8c15de9e0ae11b0612f88891bf7d767dfb336eaad613b83418aa51bf88479de9 |

Entry 8 is rerun_after_second_interruption (CF ruling (b), refs entries 1 and 7); entry 9 ends the 4201 rerun, with
report_sha256 f68196b90bb368aff6118148066056cb78b48e83e7241a28f2a3803899087a65. Earlier heads, same ledger: entry 4
(4202 end) bd9907b5…, entry 6 (4203 end) 97b144f0…, entry 7 head e4c9e41d….
Entries 10 and 11 (verdict_read_start and verdict_read_end, appended by the PI per the CF ruling) end the ledger; the copy here is byte-identical to the live ledger.

Entry 12 (v11r2_seeds_registered, 14:24:09Z) registers seeds 20001-20240 for the V11 rev 2 rerun on the independent kind-share mode, before any draw (plan sha 30cd9186…, commit f2a9103). The pin entry (merge commit of #330) must be appended before the first draw.

Entry 13 (v11r2_pin, 17:16:34Z) records the V11 rev 2 pin: merge commit 0b79ae9d of #330, before any draw of seeds 20001-20240. entry_sha256 d037c09d03f130c5500e8c4ca892c8c10e16b571fe2158df2e4f5e11e7ee7a3e. CF limit quoted in the entry: the V12-ks control detects only strong leaks (a marker on every input), so the pass does not exclude weaker within-kind leaks.
