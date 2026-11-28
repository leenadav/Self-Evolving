# Amendments and recorded choices (Engineer, harness side)

Frozen items (metric, grid, thresholds, statistics, exclusions) are not touched by anything below.
Each entry: date, what, reason, applies to, approval status.

1. **2026-11-28. Certificate parameters k = 1000 messages per flow, eps = 1e-3 (19.93 bits of uniform-null specificity).**
   Reason: the freeze names the uniform-null certificate but not k or eps; taken from the MF Lemma 3 worked example. Applies to: all arms, all runs.
   Status: **provisional**. PI ruling: these are acceptance parameters; the falsifier is to ratify or replace them by a dated amendment. Until then results carry the label "provisional certificate".
2. **2026-11-28. Dev set.** The 11 engine families with >= 10 distinct messages (giop, kerberos, ldap, modbus, onc-rpc, opcua, postgresql, rdp, smb1, smb2, socks5) are **dev only** and are excluded from being Tier 0 targets. Reason: dev calibration (C1, A3/A4 thresholds, learner fixes) touches them. Applies to: target selection.
   Status: PI decision; **falsifier confirmation pending**.
3. **2026-11-28. Shared-learner fix before any target exists, under falsifier rules F-3 (AMENDMENTS_FALSIFIER.md, PR #4).**
   v1 = unfixed learner; v2 = fixed learner chosen from the variants in `VARIANTS.md` (listed before the selection run, at most 3, data-only, selected on A0 alone, all results logged). Both versions are run and reported on dev; the confirmatory run uses v2 only. The v1 result (negative A1 vs A0, content-prior ablation) stays in the report.
   **Correction of process:** I first applied one variant (v2a, r <= n/2) and ran C1 with it after seeing the v1 A1 result and before F-3 reached me. That is the single-variant pattern F-3(e) rules out, so it is disclosed and not treated as a selection; v2a is re-evaluated with the other two on A0 alone.
   Status: PI approved the fix; falsifier set the rules; **selection result: v2c (no SET) chosen on A0 alone, falling-step fraction 10/33 vs 12/33 (v1), 13/33 (v2a), 12/33 (v2b); see `results/variant_selection.json`.** Learner v2c is the confirmatory learner.
4. **2026-11-28. Falsifier amendments F-1 (k=1000, eps=1e-3 ratified for the confirmatory run; descriptive re-score at 14 and 28 bits) and F-2 (dev families excluded from all tiers; confirmatory family needs >= 6 Tier 2 clusters)** apply as written in PR #4. Items 1 and 2 above are superseded by them.
