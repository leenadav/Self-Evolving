# Pre-registration: structure share of first-message model cost (transfer track, step 0)

Author: Sonnet 1 (Theorist). Date: 2026-11-28. Registered **before** the statistic was computed. Read-only on
`leenadav/protocol-detector` `main` @ `352b00cce317ec513494ce4ce0e93fc25643ba63`; nothing there is modified.
Analysis script (frozen with this document): `structure_content_split.py`; only its synthetic self-test was run
before registration. Before registering I looked at fixture *counts* (distinct messages per family), not at any cost.

## Question
`TRANSFER_THEORY.md` section 3 bounds macro-primitive transfer by the share s = L_struct / L_0(M) of a protocol's model
cost spent on structure (tags, widths, size and length codes) rather than content (literal constants, set members). It
illustrates s of about 0.30-0.40, hence r_L = L_C/L_0 between 0.75 and 0.95 (r_L >= 1 - s; 1 - s/2 if a codebook halves
structure). Is s of that size on the engine's own fixtures?

## Data
`migration/fixtures/cases.json`: kind `stream`, `hint` null, `config` empty, final status `identified` with a non-null
application_protocol; family = application_protocol before `/`. Message = concatenated hex chunks; distinct byte strings.
Families with >= 10 distinct messages. Window W = min(24, shortest message) bytes (24 = the engine's lookahead);
exclude if W < 4 or >= 90% of window bytes are printable ASCII (text-framed). Unit of analysis: the family.

## Proxy template (deterministic, no tuning)
Per family: (1) LEN detection: the first (offset, width in {1,2,4}, endian) in the window where value minus remaining
bytes is one constant delta in [-16, 16] across all messages, needing >= 3 distinct message lengths. (2) Remaining
positions: CONST if one value; SET if 2-8 distinct values and <= n/2; else VAR (opaque). Adjacent CONST (or VAR)
positions merge into one segment; each SET position and the LEN field are their own segment.
Cost (bits, PR #5 / MF code): tag log2 6 per segment; Elias-gamma integer codes. CONST: structure tag + gamma(len), content
8*len. SET: structure tag + gamma(r), content 8*r. VAR: structure tag + gamma(width), content 0. LEN: structure tag +
gamma(w) + 1 (endian) + gamma(|delta|+1) + 1 (sign), content 0. Plus gamma(#segments) as structure.
s_f = structure / (structure + content). Data cost per message is reported as a secondary number.

## Prediction (registered)
Primary variant (above): **median over families of s_f lies in [0.30, 0.40].** Alternatives: below 0.30 (structure
share lower than predicted, macro bound tighter: r_L above 0.85 even if all structure halves), above 0.40.
Implied r_L: lower bound 1 - s, and 1 - s/2.

## Uncertainty
Primary CI: two-stage bootstrap (resample families, then distinct messages within a family), 10,000 draws, seed
20261128, 95% percentile interval of the median. Also reported: family-only bootstrap. Caveat registered in advance:
messages are mutations of a few seeds (BASELINE_REPORT), so the message-level stage understates uncertainty; family
count (about 15-20) is the effective sample size.

## Sensitivity variants (reported, not used to choose the headline)
W=16; W=32; SET cap 16; alternative code (3-bit tag, fixed 8-bit integers); no LEN detection.

## Decision rules
- Median in [0.30, 0.40]: prediction holds for this proxy.
- Median or CI upper bound below 0.15 (EXPERIMENT_DESIGN step 0): macro transfer cannot exceed about 15%; say so.
- Any other outcome is reported as such, and `TRANSFER_THEORY.md` section 3 is revised to the measured value.

## What this cannot show
Not transfer itself. A proxy template from the first <= 24 bytes of the authors' fixtures, not a learned model of
the whole message; content of text-framed families excluded; literal-value share is sensitive to how many distinct values a
family's fixtures happen to contain (low-diversity fixtures push toward CONST and understate content for SET/VAR fields).
