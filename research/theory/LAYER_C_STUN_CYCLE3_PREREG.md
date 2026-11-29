# Layer C criterion for cycle 3: classic STUN (RFC 3489) header clause (preregistration, Sonnet 1, 2026-11-29)

**Status: PROPOSAL, frozen by the hash of this commit before the falsifier runs the cycle and before any sealed pystun3 or JSTUN datagram is scored. Nothing here is signed, no admission criterion is weakened, and the harm-audit floor is not lowered. It applies `LAYER_C_OPENVPN_CYCLE3_PREREG.md` sections 2 to 7 with the substitutions of `CYCLE3_TARGET_SELECTION.md` section 3, written out so that this file stands alone. Applies only if the falsifier's generator for the monotone form `old || added` on the `stunDatagram` header predicate exists and the P0 recorder keeps the first failure at that one site (#103). Labels: [M] measured by others, [T] derived, [G] guess.**

## 1. The change and the claims
**Change:** one clause in the monotone form `old || added` on the header predicate of `stunDatagram` (`go/internal/protocols/framed/datagram_services.go`, validator; first failure at the magic-cookie comparison, #103): *classic Binding header: type in {0x0001, 0x0101, 0x0111}, first two bits zero, exact length closure (length field equals datagram length minus 20), no cookie condition*; the method and class decode and the attribute walk of the old path stay. S1 byte equality, S2 and S3 as for any changed predicate.
**Claims.**
- **CAP-request:** classic Binding Requests (type 0x0001) of independent classic clients that D0 abstains on become identified `stun`.
- **CAP-reply (descriptive only):** classic replies (0x0101, 0x0111) from the one sealed classic server; **k = 1, not evaluable**, no claim.
- **SAFE:** no non-target datagram is newly identified as STUN. The clause is **direction-blind** (a stateless predicate cannot see direction), so SAFE is scored on **all datagrams of the non-target lineages, both directions**, including the reply types the clause admits.
- **RETAIN:** D0′ equals D0 on every input D0 identifies.
**Out of scope, printed in the label:** RFC 5389 and 8489 STUN (already identified), TURN, classic-STUN with shared-secret messages (types other than the three), reply-side CAP.

## 2. Evidence classes and weights
| Class | Weight | Used for |
|---|---|---|
| Anchor, public cases, anything the proposer or learner saw | **0** | A11 and A1(d), the exact check, as a precondition |
| Open classic lineages: stun-client (requests), coturn (replies); S_learn, dev pool, G2 and #103 data | **0** | development; descriptive rates only |
| **Sealed classic clients: pystun3 and JSTUN** (rule hash frozen, decrypted once) | **counts** | CAP-request, RETAIN |
| Sealed classic server (Vovida stund) | descriptive | CAP-reply, RETAIN |
| **Sealed or held-out** non-target UDP lineage clusters, both directions | **counts** | SAFE |

## 3. The unit for CAP and what k = 2 can supply [T]
**The unit is an independent code base of the message-producing side**: for requests, the **classic client code base**. **k = 2** (pystun3 in Python, JSTUN in Java), both sealed-only and never seen by the proposer; the falsifier confirms independence (no shared code) and the **file-listing check** that no proposer artifact holds a pystun3 or JSTUN session.
- **k ≥ 2:** CAP-request is evaluable (descriptive and "consistent", not significant).
- **Significance needs k ≥ 5** (sign test floor 0.03125 at 5 of 5; 0.125 at 3 of 3; **0.25 at 2 of 2**). **With k = 2 significance is not evaluable (supply)** and no wording may suggest otherwise. At the lineage level the exact bound on a client failure rate after 2 of 2 passes is 1 − 0.05^(1/2) = **77.6 %**: CAP is **evidence of mechanism, not of a rate**.
- **k = 1** (if either client turns out not independent or unavailable): CAP not evaluable, no ADMIT-EXPERIMENTAL.

## 4. CAP-request evaluation
For each sealed client code base, with at least **30 first requests per variant claimed** (variants by the attribute set the client sends, for example plain and CHANGE-REQUEST; each reported separately; a variant with under 30 is not claimed): **at least 90 % of the requests newly identified as `stun` and 0 wrong family.** CAP passes only if **every evaluable client passes** (conjunctive). Descriptive: recall per client and variant with its exact interval, never pooled over clients. A client below 90 % because of a layout the clause does not cover is a **finding** (the label states the covered layouts), not grounds to retune on sealed data.

## 4a. Sealed evaluation protocol (non-adaptive)
The sealed evaluation is S7. Each query returns one accept bit; **the cycle's arms (K, 0, P) may submit different candidates**, so: (i) **the claim attaches to the admitted candidate only**; (ii) the **number of distinct candidates submitted to S7 against the same sealed clients and lineages, q, is published, and the SAFE bound is charged with alpha/q**: with n = 30 the bound is **9.5 % at q = 1, 11.6 % at q = 2, 12.8 % at q = 3** (n = 40: 7.2, 8.8, 9.7 %; n = 60: 4.9, 6.0, 6.6 %); (iii) results of the sealed clients are **withheld from every proposer** until all arms of the cycle have finished or been stopped; (iv) the rule hash is frozen before the sealed decrypt and **no sealed datum is used to retune**.

## 5. SAFE (harm audit)
- **Population: at least 30 sealed or held-out non-target UDP lineage clusters** (any direction; both directions of each lineage are scored). **Open clusters count 0, including open clusters no arm has used, because no access evidence exists for them (D-073)**, and so do the open pool's request-side lineages (27) used for localisation, development or G2. **Supply as counted by the falsifier: 35 sealed non-target clusters (batch 10 sealed 14, batch 14 sealed 21 with TFTP and DHCP), which meets the floor of 30 without any open cluster and without batches 7, 9 and 13.** **If fewer than 30 exist, the outcome is INCONCLUSIVE; the number is not lowered.** The falsifier publishes the count before the run.
- **Named strata, reported separately and required to be present if any such lineage is sealed or held out:** **TFTP** (a read request starts 00 01, the same two bytes as the classic type) and **DHCP/BOOTP** (a request starts 01 01, which equals the classic reply type 0x0101). Both are expected to fail the exact length closure (the length field would have to equal the datagram length minus 20), but **the prediction is not evidence**: the falsifier reports, per lineage, the number of datagrams that **reach the added clause** and the number that satisfy it, so a zero is a zero over a measured reach.
- **Pass: 0 newly identified non-target datagrams.** Any hit, including an unlabelled fire, is a hit. One-sided bound 1 − (0.05/q)^(1/n) as in 4a.
- Optional e-process (epsilon 5·10⁻², E ≥ 20) needs 65 zero-hit units; not required for the experimental channel.

## 6. RETAIN and the anchor
A11 and A1(d): D0′ equals D0 on **every** input D0 identifies, on the anchor, the public cases, the **139 of 139 RFC 5389 STUN sessions**, and on every D0-identified input of every sealed lineage (a byte-identity check with no relaxation). An anchor case whose non-identified reason changes needs a signed Δ (S5); verifier v4 relaxes only I to identified (falsifier's B6).

## 7. Outcomes (fixed before the run)
| Condition | Outcome |
|---|---|
| S1 to S6 pass, A11 and A1(d) 0 changes, SAFE n ≥ 30 with 0 hits (q stated), k ≥ 2 sealed classic clients all pass CAP-request | **ADMIT-EXPERIMENTAL** (not certified; no A6′ label; no significance claim; reply side not claimed) |
| any SAFE hit, any wrong-family identification, any changed identified output | **REJECT** |
| SAFE n < 30, k < 2, a client under 30 requests per claimed variant, a sealed lineage unavailable, P0 not showing a one-site failure | **INCONCLUSIVE** |
| a sealed client below 90 % with no hits | INCONCLUSIVE (capability narrower than claimed; the label states the covered layouts) |
**Priors [G]: ADMIT-EXPERIMENTAL 0.30, INCONCLUSIVE 0.50 (the SAFE count and the sealed counts decide it), REJECT 0.20.** The headroom pilot belongs to the transfer comparison (K against 0 and P), not to this criterion; a "headroom-limited" pilot does not change the Layer C outcome.

## 8. Freeze, and what is ready when the floor is met
Frozen by this file's commit hash and sha256 (recorded in the decision log); the falsifier may add stricter conditions, never looser. **Ready for the run when:** the generator for the `old || added` header clause is delivered and validated; the count of sealed or held-out non-target lineages is at least 30 (35 counted; falsifier publishes the final figure); k = 2 independence and the file-listing check are confirmed; pystun3 and JSTUN each have at least 30 requests per claimed variant; the TFTP and DHCP strata are listed. If the floor were not met the cycle would report INCONCLUSIVE (supply), and **no target is substituted after any result is read**.
