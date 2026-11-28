# E-FL-03: does H5's black-box floor agree with our units-needed table and the certification law?

Status: **proposed**, desk computation only (no review, no approval). Source: FABLE-001, claim H5 (a gate on n holdout points cannot separate candidates differing on mass beta better than 1-(1-beta)^n; zero-failure gate accepts with probability (1-err)^n) and H1's bits accounting. Maps to Q-FL-15 and the registry-floor question.

**Hypothesis.** The units our table says are needed for `verified` (187 for a 16-byte rare constant at theta 27.4, 73 for 20 bytes, 39 for 24 bytes) are consistent with the zero-failure bound n >= ln(1/(gamma+delta)) / beta at the corresponding beta, and with m_eff * log2(N/1.609) >= theta once the dependence term is accounted for; any gap is explained by the dependence parameter kappa, not by an arithmetic error.
**Null.** The table understates or overstates the units needed by more than the dependence term explains (for example, 1.609 = ln 5 is unjustified, or the table ignores the 1-(1-beta)^n distinction).
**Prediction.** Registered before computing: for each of the three table rows, the zero-failure bound lies within a factor of 2 of the table figure at the matching beta and confidence, with theory's own assumptions (units independent, no lineage clustering). Outside that range the table or the bound is wrong and the theory lane must say which.
**Gate.** Theorist's check and falsifier's independent recomputation; no data, no code beyond arithmetic; PI approval to record the outcome.
**Falsified by.** A recomputed bound differing from the table by more than a factor of 2 without a stated dependence explanation.
**Data.** None. Hidden data not involved.
