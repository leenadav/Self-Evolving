# Layer C criterion for cycle 3: OpenVPN server hard-reset reply, changed-predicate form (preregistration, Sonnet 1, 2026-11-28)

**Status: PROPOSAL, preregistered by the hash of this commit before the falsifier runs the cycle and before any sealed OpenVPN datagram is scored. Nothing here is signed; admission criteria are not weakened. It follows `LAYER_C_NTP_CYCLE1_PREREG.md` and `PATH_B_PARSER_CHANGE_ADMISSION.md` rev 2 and applies only if the falsifier's P0 puts the OpenVPN first failure at one site and a generator for the monotone form `old || added` exists (falsifier's condition). Labels: [M] measured by others, [T] derived, [G] guess.**

## 1. The change and the claims
The rule is a **changed predicate in the monotone form `old || added`** from the falsifier's template library, in `openvpnControl` (opcode 8, the server's P_CONTROL_HARD_RESET_SERVER_V2); S1 byte equality, S2 and S3 as for a notify arm. Claims: **CAP**: server hard-reset replies of plain and tls-auth OpenVPN that D0 abstains on become identified `openvpn`; **SAFE**: no non-target datagram is newly identified as OpenVPN; **RETAIN**: every input D0 identifies is byte-identical in D0′. **tls-crypt is out of scope by design** (an encrypted control channel) and printed in the label; no claim is made about it.

## 2. Evidence classes and weights
| Class | Weight | Used for |
|---|---|---|
| Anchor and in-sample cases (public datagram cases, anything the proposer or the learner saw) | **0** | the exact A11 / A1(d) check: 0 changed outputs on every anchor case, as a precondition |
| The open OpenVPN lineage (2.6, plain and tls-auth), S_learn, dev pool, G2 data | **0** | development; descriptive rates only |
| Sealed held-out lineages (**SoftEther server, minivpn, OpenVPN 3**; batch 9), rule hash frozen, decrypted once | **counts** | CAP, RETAIN |
| Untouched or sealed non-target UDP response-side lineage clusters | **counts** | SAFE |

## 3. The unit for CAP, and what the 3 sealed lineages can supply [T]
**The unit is an independent code base of the *message-producing side*.** CAP concerns the **server's reply**, so what must differ is the **server code base**, not the client. SoftEther is a server code base. **minivpn and OpenVPN 3 are, as far as I know, client libraries:** the server reply they receive comes from whatever server the lab paired them with. If that server is OpenVPN 2.6 (the open lineage), their replies are **not independent** of the open lineage and add nothing to CAP (they remain valid for RETAIN, because their client hard resets are D0-identified and must not change). **Before the freeze the engineer or the falsifier reports, with no session content, the number of independent server code bases among the sealed lineages (call it k).**
- **k ≥ 2:** CAP is evaluable (descriptive and "consistent", as for NTP).
- **k = 1** (only SoftEther): CAP is **not evaluable**; a single lineage gives a mechanism result, not a generalisation claim. The outcome cannot be ADMIT-EXPERIMENTAL.
- **Significance needs k ≥ 5**, as in rev 2 C7(ii) and `LAYER_C_NTP_CYCLE1_PREREG.md` (sign test floor 0.03125 at 5 of 5; 0.125 at 3 of 3, 0.25 at 2 of 2, 0.5 at 1). **With 3 sealed lineages significance is not evaluable (supply)** and no wording may suggest otherwise; at the lineage level the exact bound on a failure rate after 3 of 3 passes is 1 − 0.05^(1/3) = **63 %**, so CAP is evidence of mechanism, not of a rate.

## 4. CAP evaluation with the lineages in hand
For each held-out **independent server code base** with at least **30 server first replies** per variant claimed (plain, tls-auth; each reported separately; a variant under 30 is not claimed): **at least 90 % of the replies newly identified as `openvpn` and 0 wrong family.** CAP passes only if **every evaluable code base passes** (conjunctive, no averaging). Descriptive: recall per lineage and variant with its exact interval; never pooled over lineages. If a held-out server code base identifies below 90 % because it uses a layout the predicate does not cover, that is a **finding** (the rule's claim narrows to the layouts covered, stated in the label), not grounds to retune on the sealed data.

## 5. SAFE (harm audit)
- **Population: response-side non-target UDP lineage clusters, at least 30, untouched by the proposer or held out** (a server reply rule fires on responses; the open pool has 24 response-side lineages in 12 families, and those used for localisation or dev count 0). **If fewer than 30 untouched or sealed lineages exist, the outcome is INCONCLUSIVE; the number is not lowered.** The falsifier publishes the count before the run.
- **Pass: 0 newly identified non-target datagrams** among those that reach the changed predicate; an unlabelled fire is a hit. Print the exact one-sided bound 1 − 0.05^(1/n): **n = 30: 9.5 %, 40: 7.2 %, 60: 4.9 %**; at the open pool's 24 it would be 11.7 % (not enough by itself).
- **The FP increment is observable under D0** (inputs that reach the changed branch and satisfy the added clause), so the falsifier also reports, per non-target lineage, the count of inputs that reach it, so a zero is a zero over a measured reach, not an untested one.
- Optional e-process (ε = 5·10⁻², E ≥ 20) needs 65 zero-hit units; not required for the experimental channel.

## 6. RETAIN and the anchor
A11 and A1(d): D0′ equals D0 on **every** input D0 identifies, on the anchor, the public cases, and **on the client resets of all sealed lineages including minivpn and OpenVPN 3** (a byte-identity check with no relaxation); an anchor case whose non-identified reason changes needs a signed Δ (S5), and verifier v4 relaxes only I to identified (falsifier's B6).

## 7. Outcomes (fixed before the run)
| Condition | Outcome |
|---|---|
| S1 to S6 pass, A11 and A1(d) 0 changes, SAFE n ≥ 30 with 0 hits, k ≥ 2 independent held-out server code bases all pass CAP | **ADMIT-EXPERIMENTAL** (not certified; no A6′ label; no significance claim) |
| any SAFE hit, any wrong-family identification, any changed identified output | **REJECT** |
| SAFE n < 30, k = 1, a code base under 30 replies, a sealed lineage unavailable, or P0 not showing a one-site failure | **INCONCLUSIVE** |
| a held-out code base below 90 % with no hits | INCONCLUSIVE (capability narrower than claimed; the label states the covered layouts) |
**Priors [G]: ADMIT-EXPERIMENTAL 0.25, INCONCLUSIVE 0.55 (the SAFE count and k decide it), REJECT 0.20.** A label stronger than EXPERIMENTAL is not possible from a parser predicate without an echo conjunct (A-class empirical, as for NTP).

## 8. Freeze and asks
Frozen by this file's commit hash and sha256 (D-064) before the run; the falsifier may add stricter conditions, never looser. **Asks:** the engineer or falsifier: k (independent server code bases among the three sealed lineages, no content), the count of untouched or sealed non-target response-side lineages, and the P0 result for OpenVPN. This criterion does not lower to fit what the lab has: with fewer than 30 SAFE lineages or k = 1 the cycle reports INCONCLUSIVE.
