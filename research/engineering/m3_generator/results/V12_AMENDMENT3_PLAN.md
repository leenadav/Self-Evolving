# V12 under AMENDMENT_3: plan preimages and one deviation (committed before any data)

Preimages of the `plan_sha256` fields in `v12_seeds_used.jsonl` (sha256 of the exact string):

- `v12|AMENDMENT_3|main|4201` -> af24cb6f84101bdd9ce45d1961dd9cc5acd48a63a365bf5e9f29de69bf3fffdf
- `v12|AMENDMENT_3|leak|4202` -> fd0ef7fc1b15f8ee1a0a9670814c0599ce0bc54ce99b4a2fa6bb0a37cc967a5a
- `v12|AMENDMENT_3|graded_leak_and_old_sampler_diagnostic|4203` -> ebc97b22de566e110dedd00f9a4cc23886b90935a33f568d0cacd2d7455cb03e

**Deviation from AMENDMENT_3 C4 (PI and CF informed):** seeds are 4201 (main), 4202 (leak) and 4203 (the graded 25 % leak and the old-sampler diagnostic together). Only the two non-binding runs share a seed, and they never decide acceptance. Seeds 4101 to 4103 are burned.
