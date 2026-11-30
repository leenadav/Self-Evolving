# L5 addendum: extra comparator for ACQ-2 (independently agent-authored, not human-authored)

Written before any run. It amends nothing in PREREG_L5_FIXED_POLICY.md; it names a second use of the same frozen arm.

- **Arm:** the frozen L5 arm, unchanged: `l5_arm.py` sha256 e737e13e6c85f5b7b71dbf8506ed07f0b575a1d8bdb05a0a18e016f338c9b0c4,
  policies L, A, M, KL = 16, cap 64. No retuning, no re-selection. Policy A is the primary L5 policy; L and M are
  reported as labelled sensitivity, as on seed 11.
- **Tasks and seeds:** allocated by PREREG_ACQ2, so the L5 run and the ACQ-2 arms see the same tasks. This addendum
  names no seed. The seed 11 tasks are not reused for this purpose.
- **Procedure:** for each task and policy, the key holder starts the capped loopback oracle (cap 64) and runs
  `python3 -B research/baselines/agent_authored/m12_baselines/l5_fixed_policy/l5_arm.py --bundle BUNDLE --port-file ORACLE.port --policy P --cap 64 --kl 16 --out report_P.json`
  under uid separation, then scores it with ACQ-1's `score.py`. The arm reads only the visible bundle and the oracle
  socket. The author runs nothing on counted tasks.
- **Readout:** calls to the first correct site, censored at 64; calls per task go to the key holder, counts only to
  the PI. Analysis follows RESULTS_L5 (mean calls, found within 64, paired log2 differences labelled sensitivity).
- **Role:** an extra no-LLM comparator for ACQ-2. It does not replace any ACQ-2 arm or its decision rule. The seed 5 to
  seed 11 drop (A 17.8 to 36.97) is a reason to treat the comparator's level as unknown until the fresh run is in.
