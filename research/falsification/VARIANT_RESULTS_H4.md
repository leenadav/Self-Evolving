# H4: real-protocol sample T, frozen v2 variants (first look)

Sonnet 2, 2026-11-28. Inputs and plan: `HELDOUT_COMMITMENT_4.md` and `HELDOUT_COMMITMENT_4B.md` (published before any run; commit `2d6c8d36`). Build: engineer's **v2**, sha256 `2196f20c87eb434b3360e9c701d06a0605734be19fbeea35adf7cb149b79c19c`, never run on H4 before. 19 variants (A, A-ANCH, B-T0..T4, B-U0..U2, C-W64/128/320/1000, D, NEG, C-ALL, D-ALL, NEG-ALL) times four segmentations, each once. Concatenation sha256 of all 76 result files: `9133299d59cd2469a2c7163980f0317981bd4c816e9ed8381a264e0bf77f038b`.

## 0. Read this first
T is 40 real protocols drawn by the pre-registered walk (30 % obtainable). But only **16 headings have a spec-derived description, 14 of them have at least one labelled message, labelled counts are tiny (1 to 30, Nano 285 from one capture), and my descriptions are minimal** (the constants I am sure of; I did not consult any capture). Labels are server ports used only as labels. **Descriptions that omit structure lower the bits of the compiled rules, which hurts C and D and not A**, so a zero gain here is a statement about the sample and my descriptions, not a proof about the architecture. All numbers are first-look and carry that caveat.

## 1. Headline: no variant adds covered protocols on T
Covered = rule admitted **and** at least 90 % of the protocol's labelled messages matched with the correct protocol (lower 95 % limit reported when n allows). **Production variants A, A-ANCH, B-T0..T3, B-U0, B-U1, C-W64..C-W1000 and D cover 0 of the 14 protocols with labelled messages.** Delta_B = Delta_C = Delta_D = 0, with no discordant protocol, so the paired sign test of the G-V2 rule (MVE_REVIEW_R4 C-M2) has p = 1: **G-V2 is not met on this sample as described** (it is not refuted either, see section 0).

Why, protocol by protocol (labelled messages in brackets):
- **Already identified by the authoritative engine**, so no experimental gain is possible: SNMP (30), S7COMM (8), X11 (5 of 6), PostgreSQL (1), DCE/RPC (1), SIP (5 of 6).
- **Spec constants too weak for the bits gate**: Nano (285; 14.4 robust bits), Harman HiQnet (12; 16.0), TDS (11; 12.9), OpenFlow (2; 6.7), iSCSI (1; 9.1), NTP (2; 3.0). The gate for C, D at 41 candidate rules is theta = 26.3 bits, so these rules are rejected. With the gates off (NEG-ALL) the same rules match Nano 285 of 285 and Harman 12 of 12, but also collide: NEG-ALL had 414 matches in total, **8 labelled S7COMM messages matched another protocol's rule**, and 36 unlabelled messages matched rules of other headings.
- **Spec strong and expressible in A**: ACN (a 16-byte run). All 9 ACN messages are on non-standard ports (not labelled), and A, A-ANCH, B-U0, C-W*, D, all match them (9 of 9): 9 matches, all inside the ACN heading's capture. No variant matches more than A there.
- B's wider eligibility reaches the failed-parser positives (Nano 285 and TDS 9 end `malformed`; SMB, X11 and iSCSI one message each) but A's DSL cannot express those rules (no 7-byte run), so **B-T1..T4 match nothing**; the gain needs the C matcher (D), and the bits gate rejects those rules. Natural failed-parser protocols: 5, effectively measurable for 2.

## 2. Variants that reach identified traffic
C-ALL, D-ALL and B-U2 (evaluate named-family messages) match SIP 5 of 6 labelled messages and NFS 1 of 1 (C-ALL/D-ALL), plus unlabelled SIP on port 5061 and two unlabelled messages of the H.223 heading on port 5060 that look like SIP (not adjudicable: labelled by heading as H.223). These are protocols the authoritative engine already identifies, so they are **redundant coverage, not new**. D alone adds two unlabelled SIP matches (port 5061).

## 3. A versus A-ANCH
Identical on T (23 of 41 rules admitted by A's DSL, same 9 matches). On H3, A-ANCH removed all planted-literal forgeries (VARIANT_RESULTS_H3_V2.md); on T there are no planted messages and the anchored form changes nothing.

## 4. Safety, cost, abstention
- **Authoritative isolation (G-V1, partial).** The `auth` field is byte-identical across all 15 non-A variants on all 1150 messages (and A differs only where its signature identifies ACN: 9 messages). This does **not** decide G-V1: the runner reports final status only, not the emission index (C-M4).
- **Cost.** Max work per message on real messages: B-T0 26,192 units (2000-byte window, anchor amplification) against C-W320 17, D 10, NEG 38, C-ALL 17. Retained shadow bytes: B 2000, C and D 20. Total CPU over 1150 messages: 5 to 9.5 ms for all (single runs).
- **Abstention.** C-W320: 878 `ineligible`, no ambiguity. D: 494 `ineligible`, 1 `multi-protocol-match`. C-ALL and D-ALL: 2 `multi-protocol-match` each, NEG-ALL: 5. The abstention test with identical rules (SMB3.1 and Legacy SMB share one rule set by construction) was therefore exercised only through those ambiguity abstentions.
- **Segmentation.** 0 of 1150 messages differ between whole and each of 1, 7, rand:20261128 in every variant. **Not a test of the non-monotone case**: my length conditions sit on rules A cannot express or that no admitted message reached.
- **Deep-only collisions:** no description lies wholly at offset 24 or later; **not exercised**.
- **Cross-negatives:** no labelled message matched another heading's rule in any production variant (only in NEG-ALL: 8).

## 5. Gate G0 on T (A's stop rule)
MVE coverage = reach and `expr_spec` (a >= 7-byte constant run in the spec) over |T| = 40. Described headings with a run of at least 7 bytes: SIP (14), PostgreSQL (8), NFS (12), ACN (16); of these only ACN is clearly on the unknown path (SIP partly). So 1 to 2 of 40 (2.5 to 5 %) if the 24 undescribed protocols count as not covered. Exact one-sided 95 % limits: 1 of 40, upper 11.3 %; 2 of 40, upper 14.9 %. **Upper limit above 10 % so the stop rule is not triggered; point estimate below 10 % so the proceed rule is not met: `inconclusive`.** The undescribed 24 make this a lower bound on coverage. Enlarging T within the same frame is impossible (ranks 134 to 141 are all that is left), so per the MVE rule this goes to Lee with the interval stated.

## 6. Weaknesses and what would change the reading
1. Minimal descriptions (above): richer descriptions of Nano, Harman, NTP, OpenFlow, TDS would carry more bits.
2. Port labels: ACN is unlabelled although every message of its capture is ACN; the Nano heading has one capture.
3. 24 of 40 protocols have no description; 34 of 40 are single-capture; labelled counts are tiny, so most verdicts are `inconclusive`.
4. Training negatives for the nulls: 77 TCP messages only.
5. Licence status of the captures is unstated; used locally only.
6. The 30 files that are not pcap in my parser were counted unobtainable by rule.
7. This is first look for v2; second looks on H4 would be new variant labels.

What would settle it: richer descriptions written by someone who sees the specifications (not captures), more independent captures per protocol, and a sample in which the unidentified protocols are the majority. I have not tried to fix any of this after seeing results.
