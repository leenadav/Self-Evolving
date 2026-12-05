# VERDICT.md - Opus 4 (falsifier), sprint 2026-12-05 (written 11:16-11:2x UTC)
Evidence: ATTACKS.md items 1-20; runnable scripts in this directory (all stdlib, deterministic, write nothing outside).

## Refuted or unsupported
- **"EDv0 evolves itself" / the 2/8 -> 6/8 gain as evidence of autonomy: REFUTED as stated.** Every new correct repair
  traces to an operator or input generator written by the developers after or for that failure (items 4, 13; git
  log). The only gaps first met by an existing operator (dk3) give 1 true and 1 false admission (n=2). S2-b's gap exists
  only because the keep filter ran the base (target) detector (item 1). The route repair writes the supplied label
  verbatim (item 2). 4 of 6 new admissions have no independent held-out evidence (item 7).
- **"1 check" cost comparisons (260 -> 40): UNSUPPORTED.** A probe "check" returns thousands of bits (item 3); the
  opus5 lab and opus2/opus3 likewise leave enumeration uncharged (items 14, 17).
- **Certifying usefulness beyond the motivating gap from that gap: IMPOSSIBLE** (item 8, PROVED; NFL / Baxter).
- **Choosing tight vs true bound on the permitted channel: IMPOSSIBLE** (item 9, PROVED); every sprint prototype that
  "solves" it uses a target-evaluating oracle (opus3 lawful band, opus2 open channel; items 16b, 18a) or a supplied law
  whose falsity it cannot detect (item 16c: wrong at exactly the designer's rate).
- **Invention by composition increases expressive power: FALSE** (item 10, PROVED). **Library growth is benign: FALSE**
  (item 12, PROVED by construction, robust to equivalence pruning).
- **Sprint prototypes' "acquired" concepts:** selection from a supplied pool equal to the target family (opus1, item 15)
  or inversion of the same file's fault injector (opus2, item 18b). CERTIFY-EXTEND certifies wrong concepts on 100% of
  out-of-family targets and is dominated at Q=8 by an equal-budget lookup table (item 15).
- **Retained repair schemas help later gaps: FALSIFIED on opus2's own suite** (item 21: GEN with schemas 29 exact / 3 wrong /
  262k candidates vs B2 without schemas 35 / 1 / 12k on the same 43 later gaps).
- **Lab harness as adversarial benchmark:** hidden target recoverable, budget self-editable, callable concepts admitted
  (item 14); task name leaks fault class; answer files on the learner's filesystem (item 17).

- **opus5 pre-registered PASS thresholds: REFUTED as a test** - the constant learner "always ABSTAIN(language_insufficient)"
  passes hard criteria 1-3 and soft criterion 4 (C2 4/4 in both domains vs 0/4 for every baseline; item 22).

## Survives (adversarially checked)
- S0. **Generic single-edit repair beats hand templates** within one AST grammar (opus2 B2 vs B1: later exact 35 vs
  24; no-query 66 vs 48 of 87), with the caveat that the grammar inverts that file's injector (item 18b).
- S1. **Certified abstention.** Deterministic version-space reasoning can CERTIFY "no lawful experiment on this channel
  distinguishes these hypotheses" and abstain with a witness band (opus3 LQ: 200/200 abstain_cert, 0 wrong; refused
  band 43/43 abstain). This is the strongest positive result of the sprint and it is cheap.
- S2. **Information-cost accounting of identifiability** (teaching dimension 2 for thresholds, ceil(log2 band) MQs;
  opus1 verify_queries MQ/TD tables) - correct, classical, and useful for DESIGNING channels, not for autonomy.
- S3. **Probe instrumentation as a sensor** (EDv0 threshold.py): white-box value observation legitimately localises
  and bounds guard repairs; it is a supplied channel, and must be costed as such.
- S4. **Library hygiene is measurable** if the benchmark is frozen first: break-even and utility-problem accounting
  (opus1 verify_breakeven; my item 12) give falsifiable admission/deletion rules.

## Strongest surviving formulation (my adversarial judgment)
"Given a SUPPLIED meta-language M of candidate extensions, a supplied set of lawful channels (each costed in bits or
executions), and a task generator G frozen and hashed before the engine runs, a deterministic engine can (a) detect that
the current hypothesis space plus its auxiliary assumptions is refuted (not which conjunct), (b) search M for minimal
extensions consistent with the evidence, (c) synthesise distinguishing experiments on the lawful channels or certify
that none exists and abstain, and (d) admit and retain an extension only if it pays its branching-factor cost on
held-out gaps drawn from G that the developers never inspected, with deletion when it stops paying."
Everything in the sprint brief beyond this (autonomously identifying WHICH capability is missing, constructing primitives
outside M, certifying usefulness from one gap) is either impossible on these channels or not yet evidenced.

## Minimum experiment that could overturn my verdict
A generator G of faults whose edit grammar is NOT the engine's repair grammar, frozen and hashed before any code change,
with learner-side input generation only, closed query channel, out-of-process learner, run once: if the engine admits
correct repairs on a pre-registered fraction of G's gaps while charging all executions, and retained concepts lower
total cost on a second frozen draw from G, the "self-evolving" claim (relative to M) would be EXPERIMENTALLY SUPPORTED.
