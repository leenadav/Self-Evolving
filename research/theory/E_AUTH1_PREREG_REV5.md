# E-AUTH1 revision 5: E1 and E2 use the mixture estimator (PI D-058) (Sonnet 1, 2026-11-28)

**Status: preregistration amendment, D-063; rev 4 stays byte-identical as the record, and rev 5 replaces its §2 estimator, §3 required-bits table, §4 verdict columns, §6 priors and K-E11 as listed below. Everything else of rev 4 (naming ruling §0, gates §5, other kill criteria, open items) stands. It only raises the bar. Amendments only before the first lab run and with the falsifier's agreement. Labels: [M] measured by others, [T] derived, [G] guess.**

## 1. The change and why (PI D-058)
Rev 4 §2 estimated the structural term of the E1 and E2 tiers as ŝ = m₀ · q̂ · q_c with **q̂ = (c + 0.5)/N_reg,echo over the decided designs only** and m₀ = 10⁻². The falsifier showed (A6′.1 rev 3 review) that this is the wrong population: it ignores the undecided designs, and the decided designs' own miss rate is the placement test's sensitivity. A6′.1 therefore gates E0 on the **mixture** q_flow,up. **A stricter tier cannot rest on the weaker estimate.** Rev 5:
- **E1 and E2 use the same structural bound as the A6′.1 gate:** **ŝ_up = m₀\* · q_flow,up · q_c,up**, with q_flow,up the mixture of A6′.1 rev 4 §2 (N_flow after collapse, N_dec inside N_flow per D-051, s_lo against an independent reference, μ_pl,up at the rule's placement and width), **four-way α (1.25 % each), q_c,up a limit over lineage clusters** (`NTP_N1_RULING.md` section 1), **m₀\* the signed ASM-3 cap** (not the conservative 10⁻²).
- **Condition (all tiers):** **ŝ_up ≤ 0.9 · T / M**, T = 5·10⁻⁶ (E1) or 5·10⁻⁸ (E2), **M ≥ 3 declared before** μ_pl,up, q_c,up and the lab null are read (the same rule as A6′.1 (2); r ≤ T/10 unchanged). The old "ŝ_up ≤ 10 T band" is withdrawn.
- **Unsigned:** these tiers depend on A6′.1 being signed. **Until Lee signs A6′.1, no E1 or E2 label can be issued** (K-E12 stands).

## 2. Required empirical bits of the constants (replaces rev 4 §3 table) [T]
Largest q_c,up allowed = 0.9 T / (M · m₀\* · q_flow,up), M = 3, s_lo 0.86 (hypothetical, independent reference not yet built), N_dec 71 (UDP) or 104 (TCP). Entries are **bits = −log₂ of the allowed q_c,up, at the limit**.
| Case (q_flow,up) | E1, m₀\* = 3·10⁻² | E1, 10⁻² | E2, 3·10⁻² | E2, 10⁻² |
|---|---|---|---|---|
| UDP, 59 clean μ designs (7.1·10⁻²) | **10.5** | 8.9 | **17.1** | 15.5 |
| UDP, 120 clean (4.0·10⁻²) | 9.7 | 8.1 | 16.3 | 14.7 |
| UDP, 300 clean (2.2·10⁻²) | 8.8 | 7.2 | 15.4 | 13.8 |
| UDP, idealised (s_lo 1, μ 0; 8.2·10⁻³) | 7.4 | 5.8 | 14.0 | 12.4 |
| TCP, 59 clean (6.7·10⁻²) | 10.4 | 8.8 | 17.0 | 15.4 |
| TCP, 300 clean (2.2·10⁻²) | 8.8 | 7.2 | 15.4 | 13.8 |
**Reading.** E1 needs **about 7 to 10.5 empirical bits at the limit** (rev 4 said 3 to 6); **E2 needs about 12 to 17** (rev 4 said 9 to 12). The headroom check measured **9 to 16 empirical bits** for five constant-only signatures [M]: so **E1 is reachable only by a rich constant set, and E2 only at the idealised end of the best signatures**, on top of the random-term bits (at least 27.6 + log₂K for E2). **E2, Lee's authoritative target, is now out of reach for the relations in hand.** Bits are at the cluster-level limit, not pooled and not analytic.

## 3. Verdicts that change (replaces the E0, E1 and E2 columns of rev 4 §4)
- **Constant-free echo no longer passes E0** (A6′.1 at m₀\* = 3·10⁻² needs q_c,up ≤ 0.16 to 0.5; the rev 4 line "constant-free passes E0" is **withdrawn**), and fails E1 and E2 as before.
- **E0** for an echo ∧ constants rule: passes the structural term if its cluster-level q_c,up is at or below the A6′.1 table (0.16 at 59 clean μ designs, 0.27 at 120, 0.51 at 300; about 1 to 2.7 bits). Plausible for DCE/RPC-UDP (`rpc_vers`), DTLS, NTP N1 (`NTP_N1_RULING.md`); not yet shown for any.
- **E1:** the minimal sets of rev 4 §3 are **not enough** (analytic 7 to 24 bits, empirical unknown and typically 3 to 5 for a one-byte conjunct); each candidate needs a measured empirical reading at or above the table of §2.
- **E2:** no relation in hand reaches it on the structural term. NTP N1 (6.3 bits pooled at the limit, 2.2 to 4 at the cluster level) **fails E1 by 1 to 8 bits** and E2 by 8 to 15.
- **TLS 1.3 and BitTorrent** stay excluded (no headroom). **TACACS+ and the eight uncalibrated relations:** no verdict, unchanged.

## 4. Priors [G] (replace rev 4 §6)
**INCONCLUSIVE 0.52, PIVOT 0.20, NO-GO 0.13, AUTH-E0 0.10, AUTH-GO (E1) 0.04, AUTH-GO-STRONG (E2) 0.01.** Reasons: the bar for E1 and E2 rose by about 4 bits each; the E0 gate is passable by a constants-bearing rule (N1's measurement) and now has a real chance, so AUTH-E0 rises from 0.06 to 0.10; AUTH-GO falls from 0.09 to 0.04 and AUTH-GO-STRONG from 0.03 to 0.01; INCONCLUSIVE rises slightly (A6′.1 is unsigned, s_lo and μ_pl,up are unmeasured, supply).

## 5. Kill criteria (changes only)
- **K-E11 (changed):** the constant conjunct's empirical `I_event`, **taken as the cluster-level limit on the S6 non-target pool** (not the pooled rate), is below the bits of §2 for its tier (E1 or E2) or the A6′.1 allowed q_c,up for E0: the candidate stays at the lower tier or is dropped. Analytic bits never substitute.
- **K-E13 (new):** q_c,up is computed over lineage clusters; a pooled message rate is printed and never used.
- **K-E10 (changed):** the factor-10 test compares the registry rate with the unseen-lineage rate using the **mixture q_flow,up**.
- K-E12 (floor unsettled, A6′.1 unsigned: no label of any tier) and all others stand.

## 6. Open items
**Lee:** sign or change A6′.1 and choose m₀\* (the tiers inherit both). **PI:** inform Lee that E1 and E2 now need about 7 to 10.5 and 12 to 17 empirical constant bits. **Falsifier:** the per-lineage numbers for N1; s_lo reference; μ_pl,up samples; empirical `I_event` per constant set at the cluster level. **Engineer:** nothing new.
