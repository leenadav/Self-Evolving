# Cross-protocol transfer harness: closeout (PI decision: pause here; no further learner work)

Branch `claude/project-thread-xusm4x`, draft PR #7 (leenadav/Self-Evolving), directory `research/experiments/transfer_harness/`. Pinned engine: protocol-detector 352b00c, read-only clone, never modified or pushed. Stdlib Python, deterministic, no LLM inside any arm, no paid infrastructure. Dev data = the 11 engine fixture families (cases.json sha256 a8e34746...bdd7), cluster map v1 from the falsifier. The reporting half (C-DBWIRE, C-MBAP, C-OPCUA, C-SOCKS) was never run: no ledger file exists (`results/run_ledger.json` was never created, so no reporting-half run was ever recorded). Held-out data was never touched. Custody: convention only.

**Bottom line.** Nothing here tests transfer. Every gated route ended at an instrument-insensitive stop or a pre-registered veto. The only effect observed is negative (v1 byte-value content prior, 8 of 8 clusters). The binding limits are the first-message constants-only template together with the certificate, not missing knowledge.

## Results, gates and stops (in order)
| Step | Outcome | Evidence |
|---|---|---|
| Harness, arms A0/A1 (+A2 priced, A3-A7, PC), tests | built; tests pass (`test_harness`, `test_gate`, `test_e`, `test_v4`) | `tests/` |
| **Gate C1** (dev, learner v1) | passed: A0 AULC 0.145-0.817, none < 0.02. A1 vs A0 descriptive rho negative in 8 of 8 clusters (mean -0.12), driven by the byte-value content prior | `C1_REPORT.md`, `results/c1_v1_*.json` |
| **Learner fix F-3** (v2a/v2b/v2c, selected on A0 alone) | v2c (no SET) selected: falling-step fraction 10/33 vs 12/33 (v1), 13/33, 12/33. Process error disclosed: v2a was applied once before the rules arrived | `VARIANTS.md`, `AMENDMENTS.md`, `results/variant_selection.json` |
| **v2c C1 and positive control** | KB arms within 0.001 of A0; PC rule failed (mean rho +0.001, 1 of 8): **"not run: instrument insensitive"**; v2c stays the pre-registered primary result | `C1_REPORT.md`, `results/positive_control_v2c.json`, `results/c1_v2c_*.json` |
| **Experiment E** (v3, expressive class; T-1/T-1b) | P-E1a +0.005/+0.022 against +0.05: **stopped**; PC1 +0.025 (1 of 4), fails. E certificate validated anyway (brute force + Monte Carlo). My first causal claim (fixtures are chunks) was retracted | `E_REPORT.md`, `results/e_*.json`, `ecert_validation.json` |
| **Stage 0** (F-9) | A0 misses dominated by constants (100% of misses in kerberos, onc-rpc, opcua, smb1, smb2) and abstention (57-77% in ldap, postgresql, socks5); length/E causes minor. T-2 capture shelved | `STAGE0_RESULT.md`, `results/stage0*.json` |
| **F-10 variants v4a/v4b/v4c** (tuning half, A0 only) | **No variant selected, v2c kept.** Mean AULC v2c 0.6958, v4a 0.6976, v4b 0.6709, v4c 0.6642; v4b/v4c also drop a family by > 0.05. RANGE certificate: my validation passes; falsifier's C4 passed (2ee1e24) | `VARIANTS_CONST_VAR.md`, `SELECTION_V4_PREREG.md`, `results/variant_selection_v4*.json`, `range_cert_validation.json`, `config/f10_c4_passed.json` |
| **T-3 Stage A** (learner-free, F-11 additions) | Passed the stop rules narrowly: macro AUC 0.751 (lowest-offset 0.614, permutation null 0.495), log-loss gain 0.028 nats (< 0.05 registered; bootstrap -0.004 to 0.072; C-SMB negative, lowest-offset beats the KB in C-BER). P-T3-1 not met. Mechanism signal, descriptive only | `STAGE_A_PREREGISTRATION.md`, `results/stage_a.json` |
| **T-3 Stage B** (v5p under F-11 C1, tuning half) | **PC1 fails**: mean cluster rho 0.069 (< 0.25); PC2 -0.062. KB arms not run: **"not run: instrument insensitive"** | `STAGE_B_RESULT.md`, `results/stage_b*.json` |
| **Headroom analysis** (Phase F) | Under the uniform certificate alone the oracle has large headroom at small n; adding the frequency-null certificate removes most of it (abstention kerberos 35-90%, onc-rpc 25-100%, ldap 15-70%); giop/smb1/smb2 already at the oracle. Look-alike acceptance is largely a window effect (80-87% of message bytes lie outside 24 bytes in kerberos/smb1/smb2) | `HEADROOM_ANALYSIS.md`, `results/headroom*.json` |
| **F8 window sweep** (fixtures, analysis only, pre-registered) | **Veto fires: K1** (oracle abstention at W = 2000, n = 4: kerberos 0.90, ldap 0.60) and **K2** (0 of 4 clusters reach headroom 0.10 at any W >= 96). K3 not evaluable (no seed). Falsifier F-13: the veto binds, F8 is a no-go, D not run for transfer. Effective-window table in the report | `F8_PREREGISTRATION.md`, `F8_RESULT.md`, `results/f8_sweep.json`, `results/effective_window.md` |

## Never run / still open
- H-X-06 (structured-negative gate) and H-X-12 (non-regression): not run; no untouched negative set. Every recall figure is "gate pending".
- Reporting half: not touched. Tier 2, held-out data and T-2 diagnostic set D: not touched. D capture was not started.
- H-X-01a, H-X-10: "not testable" (at most 4 clusters; need >= 6, F-6). T-2 was un-shelved for D only, then closed by F-13.
- A2-prior-agent (required by F-11 for any v5p arm) not authored; A1/A3/A4/A7 of E and v5p not run.
- Window > 24: certificate check (falsifier's C4) covers W <= 24 only; the F8 numbers beyond it are descriptive.

## Process notes and corrections
- v5p's LEN decision had inherited the module default `SET_RULE = "v1"`; pinned to v2c, and Stage B, headroom and F8 re-run: all numbers unchanged.
- Environment disclosure: while preparing the (now cancelled) D capture I ran `apt-get install` for slapd, ldap-utils, krb5-kdc, krb5-admin-server, krb5-user, samba and smbclient in the cloud container. No daemon was started, nothing was captured, and nothing from them is used in any result. The container is ephemeral.
- No test skipped or weakened; no history rewritten; one merge of the remote branch (the falsifier's flag commit 2ee1e24).

## Reproduce (from `research/experiments/transfer_harness/`; CASES = protocol-detector/migration/fixtures/cases.json at 352b00c)
```
for t in test_harness test_gate test_e test_v4; do python3 -B tests/$t.py; done
python3 run_c1.py CASES results/c1_v1_cert19.93.json v1 19.93     # gate C1 (v1); the 4th arg 19.93 matches the committed file (default is 19.9316); v2c: ... v2c 19.93 ; sensitivity: 14 / 28
python3 run_pc.py CASES results/positive_control_v2c.json v2c
python3 run_e_tuning.py CASES results/e_tuning_p_e1a.json
python3 run_e_pc.py CASES results/e_tuning_pc.json
python3 run_stage0.py CASES results/stage0.json
python3 tools/validate_cert.py results/ecert_validation.json
python3 tools/validate_range_cert.py results/range_cert_validation.json 1e7     # needs numpy
python3 run_variant_selection_v4.py CASES results/variant_selection_v4.json v4a v4b v4c   # needs config/f10_c4_passed.json
python3 stage_a.py CASES results/stage_a.json
python3 run_stage_b.py CASES results/stage_b.json A0-rand A0-first A0-run PC1 PC2 && python3 analyze_stage_b.py results/stage_b.json results/stage_b_analysis_pc.json
python3 headroom.py CASES results/headroom.json && python3 headroom_v2c_freq.py CASES
python3 f8_sweep.py CASES results/f8_sweep.json && python3 effective_window.py CASES results/effective_window.md
```
Files outside this directory used: the falsifier's amendments (F-1 to F-13) on PR #4, the theorist's T-1/T-2/T-3 and Phase F documents on PR #5.

Note for reuse: `stats.holm` rejects on `p < alpha/(m-k)` (strict); the usual form is `<=`. It cannot matter for the exact sign-flip p-values this track would produce (minimum 1/16 on 4 clusters), and no confirmatory test was run.
