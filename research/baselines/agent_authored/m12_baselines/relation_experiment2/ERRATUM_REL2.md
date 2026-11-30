# Erratum to the REL-2 results (relation experiment 2)

The registered REL-2 result stands as run: NO DETECTABLE EFFECT (relations versus raw probes, 0.24 bits, CI [0.13, 0.37], below the pre-registered 0.5-bit bar; prereg sha256 80f1b1bb…0fd, committed before the results).

**Defect.** The repair function in `family.py` did not implement the checksum span end token `"field"` (a span that ends at the target field), which the relation learner uses for a trailing checksum. The learner had found the K2 sum8 checksum correctly (family sum8, target the last byte, span 0 to field, `learned_identity` 1.0), and the repair code skipped it silently, so arm B had no relation to apply on K2 and equalled arm A there (B - BS 2.89 bits). The registered run is unchanged by this erratum.

**Post hoc rerun (labelled; not part of the registered verdict).** The same 120 tasks, seeds, probes and budget with one change (`--posthoc-field-end`, which makes repair apply that span; `F.FIELD_END = True`): rows `results/rows_posthoc_field_end.json`, analysis `results/analysis_posthoc_field_end.txt`.
| | registered | post hoc, span fixed |
|---|---|---|
| B vs A, paired log2 evaluations | 0.240 bits [0.132, 0.370] | **0.963 bits [0.701, 1.251]** |
| P vs B | 1.408 [1.120, 1.713] | 2.116 [1.814, 2.423] |
| B vs oracle BS | 1.216 [0.933, 1.522] | 0.493 [0.310, 0.694] |
| coverage within 100 checks, A / B / BS | 0.625 / 0.689 / 1.000 | 0.625 / 0.867 / 1.000 |
K2: B equals the oracle (both at 1 check); the remaining gap to the oracle is K4 (the learner also admitted many whole-message xor relations at other offsets). Applying the registered decision rule to the post-hoc rows would read RELATIONS HELP, but this is a rerun after seeing the data and a code change; it is reported as such and does not replace the registered verdict.

**Test that would have caught it.** `test_repair_vs_oracle.py` takes every learned relation, checks it on valid wire messages with the independent evaluator in `../relation_experiment3/checks.py` (relation holds on at least 90 % of the messages where its target exists, the learner's own admission level), corrupts the target byte and requires the repair code to make the relation hold again. With the fix it passes; with the registered behaviour (`--registered`) it fails and lists the 8 silently skipped relations.
