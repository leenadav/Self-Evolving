# Benchmark critique (initial)

No benchmark has been supplied for review; this document states the standards the future one must meet and the known weaknesses in the setting.

## Known weaknesses in the setting
1. **No labelled real corpus.** The engine states none has been supplied [V, ARCHITECTURE.md]. Anything measured is on synthetic or small public data.
2. **Generator coupling.** If the engineer writes both protocol generator and learner, success may mean the learner recovered the generator.
3. **Existing-engine bias.** Protocols already supported are poor test cases for discovery unless their knowledge is removed first; otherwise the learner is rediscovering what the engine already encodes.
4. **Metric choice.** Format Match Score and V-measure (used by NEMESYS, DYNPRE, FieldHunter comparisons [V]) measure *inference quality*, not detection quality. The brief's objective is detection: precision, recall, FPR, budgets.
5. **Small N.** With few traces, F1 differences between methods are within noise; require confidence intervals over seeds and protocol instances.
6. **Leakage via split.** Random message-level split puts near-duplicates in train and test. Split by capture session/implementation.

## Required properties
- Baselines: LCP/regex signature, n-gram/keyword (ProParser-style), BIC Markov model, EDSM without MDL, and the existing engine unmodified.
- Matched compute and detector-size budget across methods.
- Negative controls: random bytes, encrypted, mutated-known, and equivalence pairs.
- Pre-registered pass/fail thresholds written before any run.
- All seeds, data and harness hashes recorded.
