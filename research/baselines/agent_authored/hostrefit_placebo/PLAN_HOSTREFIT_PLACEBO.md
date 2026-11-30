# Plan: an attempt-matched no-LLM placebo for the host-refit operator (control for D3 and for later host-refit amendments), demo pool

Independently agent-authored, not human-authored. Written and committed before any run. Public demo pool only (`/mnt/project-files/t_public/demo_pool`); no library, oracle, claims, INDEX or sealed file; zero LLM spend.
Frozen scripts (`host_refit.py`, `host_refit_mask.py`, `lib_replace*.py`, `open_anatomy.json`) are imported or read unchanged. Demo (seen) data: a reference level, not a reading of D.

## Why
D4's label-shuffled placebo attempted 0 tasks (RESULTS_HOST_REFIT_PLACEBO.md), so it cannot say how often a refit that attempts is wrong. D3 attempts 6 of the 9 demo tasks with false negatives (4 mask, 2 by the <= 3-value rule), covers 6, 0 wrong.
This placebo must **attempt at D3's rate** and report its correct and wrong rates against D3's.

## The placebo: SITE-AND-WIDTH-BLIND CLEAN REFIT
The same operator family and the same cleanliness gate as `host_refit.run_task`, with the two things the operator reads from the host removed: **which atom blocks** and **which width**.
Per task, labels with false negatives in the frozen order (most errors first). For each label L, candidates are every equality atom of L's rule (not only the blocking atom): `A == B` (B non-constant) gives the difference `(A) - (B)`, `A == c` gives A.
Over L's training probes: if the expression takes <= 3 values the candidate is the frozen `== v` / `in (...)` form; otherwise one candidate per width k in 1..16: `expr & (2**k-1) == v0 & (2**k-1)` with v0 the smallest value (the frozen mask form without the KMIN floor).
A candidate is kept if it is training-clean (adds no training error, the frozen criterion). The placebo then picks **uniformly at random** among the clean candidates (seeded `Random("20261130:<tid>:<draw>")`), edits the engine, and goes to the next label.
It abstains when no clean candidate exists. Holdout probes only score. 300 draws per task.
It differs from D3 only by choosing among clean candidates blindly instead of by the located blocking atom and the trailing-zero width. A cover or a wrong cover here is attributable to the clean gate and the form alone.

## Readouts (demo, 9 tasks with false negatives; per draw, then mean and 90 percent range over draws; D3 from `host_refit_mask.json`)
- attempted (the placebo produced a clean fix for every label of the task), attempted rate over 9 (D3: 6 of 9 = 0.67);
- covered (training and holdout), wrong (training pass, holdout fail), wrong rate = wrong / attempted (D3: 6 covered, 0 wrong, 0.0);
- per-task probability of a cover and of a wrong cover (exact averages over draws).
Also report, as sub-placebos: SITE-ONLY-BLIND (site random among clean, width = the operator's) and WIDTH-ONLY-BLIND (the located blocking atom, width random among clean; this is the exact expectation of `claims_baseline.py m`, reproduced here as a check: 5.44 expected covers of 9).

## Rule, fixed now
The placebo **attempts at D3's rate** if its mean attempted count is within 1.5 of 6. It **matches D3** if its mean covers are >= 0.8 x D3's covers and its mean wrong rate <= 0.1 (then the clean gate and the form do the work and D3's reading adds little).
It **separates from D3** if its mean wrong rate is >= 0.25 or its mean covers are <= 0.5 x D3's (the located atom and width carry information). Otherwise intermediate, stated as such. Reported for any later host-refit amendment as the matched control; no threshold above is a significance claim.

## Limits
Demo pool, 9 tasks, 6 attempted by D3; the operator was designed after seeing the borrowed masks; candidates include only equality atoms with the host's forms; draws estimate an expectation over the random choice.
