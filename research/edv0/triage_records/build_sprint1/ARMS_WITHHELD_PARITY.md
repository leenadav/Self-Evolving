# Arms parity for --loc-widen, WITHHELD labels, rules W1 / W2-10 / W2-30 (14 Dec 2026)

Report-only. **Dev, R. Not a counted use. No rule is chosen.**

PR #431 checked arms parity for `--loc-widen` on dev set 1. Its proof left three cells NOT CHECKED: withheld labels under W1, W2-10 and W2-30. The CF listed those as required before any counted use of those rules. This record fills them in.

## Procedure

The procedure is the one #431 used, unchanged:

1. `plan_compare.py --loc-widen RULE --labels withheld` compares SYSTEM's bound Run with the arms' view of the same gap.
2. `check_setup.py --plan-compare OUT.json` passes when, on every gap, only_system = 0 and only_arm = 0, and the list, order, knowledge, triage and plan are identical.

- Code: main 2a20031f (includes #431, #443, #444, #445, #459).
- Inputs: dev set 1 `traffic_dev.jsonl`, detector pinned commit e5c0f90, seed 0, cand-cap 40. Withheld mode has 5 gaps.
- Each run had its own work dir. At most 2 runs at once on 4 cores, so M2's 7200 s per-gap timeout was never reached.

## Results

| Rule | rc | Gaps | only_system | only_arm | check_setup | SYSTEM list, sum over gaps (none = 1,963) | Output sha256 |
|---|---|---|---|---|---|---|---|
| W1 | 0 | 5 | 0 | 0 | pass, exit 0 | 5,343 | a304ba8e837bd4d7915a05c992b5f1d08784915f18576b4e3655aff9666dd327 |
| W2-10 | 0 | 5 | 0 | 0 | pass, exit 0 | 2,373 | 930a28413103afd1727d17475f279fba212461f6a7408fdcf7a78bf3f01a3be5 |
| W2-30 | 0 | 5 | 0 | 0 | pass, exit 0 | 3,655 | 2e7a5c10a470e8fe3c03b5ba9fcf8fa542425dd78426df22f9f47a589d135b4c |

SYSTEM list size per gap. Gaps are named by their content id prefix. The none, W3 and W2-60 columns come from the #431 proof.

| Gap | none | W1 | W2-10 | W2-30 | W2-60 | W3 |
|---|---|---|---|---|---|---|
| G687b8ca | 137 | 137 | 227 | 611 | 827 | 4,019 |
| G251931d | 259 | 597 | 397 | 613 | 805 | 1,445 |
| G0e14cd2 | 371 | 397 | 417 | 457 | 617 | 2,593 |
| Gb93594c | 1,163 | 3,989 | 1,245 | 1,509 | 2,093 | 5,997 |
| G8469162 | 33 | 223 | 87 | 465 | 679 | 2,419 |

## Coverage of the --loc-widen parity check

Each cell is plan_compare on dev set 1, with only_system = only_arm = 0.

| Rule | supplied | withheld |
|---|---|---|
| none | byte-equal to main (#431) | byte-equal to main (#431) |
| W1 | pass (#431) | pass (this record) |
| W2-10 | pass (#431) | pass (this record) |
| W2-30 | pass (#431) | pass (this record) |
| W2-60 | pass (#431) | pass (#431) |
| W3 | pass (#431) | pass (#431) |

On dev set 1, every rule now passes parity in both label modes.

## Limits

- One dev set (dev set 1) and one seed. Parity on other sets, such as the DK5 patch sets, is not checked here.
- Parity is a membership and order check of the planned candidate lists. It says nothing about closures or about which rule is better.
- The list sizes are larger with the rule on, as #431 found. This record does not read them as a benefit or a cost.

## Where the evidence is

The full outputs, logs, RUNS.md and SHA256SUMS are in the project folder `edv0/build_sprint1/arms_withheld_parity/`. They are not committed, because they hold per-gap candidate ids and knowledge lists.
