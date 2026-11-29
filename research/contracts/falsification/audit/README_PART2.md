# Tools pre-built for the G-KO v3 walk (contract falsifier)

Keyless, target-free, and not listed in `GATE_OPERATOR_V2.sha256` (they change no operator file). Python 3.9, standard library only. Each has a `--self-test`.

## `gate_config/make_gate_config.py`: gate rev 2 config

- `template OUT` writes a config with `<<FILL:name>>` placeholders (18 of them: paths, the absolute E0 directory outside any checkout, the pre-check timeout and the pad).
- `fill TEMPLATE VALUES OUT` fills them from a flat JSON; a missing or unknown name is refused.
- `validate CONFIG --manifest SET=MANIFEST.json ... [--control-seconds S] [--max-total-seconds S]` is the pre-flight: no placeholders left; caps at most 20 per pair and 100 per set; adapter, hidden cases and pre-check hashes match (the pre-check pin is `77cdae7c…`, the frozen `policy_precheck.py`); `argv_prefix` carries exactly one absolute `E0_DIR=` outside every checkout and this repository and no sudo, su or doas (the harness starts the gate with `--no-new-privs`); `precheck.timeout` at least twice the control run's wall time; `pad_seconds` at least the worst-case total and below the harness gate timeout (`--harness-timeout`); one gap per set; each hidden set's units disjoint from the readable manifest (defence d, with the gate's own functions); each companion manifest agrees with the config (`n_units`, `unit_hashes`, `cases_sha256`, `max_submitters` at most 5, `system_ids`, `gap_id`, 64-hex commitments). Output is `config ok` or one problem per line; nothing private is printed.

## `audit/metamorphic_part2.py`: target-free audit, part 2

- `pair`: runs the frozen pipeline (any command with `{interface}` and `{out}`) on an original and on its renamed copy, checks the projection byte for byte with the section 6.1 mapping by template (longest first; an ambiguous match is a difference), and compares the two reports with no key: top-N cluster sets at the same rank and in both, tags, top-3 sites with the path mapping. Counts only.
- `leak`: counts target tokens (salted HMAC list that the contract falsifier keeps; pass `--salt` and `--tokens`) left in a renamed copy, by file class. Counts only.
- `verdict`: the key holder supplies per-tree recalls at 10 for the original and the copy (numbers only); the macro difference must be within 0.15.
- Self-test: builds the public toy copy of `a2_m1` and its renamed twin; the real A2 pipeline gives equal projection and ranks; a behaviour-changed copy, an ambiguous template and a name-keyed pipeline stub are caught; the leak scan finds hits on the original and none on the copy.

Finding from building it (not a failure): the A0 discover stage breaks ties between equal-mass clusters by the reason text (`m1_pipeline/discover.py:184`, `repr(c["reason"])`). A rename that does not preserve the order of the reason texts reorders such clusters (the self-test shows the clusters stay the same, only their ranks move). That is noise in recall at 10 where equal-mass clusters straddle the cut, and it is absorbed by the 0.15 threshold; an order-preserving map on the reason set R removes it.
