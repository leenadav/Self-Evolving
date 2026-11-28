# Verifier v4 (Falsifier), frozen

sha256 of `verify_retention_v4.py`: `9ca62284db9d28357ea0c7edbb8d59d5493588561684f3714cb96030af4b8042`. Supersedes v3 `4d9b257c…56c38`. Same CLI and exit codes (0 accept, 1 reject, 2 error). Custody: `convention only`.

## What v4 adds
1. **Hidden datagram companion** (11,430 cases; pinned by hash inside the file; the files stay private): seeded, secret transforms (truncate, bit flip, splice, alphanumeric overwrite) of the public datagram originals, with the anchor's own answers as expected. D0 identifies 1,709 of them. Rules: retention at least 0.995, no wrong relabel, no new identification, no other change.
   **Label: this is a robustness and harm check on transforms of public originals. It is not independent lineage evidence and must not be counted toward the Layer C lineage requirement or q_c.**
2. **Target gate.** The *gate* (not the candidate) sets `VERIFIER_TARGET=<family>` in the verifier's environment (through the PrepareCmd hook). A case whose label is that family (or `family/version`), that the anchor does not identify, may become identified, only as that family; it is counted as `target_gain` and reported. Everything else stays at v3 strictness. With `VERIFIER_TARGET` unset v4 gives the same verdicts as v3 on streams, sessions and public datagrams, plus the new datagram companion.
3. Public datagram cases are classified like stream answers (lost, wrong relabel, new identification, other change) instead of a bare whole-entry difference; the verdict is unchanged, the counts are finer.

## Verification (counts only)
- Sensitivity control over the 599 planted-defect mutants: answer-changing **268 of 269** rejected (the one miss is the known within-floor case: 1 of 3,398 stream identifications lost, retention 0.9997); crash or timeout **29 of 29**; unchanged **38 of 40** accepted. The two "unchanged" mutants v4 rejects are real datagram answer changes (1 and 8 hidden datagram cases) that v3 could not see, so they move to the answer-changing class: v4 catches strictly more than v3 and loses nothing.
- NTP constants rule (authoritative-channel build): ACCEPT, 0 changes on the 7,474 public and 11,430 hidden datagram cases, RSS 1.00, CPU 0.93. Mode-3-only control with `VERIFIER_TARGET=ntp`: REJECT, `public new_identification=8`, `datagram companion new_identification=64`.

## Limits
- The datagram companion carries no hidden evidence about unseen lineages. NTP certificate evidence (Layer C) needs sealed lineages; that is separate.
- The candidate still runs under the verifier's uid, which owns the hidden data: safe only while candidates are gate-built from closed rule or arm libraries (see E2E_GATE_RESULTS.md).
- Scaling slope is still report-only with a gross guard; the A8 ceiling, the 16 MiB growth rule and the named 271 list are not implemented.
