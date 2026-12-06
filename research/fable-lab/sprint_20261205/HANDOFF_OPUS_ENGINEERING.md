# Engineering handoff for Opus

Development-only. Nothing here is authorised for the detector, the frozen experiments, the admission criteria, the
sealed environments or the real gate. Base commit `6df787b`. The full plan with file and line references is
`w2f_edv0_map/HANDOFF_ENGINEERING.txt`; this page is the order of work and the reasons.

## Build, in this order

1. **Typed admission, record-only first.** Next to every admission store the tightest consistent value S, the
   loosest consistent value G, the lawful experiments run, the assumed family, and the claim `EXACT_H` or
   `CLASS_H`. Claim EXACT only when S equals G. Today the tight bound is admitted because `run/threshold.py:185-190`
   puts it first and `edv0.py:503-518` admits the first candidate that passes dev. G is missing because the probe
   replays positives only (`threshold.py:294`). Replaying one batch of negatives on the same probe build gives G
   without a new build. `core/store.py` needs no schema change; do not add a field to `KnowledgeArtifact`.
2. **Meters.** A `--meters` flag that adds builds, replays, observed values, gate bits and candidate constructions
   to the `charge()` payloads. One probe check today hides one build that instruments up to 64 or 4,000 guard
   terms, up to 200 replays, and an unbounded number of recorded values; build failures and duplicate skips are
   not charged.
3. **A generic instrument and decoder, in the dev sandbox only.** Record the value at every expression site and
   the outcome with each boolean site forced; decode the consistent single edits per site from the readings.
   Prototype and evidence: `w3_instrument/instrument.py` (70 of 87 generated gaps within 64 checks without label
   lookups, 79 with; mean 3.2 to 3.6). The suite's inputs sit at the target's constants, so expect CLASS claims,
   not EXACT ones, on real fixtures. Do not copy the prototype's EXACT rule (cheapest consistent edits agree on the
   corpus): with inputs 6 to 9 away from the constants, 9 of 47 EXACT claims were wrong
   (`fable_pi/w3_far_inputs.py`). Claim EXACT only when S = G over the whole consistent set. With that rule: 0 wrong EXACT claims on
   the original suite and 1 with far inputs, every remaining error on a fault outside the single-edit family
   (`fable_pi/w3_sound_typing.py`).
   Measure replays per probe on the real detector before believing the saving: the prototype spends about 3,071
   forced re-executions per probe.
4. **Scheduler, last and optional.** An earliest-virtual-deadline merge at `edv0.py:509`; a share of 0 reproduces
   today's order. It bounds the harm of anything added later. It does not find anything by itself, and on 61
   candidate checks a share of 1/4 already pushes a rank-48 hit out of the budget
   (`w2f_edv0_map/evd_table.py`).

## Do not build on present evidence

- A schema or operator library. Under sound admission a reordering saves nothing (`w2a_dovetail_rsynth`), and
  schema-first reuse lost (`opus2_repair_synth`).
- A self-knockout retention gate. It measures how well the dev inputs kill mutants, not [redacted-dk3] a concept is right
  (`opus10_self_knockout`).
- Any learning from admitted repairs before admissions are typed. At 1 false admission in [redacted-dk3-const] the library fills with
  junk (`w2c_falsifier2`, attack F2).

## Predictions for the first dev run with typing (written before the run)

- 0 false EXACT claims on the 8 dev gaps.
- S2-b and S3-B typed CLASS, with the true constant inside [S, G].
- The tplink registration gap typed EXACT.
- 40 charged checks if negatives are only metered; at most 48 if each negative batch is charged.
- Expected side effect: EXACT claims fall from 6 to 1 unless the negatives narrow the classes. That is the honest
  reading of the current scorecard, not a regression.
- All 8 knockouts were used to write the operators. The run is development data and supports no generalisation.

## Code-reading findings to confirm or refute

1. `threshold.positives()` picks probe inputs by the dev rows' supplied label field in every labels mode
   (`adapter.py:193-194, 205-211`; the withheld filter at `edv0.py:229-234, 482-483` does not touch it). Supplied
   labels would then steer S even when labels are withheld. The effect on recorded runs is not measured.
   Confirmed by a second independent reading (`w4_label_path/REPORT.txt`). The path is live only when threshold
   search is on, which is off by default (`edv0.py:133, 151`); [redacted-dk3] any recorded run combined it with withheld
   labels was not checked.
2. `len_mutate.py:12-14, 103-121` and `edge_mutate.py:13-14` keep mutants by the unmodified base detector and write
   the label as supplied. This is dev tooling, but its output is the dev traffic that the checks read.
3. `route.py:66` writes the gap family; with supplied labels that is the asserted label verbatim.
[redacted-dk3-const]. The reference boundary tests fail on the parent, and the parent-relative gate bit discards them
   (`RESULTS.md:61-64`). [redacted-dk3] to read them absolutely is a decision for Lee and the gate lane.
5. Reject messages contain the true constants ("requires [redacted-dk3-const] bytes", "[redacted-dk3] [redacted-dk3-const] bytes"). Decide [redacted-dk3] the
   learner may read them, and say so in the protocol either way.

## Tests specified (not added: the tree was read-only for this sprint)

`test_typed_admission`, `test_meters`, `test_dovetail`, `test_generic_edits`, `test_self_knockout`; definitions in
`w2f_edv0_map/HANDOFF_ENGINEERING.txt`.

## Limits of this handoff

No Go build was run; the 748-term and 182-replay figures are observed counts from earlier records, and the code
caps are 4,000 and 200. The worker code in this folder is not linted and is not meant to be imported.
