# PREREG_HOST_REFIT_EXT: host-typed refit extended to offset shifts and enum extensions (math lane, M12/M14)

Frozen 2026-11-30T12:54:09Z before any run. Script `host_refit_ext.py` sha256 `7e5448d8974802d3789e23c8f60297777cf0d6a9ccac53a4e256b966cdf4910d`. It imports host_refit.py and
host_refit_mask.py unchanged and adds two refits where they abstained on a constant right side. The parameters are
OMAX 32, SMAX 8 and the Good-Turing guard 0.05, all set before the run. Public demo pool only, no library. LLM off.
No oracle, claims, INDEX or sealed data. Holdout probes only score. Exploratory. The theory is in
research/theory/math/M14_HOST_REFIT_SAMPLE_COMPLEXITY.md, written before this run.

## Targets
The 9 false-negative tasks of results/open_anatomy.json. The 6 covered by host_refit_mask keep the same path. The new
refits can only act on the 3 tasks whose blocking atom has a constant right side and too many values:
t2e855136c1cc (marl), t4318b25fe890 (jasper) and ta5b03c9d93cf (garnet). Their holdout outcomes under other
operators are seen, but not under these refits. I have not looked at their probes at other offsets.

## Predictions (written before the run, from M14)
- P1: the 6 host_refit_mask covers are reproduced, with the same fixes.
- P2: enum extension is accepted on **0** of the 3. The Good-Turing guard blocks it at n of 10 to 25 per label.
- P3: offset shift covers at least **1** of the 3.
- P4: every accepted new refit passes the holdout (M14: a unique offset at a high-entropy byte needs only 2
  positives).
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
`python3 -B host_refit_ext.py run --pool /mnt/project-files/t_public/demo_pool --anatomy results/open_anatomy.json --out results/host_refit_ext.json`
