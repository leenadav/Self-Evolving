# Result: structure share of first-message model cost (transfer track, step 0)

Method, data and prediction were fixed in `PREREGISTRATION_STRUCTURE_SHARE.md` (commit 37b25e6) before this was computed. The
script was run unchanged: `python3 -B structure_content_split.py <protocol-detector>/migration/fixtures/cases.json --out data/structure_content_split.json`
on `protocol-detector` @ 352b00c (read-only; `git status` clean afterwards). Raw output: `data/structure_content_split.json`.
Method was **not** changed after seeing data; deviations: none.

## Outcome
**The registered prediction is not met.** Primary median structure share s = **0.222**, two-stage 95% CI [0.189, 0.278],
which excludes the registered band [0.30, 0.40]; 0 of 11 families fall in the band. It is above the 0.15 floor of the decision rule
(CI upper 0.278 > 0.15), so macro transfer is not ruled out as negligible, but it is bounded more tightly than the theory illustrated.

Included: 11 binary families with >= 10 distinct messages (giop, kerberos, ldap, modbus, onc-rpc, opcua, postgresql, rdp, smb1, smb2, socks5).
Excluded as text-framed: git, http, irc, smtp, ssh. Fixtures: 5297 stream cases, 59 families with a clean identified case (16 with >= 10 distinct).

| Variant | median s | CI95 two-stage | CI95 family-only | share of families in [0.30,0.40] | implied r_L >= | r_L if half the structure is removed |
|---|---|---|---|---|---|---|
| W16 | 0.228 | [0.196, 0.292] | [0.196, 0.248] | 0.00 | 0.772 | 0.886 |
| W32 | 0.213 | [0.186, 0.278] | [0.189, 0.248] | 0.00 | 0.787 | 0.893 |
| altcode | 0.326 | [0.284, 0.437] | [0.280, 0.361] | 0.64 | 0.674 | 0.837 |
| nolen | 0.212 | [0.186, 0.261] | [0.189, 0.239] | 0.00 | 0.788 | 0.894 |
| primary | 0.222 | [0.189, 0.278] | [0.189, 0.248] | 0.00 | 0.778 | 0.889 |
| setcap16 | 0.222 | [0.168, 0.278] | [0.161, 0.248] | 0.00 | 0.778 | 0.889 |
Per family (primary code; alt-code share for comparison):

| Family | distinct msgs | structure bits | content bits | s (primary) | s (alt code) | data bits/msg |
|---|---|---|---|---|---|---|
| smb2 | 58 | 48 | 256 | 0.158 | 0.249 | 4.8 |
| smb1 | 31 | 43 | 224 | 0.161 | 0.220 | 3.0 |
| ldap | 64 | 84 | 360 | 0.189 | 0.280 | 66.1 |
| rdp | 15 | 97 | 360 | 0.212 | 0.325 | 18.6 |
| kerberos | 25 | 143 | 512 | 0.219 | 0.327 | 61.6 |
| opcua | 10 | 155 | 544 | 0.222 | 0.323 | 31.9 |
| postgresql | 14 | 52 | 176 | 0.228 | 0.326 | 18.0 |
| giop | 11 | 78 | 248 | 0.239 | 0.361 | 17.6 |
| socks5 | 12 | 50 | 152 | 0.248 | 0.359 | 56.9 |
| onc-rpc | 11 | 99 | 288 | 0.257 | 0.402 | 20.1 |
| modbus | 12 | 46 | 128 | 0.262 | 0.396 | 6.9 |

## Reading
- Under the registered primary code (tag log2 6, Elias-gamma integers) the structure share is about 0.22, stable across window
  (16, 24, 32 bytes), SET cap and LEN detection (0.21-0.23). Under the alternative code (3-bit tag, fixed 8-bit integers) it is 0.33 (CI [0.284, 0.437]), inside the
  band. **The share is code-dependent by about 0.1**, as FX-15 argued. The registered headline is the primary code; the alternative-code
  value is a sensitivity result and is not promoted after the fact.
- Implied bounds on macro-only transfer: r_L >= 0.67-0.79 (all structure removed, an impossible ceiling) and about 0.84-0.89 if a codebook
  halves the structure cost. So **macro-only transfer can reduce the model-description cost by at most about 11-16% (half-structure case)**.
  The theory's 0.75-0.95 range was too wide on the favourable end; the plausible range is r_L of about 0.84-0.93 for macro-only.
- The falsifier's correction of the illustration (71 structure bits over 143 bits is 0.50, not 0.35) stands as arithmetic on a hypothetical template.
  It is **not** a measurement and differs from this one (0.22). A plausible, untested reason: real headers have long CONST and VAR runs that merge into
  single segments, so they pay fewer tags than the hypothetical 12-segment template.
- smb1 and smb2 have the lowest shares (0.16): long constant/zero-filled headers. High-share families (modbus, onc-rpc) are short headers.

## Limits (as registered, plus two found while reading)
Proxy template from the first <= 24 bytes of the authors' fixtures, not a learned model of the whole message; effective sample is 11 families
(the bootstrap CI treats them as independent although smb1/smb2 and ldap/kerberos are lineage-related); fixtures are mutations of few seeds,
which pushes positions toward CONST and so toward content; text families excluded; VAR regions carry no model content by construction (their cost
is on the data side), so s measures only L(M), not L(M) + L(D|M). Data bits/msg are listed for completeness and are dominated by VAR runs.
Not tested: transfer itself. This measures the ceiling on one channel only.

## Addendum (2026-11-28, after the falsifier's audit; analysis and numbers above unchanged)
- **Headline wording:** the structure share is **about 0.2-0.3 depending on the integer code** (0.222 under the registered Elias-gamma code; 0.326 under fixed 8-bit integers). Always quote the code with the number.
  The falsifier's decomposition attributes the 0.1 gap mainly to the integer code (Elias-gamma vs fixed 8-bit), not to the tag cost (2-4 bits moves it by about 0.05).
- **Disclosure: the family cut was not blind.** I looked at per-family distinct-message counts before registering and then chose the cut of >= 10 distinct messages; I expected about 15-20 families and 11 were included.
  The falsifier's independent re-implementation reproduced 0.222 and 0.326, and reports the median under other cuts: 3 -> 0.249 (35 families), 5 -> 0.253 (29), 8 -> 0.238 (18), 15 -> 0.189 (5), 25 -> 0.175 (4);
  dropping lineage relatives gives 0.228 (9 families) and 0.239 (7). The band [0.30, 0.40] is not reached at any cut under the primary code. (Source: `research/falsification/transfer/RESPONSE_REVIEW.md`, section 4; not recomputed by me.)
- The registered band was kept after the falsifier's correction of my illustration (0.50); it was a prediction already contradicted by a competing calculation, which is why the result should be read as the illustration being wrong.
- Hygiene: a committed `__pycache__` was removed and ignored; the script and registration are unchanged since commit 37b25e6.
