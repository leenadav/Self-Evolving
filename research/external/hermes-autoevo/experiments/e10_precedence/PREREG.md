# E10: black-box detection of precedence collisions and shadowed validators (Q3)

Frozen before any run. Date: 2026-12-05 03:xx IST. Host: protocol-detector `e5c0f90`, throwaway worktree,
`engine.Datagram.Inspect(data, hint)`, default config. Product never modified.

Disclosure: while locating the `Inspect` signature I accidentally saw 4 lines of `candidates()` (sflow needs
`00 00 00 05` and len >= 28; bacnet needs 0x81, byte1 <= 0x0c, BE16 length == len). No other dispatch code read.
The code-derived ground truth (dispatch order, gating) is read only after the primary run.

## Prior art (brief)
- dMAP (Xue et al., IETF 126 / 2026): differential fuzzing to expose DPI parsing ambiguities, across *devices*.
- "The Price of Auditing a Firewall" (2026): Lemma 1, shadowed rules are invisible to every black-box observer
  with action-only or identity queries. Our host exposes an extra side channel, the per-validator `hint`, which
  isolates one validator; the question is whether that channel plus reason labels makes shadowing and collisions
  cheaply detectable without code.
- E8 here: reason label as a multi-class oracle (guided repair ≫ blind).
I have not seen reason-guided search for inputs accepted by two validators at once, with matched controls.

## Definitions (black box only)
- Families: the 32 `DatagramHints`. Fixtures: identified datagram cases of `cases.json` (as in E1).
- P_F = set of protocol strings returned for F's fixtures under hint F. H_F(x) := Inspect(x, F) is identified with
  protocol in P_F. Dispatch D(x) := family whose P contains Inspect(x, "").protocol, else "unknown"/"other".
- Witness of collision {A,B}: x with H_A(x) and H_B(x). Its precedence = D(x).
- Shadow rate of F: among H_F-accepted points sampled around F's fixtures, fraction with D(x) != F.

## Arms (per ordered pair A -> B, A != B, same call budget Q = 20,000 counted calls, seed 20261205)
Shared mutation generator on a seed (an A fixture or a beam member): with prob 1/2 a random byte at a uniformly
random offset < min(64,len); otherwise copy a run of 1-8 bytes from a random B fixture at the same offset
(position-aligned splice, length unchanged).
- R0 deterministic baseline: A's fixtures checked under H_B (passive cross-check; few calls).
- R1 random: 1-4 generator steps from a random A fixture, no selection; check H_A and H_B.
- R2 generic heuristic (no host knowledge): crossover, B fixture prefix of random length + A fixture suffix (and
  the reverse), check H_A and H_B.
- K1 reason-guided beam: child kept iff H_A(child) and (H_B(child) or Inspect(child,B).reason is new for this pair).
  Beam cap 16 (FIFO); a seed fixture is re-added when the beam is empty.
- K0 blind beam: identical, but an H_A child is kept with probability equal to K1's keep rate on that pair.
- Kw wrong knowledge (shuffled reasons): identical to K1, but novelty is judged on the reason of a fixed random
  other family C (C != A,B), whose calls are *not* counted (conservative for the control).
Each counted call = one Inspect with hint A or B. Witnesses get one extra D(x) call (not counted).

Shadow sampling: per family F, 400 children of F fixtures (1-3 generator steps using F's own fixtures for
splices), kept if H_F; D(x) for each kept point and for the fixtures themselves.

## Predictions (falsifiable)
- P1 K1 finds >= 1.5x the unordered collision pairs of the best of R1, R2, K0, and >= 2 pairs that R0 misses.
- P2 Kw finds <= half of K1's gain over K0 (in pairs).
- P3 Shadowing is visible through the hint channel: >= 1 family has shadow rate >= 0.5 on its own accepted samples,
  and its dispatch destination is a family with which a collision witness was found.
- P4 The known NTP/QUIC-type collision (README of the product) is rediscovered by at least one search arm.
- P5 (checked after reading code) Every family the black-box run classes as "shadowed" (rate >= 0.5) is explained
  by code-level dispatch order/gating (precision >= 0.8), and every code-level hint-only / never-dispatched family
  with fixtures has black-box shadow rate >= 0.5 (recall >= 0.8).
If P1 fails, reason labels do not help cross-validator search, and the E8 win was specific to repair within one
validator.

## Amendment A1 (after the v0 run, before any v1 run; arms, budgets, seed and predictions unchanged)
v0 defined identity by `application_protocol` only. It is nil for dtls, openvpn, quic and wireguard (they report
`encryption`), so H for those four accepted *any* nil-protocol identification and the v0 numbers involving them are
invalid (kept as `results/e10_prec_v0_invalid.*`). Also mdns/netbios-ns fixtures sometimes report "dns".
v1 identity: owner(o) = prefix before "/" of application_protocol, else of encryption, if it is a hint family;
H_F(x) := owner(Inspect(x,F)) == F; D(x) := owner(Inspect(x,"")). Seed fixtures must satisfy H_F (others dropped
and listed in the meta line). Observed in v0 and not used to change any prediction: fixtures of ntp, radius, rtcp
dispatch to unknown without a hint.
