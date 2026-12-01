# B-V11T ledger heads (independently agent-authored, not human-authored)

Ledger: `ledger.jsonl` (live copy `/mnt/project-files/bv11t_ledger/ledger.jsonl`), hash-chained by `engineering/v12_ledger/v12_ledger.py`, genesis argument `5296a529e4c39210ab066a001866ff9f8e16f815caa615ce75c4202309a534d0` (sha256 of `B-V11T-v1|ledger genesis`). Verify: `python3 -B ../v12_ledger/v12_ledger.py verify --ledger ledger.jsonl --genesis 5296a529e4c39210ab066a001866ff9f8e16f815caa615ce75c4202309a534d0`.

| seq | at (UTC) | event | entry_sha256 |
|---|---|---|---|
| 1 | 2026-11-30T18:21:04Z | bv11t_seeds_registered (seeds 50001-50240 main, 60001-60240 control; plan a1c88f33) | b7fb17e952f541ced410025b93be8c4a212a7db90925adf7916199440b513d6b |

| 2 | 2026-11-30T18:25:55Z | bv11t_shas_registered (constants v7 dfaafbf5; b_v11t.py 5b6916e2 = scorer; chance 25859433; marker 92581aa0; marker_verify 56c76018; collisions 498aea13; Engineer commit acd6487) | 5b6f873dc4f171ea19e39ff848ebaac9174baf81c2ecfa8e308454f4f8ae4201 |

Entry 2 (the shas the CF gives me for the constants file, `b_v11t.py`, the scorer, the chance script and the marker spec) is appended BEFORE any draw; the main result and the control result follow as entries 3 and 4.

| 3 | 2026-11-30T21:10:54Z | bv11t_generator_registered (generator commit 2d737f7; freeze list 3d6b14d6; vocab 8a12ad8d) | 7cb08ed4bf4abcfd6c89821e52f6981589a286ccfc46aebca3296994464c0cdc |

| 4 | bv11t_main_result (seeds 50001-50200, rows 72649c6f, B-V11T asc top1/top3 FAIL, other legs no; RESULT_MAIN.json fabf7b7b) | 16d2799d99073c738c3f773bb0a5cc65137ded53451bda8cc9a365aeb560c399 |

Entries 3 and 4 were appended after entry 2: 3 before the main draw, 4 after scoring. The control result follows as entry 5.

Entry 4 reading (CF recomputed byte-identical, 21:18Z): the main check FAILS (B-V11T asc top1 and top3, B-V11T-p asc top1). Round 2 needs a generator fix, a new generator commit and freeze list, and fresh main seeds that are neither 50001-50240 nor 60001-60240.

CORRECTION (21:30Z): the control was run after the main FAIL (CF ruling a, as preregistered order; diagnostic only). Seeds 60001-60200 are consumed; 60201-60240 are not. Entry 5 (head 3eb7835c…): n=123 literal-equality controls (77 excluded), marker_verify 123/123 verified, dist top1 lower95 -0.077, so the planted 0.50 marker was NOT detected (the check was deaf at that strength). The main verdict does not change.

| 5 | 2026-11-30T21:3xZ | bv11t_control_result (control after main FAIL, diagnostic only; n=123; dist top1 lower95 -0.077, marker not detected; RESULT_CONTROL.json a5479182) | 3eb7835ce10143d80e471cc62258ab315799059581d70cbf08cfd8f1a66f7d5e |

| 6 | bv11t_round2_generator_registered (generator fd1dec03; freeze list v3 6de61e4c; marker2 5ddde014; make_control2 9eb48aaa; main seeds 70001-70240, control seeds 80001-80240; M_eff 15) | 2ec0b1a73b9b99c27a83f1c63908b2f4ec2ac9e035df98a289a47f3dba007f18 |

Entry 6 registers round 2 before any round 2 draw. The seed collision check (check_seed_collisions.py) was clear against the 932-line registry on main before the entry. The main result is ledgered before the control is run.

| 7 | bv11t_round2_main_result (seeds 70001-70200, rows 30f83b6e, 0 of 8 tests FAIL; RESULT_MAIN_R2.json 0f990b65) | 10d4859067579ab0bee2d9a7562b6480d6d27e93ef17459324fd0eb398d18b88 |

Entry 7 is the round 2 main result, mechanically: no test fails. The control (seeds 80001-80240) is run after it, then ledgered as entry 8.

| 8 | bv11t_round2_control_result (seeds 80001-80240, n=116 of 200; marker_verify 116/116; dist top1 lower95 0.933, marker detected; RESULT_CONTROL_R2.json 32915da7) | 5eaed999c3285da140a40d7aae69cf11e02064fb10abb0e0b0132ec1a513a677 |

Entry 8 closes the round 2 chain: main (entry 7) shows no failing test and the control (entry 8) detects the planted 0.50 marker. The CF recomputed entry 7 byte-identically (recorded in entry 8); it still verifies the control draw dir hash and recomputes entry 8.
