# E2E-1 prereg: cost accounting, four separate measures (math lane draft for the PI and the Theorist, 30 Nov 2026)

Proposed text for the E2E-1 preregistration. It makes §5 and §10 of draft v9 concrete and changes no outcome, arm
or cap rule. The four measures are never netted against each other and never combined into one score (Lee, 30 Nov
18:37Z). A field that is not logged is reported as NOT RECORDED, never estimated.

**Common units.** Checks are the primary, replayable unit, with the §5 definition: builds, verifier submissions and
spec-layout checks. CPU seconds are the process rusage (user + sys) of the arm's own process: one arm per process,
run sequentially (§4a). Wall-clock time is reported apart from CPU. Each quantity is reported per arm, per gap and at
f ∈ {0.50, 0.75, 1.00} of the cap, by prefix replay.

## 1. One-time acquisition cost (A)
- **What:** knowledge built before or for gaps rather than spent searching on one gap. It has two parts.
  - A_off: offline builds on development environments before D0 is drawn. Examples are SYSTEM's library and
    frequency counts, CONVENTIONAL's table T and RECHECK-WITNESS's witness store.
  - A_gap: per-gap acquisition steps logged under stage `acquire`. Examples are spec-reading passes and the traffic
    lab sessions generated for a gap.
- **Measured as:** the checks and CPU of the build processes, from their own ledger entries. Each entry carries the
  input hashes and the output store hash and bytes, and is written before D0 is drawn (A_off) or in the run ledger
  (A_gap).
- **Reported:**
  - A_off in total;
  - A_off amortised over G = the gaps the arm attempted (column B of §5);
  - A_gap per gap.
- **Not in A:** the shared τ run and the shared supplied set, which are the same for every arm.

## 2. Recurring discovery cost (R)
- **What:** the per-gap work of the loop after acquisition: observe, triage, construct, verifier submissions and
  admission steps. It runs until an accept is admitted, or until the gap's cap is reached (then it counts the cap).
- **Measured as:** checks and CPU per stage per gap, from the run ledger (the IE's per-stage fields). Verifier
  submissions are counted separately as well.
- **Reported:**
  - R per gap and in total (column A of §5);
  - CPV = R_total / verified closed gaps (CPV infinite when none are closed);
  - CPS = R_total / admitted changes beside it.
- **The economics gate reads only A and R.** A enters as D, R through the paired costs.

## 3. Data-plane performance (P)
- **What:** the cost of the admitted detector itself, not of finding the change.
- **Measured as:** the key holder's fixed benchmark corpus (first-message inspection, synthetic loopback), run on D0
  and on the detector after each admission D_k. The figures are the Go benchmarks' ns/op, B/op and allocs/op, as the
  median of 10 repetitions (`-count=10`) on one pinned toolchain and machine class. Results are reported as ratios to
  D0, beside the key holder's CPU, allocation and latency budgets (pass or fail).
- **Reported:** per admission and for the final detector. It is never converted into checks and never subtracted
  from a saving.

## 4. Capability value (V)
- **What:** what the admitted changes are worth as detection capability.
- **Measured as**, per admitted change and in total, all from the key holder's battery (§6):
  - verified gaps closed (with families);
  - the held-out-lineage pass rate;
  - the measured false-positive rate on the negative corpus, as a count over n. With 0 FP it is reported as the
    empirical bound 1 − δ^(1/n) at δ = 0.05, never as a guarantee;
  - the false-negative rate on held-out positives, as a count over n;
  - decoys correctly left alone, out of the total;
  - the outcome label (§8).
- **Reported:** counts and rates only. V is never priced in checks.
- **A verified new capability is never discounted or rejected because its A or R was high.** A cheap change that
  adds no verified capability earns no credit.

## 5. Report layout
One table per arm per f, with the four blocks side by side:
- A (A_off, A_off/G, A_gap);
- R (checks, CPU by stage, CPV, CPS);
- P (ratios to D0, budget pass or fail);
- V (closed, FP, FN, decoys, labels).

No column sums across blocks. A sentence beside the table states that savings measured in a synthetic environment
are not product gains.

## Open (not mine to decide)
- Whether A_gap belongs under A, as §10(1) of v9 puts it, or under R. This draft follows v9, and either way it is
  reported as its own column.
- The pinned machine class for P, and whether the key holder can run 10 repetitions within the run window.
