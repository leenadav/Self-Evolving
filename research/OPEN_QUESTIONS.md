# Open questions

| ID | Question | Raised by | Needed from |
|---|---|---|---|
| Q-01 | Is there an independent, labelled, legally usable corpus of IPv4 first-message traffic (positives and a large negative set)? The engine repository says none has been evaluated. Certifying FP ≤ 1e-4 needs ~3e4 independent negatives (Lemma 4). | Sonnet 1 | PI / Sonnet 2 |
| Q-02 | Which 3-5 protocols for the first experiment, chosen by Sonnet 2 so the engineer does not see held-out data? | Sonnet 1 | Sonnet 2 / PI |
| Q-03 | Does a published system already provide certified-specificity synthesis in a regression-gated engine (H-T-13)? Patents unsearched. | Sonnet 1 | Sonnet 2 |
| Q-04 | Is ordering "unknown-context evaluated only after dispatch rejects every family" enforced in Go code and tests (needed for H-T-10)? Only the docs were read. | Sonnet 1 | Sonnet 3 |
| Q-05 | Can the signature DSL express length-relative fields, or must they be dropped (L-14)? | Sonnet 1 | Sonnet 3 |
| Q-06 | Which alternative description-length codes to use for the code-sensitivity sweep (A-05)? | Sonnet 1 | PI |
