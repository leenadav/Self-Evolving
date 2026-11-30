# E-CUM M11 per-layer line: can "mean D ≤ +0.1" be decided at these sizes? (theorist draft)

Rule as registered (pilot rule): under every shift condition, the **point estimate** of mean D must be ≤ +0.1 bits. Normal model, se = σ·sqrt(DE/n), n = late-cycle tasks (32 per cycle). `m11_line_power.py` (self-test ok). σ is an assumption (1 to 3 bits; M3 paired log-cost differences), not a measurement.

## Headline: no, not as a point-estimate rule
- **A store with true mean D exactly 0 (no effect) fails the line with probability 0.29 to 0.42** at σ 1 to 2, whatever n up to 128 (0.13 at σ 1, n 128). At true D = +0.1 the pass probability is exactly 0.5 by construction.
- A true +0.3 (real but mild harm) is **missed 13 to 34%** of the time at σ 2 (n 128 to 32) and passes 29% at σ 2, DE 2, n 32 (power 0.66 to 0.87).
- So the line is a coin-flip near its own value; what it can really separate is a clear gain (true D ≤ −0.5: false-fail ≤ 0.12) from a clear harm (D ≥ +0.5: caught 0.79 to 0.99 at σ 2). Every outcome is a noisy reading of the point estimate.
- A lower-bound version (fail only if the 95% LB of mean D exceeds 0.1) has false-fail ≤ 0.05 for every true D ≤ 0.1 (0.01 to 0.03 at D = 0) but low power for mild harm: at σ 2, DE 1, power to flag true +0.5 is 0.30 / 0.48 / 0.62 / 0.73 at n = 32 / 64 / 96 / 128; at σ 2, DE 2 it is 0.20 / 0.30 / 0.40 / 0.48. Tasks for 80% power: +0.5 needs 39 (σ 1), 155 (σ 2, DE 1), 310 (σ 2, DE 2); +1.0 needs 8, 31, 62.

## Proposed pre-run fix (pick one; none changes the guard)
1. **Keep +0.1 but report it with its interval**: the line is read as "point estimate ≤ +0.1 AND the 95% UB ≤ +1" (the proven worst case), and the text says the +0.1 comparison is descriptive, with the false-fail rate (about 0.3 at no effect) stated. Cheapest; no new tasks.
2. **Switch to the lower-bound rule** (fail only if LB > +0.1): no false failures on harmless stores (≤ 0.05), flags harm of +0.5 or more only with 0.5 to 0.7 power at the T-supply sizes; harm of 1 bit is flagged with power 0.8 to 1.0 at σ 2. This is the same logic as the harm stop with a lower line.
3. **A wider stated line** (for example ±0.3 on the point estimate, se 0.18 to 0.35): false-fail at no effect falls to 0.05 to 0.2 at σ 1 to 2, n 64 to 128; stated before the pilot.
**Ruling (PI):** option 2 is not adopted, because it would loosen a harm guard; the point-estimate rule stays as the decision rule and this note is a pre-run disclosure only. The interval and lower-bound reading are descriptive, and the M3 pilot's report states its measured sigma and DE. More tasks per cycle cannot help much: the supply (250 in-space of 640) caps the chain at 128 to 192 tasks.
