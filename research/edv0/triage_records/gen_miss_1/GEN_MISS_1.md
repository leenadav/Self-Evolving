# GEN-MISS-1: why the true edit E is never generated (census, report only)

**Label.** Dev, R, SELECTED-ON: the units and rules were written after reading the S3 census, the value-order census, DEV_TABLE rev 3 and TALLY_REV6. Counts are given with n and no rates. This makes **no claim about which lever helps**. A class count is not a ranking of causes. Public text uses gap labels only: no family names, no constants and no values. Value evidence is given as a rank.

**Run.**
- Tool `research/edv0/tools/gen_miss_census.py` (sha8 ee7dcc29), PR #452 merged; main 2b10196a; run/operators.py sha8 d65cf0b8.
- Rules: GEN_MISS_RULES.md 6fe6c29d (copied here), as amended by the CF's rulings of 12 Dec 12:52Z, 13:01Z and 13:04Z. Machine output: `gen_miss_1.json` (sha8 ca78c628).
- One run, rc 0. No new loop run.

**Inputs.**
- Classifier stages come from the harness rows (main column). They are the TALLY_REV6 sources: set1 dry run 4, dk3 run 2, dk4 fd835a82, dk2 fd835a82 and DK5 run 6.
- Each unit's localize record, knowledge records and order come from its recorded run ledger:
  - dk3 22e18948;
  - DK5 cc4b8946;
  - set1 dry run 4 45cbbfb1.
  - Each ledger's sha256 equals the ledger_sha256 of the loop position replays.
- Order positions come from those replays (order equal to the recorded order). In every unit the replay's order list equals the ledger's order record.
- E for each unit is the knockout's inverse on the rebuilt D0 file. Its id equals the DEV_TABLE rev 3 target id, and its diff equals the loop's diff format.

## Units (derived by the tool)
- **In scope, n = 5:** dk3:k2 (g02, S3), dk5:k2 (g03, S3), dk5:k5 (g02, S4a), set1:k2 (g02, S4a) and set1:k3 (g04, S4a). This equals the list in the rules, with no difference.
- **Excluded by the 63 test (E within the first 63 distinct positions):** dk3:k1 (g01, at 48), dk5:k3 (g01, at 12) and dk5:k4 (g01, at 50).
- S1 and S2 rows are out of scope: dk2:k1, dk2:k2, dk4:k1, dk5:k1, dk5:k6 and set1:k1.
- set1:k2 row note: its override column says the gap was closed by another candidate. Its E is judged by E's own position.

## Per-unit evidence
| unit | E in the order? (position / distinct; list length) | E's line localised (site rank of n recorded) | shape (operator) | value rank: knowledge (slots) | value rank: library (slots) | operator control (cap 8 / uncapped; regenerated ids at E's line in order) |
|---|---|---|---|---|---|---|
| dk3:k2 | no (717) | yes, 1 of 5 | comparison constant change (one_atom_replace) | not in list (17) | 31 (837) | not generated / generated; 16 of 16 |
| dk5:k2 | no (2,232) | yes, 3 of 8 | comparison constant change (one_atom_replace) | not in list (2) | 10 (835) | not generated / generated; 20 of 20 |
| dk5:k5 | yes, 296 / 240 (3,860) | yes, 3 of 8 | comparison constant change (one_atom_replace) | 10 (10) | 2 (834) | generated / generated; 16 of 16 |
| set1:k2 | yes, 89 / 88 (881) | yes, 1 of 6 | comparison constant change (one_atom_replace) | 1 (3) | 68 (836) | generated / generated; 11 of 11 |
| set1:k3 | yes, 206 / 195 (361) | yes, 1 of 5 | condition term add (value_set_extend) | not defined | not defined | not run (no value test for this shape) |

- A rank is the 1-based slot at which one_atom_replace would emit E's value from that source, counted exactly as the operator counts toward its cap of 8.
- "Slots" is the number of emittable entries in that source's list for E's literal.
- No list was cut by a timeout, so no position is a LOWER BOUND. No localize record was truncated (all hold fewer than 10 sites).
- In every one-literal unit, the rank agrees with the operator itself: it generates E under the cap exactly when the smaller rank is 8 or less, and generates E uncapped exactly when a rank exists. All regenerated ids at E's line are in the recorded order, so the D0 tree and library order reproduce the run.

## Classes: both readings, side by side
Reading A uses the knowledge list only (as the PI wrote it). Reading B uses either source's uncapped list. Reading B was proposed after the lane had seen the S3 census.

| unit | reading A | reading B |
|---|---|---|
| dk3:k2 | C2 missing-value | C3 value-capped |
| dk5:k2 | C2 missing-value | C3 value-capped |
| dk5:k5 | C3 value-capped | C6 generated-but-late |
| set1:k2 | C6 generated-but-late | C6 generated-but-late |
| set1:k3 | UNCLASSIFIED (shape condition term add: operator exists, value test not defined) | UNCLASSIFIED (same) |

Two notes on this table (CF, 13:20Z):
- dk5:k5's reading A class (C3, knowledge rank 10) is counterfactual. E IS in the recorded order (position 296), because the library list, which reading A ignores, generated it at library rank 2.
- set1:k3's UNCLASSIFIED is not a count of any cause. E is generated there (distinct position 195), so "no value test" does not mean "missing".

| class | reading A (n = 5) | reading B (n = 5) |
|---|---|---|
| C1 wrong-location | 0 | 0 |
| C2 missing-value | 2 | 0 |
| C3 value-capped | 1 | 2 |
| C4 missing-operator | 0 | 0 |
| C5 multi-edit | 0 | 0 |
| C6 generated-but-late | 1 | 2 |
| UNCLASSIFIED (operator exists, no value test) | 1 | 1 |
| provisional (C1 not available or not established) | 0 | 0 |

**Every test, every unit** (in `gen_miss_1.json`):
- C1 is false for all 5.
- C4 and its raw "no operator" test are false for all 5.
- C5 is false for all 5: one hunk and one changed token each.
- C6's condition is true for dk5:k5, set1:k2 and set1:k3, and false for dk3:k2 and dk5:k2 (E not in the order).
- dk5:k5 under reading A is C3 because its knowledge rank is 10. Its C6 test is also true; under reading B its library rank is 2, which is why E is generated there.
- set1:k3 does not reach C5 or C6 by the CF's ruling. Its C6 condition is printed as true (distinct position 195).

## Reading (counts only)
- In all 5 units E's line is localised. No unit is a location miss.
- In the 4 one-literal units, the operator that makes E's shape fires on E's own line. Whether E is generated depends on where E's value sits in the operator's per-source value lists relative to the cap of 8:
  - dk3:k2 and dk5:k2: the value is in no knowledge list and is beyond the library cap (ranks 31 and 10). The two readings call this C2 and C3 respectively.
  - dk5:k5 and set1:k2: E is generated (library rank 2, knowledge rank 1) but ordered beyond the budget of 63.
- set1:k3's shape has an operator with no value test in these rules, so it stays unclassified. E is generated there, at distinct position 195.
- n = 5 units from 3 sets and two heads; dev only. Nothing here is a lever claim. Any operator or cap change would be a post-hoc search-space change (CF, S3 census addendum 2, point 3).
