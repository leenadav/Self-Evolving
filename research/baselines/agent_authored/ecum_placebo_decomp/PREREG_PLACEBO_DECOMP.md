# Pre-registration: SHUFFLED placebo decomposition (independently agent-authored, not human-authored)

Written before the run. Public M3 dev tasks only (seeds 5, 11, 17; conditions E1 to E4; stages 1 to 4; 10 tasks per stage), no sealed data, no LLM.

**Question.** SHUFFLED (production `k_builder.shuffle`) gained +0.24 bits over COLD in the guard audit. Is that the store's marginals (kept by SHUFFLED) or joint structure (destroyed by it)?

**Design.** `decomp.py`. One chain per (seed, condition); cycle j store = true fixes of stages < j, tested on stage j (j = 2, 3, 4). Stores and orders are production code (`accept_log.append`, `k_builder.build`, `k_builder.shuffle`, `interleave.arm_order` at pinned sha 6a0f711c). Arms: SELF, SHUFFLED (mean over 20 shuffle seeds per task), IRRELEVANT (E5 chain, same seed, truncated to SELF's size), INDEP (marginals-only counts, the shuffle's expectation), EMPTY. Gain = log2(COLD rank / arm cost).

**Reported (no pass/fail bar; the CF decides what the prereg text needs):**
1. Mean gain and bootstrap 95% CI (10000 resamples over tasks, seed 20261129) per arm, overall and per condition and seed.
2. Marginal part = gain(INDEP); joint part = gain(SELF) - gain(INDEP); SHUFFLED - INDEP (does the production shuffle behave like its expectation?); SELF - SHUFFLED and SHUFFLED - IRRELEVANT.
3. Per-factor ablations (template, vrule given shape, off): gain with only that factor kept, for SELF and INDEP.
4. The spread of SHUFFLED over shuffle seeds.

**Reading rule fixed in advance.** "SHUFFLED is not a neutral control" is stated if the lower CI bound of gain(SHUFFLED) is above 0.1 bits. "SELF-minus-SHUFFLED understates SELF's learning" is stated if the lower CI bound of gain(INDEP) is above 0. The marginal share is reported as gain(INDEP) / gain(SELF) with no cut-off.

**Caveats stated now.** The chain is a proxy (the true fix stands for the accepted candidate; the real SELF logs any dev-verified accept). Gains here are uncharged query costs; the prereg's charged cost adds K-builder compute.

## Addendum 1 (30 Nov, written before the run): the same decomposition for every registered representation

`decomp_rep.py` repeats the chain design through `representations` (`rep.build`, `rep.shuffle`, `R.arm_order`; main after #286, so kentries/1, kjoint/1 and plib/1). Arms: SELF, SHUFFLED (mean over 20 shuffle seeds per task, which estimates what the marginals alone give, since a representation-free INDEP store does not exist), SHUFFLED at the committed seed 20261129, IRRELEVANT (E5 chain), EMPTY. Reported per representation: gains with bootstrap CI, SELF - SHUFFLED (20-seed mean and committed seed) with the per-task SD, SHUFFLED's share of SELF, and the SD of SHUFFLED over shuffle seeds. Reading rules as above (SHUFFLED not neutral if its lower CI is above 0.1). No pass/fail bar.
