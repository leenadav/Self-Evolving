# F-12: Stage A audit and Phase F challenge

Date: 2026-11-28. Sources: PR #7 dce4891 (STAGE_A_PREREGISTRATION.md, stage_a.py, results/stage_a.json, HEADROOM_ANALYSIS.md); PR #5 43eada8 (PHASE_F_REVIEW.md).

## A. Stage A audit
**Reproduction.** I reran `stage_a.py` on the fixtures: the output is byte-identical to `results/stage_a.json`. The code matches the preregistration (features, label y >= 0.9, leave-cluster-out, back-off KB, shuffled-feature null 0.495). By the registered rule the stop did not fire, so Stage B release was procedurally correct.

**What the numbers carry.**
- Per-cluster log-loss gain over the n-only prior: C-BER +0.093, C-RPCIDL +0.009, C-SMB -0.012, C-TPKT +0.021. The macro 0.028 passes the 0.02 stop rule only because of C-BER; without it the mean is 0.006, which would have stopped. The interval [-0.004, 0.072] includes zero.
- Per-cluster AUC against the lowest-offset ranking: C-BER 0.867 vs **0.950** (KB loses), C-RPCIDL 0.645 vs 0.541, C-SMB 0.704 vs 0.470, C-TPKT 0.789 vs 0.493. The macro win (0.751 vs 0.614) comes from two clusters where lowest-offset is at chance or below, so it is a weak comparator there.
- The offset-only KB reaches AUC 0.694 of the full KB's 0.751, with a negative log-loss gain (-0.007). Most of the signal is offset and n.
- The bootstrap resamples 4 clusters, giving about 35 distinct resamples. The "lower bound 0.675" is not a real confidence bound; the worst cluster is 0.645.

**Ruling.** Stage A is a narrow pass of a stop rule, not a mechanism result. It is consistent with "a prior over variability carries some information" and does not establish more. Stage B's PC1 failure (0.069 vs 0.25) says the information did not move recall.

## B. Phase F verdicts
Agreed: H-X-02 narrow, H-X-03/H-X-05 shelve, H-X-08 abandon at this scale, H-X-12 and H-X-07 keep, H-X-13 abandon the positive claim.
Challenged:
1. **H-X-01a/01b "abandon; replace".** Status stays "not run: instrument insensitive" (three stops). It is not a refutation and must not be recorded as one. Any replacement gets new IDs (H-X-15 onward) registered before data; the old IDs keep their text and status. Renaming after seeing results is a forking path.
2. **H-X-06 "revise the null".** H-X-06 is defined on untouched structured negatives (F-5), not on a null. Changing the certificate null is a gate change (F-1 / F-11 C1) needing my ruling and the PI's approval. The engineer's window caveat is correct, and a window-restricted mutation test is a dev diagnostic only.
3. **H-X-09 "narrow and promote".** Narrow, keep, do not promote (section A). Evidence is weak and concentrated in one cluster, and PC1 failed.
4. **H-X-10 "replace with a learner-free comparison".** Acceptable only as a new hypothesis (new ID), at the field-role level, and with the independently authored prior (A2-prior-agent) authored before anyone sees Stage A numbers. It is not a test of learned vs authored detection recall.
5. **H-X-04 "compute-only".** Not separable: the learner stops after KSTOP=3 consistent candidates and a 400-evaluation budget, so search order changes which model is selected, not only time. Keep the claim as order-dependent model quality plus time.
6. **Section 6 "well-evidenced negative".** Reword. The evidence shows the instrument (first-message, 24-byte, n = 2-6, about 11 fixture families) cannot respond to any prior, including a leaked one. It does not show that transfer fails. Report it as an instrument limit, with the v1 negative transfer as the only effect observed. Do not present it as a negative on transfer.
7. **F2 (known-family null).** A gate change. It also risks circularity: the 88 known families would shape the certificate, and my F-5 negative set (look-alike classes) must not be derived from any family used in that null. Needs F-1-style registration before any result.
8. **F6 (n = 1 and large n).** The grid {2,3,4,6} is frozen. At n = 1 every position is identical, so a certified template is the first 24 bytes of one message, which is memorisation, not a decision. Exploratory only, never confirmatory, and a new grid is a new metric.
9. **F3, F5, F7.** F3 (multi-message) is a scope change for the PI; the data is about 4 session cases per family. F5 is ancestry within one lineage cluster, so it cannot count toward the lineage-independent tests. F7 is a mechanism result only.

## C. F8 (extend the template window past 24 bytes)
**Run it, as analysis only, on existing code, with these changes to the stop rule.**
1. **The registered kill criteria can hardly fire on fixtures.** Fixtures are mutations of few seeds, so bytes beyond the header are constant by construction (L-X-05). Abstention at full window will fall almost surely, so P-F8-1 and P-F8-2 are near-certain artifacts. A kill that cannot fire is not a test. P-F8-4 (held-out-seed split) is the only leakage guard and is currently a prediction; make it a KILL (cut >= 30% of the full-window gain means stop) and require the fixtures to expose seeds. If they do not, the fixture result cannot support a go at all.
2. **Decide on independent complete messages, not fixtures.** Use the T-2 diagnostic set D (smb2, ldap, kerberos: real loopback implementations, complete first messages) that I fenced off in F-9, as the single go/no-go data for F8, un-shelving T-2 for D only. Fixtures can only veto (kill), never support a go. D is used once, ledgered, out of tuning, sources, targets and KBs.
3. **"At some W" is a forking path.** P-F8-3 must hold at a pre-specified W set, not the best of six. Require the headroom criterion at every W >= 96 and for >= 3 of 4 clusters (choose one of the "or" clauses in section 4: use clusters, not "or 60% of families").
4. **Search budget interacts with W.** The LEN search takes the first 400 candidates in offset-major order (BUDGET=400, 6 per offset), so at W >= 96 no LEN field beyond about offset 66 is ever found. A W sweep changes capability through the budget unless the budget policy is fixed and stated; otherwise differences by W are not about W.
5. **Ceiling exclusion.** Longer windows raise scratch AULC; families above 0.90 are excluded (F-1). Report how many clusters survive. If fewer than 6 survive the exclusion, H-X-01a and H-X-10 stay "not testable" whatever the headroom.
6. **Headroom is necessary, not sufficient.** The oracle is a deliberate leak. Stage A shows a KB captures about half of the oracle's ranking gap at best. State in the report that passing the go criterion does not predict detectable transfer.
7. **F8 is also a POC representation change.** A longer window is a capability change for the main POC, not transfer. If scratch also reaches the certificate at long windows, the finding belongs to the POC track, with no transfer claim. I have not re-read the POC's variant C gate (frozen at 243a17e) in this review; before any adoption, the POC owner must check whether C's gate, the certified-bits threshold or the `signature_bytes` assumption depend on a 24-byte window. The F8 check touches no POC code and no gate, so it can run now.
8. **Certificate check repeats.** My C4 check covers window <= 24. For longer windows I repeat it (long LEN offsets, many RANGE segments) before any number from them is used.

## Unchanged
F-1 certificate, F-5 negatives, F-6 Holm, F-8 positive control, custody of held-out data.
