# Option (b) materials: structural oracle and fresh-companion plan (oracle frozen v1, see ORACLE_V1_FREEZE.md; plan still a draft)

ESTIMATED, empirical; no contract check applied. Custody: convention only. Falsifier draft, prepared at the coordinator's request so it is ready if Lee picks option (b) of `theory/NTP_CRITERION_CHOICE_ANALYSIS.md`. **Nothing here is frozen or in force.** Written without looking at any candidate, at the 29 or 22 cases, or at the old companion's contents.

## 1. The oracle (`ntp_structural_oracle_v1.py`, self-test passes)
Derived from RFC 5905 section 7.3 alone. `classify(payload)` returns `valid_client`, `invalid` or `valid_other`. Scope: layouts of 48, 68 and 72 bytes.
- **Constrained:** version 1 to 4, mode 3 (client), stratum 0 to 16, poll 0 to 17 (signed), precision at most 0.
- **Free (the mask):** root delay, root dispersion, reference id, the four timestamps, and the MAC bytes. Any value keeps the class.
- **Invalid:** any other length, a truncation, mode 0, 6 or 7, version 0 or above 4, a reserved stratum, a poll or precision out of range.
- Free-field choices are the permissive reading of the RFC (a root delay of any size is a legal 16.16 value). A tighter reading would make the oracle depend on what real clients send, which is a sample, not the structure.

## 2. Decisions for Lee or the PI (needed before a freeze)
- **D1 scope.** Include RFC 7822 extension fields (lengths above 48 other than the MAC sizes)? Draft: no.
- **D2 neutral class.** A server, symmetric or broadcast packet (modes 1, 2, 4, 5) is valid NTP but not a client request. Draft: neutral (identifying it is neither a gain nor a violation). Alternative: a violation for a rule written only for clients.
- **D3 poll range.** 0 to 17 (draft) or 3 to 17 (the RFC's operating range; a first request with poll 0 would then be invalid).
- **D4 same principle for IKE and STUN** before their arms run, with its own oracle and mask.

## 3. Fresh hidden companion (built only after the decision and the oracle freeze)
1. **Order.** Lee picks (b), D1 to D4 are answered, the oracle is hash-frozen; only then is the generator run. The generator and its hash are committed; the seed is created after the freeze, held privately, and never shown to any builder.
2. **Contents (counts fixed in advance).** From public NTP client originals: (i) *valid-preserving* edits drawn from the mask (free-field overwrites, ASCII reference ids, timestamp flips; MAC contents): `valid_client` by the oracle, a detector must identify; (ii) *invalid* edits (mode, version, stratum, poll, precision, length change, truncation, appended bytes): the oracle says `invalid`, a detector must not identify; (iii) the unhinted capability block of valid originals; (iv) cross-family cases from the public originals of every other family (and lengths 48, 68 and 72 of non-NTP protocols): must stay unidentified. The oracle, not the byte-equal rule, labels each case.
3. **Single use.** One candidate run per build gate. If a candidate is run and the result is read, the companion counts as used for that candidate family; a rebuild needs a new seed and a new hash. The old companion (11,610 cases) becomes development data, shared with builders.
4. **New verifier (v5).** v4.2 plus: gain counts only for a case the oracle labels `valid_client`; a new identification of an `invalid` case rejects; neutral cases as D2. Everything else unchanged.
5. **Required controls before use (fixed now).** (a) Over-wide rule (any mode, any length): REJECT. (b) Constants-only rule with the oracle's checks: ACCEPT. (c) Exact-memoriser rule: accepted by the oracle test but still not credited beyond Layer C. (d) Wrong family, false-positive stubs, anchor-equivalent builds: unchanged results. (e) The 598 planted-defect mutants rerun: every mutant rejected by v4.2 for a reason other than a damaged-but-valid NTP message stays rejected; v5 may accept more only in that one class. (f) The v4.2 REJECT of cycle-1 candidates stays on record.
6. **Not changed.** E0/E1/E2, q_c, s_lo, the A6′.1 gate and the Layer C thresholds. Layer C still needs Lee's key.
7. **Cost.** Oracle and generator: small. A re-run of the sensitivity study (about 10 minutes of machine time). New freeze and a documented rebuild.

## 4. What I will not do
Look at a candidate's behaviour on the new companion before the freeze; edit the oracle after seeing candidate results; reuse the old companion as evidence; merge or freeze this draft without the decision.
