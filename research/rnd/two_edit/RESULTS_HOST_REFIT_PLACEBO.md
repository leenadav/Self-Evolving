# Results: label-shuffled placebo for the host mask refit (M12)

Prereg: `PREREG_HOST_REFIT_PLACEBO.md`, frozen and pushed at 12:33:18Z before the run. Exploratory, demo only.
Output `results/host_refit_placebo.json`, log `results/host_refit_placebo_log.txt`.

On the 9 false-negative tasks the placebo attempts **0** and covers **0** (host_refit_mask: 6 covered at 6/6). With
shuffled labels, the value set of the blocking expression is either unreadable (a shuffled "positive" is too short for
the field) or wide with no shared low zero bits (k = 0), so the operator abstains everywhere.

- P1 (at most 1 covered): **HELD**, 0.
- P2 (at most 3 attempted): **HELD**, 0.

Reading: the host's form alone does nothing; the covers come from the evidence in the correctly labelled probes. On
demo the placebo is a floor of 0, which Amendment D discloses.
