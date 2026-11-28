# Open questions

| ID | Question | Raised by | Needed from |
|---|---|---|---|
| Q-01 | Is there an independent, labelled, legally usable corpus of IPv4 first-message traffic (positives and a large negative set)? The engine repository says none has been evaluated. Certifying FP ≤ 1e-4 needs ~3e4 independent negatives (Lemma 4). | Sonnet 1 | PI / Sonnet 2 |
| Q-02 | Which 3-5 protocols for the first experiment, chosen by Sonnet 2 so the engineer does not see held-out data? | Sonnet 1 | Sonnet 2 / PI |
| Q-03 | Does a published system already provide certified-specificity synthesis in a regression-gated engine (H-T-13)? Patents unsearched. | Sonnet 1 | Sonnet 2 |
| Q-04 | **ANSWERED (Phase B)**: partly. Signatures run only when TCP `Select` returns `Unknown` (or never resolves before `End`), and on UDP when no candidate or all candidates failed `unknown`; failed parsers never reach them. See theory/RESPONSE_TO_CHALLENGE.md §1. Original question: Is ordering "unknown-context evaluated only after dispatch rejects every family" enforced in Go code and tests (needed for H-T-10)? Only the docs were read. | Sonnet 1 | Sonnet 3 |
| Q-05 | **ANSWERED (Phase B)**: no. Raw payload contexts allow `pattern-match` (needs a ≥ 7-byte literal run) and integer payload-length comparisons only; field-relative lengths and short-magic binary messages are inexpressible. | Sonnet 1 | closed |
| Q-06 | Which alternative description-length codes to use for the code-sensitivity sweep (A-05)? | Sonnet 1 | PI |
| Q-07 | What does the Go parity harness compare with a signature set installed: per-event streams or final status only? Decides whether H-T-10′ is already tested. | Falsifier E3 | Sonnet 3 |
| Q-08 | Landing format: signature JSON only (thin, reachable ∩ expressible) or a richer engine-lane change (route text/malformed outcomes into signatures; shorter literal run for raw contexts)? | Sonnet 1 | PI / Lee |
| Q-09 | Is a loopback test bed of real client/server software an acceptable independent corpus, and who authorises it? | Sonnet 3 | Lee |
| Q-10 | Stale doc-comment `inspector.go:637` says signatures are not ported; code does port them. Engine-lane cleanup. | Sonnet 1 | engine lane |
| Q-11 | Pinned commit SHA and tree hash of the isolated clone (record in DECISION_LOG before any variant run). | Sonnet 1 | Sonnet 3 |
| Q-12 | Spec-derived structural descriptions per target protocol (oracle rules) and the real-protocol sample frame/seed hash. | Sonnet 1 | Sonnet 2 |
| Q-13 | Can a person (Lee or named reviewer) run B-HUM on ≥ 5 protocols? Otherwise B-AGENT, labelled. | Falsifier | Lee |
| Q-14 | Which null corpora (position-specific marginals, bigrams) may be used to fit the robust null without capturing external traffic? Known-family loopback traffic is the proposed source. | Sonnet 1 | Lee / Sonnet 3 |
