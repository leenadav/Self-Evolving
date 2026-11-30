# E-CUM M3 pilot: frozen spec (representation selection, not H-CUM)

Status: committed by hash before any arm runs. PREREG_E_CUM rev 5 (main a3d0ffda) governs. This file records the
pilot as cleared by the PI and the CF (8 conditions, 3 #292 gates, rulings (1) and (2)). Nothing here amends the
prereg. Runner: `m3_pilot.py`; assembler: `m3_chain.py`; trace gate: `m3_trace.py`; audit: CF `ecum_audit_cf.py` v6.

## 1. What the pilot decides

- It selects one store representation among `kentries/1`, `kjoint/1`, `plib/1` by D2 (§6). It is **not powered for
  H-CUM** and no H-CUM claim is made from it (CF condition 8).
- Selection reads the **E1 late cycles** only. E2–E4 variants check the shift rule (§6) and are reported, never
  used to pick.
- Only pipeline health is reported while runs are in progress. No per-representation cost, rank, D or D2 is read or
  reported before all runs of chain A are sealed and audited. Cost numbers stay sealed, unread, in scratch.

## 2. Chains, seeds, parameters (CF condition 8)

| chain | declared keys | seed | late conditions | arms |
|---|---|---|---|---|
| A | {3,4,5} | 2026120101 | E1, E2, E3, E4 | FRESH, A0, SELF, SHUFFLED, IRRELEVANT, ORACLE |
| B | {1,7,8} | 2026120102 | E1, E2, E3, E4 | same (confirmation, only after selection) |
| C | {2,6} | 2026120103 | E1, E2, E3, E4 | same (only if B does not settle it) |
| I | {9,10,11,12} | 2026120104 | E5 | SELF only: the IRRELEVANT source, run once per representation |

n=32 tasks per cycle, K=4 cycles, Q=4096 check calls per task. Cycle j uses task seed `seed*100+j`; cycles 1–2
draw under E1, cycles 3–4 under the variant's late condition. Generator part D, keys restricted to the declared set.

**Seeds 2026120101–2026120104 are consumed by this pilot and are never used in a decisive chain** (CF condition 6).
Every pilot report repeats this line.

The 4 variants of a chain share cycles 1–2 (identical tasks). They are **not independent**: statistics over variants
use the family bootstrap (resampling chains, not variants) and never count them as 4 chains (CF condition 5).
The pilot stays at 3 chains (A, B, C); the 4-chain T-demo rerun of plib was a health check only (ruling 2).

## 3. Arms

- FRESH: null store (COLD order). A0: see the verbatim line below.
- SELF, SHUFFLED, IRRELEVANT as in PREREG_E_CUM §3. IRRELEVANT uses chain I's SELF log built under the same
  representation.
- ORACLE: **an upper-bound arm only.** It never enters H-CUM and never enters the D2 choice (CF condition 4). Its
  store is built by the representation's own builder from a synthetic accept log of n=256 rows drawn from the true
  tables of the cycle's condition restricted to the declared keys (offset prior 0:0.96, 1:0.04), RNG seed string
  `ecum-oracle:<cond>:<keys>:<chain seed>`. Each log and store sits in AUDIT_INPUT under `oracle` so the CF rebuilds
  it (gate 3).

**A0 line (ruling 1, verbatim in every pilot and T report):**
"A0 here is FRESH's empty-store COLD-order walk by definition of §3. The M1 A0 pipeline itself was not run under the cap. A0 and FRESH are one arm shown twice (bit-identical rows)."
For chains run under the accounting harness (per-task CPU fields, after the pilot; not chains A and B, which ran on
4eca6f2a), the last sentence of that line reads: "A0 and FRESH are one arm shown twice (identical rows apart from the
compute-accounting fields)."
A0 never counts as a second arm in pooling, bootstraps or multiplicity. A0 rows carry
`received_store_sha256 = sha256(b"")` (= e3b0c442…b855). No "A0 ordering reference" is built for this pilot.

## 4. Gates (hard; a failure voids the run, it is never patched over)

1. **Access trace** (CF condition 1, gate 1). Each M3 task is solved under `m3_trace.py`: the task object the solver
   gets is a proxy that allows only `space` and `check_detail` and raises on anything else (`submit`, `true_fix`,
   tables, …); direct construction of the bundle Task is refused. Each row carries `access_trace` (sorted names) and
   `access_trace_sha256`. A trace with any refusal or any name outside {space, check_detail} raises Invalid. Without a
   clean trace on every row the D2 selection is void.
   *Pilot limit, stated:* the arm runs in-process with the public generator, so it *could* regenerate the true fix;
   the evidence that it does not is the trace above plus the solver source, not isolation.
2. **MF4 measured** (CF condition 2, gate 2). Feasibility is a generator property: a draw is feasible iff
   `generate.draw` returns a task. Repeats of (family, task_seed) or of the engine hash are skipped at assembly and
   counted afterwards; a hashed cross-chain report checks repeats across chains over the same keys, excluding the
   shared cycles 1–2 of variants. Measured: every variant 128 tasks, 0 within-chain repeats, 0 skips, 0 infeasible;
   cross-chain repeats 0.
3. **ORACLE in AUDIT_INPUT** (gate 3): `oracle` list of {arm, chain, cycle, log, store, built_store_sha256,
   received_store_sha256}.
4. **Validity** (CF condition 7): `validity = submit(candidate)` is computed by the harness **after** the arm,
   stored as a separate row field, never visible to the arm.
5. CF audit v6 (`ecum_audit_cf.py`, sha 046a5b2a…cd8230) all_ok on every run's AUDIT_INPUT, run as root.

## 5. SHUFFLED degenerate (ruling 2)

A SHUFFLED cycle is degenerate when the shuffle leaves the joints unchanged. Degenerate cycles are counted and
reported per representation and per chain (`shuffled_degenerate` in the seal). Never rerun, reseed or reassemble;
no imputation. **A representation with more than 25% degenerate SHUFFLED cycles (non-empty stores) cannot be chosen
on H-CUM-2 grounds.**

## 6. Selection rule

- D2 is computed on the E1 late cycles (3–4) of chain A, per PREREG_E_CUM, family bootstrap over chains when B/C are
  added. ORACLE and A0 are excluded.
- **Ties within 0.01 bits go to the smaller store** (bytes, mean over cycles).
- **Shift rule:** a representation whose mean D on any of E2–E4 exceeds its E1 value by more than +0.1 is flagged and
  reported; the flag is part of the report, not a silent filter.
- The ≤25% degenerate rule (§5) applies before the tie rule.
- Oracle ceilings on the late tasks are recomputed through the frozen math-lane `oracle.py` (sha 8d1d4fdd3b4b5f0a…
  6fc8ee) by `m3_ceiling.py`, key-holder side only (the rows hold the reference fix).

## 7. Frozen inputs (sha256)

| file | sha256 |
|---|---|
| m3_chain.py (assembler) | 883e747c50429654348280917b16adfe2c15ffd6ae8c8bc687793a4ad8425580 |
| m3_pilot/CROSSCHAIN.json | 1d921ffc37ede4c1d19c7259cf3103fa740bfd2572daa529e3f67af1f016d921 |
| oracle.py (math lane M11) | 8d1d4fdd3b4b5f0a171359003ddb3c4a561399e87b3a1f5a569f766b4a6fc8ee |
| ecum_audit_cf.py (CF v6) | 046a5b2a7521a2922bf6110df373e5804460a582787eccbd5a41c83ba8cd8230 |

Assembly reports (committed under `m3_pilot/`; the `oracle_rows.json` files hold the reference fix and stay out of
the repository, hashes only):

| variant | assembly_report | oracle_rows |
|---|---|---|
| A_E1 | 247cad7f8f31d08dcee82bc01a9dd64c7d215c17df3713b544151d35085ef633 | fff28f87c71cba7f77f4f77031ace5ffe74d093a0c813fa4ea13ffb95be884d0 |
| A_E2 | 4cf90328b1e772f5ad7845b7e3ac6cc6adc94749fc3d4ed559324986200f62c6 | 60aeb099fb864051b5bd52a382c46f51e871d83d03046c0a4edbd8d43ec94b95 |
| A_E3 | 5904272fbae5fa51ea5240243a18ddc746b924b4ecc8094d55da842891e38fe8 | 889489ae6ded849c30af2f0aeb4c2717cd13845a7bfac2e3e0e999d277e7903b |
| A_E4 | 85b4213236d637b960faa5533ef9a0c3fa834114a3f3d9eb41708d91057f095d | 5806b046551ccab7a6b0fe2df5a3f196208fd3915962e187fe7aa3b0ff95c45b |
| B_E1 | 0116eda620f36cdf0c7e00821cc0d70b3166782d17adf3ed153fab89c3b9b45c | f8f83751bf96c3ff0e092a35a95e60a349a2f8dfd2dbdbe53526e9f2c2cd5256 |
| B_E2 | 667004d3168c24edaef3eaa161e240e1ee03efa49c4dc5a8dcc1084d31103a75 | d0ab6ae0333eca753f1b0baa1a1b32ea3549987aa7a2999354ef9a8b3c9f3347 |
| B_E3 | f647cbb5fa5b4a182fcaeea91a88d1658c42faee0f2b616bbeadcfaa14fe57d4 | 3b4c197820214b907e94bec49a2527ca92b2b59ebf625def8c3b3d210f1ce88b |
| B_E4 | 9a5207345386f566976d8d2fb98e8c8e9ea52e7dd192920b27ff4ce46558cb70 | e27b03be8e2da023894b85fe89506b67498757053724ba767ebee496c9930790 |
| C_E1 | 4206f34d8049646420c9975ec6c19159b821a1fd392cd3f83d4344e0ebf70d34 | 1a9eb9274ed8082f2079574213f408cbd542123834aa9ca1abcad1ccf0b2bfaa |
| C_E2 | 18e6ad56f4a37539bcb501e56bb2fa003d5fdd4077c4cfa0c7199a798b354001 | d79ab6388a70b9a5b6393e041fa98e16c02b7688ccea0264068bb03a30f8a92d |
| C_E3 | 5998076581c543033f8236acb88d0ecc1ffac3a4546f0a357d2a9c77303dd94e | f30b21cb1091f6d71d996c91c70256a94e6e819409abbae657777d9341c524a7 |
| C_E4 | 4b9f4ef795f7c0edd20e13917a674e72fd02eba7a9bef2dd1340eb8a684988c9 | bb820b46d91c5f2b31eabd462d4a1822992f9821e527c8f53267b398f837cd8a |
| I_E5 | a98de8931294eeb9272c52d869f71909384877d56a5bff16b765bd0b03c71170 | aadc2a1637281a0c558230b6318cc80e3691e3061f43b5241b74283ca821d9c0 |

## 8. Run order

1. Chain I, SELF only, once per representation (`m3_pilot.py run --source`).
2. Chain A × {E1, E2, E3, E4} × {kentries/1, kjoint/1, plib/1}: 12 runs, IRRELEVANT from chain I under the same
   representation. CF audit v6 and `m3_pilot.py health` on each; only health is reported.
3. After all 12 are sealed and audited: D2 on E1, degenerate shares, shift flags, ceilings, layer ablation. Then
   chain B (and C if needed) for confirmation.
