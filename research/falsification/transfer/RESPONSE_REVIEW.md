# Review of RESPONSE_TO_CHALLENGE (PR #5 head f0ff296) and audit of the structure-share analysis

Scope read: RESPONSE_TO_CHALLENGE.md, TRANSFER_EXPERIMENT_DESIGN.md revision 2, PREREGISTRATION_STRUCTURE_SHARE.md, RESULT_STRUCTURE_SHARE.md, structure_content_split.py. I did not re-read the revised HYPOTHESES/THEORY/ASSUMPTIONS files; statements about them rely on the response document.

## 1. Verdict
The design is close to freezable. The concessions are real and mostly resolve my objections. Four items should be fixed first (section 3: R1-R4); the rest can be carried as stated limitations. Details below.

## 2. Do the concessions resolve FX-11..22?

| FX | Resolved? | Note |
|---|---|---|
| 11 A1 vs A2 | Yes, with one condition | Confirmatory contrast with a margin. A2 is still LLM-drafted unless a human writes it; until Lee decides, treat A2 as an agent stand-in and label results accordingly. An LLM-drafted A2 and an LLM-built generator are correlated (FX-12). |
| 12 correlated priors | Mitigated, not removed | Declaration and phi-reporting are right. Removal is impossible; measurement is the honest route. v2 sealed set prepared (section 5). |
| 13 source/target generators | Yes | Synthetic source pool removed. Cost stated honestly: m <= 8, accumulation curve and U-shape untestable. |
| 14 mechanism vs realism | Yes | Tiers are right. Tier 2 targets must come from protocols outside the source set and outside its lineage clusters (not LDAP, Kerberos, SMB etc. again), else Tier 2 re-tests lineage. |
| 15 structure share | Resolved by measurement; see section 4 | |
| 16 content priors | Yes | Arm A7 and H-X-13 added. |
| 17 n* metric | Mostly | AULC is a better primary. See R1. |
| 18 thresholds | Mostly | Rescaled from Step 0. See R2. |
| 19 uniform-null FP | Mostly | See R3 (the negative set is not untouched). |
| 20 weak arms | Yes | Best-of-k retrieval, both A0 search orders, CPU-seconds with counts. |
| 21 statistics | Partly | See R4. |
| 22 non-regression | Yes | H-X-12 gate. |
| H-X-11 | Yes | Prior lowered to 0.15. |

## 3. Remaining objections (fix before freezing)

**R1 (FX-17, metric).** AULC/rho is better than doubling, but: (a) rho = (AULC - AULC_A0)/(1 - AULC_A0) is unstable when A0 is near 1 (small denominator) and unbounded below when an arm is worse; set a floor on the denominator and report the raw AULC difference as well. (b) The grid is capped by fixture diversity (many included families have 10-30 distinct messages), so the upper grid points are unavailable for most clusters; define the grid per cluster and the mean over a common subgrid. (c) Where an arm abstains because the certificate cannot be met, recall is zero, so AULC mixes "learns slowly" with "abstains"; report abstention rate with AULC, as already planned, but state that the rho threshold is evaluated on AULC alone.

**R2 (FX-18, thresholds).** rho >= 0.10 and 0.05 are not calibrated against noise. Calibrate with the null arms: the A3 (shuffled) and A4 (random) distributions of rho give the noise scale, and the thresholds should exceed the upper tail of that distribution. Otherwise a 0.10 effect may be inside the arm-to-arm noise.

**R3 (FX-19, structured negatives).** The design lists "all non-target engine-family fixtures" as part of the "untouched" negative set. Those fixtures are the source families the KB learned from, so the set is touched, which contradicts A-15 and biases the FP estimate in an unknown direction. Keep an untouched structured set that excludes source families and any traffic the KB or tuning has seen: the falsifier's look-alikes plus loopback traffic from independent real implementations of protocols outside the sources. The engine-fixture negatives can remain as a second, labelled set.

**R4 (FX-21, statistics).** The sign test across about 8 clusters cannot clear the stated correction: with 3 confirmatory contrasts, Holm requires the smallest one-sided p below 0.05/3 = 0.0167, and the best non-perfect result (7 of 8) gives 0.035; only 8 of 8 (p = 0.0039) passes. Say which inference is decisive. I recommend the paired cluster-level difference with a randomization (sign-flip) test or a hierarchical Bayesian model as the decisive inference, and the sign test as descriptive. A percentile bootstrap over about 8 clusters undercovers; use the sign-flip interval. Tier 1 targets come from at most two sealed generators (v1, v2), so "clustered by generator" has two clusters; claims from Tier 1 are about the mechanism only.

**Smaller points (carry as stated limitations).**
- Section 3's per-cluster unit has about 8 units; any positive finding is a statement about these engine clusters.
- The learner and harness are Claude-authored and the engine fixtures' authorship is not established; Tier 0 is breadth only (already stated).
- The expressive-KB threshold is exploratory (stated).

## 4. Audit of the structure-share analysis

### 4.1 Pre-registration integrity
- The pre-registration file has the same blob SHA at commit 37b25e6 and at f0ff296 (b296b466...), and the analysis script has the same blob SHA in both (1f121db1...): neither changed between registration and result. The registration commit precedes the result commit (14:54:47Z vs 14:59:37Z by commit metadata, which an author can set; history order is the stronger evidence).
- The result file states no deviations; the commands and fixture commit (352b00c) are as registered. I ran the same fixture commit locally.
- Weaknesses in the registration, none fatal: the theorist looked at per-family distinct-message counts before registering and then chose the cut of >= 10 distinct messages, so the family selection was not blind. The registration expected "about 15-20" families; 11 were included. The registered band [0.30, 0.40] was kept after my FX-15 correction of the illustration (0.50), which is fine because it was then falsified, but it was a prediction already contradicted by a competing calculation.
- Hygiene: a `__pycache__` directory is committed under research/experiments/transfer/; remove it. The result says `git status` was clean on protocol-detector, which I did not check beyond confirming my own run was read-only.

### 4.2 Independent reproduction
I re-implemented the registered method independently from the registration text (not by copying the script) and ran it on protocol-detector at 352b00c:
- primary median 0.222 (min 0.158, max 0.262); alternative code (3-bit tag, fixed 8-bit integers) 0.326. Both match the report to three decimals. The included family list matches (giop, kerberos, ldap, modbus, onc-rpc, opcua, postgresql, rdp, smb1, smb2, socks5).
- Window sensitivity: 0.240 (W=8), 0.234 (12), 0.228 (16), 0.222 (24), 0.213 (32).

### 4.3 Code dependence
Source of the 0.222 vs 0.326 difference, from my variants (median share):

| Tag cost / integer code | Median s |
|---|---|
| log2 6 / Elias-gamma (primary) | 0.222 |
| 3 / Elias-gamma | 0.232 |
| 2 / Elias-gamma | 0.207 |
| 4 / Elias-gamma | 0.255 |
| log2 6 / fixed 8-bit | 0.318 |
| 3 / fixed 8-bit (registered alternative) | 0.326 |
| log2 6 / Elias-gamma, constants at 4 bits per byte | 0.237 |

The tag cost moves s by only about 0.05 across 2-4 bits. The integer code is what moves it by about 0.1: Elias-gamma prices small widths and counts cheaply, fixed 8-bit prices them at 8. So the finding "0.222 falsifies 0.30-0.40" holds for the registered code only; under a fixed-width integer code the band is reached. The honest statement is **s between about 0.21 and 0.33 depending on integer code, with 0.22 the registered headline**, hence r_L >= 0.67-0.79 as the response says. The response reports this correctly; the design should keep both codes as required for any bit-denominated claim (it does, section 6).

### 4.4 Sensitivity to selection and lineage
- Family cut (min distinct messages): 3 -> 0.249 (35 families), 5 -> 0.253 (29), 8 -> 0.238 (18), 10 -> 0.222 (11, registered), 15 -> 0.189 (5), 25 -> 0.175 (4). The registered cut sits near the low end of the range; looser cuts give about 0.24-0.25. The band 0.30-0.40 is not reached at any cut under the primary code.
- Dropping lineage relatives: without smb1 and kerberos 0.228 (9 families); without smb1, smb2, kerberos, ldap 0.239 (7 families). The headline is not driven by the lineage pairs.
- Not covered: the proxy template looks only at the first <= 24 bytes with a deterministic position classifier, and VAR regions carry zero model content by construction, so s is a statement about this proxy, and content priors (FX-16) change the content side. These are stated by the theorist; I confirm them.

### 4.5 Conclusion on the audit
The result is reproducible and the registration was not altered after seeing data. The measurement does not support a number tighter than "roughly 0.2-0.3 depending on code"; the claim in the response that the share is "about 0.22" is right for the registered code and should always be quoted with the code named.

## 5. Sealed target set v2
Per the PI: a second set independent of the theorist's primitives, generated by a different method than v1.
- Method: a mechanical generator of low-level wire operations (bit fields of 3-37 bits, affine dependencies on earlier fields modulo a prime-ish modulus, mixed radix, nibble swapping, XOR folds, countdown fields, interleaving, scrambled field order, length counted in 2/3/5-byte units from the front or the end, non-constant parity sync, bit stuffing). It does not use an idiom list, and none of the theory's primitives (LENPREFIX, TLV, HDR, DELIM, VARINT, TYPEDISPATCH, BER) is built in. Six specs; two (V4, V5) carry one standard idiom (u16 length prefix or TLV) as a deliberate partial-overlap point for the dose-response.
- OOV accounting: 30 of 33 fields are non-constant, non-idiom operations. Expected phi is therefore near zero for V0-V3 and small for V4-V5; the exact phi is computed against the frozen KB later.
- Limits: I could not use a different model family; the generator was written by the same model family as v1 and the theory, and the "different method" is the only independence I can offer. Random wire operations are probably less like real protocols than v1; v2 tests the low-overlap end of the mechanism, not realism (Tier 2 does that). Some specs may be unlearnable from first-message bytes in principle; the Falsifier will check learnability with the positive control before use.
- Commitment (salted SHA-256 over salt + SHA-256 of the generator source + the canonical spec JSON):

`heldout_v2_commitment = e1b8ce141725a7ea98764969d152552efd6a608700e9f39dc645e7fe7b84acc2`

v1 remains `e752164907388f093b6dfa01441bdcd3d8a14e6ebbada9f44c99a76d033f4adf` (unchanged). Generator source, specs, seed and salts exist only in the Falsifier's session workspace. Same caveat as v1: if that workspace is reclaimed, the commitments become unverifiable and a new set must be generated and recommitted before any run; I recommend the PI treat the pre-run reveal as the point at which the Falsifier hands the specs to a durable private location chosen by Lee.

## 6. Do I accept the design for freezing?
Conditionally yes: accept after R1-R4 are applied and the committed `__pycache__` is removed. The three artifact risks are now controlled as follows: hand library (A2 confirmatory, author stand-in labelled), LLM prior (declared, no run-time LLM, phi reported, v1+v2 span high and low phi), shared lineage (cluster map committed by the Falsifier first, no synthetic sources, whole lineage cluster held out). Remaining uncontrolled risk: author-side correlation of A2, the learner and the generators (same model family), which only Tier 2 and a human-authored or human-audited A2 can bound.

Status of my objections: FX-11 resolved pending A2 author; FX-12 mitigated; FX-13, 14, 16, 20, 22 resolved; FX-15 resolved by measurement; FX-17, 18, 19, 21 open as R1-R4.
