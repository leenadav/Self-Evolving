# Results: no-LLM comparators for the primitive-library gain (demo pool; independently agent-authored, not human-authored)

Plan `PLAN_LIB_BASELINE.md` (commit 6b41109, before the run). Data: `results/lib_baseline_demo.json`. Public demo pool only. Reproduced M12's plain and
freq ranks exactly on every task (`ref_mismatch` 0). The same 13 covered tasks (both orders pass train and holdout). On every one of the 13, exactly
one candidate passes the training probes (k = 1), so RANDOM is the uniform-rank case, mean log2 rank about log2 N − 1.4.

| Comparator order | Median gain of FREQ over it (bits) | Mean | Bootstrap 90% (median) |
|---|---|---|---|
| PLAIN (M12 headline) | 3.36 | 3.32 | [2.38, 4.61] |
| RANDOM, uniform prior (5000 permutations per task) | **4.57** | 4.38 | [4.01, 4.86] |
| COUNT-SHUFFLED (same counts, random assignment, 200 draws) | 3.31 | 3.69 | [3.05, 4.42] |
| SHORT-FIRST (shortest edit first) | 5.77 | 5.68 | [5.19, 6.23] |

Decision rule from the plan: FREQ vs RANDOM median ≥ 2 bits with lower bound > 1 bit: **met** (4.57, lower 4.01). FREQ vs COUNT-SHUFFLED median ≥ 1
bit: **met** (3.31). So the gain is independently supported on the demo pool, and the 3.36 headline is, if anything, conservative against a
uniform prior, because the plain order happened to be about 1.2 bits better than random on these 13 tasks (plain median rank 1,385 of about 5,000).

Readings
1. Frequency ordering moves the winning edit from about rank N/2 (random) to rank 24–180 (median 80): roughly 4.6 bits, 20× fewer candidates tried.
2. The counts carry the information: shuffling them across candidates loses 3.3 bits, back to about the plain level. The key is not merely "any skewed key".
3. A cheap length heuristic is worse than random here (shortest edits are mostly non-fixes), so no trivial no-LLM ordering reproduces the gain.
4. Limits: demo pool only, where the operator was designed after looking at it (the M12 caveat); 13 tasks; k = 1 on all of them, so no pass-set-size
   effect is tested. The sealed pools (5, 6, 7, 8) are not touched. The key holder can run `lib_baseline.py --pool P --prior two_edit_P.json --out F` unchanged.
5. The 2.98-bit figure in the task note was not located in the committed files (grep finds 2.98 only in an unrelated store eval); if it is the
   sealed pools 5/6 median, run the script on them for the same table, then compare against RANDOM.

## Disclosures (CF, added after the run)
a. **Deviation from the plan, SHORT-FIRST.** The plan says "length of the added source". The code orders by `len(cand[i][2])`, the length of the whole edited
   source (the key line also contains a dead `if False` branch that was left in). Both are monotone in the added text only up to the base engine's length, which
   differs between tasks but is constant within one task's candidate set, so the within-task order is the same for single-edit candidates except where an edit
   deletes text. The comparator is as run, not as planned; it is a secondary heuristic and no decision rule uses it.
b. **CAP.** The code uses `library.CAP`, which is `cross_donor.CAP = 30000`, the plan's value. It was not reached (largest N is 7,503).
c. **Code pin.** `lib_baseline.py` was committed together with the results, after the run, not with the plan. Its sha256 is `586ad43851da…`
   (`sha256sum lib_baseline.py`, first 12 hex). Every one of the 13 demo tasks has k = 1 (one passing candidate), so RANDOM is the uniform-rank case and no
   effect of the pass-set size is tested.
