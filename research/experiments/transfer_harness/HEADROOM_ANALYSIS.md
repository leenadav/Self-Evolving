# Headroom analysis: what limits the first-message template learner (tuning half)

Requested for the Phase F review. Script `headroom.py` (+ `headroom_v2c_freq.py`), data `results/headroom.json`, table `results/headroom_table.md`. Tuning half only (7 families), 20 resamples per n, certificate 19.93 bits, abstention counts as recall 0. Nothing here is a transfer result and nothing was tuned.

**Definitions.**
- *Oracle ceiling* = the v5p learner with the PC1 ranking (r_j from the target's own full message set, a deliberate leak): the best constant set the template class can pick, with the fewest constants that clear the certificate. Recall is measured on the family's remaining messages.
- *Certificates.* "unif" = F-1 uniform null only. "unif+freq" = F-11 C1 as well (frequency null from the pooled leave-cluster-out source messages; a LEN field priced at its worst case).
- *Abstention* = share of resamples for which no template reaches the certificate. It does not depend on the ranking: if the oracle abstains, every ranking abstains, because the oracle takes all identical positions it needs. Abstention under unif+freq is therefore a structural cap: recall <= 1 - abstention.
- *Look-alike acceptance* = share of the touched dev negatives accepted by the certified oracle templates (unif+freq): other-cluster tuning fixtures, and 300 each of three seeded synthetic mutations of the family's own messages (one byte replaced, a 4-byte window replaced, truncation plus random tail).

## Table (per family and n)

| family | n | v2c recall | v2c abst | oracle recall (unif) | abst (unif) | oracle recall (unif+freq) | abst (unif+freq) | A0-first recall (both) | look-alike accept, cross / flip1 / window4 / trunc (oracle, both) |
|---|---|---|---|---|---|---|---|---|---|
| giop | 2 | 0.35 | 0.00 | 0.78 | 0.00 | 0.78 | 0.00 | 0.78 | 0.00 / 0.64 / 0.57 / 0.11 |
| giop | 3 | 0.68 | 0.00 | 0.83 | 0.00 | 0.83 | 0.00 | 0.83 | 0.00 / 0.71 / 0.64 / 0.21 |
| giop | 4 | 0.65 | 0.00 | 0.78 | 0.00 | 0.78 | 0.00 | 0.78 | 0.00 / 0.69 / 0.62 / 0.20 |
| giop | 6 | 0.86 | 0.00 | 0.86 | 0.00 | 0.86 | 0.00 | 0.86 | 0.00 / 0.76 / 0.69 / 0.25 |
| kerberos | 2 | 0.54 | 0.00 | 1.00 | 0.00 | 0.37 | 0.35 | 0.31 | 0.00 / 0.54 / 0.56 / 0.00 |
| kerberos | 3 | 0.71 | 0.00 | 1.00 | 0.00 | 0.25 | 0.55 | 0.21 | 0.00 / 0.55 / 0.57 / 0.00 |
| kerberos | 4 | 0.93 | 0.00 | 1.00 | 0.00 | 0.04 | 0.90 | 0.03 | 0.00 / 0.47 / 0.47 / 0.00 |
| kerberos | 6 | 0.95 | 0.00 | 1.00 | 0.00 | 0.05 | 0.90 | 0.05 | 0.00 / 0.57 / 0.60 / 0.00 |
| ldap | 2 | 0.49 | 0.00 | 0.68 | 0.00 | 0.57 | 0.15 | 0.54 | 0.00 / 0.63 / 0.58 / 0.04 |
| ldap | 3 | 0.38 | 0.35 | 0.42 | 0.35 | 0.35 | 0.50 | 0.35 | 0.00 / 0.66 / 0.60 / 0.13 |
| ldap | 4 | 0.26 | 0.55 | 0.30 | 0.55 | 0.24 | 0.65 | 0.24 | 0.00 / 0.66 / 0.59 / 0.17 |
| ldap | 6 | 0.25 | 0.60 | 0.27 | 0.60 | 0.21 | 0.70 | 0.21 | 0.00 / 0.67 / 0.60 / 0.02 |
| onc-rpc | 2 | 0.49 | 0.00 | 1.00 | 0.00 | 0.32 | 0.25 | 0.31 | 0.00 / 0.32 / 0.21 / 0.02 |
| onc-rpc | 3 | 0.61 | 0.00 | 1.00 | 0.00 | 0.24 | 0.40 | 0.24 | 0.00 / 0.34 / 0.23 / 0.02 |
| onc-rpc | 4 | 0.87 | 0.00 | 1.00 | 0.00 | 0.07 | 0.80 | 0.07 | 0.00 / 0.37 / 0.30 / 0.02 |
| onc-rpc | 6 | 1.00 | 0.00 | 1.00 | 0.00 | 0.00 | 1.00 | 0.00 | - / - / - / - |
| rdp | 2 | 0.48 | 0.00 | 0.87 | 0.00 | 0.71 | 0.05 | 0.61 | 0.00 / 0.49 / 0.24 / 0.19 |
| rdp | 3 | 0.58 | 0.00 | 0.89 | 0.00 | 0.77 | 0.05 | 0.65 | 0.00 / 0.50 / 0.20 / 0.18 |
| rdp | 4 | 0.70 | 0.00 | 0.92 | 0.00 | 0.60 | 0.25 | 0.52 | 0.00 / 0.52 / 0.22 / 0.17 |
| rdp | 6 | 0.82 | 0.00 | 0.92 | 0.00 | 0.48 | 0.40 | 0.46 | 0.00 / 0.54 / 0.23 / 0.22 |
| smb1 | 2 | 0.81 | 0.00 | 1.00 | 0.00 | 1.00 | 0.00 | 0.81 | 0.00 / 0.98 / 0.94 / 0.86 |
| smb1 | 3 | 0.82 | 0.00 | 1.00 | 0.00 | 1.00 | 0.00 | 0.86 | 0.00 / 0.98 / 0.94 / 0.86 |
| smb1 | 4 | 0.89 | 0.00 | 1.00 | 0.00 | 1.00 | 0.00 | 0.89 | 0.00 / 0.98 / 0.94 / 0.86 |
| smb1 | 6 | 0.96 | 0.00 | 1.00 | 0.00 | 1.00 | 0.00 | 0.96 | 0.00 / 0.98 / 0.94 / 0.86 |
| smb2 | 2 | 0.66 | 0.00 | 1.00 | 0.00 | 1.00 | 0.00 | 0.69 | 0.00 / 0.97 / 0.96 / 0.91 |
| smb2 | 3 | 0.83 | 0.00 | 1.00 | 0.00 | 1.00 | 0.00 | 0.85 | 0.00 / 0.97 / 0.96 / 0.91 |
| smb2 | 4 | 0.95 | 0.00 | 1.00 | 0.00 | 1.00 | 0.00 | 0.97 | 0.00 / 0.97 / 0.96 / 0.91 |
| smb2 | 6 | 1.00 | 0.00 | 1.00 | 0.00 | 1.00 | 0.00 | 1.00 | 0.00 / 0.97 / 0.96 / 0.91 |

Columns: v2c = the frozen scratch learner (all identical positions constant, uniform certificate only); oracle (unif) and oracle (unif+freq) as defined above; A0-first = lowest-offset hand rule under both certificates. "-" = no certified template (onc-rpc n = 6, oracle abstains in 100%). v2c share of templates that would also pass the frequency certificate: giop 1.0 at all n; kerberos .65/.45/.10/.10; ldap .85/.50/.35/.30; onc-rpc .75/.60/.20/.00; rdp .95/.95/.75/.60; smb1 and smb2 1.0 (n = 2, 3, 4, 6). It equals 1 - abstention(unif+freq) for the oracle, as it must.

## What the numbers say

1. **Under the uniform-null certificate alone the template class has large headroom at small n.** Oracle vs v2c recall at n = 2: kerberos 1.00 vs .54, onc-rpc 1.00 vs .49, giop .78 vs .35, rdp .87 vs .48, smb2 1.00 vs .66, smb1 1.00 vs .81. This is the room the T-3 idea (choose the right few constants) was aiming at. It is also the room that the minimal, three-byte templates buy at the price of permissiveness (point 4).
2. **Adding the frequency-null certificate removes most of it where the first 24 bytes are low-entropy.** Oracle recall under unif+freq: kerberos .37/.25/.04/.05 (abstention .35/.55/.90/.90), onc-rpc .32/.24/.07/.00 (.25/.40/.80/1.00), ldap .57/.35/.24/.21 (.15/.50/.65/.70), rdp .71/.77/.60/.48 (.05/.05/.25/.40). giop, smb1 and smb2 are unaffected (abstention 0). So for four of seven families the binding limit is the representation (first 24 bytes, constants only) together with the certificate, not which constants are chosen; a KB ranking cannot change abstention.
3. **Abstention grows with n in the families where it binds.** More samples make fewer positions identical, and the remaining identical bytes are common ones (0x00, low ASCII) that carry little frequency-null information. That is why more data lowers the structural cap here (kerberos .65 -> .10 certifiable from n = 2 to 6).
4. **Look-alike acceptance is high, but read it with the window limit.** Certified oracle templates accept 0% of other-cluster fixtures in every family except the smb pair under the uniform-only oracle (19-20%, which is the SMB1/SMB2 cluster boundary artefact: same magic prefix). They accept 47-98% of single-byte mutations of the family's own messages. **Caveat found while writing this:** my mutations hit any byte of the message, but templates see only the first 24 bytes, and 80% (kerberos), 82% (smb1), 87% (smb2), 53% (ldap), 37% (onc-rpc), 24% (giop), 19% (rdp) of message bytes lie outside that window. So much of this acceptance is the window, not permissiveness of the constants. The STAGE_B_RESULT.md sentence that minimal templates "accept most single-byte-mutated own messages" holds as a count but overstates the permissiveness reading for smb1, smb2, kerberos and ldap. A mutation restricted to the window would be the fair test; the untouched F-5 set (falsifier) is the real gate. All recall figures remain "gate pending".
5. **Where there is headroom under both certificates, it is small and in few families:** rdp (oracle .71/.77/.60/.48 vs A0-first .61/.65/.52/.46) and ldap at n = 2 (.57 vs .54). Elsewhere the oracle equals the hand rule (giop, smb1, smb2) or sits near zero because it abstains (kerberos, onc-rpc).

## Reading for the review

- Consistent with the coordinator's hypothesis: for kerberos, onc-rpc and ldap the cap is certification of a constants-only first-24-byte template against a non-uniform null; for giop and the smb pair the learner already reaches the oracle, so knowledge cannot add recall there either. Only rdp (and ldap at n = 2) show a gap that a better prior could close, about 0.05-0.15 recall.
- The two certificates disagree strongly about what a good template is: uniform-only rewards three constants that are common bytes; frequency-null forces more constants than the sample can supply. Which one is the right specificity measure is a design question for the falsifier (F-1, F-11 C1), not a learner question.
- Limits: fixtures are mutations of few seeds (fixture-habit leakage, L-X-05), 11 messages per family, one window of 24 bytes, oracle independence approximation, tuning half only (reporting half untouched), and the frequency table pools fixture bytes, not real traffic.
