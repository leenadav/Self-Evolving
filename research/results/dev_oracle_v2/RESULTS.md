# Dev evidence for the variants: oracle coverage, V13/V15/V16, G4, deep-offset diagnostic

Author: Sonnet 3 (Experimental Engineer). Dev data only (nDPI public test pcaps, units = capture files, 6906 flows,
6623 labelled, **283 unlabelled**). Not held-out; no acceptance claim. Experimental outputs only; authoritative
verdicts are untouched. Build: `build/expvariant-linux-amd64-v2`, sha256 `2196f20c…9c19c`, manifest
`FREEZE_MANIFEST_v2.json`. Numbers: `oracle_summary.json`, `v13_bench.json`, `deep_offset_diag.json`.

## 0. Defects found and fixed (disclosure)

1. **Stale TCP status.** The tap was armed from `finish()` before the observation was published, so
   `Auth.Status` was the previous status ("detecting"). In the v1 freeze (5e390c5a…) this affects TCP eligibility
   of B-T4, the incomplete branch of B-T2 and D-T2. A, C and NEG on T0/U0 do not read it. H3 numbers for C/D used
   T0/U0 eligibility and are likely unchanged, but I have **not** re-run H3 (the falsifier holds that data); the
   falsifier decides whether to re-run with v2. Regression test `engine/exp_auth_test.go` fails on the old code.
2. **Unarmed end paths** (unknown-payload and some continued-parser endings never armed the tap, giving an abstain
   with empty reason). `End()` now arms idempotently. Empty-reason abstains on the dev run: 0 of 6906 (were 20).
3. v1 identities stay as frozen. v2 adds A-ANCH, C-ALL, D-ALL, NEG-ALL, `bench`, `diag`.

## 1. A-ANCH (anchored conjunction arm)

Each rule becomes one anchored pattern: a constant atom at offset o becomes `^.{o}literal`, enum/range/mask atoms
over one byte become classes, multi-byte range/mask atoms are relaxed to wildcards (counted in
`LoadReport.Relaxed`); A's own loader accepts every pattern (test `anch_test.go`). On the dev run A-ANCH and A are
identical: **0 false identifications on V units for both, 0 unlabelled matches for both**, 4 pairs with any
recall. So the dev set contains no planted false identification that separates them; the attribution test needs
the falsifier's plant set.

## 2. V15 conflicts on known-family units (331 units, 3419 flows, authoritative = identified)

| Variant | admitted rules | conflict units | rate (95% upper) | conflict flows | unlabelled flows matched | worst case, ALL 283 unlabelled as conflicts (flow rate) |
|---|---|---|---|---|---|---|
| C-ALL (gated) | 22 | 0 | 0 (0.009) | 0 | 1 | 0.0764 |
| D-ALL (gated) | 22 | 0 | 0 (0.009) | 0 | 1 | 0.0764 |
| NEG-ALL (gates off) | 54 | 25 | 0.0755 (0.104) | 65 | 15 | 0.094 |

Gated rate ≤ 0.5%: **not established** at this n (the upper bound 0.9% exceeds 0.5%; 0 events in 331 units cannot
show ≤ 0.5%). Forced sub-threshold ≥ 5×: NEG point rate 0.0755 against the gated upper bound 0.009 gives a ratio
**≥ 8.4**. The strict worst case (every unlabelled flow a conflict) is dominated by the 283 unlabelled flows, so it
is uninformative until they are labelled. NEG conflicts: Teredo 48, RX 11, BFCP 3, CAPWAP 2, SMB2 1 flows.

## 3. V16 abstentions (flows 6906)

| Variant | match | no_match | ambiguity abstain | window-truncated | budget/cap | ineligible |
|---|---|---|---|---|---|---|
| C-ALL / D-ALL | 125 | 6781 | 0 | 0 | 0 | 0 |
| C-W320 (T0/U0) | 26 | 2649 | 0 | 0 | 0 | 4231 |
| D (T0–T3,U0,U1) | 99 | 3314 | 0 | 0 | 0 | 3493 |
| NEG-ALL | 1153 | 5104 | 158 (12.1% of matches) | 491 | 0 | 0 |

Gated variants: ambiguity 0% (≤ 1%), budget 0% (≤ 0.1%), insufficient-bytes recall cost 0 pp (≤ 2 pp). With gates
off the ambiguity abstentions are 12.1% of matches, so the gates are what hold the threshold on this data. The
"ineligible" abstentions are the eligibility rule, not a data limit: eligibility is where recall is lost
(C-W320 26 matches vs C-ALL 125).

## 4. V13 overhead on dispatched flows (2287 TCP c2s flows with authoritative `identified`)

Paired interleaved repetitions (21, one warm-up dropped, rotating order), median overhead of engine+tap+matcher
over the engine with no tap; synthetic const rules (two 4-byte atoms in the first 24 bytes), two populations.
Matcher work units per flow are deterministic.

| pop, R | naive median | indexed median | naive work | indexed work |
|---|---|---|---|---|
| random, 100 | +28.6% | +7.8% | 100 | 8.4 |
| random, 1000 | +221.7% | +12.6% | 1000 | 12.8 |
| ascii, 100 | +20.8% | +3.9% | 100 | 4.6 |
| ascii, 1000 | +223.4% | +24.1% | 1000 | 25.6 |
| R=0 (tap only) | +6–13% | +7–12% | 0 | 0 |

Read with the noise: R=0 does identical work in both arms yet differs by up to 6 pp between arms, per-repetition
ratios span 0.75–1.5 on a shared 4-core machine. Results: indexed ≤ 10% at R=100 holds for ascii (3.9%) and random
(7.8%); indexed ≤ 25% at R=1000 holds (12.6%, 24.1%, the latter at the edge); naive at R=100 is **+20.8% to
+28.6%, below the +30% the prediction needs**, and at R=1000 is +220%. So the naive-R=100 ≥ 30% claim is not met
by these rules/hardware, the naive-R=1000 and indexed claims are. Roughly 7–12% of the indexed figure is the tap
copy itself, independent of R. Timing is dev evidence only; the decision metric should be work units.

## 5. G4 abstention tests (`variants/g4_test.go`, all pass)

- Two identical prefix-only rules of different protocols: abstain `multi-protocol-match`, both rule ids listed, in
  naive and indexed matchers. Two rules of the same protocol: one match.
- Decisive byte beyond the window: abstain `window-truncated` (U); the same message in full is a match, or
  `no_match` when the byte differs, so U ≠ T. A definite mismatch inside the window stays `no_match`.
- More than 256 index confirmations: abstain `cap-confirm`, no matches. A naive scan with a matching rule behind
  2^20 earlier evaluations: abstain `cap-work`. Shadow meter exhausted: never a match.

## 6. Deep-offset diagnostic (dev rules with atoms at offset ≥ 64)

| rule | extent | I_unif | I_robust | I_robust, ≥64 reset to uniform | null-conservatism loss |
|---|---|---|---|---|---|
| DHCP#0/udp | 240 | 47 | 35.74 | 35.79 | 0.05 |
| SMB2#0/tcp | 70 | 72 | 40.42 | 40.42 | 0 |

The null-conservatism loss is about 0 bits: resetting the deep atoms to uniform does not change I_robust, so
the gap to I_unif (11.3 and 31.6 bits) is fundamental or mechanism loss from the floor and the shallow-atom
estimator, not from the pooled ≥64 null. Two rules only; this is not a population estimate.

## 7. Oracle rule coverage on the 52-protocol frame (T_strict, dev)

38 of 52 protocols are described (47 protocol/transport pairs, 46 with flows); 14 are skipped, with reasons in
`make_descriptions.py` (`SKIPPED`). theta = 26.7 bits. Of the 47 pairs, 17 pairs (21 rules; 22 in the loaded set with the deep-offset DHCP rule) are admitted by the C gate; 30 are
rejected by the bits gate (examples: ATG 14 bits, CAPWAP, H323, DICOM) because the first-message constants carry
too little information, which is the binding limit the transfer track found.

| Arm | pairs with every flow matched | pairs with any match | V-unit FPs | unlabelled matches |
|---|---|---|---|---|
| A | 3 | 4 | 0 | 0 |
| A-ANCH | 3 | 4 | 0 | 0 |
| C-W320 (T0/U0) | 5 | 6 | 0 | 0 |
| D | 9 | 12 | 0 | 0 |
| NEG (gates off) | 11 | 16 | 65 flows | 11 |

Only 3 pairs have two or more independent captures **and** any match under D (and under NEG; 1 under A, A-ANCH and C-W320); the rest are
**same-capture generalisation** and say nothing about transfer to new traffic. Per-pair rows (flows, captures, bits,
rejection reason, reach, recall per arm) are in `oracle_summary.json` `rows`. Unlabelled flows: 283 of 6906.

## 8. What this does and does not show

Gated C/D produced no conflicts and no ambiguity or budget abstentions on dev; the gates are what do it (NEG
shows 7.6% conflicts and 12% ambiguity without them). Coverage is low and bounded by information, not by the
matcher: 17 of 47 pairs pass the bits gate, 3 pairs have an independent-capture hit. Open: the falsifier's H4
decides everything about generalisation; the A vs A-ANCH attribution needs planted false identifications.
