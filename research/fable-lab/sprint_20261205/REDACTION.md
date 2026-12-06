# Redaction note (PI, 5 Dec 2026)

This folder is Fable's 5 Dec research sprint, copied from branch `claude/busy-carson-do5gwk` at 0084d85f (PR #407), with name redaction on Lee's decision (card, 5 Dec 12:54Z: "redacted copy, then merge").

- Knowledge label: everything here is R (retained/supplied, dev-derived). Fable-reported numbers are NOT reproduced; the plan reproduces them before relying on them. Nothing here is counted evidence.
- Redaction, done name-blind by script:
  - dk3 exposed names/constants: the CF's token derivation (`cf_tokens.py`, pinned to base 8332da2d, #401 head e5277558, main 09293a91), whole-word matches plus lowercase and hyphen/underscore variants, replaced by `[redacted-dk3]`.
  - 2 burned family names located by the key holder (positions only), replaced by `[redacted]`.
- `SHA256SUMS` lists the hashes of the UNREDACTED files at 0084d85f. The files below were changed by the redaction, so their hashes no longer match:

  - HANDOFF_ASTRA_MATH.md
  - HANDOFF_OPUS_ENGINEERING.md
  - README.md
  - fable_pi/SCOUT_DIGEST.txt
  - fable_pi/THEORY.md
  - fable_pi/evo_model.py
  - fable_pi/w3_far_inputs.py
  - opus10_self_knockout/REPORT.md
  - opus11_growth_control/FINAL_MESSAGE.txt
  - opus11_growth_control/REPORT.md
  - opus1_foundations/verify_antiunify.py
  - opus2_repair_synth/FINAL_MESSAGE.txt
  - opus3_experiments/FINAL_MESSAGE.txt
  - opus7_real_grounding/FINAL_MESSAGE.txt
  - opus7_real_grounding/KNOCKOUT_TABLE.md
  - opus7_real_grounding/REPORT.md
  - opus7_real_grounding/rank_bits.py
  - opus7_real_grounding/results.json
  - opus9_prior_art/PRIOR_ART.md
  - w2c_falsifier2/ATTACKS2.txt
  - w2c_falsifier2/FINAL_MESSAGE.txt
  - w2c_falsifier2/VERDICT2.txt
  - w2c_falsifier2/evo_model.py
  - w2d_math_attack/FINAL_MESSAGE.txt
  - w2e_relaxation/REPORT.txt
  - w2f_edv0_map/FINAL_MESSAGE.txt
  - w3_instrument/FINAL_MESSAGE.txt
  - w4_label_path/FINAL_MESSAGE.txt
  - w4_label_path/REPORT.txt
  - w4_repro/FINAL_MESSAGE.txt
  - w4_repro/REPORT.txt

## Second pass: dk3 constants and site ids (PI, 6 Dec 2026)

The CF ruled that #401 covered true constants as well as names. Its `cf_tokens.py` constants mode (sha256 eaf64987..., pinned to the same three shas) lists 18 numeric literals and 2 site ids. They were replaced by `[redacted-dk3-const]`, as whole tokens only, and only on these lines: lines with a `[redacted-dk3]` marker, lines with a listed site id, and the 2 lines either side of a marker line. The same numbers elsewhere stay as plain numbers. This pass made 128 replacements in 18 files, which no longer match `SHA256SUMS`:

  - HANDOFF_OPUS_ENGINEERING.md
  - README.md
  - fable_pi/SCOUT_DIGEST.txt
  - fable_pi/THEORY.md
  - opus10_self_knockout/REPORT.md
  - opus11_growth_control/FINAL_MESSAGE.txt
  - opus11_growth_control/REPORT.md
  - opus7_real_grounding/FINAL_MESSAGE.txt
  - opus7_real_grounding/KNOCKOUT_TABLE.md
  - opus7_real_grounding/REPORT.md
  - opus7_real_grounding/rank_bits.py
  - opus7_real_grounding/results.json
  - w2c_falsifier2/ATTACKS2.txt
  - w2c_falsifier2/VERDICT2.txt
  - w2f_edv0_map/FINAL_MESSAGE.txt
  - w3_instrument/FINAL_MESSAGE.txt
  - w4_repro/FINAL_MESSAGE.txt
  - w4_repro/REPORT.txt

Not checked here: dk4 and E2E-1b constants (that needs the key holder's scan).
