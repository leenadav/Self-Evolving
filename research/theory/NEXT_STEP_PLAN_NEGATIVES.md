# NEXT-STEP PLAN: raising the verified ceiling with licence-clear data (Sonnet 1, 2026-11-28)

**Status: proposal only.** No gate, threshold, tier or hash changes (cgate-v2 stays frozen; D-026). Evidence labels: **[M]** measured by the falsifier or engineer, **[T]** derived here from stated formulas, **[G]** guess (priors, not evidence).
Trigger: cgate-v2 offline re-score (falsifier, `CGATE_V2_FREEZE_CHECK_AND_RESCORE.md`, PR #12): H4 0 of 41 admitted, H-2 11 of 90, H3 gain over A = 0. All three are data-limited at 14-30 training units. [M]

## 1. What limits us, in one line
The verified tier is capped at about log₂(N) bits per rare block, where **N is the number of independent negative units that reach the atom's offset**. At N = 14-30 the cap is 3.6-4.2 bits per 4-byte block, so a rule needs 7-8 rare blocks (about 30 bytes of constants). More negatives is the only way to lower that, and it does not depend on any gate change.

## 2. How many negative units are needed to reach `verified` [T]
Block reading, rare atoms (p_a ≤ 2⁻²⁴, k\* = 1, λ₈₀ = 1.609): a rule with m disjoint rare blocks is `verified` iff m · log₂(N / 1.609) ≥ θ. Smallest N:

| m rare blocks (≈ bytes) | θ = 27.4 (R = 90, ε = 10⁻⁶) | θ = 26.3 (R = 41) | θ = 24.3 (R = 10) |
|---|---|---|---|
| 12 (48 B) | 8 | 8 | 7 |
| 8 (32 B) | 18 | 16 | 14 |
| 6 (24 B) | 39 | 34 | 27 |
| 5 (20 B) | 73 | 62 | 47 |
| 4 (16 B) | **187** | 154 | 109 |
| 3 (12 B) | 909 | 700 | 442 |
| 2 (8 B) | 21 568 | 14 579 | 7 315 |

Bits per rare block: N = 19 → 3.56, 40 → 4.64, 72 → 5.48, 100 → 5.96, 190 → 6.88, 300 → 7.54, 1 000 → 9.28.

**Four things the table does not say.**
1. **N counts independent units at protocol-family level** (distinct protocols or clusters of implementations of one protocol), because the null models the unknown-path traffic of *other* protocols. Sessions of one implementation are one unit (A-03). The target's own family is excluded from its negatives.
2. **N is per stratum** (transport, direction) and per **offset**: a rule with atoms at offset o needs N units whose messages reach o + length. The MS Browser rule had 5 eligible units at offsets 81-86 (H-2 re-score). A corpus needs enough long first messages, not only enough units.
3. **Only rare bytes count.** Bytes in frequent-value regions (zeros, padding, common ASCII, common framing) are rejected by the excess test and carry about 1 bit however large N is. The ACN example: 5 of 16 cells rejected, the rest at 1.27 bits. [M] The table is for fresh constants and typed fields with a rare event rate.
4. **θ depends on R.** R is the number of loaded rules; a smaller experimental set lowers N by about 1.7× (4 blocks: 187 → 109 at R = 10). That is a policy choice, listed here, not applied.

**Positives, a separate number.** Recall claims need independent *sources* of the target, not negatives. For a one-sided 95 % lower limit on recall: 14 sources with no miss for 0.8; 22 with one miss; 29 with no miss for 0.9; 46 with one miss. [T] Loopback gives one to three implementations per protocol, so most protocols stay "same-implementation generalisation" (falsifier's label); the protocol, not the message, is the unit for coverage (|T| ≥ 30, MVE §3).

## 3. Data sources: what we may use now
| Source | Status | Use | Limit |
|---|---|---|---|
| **Self-generated IPv4 loopback traffic** from real client and server software run locally | **Approved** (Lee, 2026-11-28; D-021): strict separation of families, implementations, sessions and evaluation sources; the falsifier keeps exclusive control of held-out data. Licence-clear: we generate the bytes; only software names, versions and licences are recorded | negatives S (nulls), controls, training positives; held-out by the falsifier's draw | family count is bounded by what can be installed and run offline; first messages of one implementation are near-deterministic |
| Engine repository fixtures (`protocol-detector`, read-only) | Project-owned | negatives for S only; they can veto, never support a go (low diversity, authored by one hand) | 88 families; about 64 distinct strings across 219 LDAP fixtures |
| Falsifier-private synthetic generators | Project-owned | positive and negative **controls** only (instrument sensitivity) | Synthetic; never a coverage claim |
| Public captures (Wireshark samples and the like) | Approved **in principle** after licence, privacy and provenance checks (D-022); the licence ruling is pending | later, larger S and independent held-out | **This plan does not wait on it** |
| External or user traffic | **Not allowed** (repository policy: no capture of external or user traffic) | none | |

## 4. Staged, preregistered plan
Each stage has an owner, a deliverable, and a stop rule. Stages E0 and E1 can start now; E2 is offline analysis.

### E0: structural census (headroom first; no traffic; theory with the falsifier's spec reader and the engineer's `specc`)
For each protocol in the real sample T (40 headings, 16 already described), a spec reader (fresh agent, public specifications only, never captures; labelled agent-authored) writes the *full* fixed structure of the first message in each direction. `specc` (frozen) turns it into: `m_spec` (rare blocks), longest contiguous constant run, whether A can express it (a ≥ 7-byte run), and the N it needs (§2). Output, one table: for N in {20, 40, 72, 100, 190, 909}, how many protocols are `verified`-capable, how many of those A already covers, how many are **C-only** (no 7-byte run).
- **Go criterion (written now):** at least 3 of 40 protocols are C-only and `verified`-capable at some N ≤ 190, and the median needed N of the protocols that A does not cover is ≤ 909.
- **Kill / redirect:** fewer than 3 C-only protocols at N ≤ 909 means the C-over-A claim is structure-limited, not data-limited. Report that as a result and redirect to multi-message evidence (D1) and the triage objective (D2) of the transfer Phase F review; do not build the larger corpus for this claim.
- **Why first:** it costs no traffic and tells us what N is worth buying (headroom-first rule).

### E1: loopback negative corpus S-LB (engineer; custody rules below)
1. **Inventory (half a day):** count (protocol family, implementation) pairs runnable offline from locally available software, per stratum, per first-message length bin (≥ 64, ≥ 128, ≥ 256 bytes). Record name, version and licence. If the total is below 40 family-units for TCP client→server, stop and report the shortfall; that is a result.
2. **Build:** run each pair with several client operations (not only the default) and capture the first message per direction per session on `127.0.0.1` (IPv4 loopback only). Unit = (family, implementation). Manifest lists every unit, its stratum and the length bin; hashes are committed, data is not.
3. **Targets [G]:** at least 72 family-units TCP c2s (the 5-block level), at least 40 TCP s2c, at least 40 UDP c2s; as many long-message units as exist.
4. **Separation:** the falsifier draws, before the engineer sees the list, the held-out family set F_V (≥ 30 families, never seen by the engineer) and holds its traffic. The engineer builds F_S only. The target protocol's family never enters its own negatives. The S/V partition function is the frozen `InS` (salt `cgate-v1`), applied to F_S units.

### E2: preregistered analyses (frozen cgate-v2; frozen `specc`; no gate edit)
- **H-N0 (census ceiling).** E0's go criterion holds. Prior 0.35 [G].
- **H-N1 (feasibility).** E1 reaches ≥ 72 TCP c2s family-units and ≥ 40 UDP c2s. Prior 0.35 and 0.3 [G]. A miss is "data-limited, reported", not a refutation of anything about protocols.
- **H-N2 (scaling).** Freeze before reading S-LB: for each rule, `m_fresh` = its rare blocks (k\* = 1, p_a ≤ 2⁻²⁴); the formula predicts `verified` at N iff m_fresh · log₂(N / 1.609) ≥ θ. Subsample S-LB at N in {20, 40, 72, 100, 190 (if reached)} and count `verified` rules in the H-2 oracle set and the four H3 random-constant controls. (a) **No rule is `verified` that the formula excludes** (an implementation check; fails only on a code defect). (b) **At least 80 % of the rules the formula includes are `verified`**: the real negatives contain no frequent value at their fresh blocks. Prior (b) 0.6 [G]; refutation of (b) means the nulls at larger N reveal common events at fresh blocks, which would itself be a finding.
- **H-N3 (calibration of the verification procedure).** From S draw about 300 short calibration rules (1-2 byte atoms) whose `p_cert` lies between 2⁻³ and 2⁻⁷, the range where N_V = 30 units can test them. On F_V (held out) compute each rule's hit rate. Prediction: the share of rules whose F_V rate exceeds `p_cert` (one-sided, unit-cluster Wilson at 95 %) is ≤ 25 % (nominal 20 % plus slack). Prior 0.6 [G]. Failure means `verified` does not mean what we say it means and the gate needs a v3; success is the first calibrated evidence that it does.
- **H-N4 (admission, descriptive).** Report, with exact limits, how many described protocols have a `verified` oracle rule at the final N, how many of those A does not cover, and per-protocol recall in the falsifier's runs. No claim threshold.
- **Controls at every N [T].** A planted 16-byte random constant must land in the tier §2 predicts (cell-verified, not verified, at N < 187); a 36-byte constant `verified` at N ≥ 19; a planted common-framing rule rejected at both tiers. If a control fails, no number is shown (the Track 2 lesson).

### E3: decision memo (theory + falsifier + PI)
Go to a **fresh held-out G-V2 look** only if H-N0 and H-N1 hold and H-N3 is not refuted. The look then needs the falsifier's new commitment, a new freeze hash if any file changed, and the unlabelled-count reporting rule (VARIANT_DESIGN §11, item 11). If H-N1 is missed, the next data step is the public-capture route and depends on Lee's licence ruling; the memo says how many more units it needs (§2).

## 5. What this plan changes and does not change
- **Changes:** adds data (S-LB), a structural census, and a calibration test of the verification procedure. Adds hypotheses H-N0 to H-N4 as **proposed**.
- **Does not change:** θ, ρ_max = 16, α_x = 10⁻³, power 0.8, the tiers, the freeze hashes, the Stage 2 block, the separation of experimental from authoritative output, the no-external-traffic rule, the 10 % G0 rule (for A only), or any held-out commitment. Held-out use stays the falsifier's.
- **Honest expectation [G]:** loopback can plausibly lift N from about 20 to 60-100 per stratum, which moves the verified requirement from about 8 blocks (32 B) to 5-6 blocks (20-24 B). The 4-block (16 B) level needs N ≥ 187 and will probably need the public-capture step. DCE/RPC-style long-constant protocols are already `verified`; the open question is whether protocols without a 7-byte run reach it at all. E0 answers that before E1 spends effort.

## 6. Roles
| Who | Does |
|---|---|
| Engineer | E1 inventory and build, harness (not data) for F_V, rerun of E2 on frozen `specc` |
| Falsifier | spec reader for E0 (descriptions and their hash), F_V draw and custody, controls and acceptance, H-N3 held-out run |
| Theory | E0 formulas and go/kill, H-N2 frozen predictions, H-N3 analysis plan, review of results |
| PI | decision-log entry (D-027, proposal), merge of document PRs, escalation of the licence ruling only when E3 needs it |

## 7. Risks
- Loopback first messages are low-diversity; family count, not message count, is the binding quantity, and it may stay below 72. Mitigation: E1 stop rule.
- Unit independence across families that share code (two HTTP servers) is imperfect; cluster at the family level and report both counts.
- Lengths: many loopback first messages are short, so deep atoms stay unverifiable; E1 reports the length bins instead of hiding it.
- The calibration test (H-N3) uses short rules, where `p_cert` is testable; it says nothing directly about the 27-bit regime (F2). It tests the procedure where it can be tested.
