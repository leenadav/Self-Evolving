# Cycle-1 (NTP) gate events in `cand-*/` form (D-072)

Falsifier, 2026-11-28. Custody: `convention only`. No hidden payload, mutant binary or private path is in this directory.

18 events, the only cycle-1 gate decisions in my records that have a text for a candidate:
- `cand-000`: the authored NTP constants rule (`lab/ntp4-client`), ACCEPT through the full gate (1 query). The gate text is a
  transcription of the S1 row of `E2E_GATE_RESULTS.md`; the raw run output was not kept as text.
- `cand-001` to `cand-017`: the 17 engine mutants of the S2 study (12 answer-changing, 5 not) submitted in place of the builder
  output. The candidate text is `engine-mutant sha256:<hash of the mutant binary>`: the binary stays private. The gate
  text is my result line, verbatim, which my script cut at 40 characters (so a REJECT reads `B:verifier-reject report sha256:4`).
  7 ACCEPT (1 answer-changing mutant with retention 0.9997 and the 5 unchanged, plus the rule) and 11 REJECT.

`verb` is `submit` for all (these are chain decisions, not S1-S6 local checks), so no event carries `final`. `deterministic` is
not measured (`rerun_failures: false`): I did not rerun them.

**Left out, and why.** The W7 control (`ERROR B:hidden-data-readable-by-loop`) is an error, not an accept or reject. The S4
resource mutants (still running) are verifier-direct, not gate events; they can be added after S4 closes. The defect runs of
#82/#95 are tooling defects in my copy of the gate, not decisions on a candidate.

**Result of the mechanical conversion (measured).** `arm_harness.py obs` (#104 at 0f917bf) with the frozen taxonomy and the
frozen tagger of `space_c2/` wrote `obs.jsonl` (18 records, no `tag_error`). `k_to_prior.py build` on it:
`records 18, records_outside_space_contribute_nothing 18, records_with_at_least_one_exported_feature 0`, and K2, K3 and K5
have 0 weights. **Every cycle-1 event is outside the cycle-2 space, so K for cycle 2 is empty and equals arm 0** (the proposer's
null-bundle equivalence was verified separately, #107 v2). This is the honest recorded result, not a failure of K.
