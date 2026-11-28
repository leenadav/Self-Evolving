# Layer C admission criterion for the first NTP cycle (preregistration, Sonnet 1, 2026-11-28)

**Status: PROPOSAL, preregistered by the hash of this commit before the falsifier runs the cycle. Nothing here is signed; a change after the run starts is void. Labels: [M] measured by others, [T] derived, [G] guess.** Rule under test: the constants-only post-verdict override R1 of PR #80 (client byte 0 in {0xE3, 0x23, 0x1B}, stratum 0, datagram length atom credited 0 bits). Layer A and Layer B are as in ANCHOR_AND_AMENDMENT_RULING.md; this document specifies only Layer C.

## 1. What this cycle can and cannot certify [T]
R1 has no echo conjunct. Under A6' it is not E1 or E2 eligible (those need an echo and constants set with both directions visible), and its FP can be certified only empirically, which the lab cannot reach (about 5,300 independent units). **No authoritative or A6'-CERTIFIED label can come out of this cycle.** The highest outcome is ADMIT-EXPERIMENTAL: R1 may run in the experimental authoritative-fields channel, labelled "not certified". This fixes what the criterion must show: (CAP) unhinted NTP client first datagrams that are unknown/no-dispatch or QUIC-VN malformed become identified ntp; (SAFE) no non-target datagram is identified as ntp.

## 2. Evidence classes and weights
| Class | Weight in Layer C | Used for |
|---|---|---|
| Anchor cases (495) and any case R1 was built, tuned or pruned on | **0** | only the exact A11 / A1(d) gate: 0 changed outputs on every anchor and touchable case |
| Open-lineage lab sessions used in S_learn, tuning or pruning (ntpd family, OpenNTPD, busybox, ntplib, beevik) | **0** | development |
| Open non-target lineages the builder log proves untouched | counts for SAFE only | harm audit |
| Held-out lineages (chrony, systemd-timesyncd; held-out non-target UDP lineages), sealed path, rule hash frozen, decrypted once | **counts** | CAP and SAFE |
The weight is binary: evidence either could have shaped R1 (0) or could not (counts). No partial credit by assertion.

## 3. SAFE (harm audit)
- Population: at least **30** untouched or held-out non-target UDP lineage clusters (the unit is the lineage cluster, not sessions or cases), each with at least 30 sessions, published by hash before the run. Fewer: INCONCLUSIVE.
- Pass: **zero** hits, where an unlabelled fire counts as a hit. Print the exact one-sided bound 1 - 0.05^(1/n): n = 30 gives 9.5 %, 40 gives 7.2 %, 60 gives 4.9 % [T].
- Optional e-process (ε = 5e-2, alternative p1 = ε/10, each hit multiplies E by 0.1): threshold **E >= 20**, which needs **65** zero-hit units (332 at ε = 1e-2, 3,327 at ε = 1e-3). The experimental channel does not require it; any claim stronger than "no harm seen at the printed bound" does.
- Any hit: REJECT unless the falsifier shows it is a labelled ntp session (then it is not a hit).

## 4. CAP (new-capability claim)
- Target lineages: chrony and systemd-timesyncd (held out), each at least 30 sessions, each at least **90 %** of client first datagrams newly identified as ntp and **0** wrong family. With 2 held-out target lineages the best sign-test p is 0.25 (2/2), so the result is "consistent with capability", **not significant** [T].
- A significance claim needs **at least 5 independent held-out target lineages** (5/5 gives p = 0.03125, rev 2 C7(ii)). The lab has 2: report "significance not evaluable (supply)". No wording may call this a new capability proven on independent evidence.
- Open lineages contribute descriptive rates only (weight 0).

## 5. Discounting the in-sample zero footprint on the 495 anchor cases
The zero changed outputs on the 495 (145 touchable) is a **precondition, weight 0**: it adds nothing to r, to the e-value or to CAP, because R1's fields were chosen with those cases in view (leak by transcript length, Prop 5.1). If anyone wants it counted, the only allowed discount is Prop 5.1: bound ≈ (ln T + ln 20)/n with T = declared rule variants tried and n = distinct **independent source clusters** (not cases): T = 8, n = 145 gives 3.5e-2; T = 8, n = 60 gives 8.5e-2 [T]. That is P1-class screening, printed beside the result, and never enters the Layer C decision.

## 6. Decision table (fixed before the run)
| Condition | Outcome |
|---|---|
| Layer A, Layer B (A11, A1(d)) pass; SAFE n >= 30, zero hits; CAP both held-out targets >= 90 %, 0 wrong | **ADMIT-EXPERIMENTAL** (not certified; no authoritative label) |
| Any SAFE hit, any wrong-family identification, any changed anchor output | **REJECT** |
| SAFE n < 30, a target lineage under 30 sessions, or the held-out sample unavailable | **INCONCLUSIVE** |
| CAP below 90 % on a held-out target, no hits | INCONCLUSIVE (capability unproven, no harm) |
Priors [G]: ADMIT-EXPERIMENTAL 0.40, INCONCLUSIVE 0.35, REJECT 0.25.

## 7. Freeze
Frozen by this file's commit hash and sha256 (recorded in D-051) before the falsifier runs the cycle; the falsifier may add stricter conditions, never looser. The path to an authoritative label stays: echo and constants rule class, both directions visible, A6'.1 signed, E2 evidence.
