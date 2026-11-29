# NTP structural oracle v1, frozen

`ntp_structural_oracle_v1.py` sha256 `0a6e7f341b4429d922b676d30e71b9ead54d1b6192976984894ac156584ea209`. Custody: convention only. ESTIMATED, empirical.

Decisions (Lee, 2026-11-29 04:16 UTC, on the D1 to D4 card): D1 no extension fields (48, 68 and 72 only); D2 valid server, symmetric and broadcast packets (modes 1, 2, 4, 5) are neutral; D3 poll 0 to 17; D4 an IKE and a STUN oracle, frozen before their arms run (not part of this freeze).

Written from RFC 5905 section 7.3 only. No candidate, no case of the old hidden companion and no run result was looked at while writing it; it is unchanged from the draft except the header, the length rule text and the file name. Self-test: `python3 ntp_structural_oracle_v1.py --self-test` prints `ntp_structural_oracle_v1 self-test ok`. Any change is a new version with a new freeze; none is allowed after a candidate has been run against a companion labelled by it.

The fresh hidden companion is not built yet. Its generator and the verifier v5 come in the next PR; the seed is created after this freeze is merged.
