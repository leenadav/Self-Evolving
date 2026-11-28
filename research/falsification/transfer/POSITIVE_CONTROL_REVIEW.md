# Review of the positive-control rule (GATE_REGISTRATION.md section 3, PR #7 head 2e8f0874)

Read: GATE_REGISTRATION.md, `run_pc.py` and `transferx/run.py`. The registered rule is: KB built from the target's own source model (clusters requirement relaxed to 1), learner v2c on the 11 dev families, m = target only; pass iff mean cluster rho >= 0.10 and at least 6 of 8 clusters positive. For learner v3 on the tuning half: mean >= 0.10 and at least 3 of 4.

## Ruling
The v2c control result stands: it was registered before it ran, it failed, and a stricter rule cannot rescue it (so replacing the rule changes nothing for v2c). **The rule is replaced for Experiment E and for any later learner (Amendment F-8)**, set before any E run, because it has three flaws.

## Flaws
1. **Threshold too low.** The control is a deliberate leak: it is the upper bound of what a KB can give. If a leak of the target's own model only just reaches the confirmatory floor (0.10), a realistic KB, which carries a fraction of that information, cannot be expected to reach it. A passing control should leave room: the leak must reach a few times the floor.
2. **Weak positive-cluster requirement.** 6 of 8 is p = 0.145 under a symmetric null; for a deliberate leak every cluster that is not at ceiling should respond.
3. **It tests the wrong information.** The leak includes the target's content (constants, byte values, the held-out messages' own bytes). It shows the instrument can use information about the target. It does not show that the instrument can use *transferable* information, which is structure without content. The design (section 6) says the control is a KB built from the target's own *primitives*, which is the structural reading.

## F-8: replacement rule (registered before any E run)
- **PC1 (leak control, kept, with a higher bar).** KB = the target's own source model, as registered. Pass iff mean cluster rho >= **0.25** and rho > 0 in at least **C - 1** clusters, where C counts the clusters that are not ceiling cases (A0 AULC above 0.90, excluded and listed). Tuning half (C = 4): mean >= 0.25 and at least 3 positive. Reporting half: same rule with its own C.
- **PC2 (structure-only twin; new).** KB built from a twin of the target's own source model with all content randomised and all structure kept: the token sequence and the library fragments, LEN (offset, width, endian, delta) and kind assignments stay; every CONST value is replaced by a uniformly random byte and the byte counts are rebuilt from the randomised model. This is the information that can transfer between families. Report mean cluster rho and positives; **no pass threshold is needed to run it, but it decides how the result reads**:
  - PC1 fails: the instrument is insensitive to the KB; the confirmatory family is recorded as "not run: instrument insensitive" (as for v2c).
  - PC1 passes and PC2 mean rho < 0.05: this learner cannot use structure-only information at this scale; any A1 gain would have to come from content, and a null for A1 is expected, not informative about structure.
  - PC1 passes and PC2 mean rho >= 0.10: the instrument can use structural information; a null for A1 then counts against transfer.
- Both controls use the same AULC pipeline, grid, certificate and ceiling rule as the arms, and both are run on the tuning half before the learner hash is frozen and once on the reporting half after.
- The positive-control result for the v2c learner is already in the record and is not re-run under F-8; if the engineer wants PC2 for v2c as a descriptive result, it is allowed and labelled exploratory.

## Smaller points
- PC uses m = target only, so `draws` is 1; fine. The leaked KB's byte counts include held-out messages; for PC1 that is intended and must be labelled in the report.
- For clusters with two families (BER, SMB, RPC/IDL) the cluster value is the mean of their rhos, as registered.
- Optional (not required): a dose-response control with 25%, 50%, 100% of the target's source messages used to build the KB. If it is not monotone the instrument is noisy; it would also tell us how much information is needed before recall moves.
