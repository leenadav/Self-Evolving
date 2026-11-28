# F8 window sweep: pre-registration (analysis only), written before any sweep result exists

Source: PHASE_F_REVIEW.md section 5A (F8, P-F8-1..4) and the falsifier's F-12 section C changes, approved by the PI as analysis only. No learner is built, no KB arm is run, no POC code or gate is touched, the reporting half is not loaded. Existing v5p oracle/scratch code (`transferx/learner5.py`, `run_stage_b.make_rank`) with the window as a parameter.

**Design.**
- Windows W in {24, 96, 192, 512, 2000} bytes (2000 is the engine's default `signature_bytes`). Template length = min(W, shortest training sample), as before. W = 24 reproduces the earlier headroom numbers (a control).
- Learner, both certificates (uniform and pooled-frequency null, 19.93 bits each; frequency table from the other-cluster tuning families), grid {2,3,4,6}, 20 resamples, abstention = recall 0.
- **LEN search budget fixed (F-12 C4):** the v5p LEN decision enumerates every offset x width {1,2,4} x endian candidate in the window (offset-major) and keeps the first 3 consistent ones, at every W. There is no 400-candidate cap in this learner; the descriptive v2c scratch line sets its budget to 6 x W so no W is limited by the cap.
- Arms: oracle (PC1, r from the target's full message set, deliberate leak), A0-rand, A0-first, A0-run, plus v2c scratch (descriptive, POC-relevant, not a transfer arm). Best scratch = the best of the three v5p scratch arms per cluster (chosen after the fact; biases against headroom).
- Tuning half only (7 families, 4 clusters), as data for a VETO. **Fixtures can veto a go and can never support one** (F-12 C2): the go/no-go comes from the loopback diagnostic set D, run once and ledgered, out of every KB, source, target and tuning set.
- Ceiling: a family whose best-scratch AULC exceeds 0.90 at a given W is excluded at that W (F-1); the report lists, per W, how many clusters survive. With at most 4 clusters, H-X-01a and H-X-10 stay "not testable" whatever the headroom (needs >= 6).

**Metrics per W, family and n:** oracle recall, oracle abstention, best-scratch recall, v2c recall; per cluster: headroom = mean over surviving families of (oracle AULC - best-scratch AULC).

**Kill rules (fixtures; any one fires = veto, report and stop F8 on fixtures):**
- K1: oracle abstention at W = 2000, n = 4, above 0.50 for at least 2 of kerberos, onc-rpc, ldap.
- K2: at any W >= 96 (all four of 96, 192, 512, 2000), fewer than 3 of the 4 clusters have headroom >= 0.10 AULC. No "best of W": the criterion must hold at every W >= 96 in 3 of 4 clusters (clusters not surviving the ceiling count as failing).
- K3 (P-F8-4 held-out-seed split, a kill at a >= 30% cut of the full-window oracle gain): **not evaluable on fixtures**, because the fixture cases carry only an id, kind, label and chunks and expose no generation seed. Consequence by F-12: the fixture sweep cannot support a go, whatever it shows.
- A fixture result that does not fire K1/K2 means only "not vetoed".

**Registered predictions (Theorist's, scored as written):** P-F8-1 oracle abstention at the full window <= 0.20 for kerberos, onc-rpc, ldap at n = 4 (prior 0.60); P-F8-2 oracle recall at the full window exceeds its W = 24 value by >= 0.15 on average over those three families at n = 4-6 (0.55); P-F8-3 the Theorist's "at some W" form is replaced by K2 (every W >= 96, 3 of 4 clusters) per F-12; P-F8-4 see K3.

**D (go/no-go), registered now so it cannot move after the data:** D = complete first messages of smb2 (direct TCP), ldap and kerberos from loopback clients and servers. D families sit in 2 clusters (C-SMB; C-BER holds ldap and kerberos), so the falsifier's "3 of 4 clusters" cannot be met literally; I register the closest rule and ask the falsifier to confirm or replace it: the F8 go requires, on D, (G1) oracle abstention at W = 2000, n = 4, <= 0.50 for kerberos and ldap; (G2) at every W >= 96, headroom >= 0.10 AULC in every D family that survives the ceiling, with at least 2 surviving (D families are scored per family, 2 clusters); (G3) the same freeze of learner and certificates, window code hashed before D is touched. Passing does not predict detectable transfer (oracle = deliberate leak; Stage A: a KB captured at most about half the oracle's ranking gap). A "go" is a go for a later, separately registered learner, not a transfer claim. A window change is a POC representation change and belongs to the POC owner, who must first check the frozen variant C gate (243a17e) for any dependence on a 24-byte window.

**Limits.** The falsifier's C4 certificate check covers window <= 24; for longer windows the same check must be repeated (long LEN offsets, many segments) before any number from W > 24 is used for anything beyond this veto. The sweep's W > 24 numbers are therefore descriptive veto evidence only.
