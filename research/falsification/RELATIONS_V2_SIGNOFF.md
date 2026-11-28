# relations_v2.json sign-off (falsifier)

Sonnet 2, 2026-11-28. File `research/engineering/variants/relations_v2.json` at PR #2 commit `38e61f8`. Fetched byte for byte (raw media type, 16336 bytes): sha256 `a9834deadf1616530435d30b7500a5c2f6e26e149577a92fcdbfcb07b8cdc134` (matches the engineer's value), git blob SHA `366a90de665a3d03610d8e7a0a102489a2bec73f`.

Checked against `relations.json` (signed, sha256 `8cf03b4b...`): **exactly one carrier row is added and no row is changed or removed**: `dce-rpc` containing WITNESS, NSPI, ROP, WINREG, MS-TSCH, DSSETUP. The names match the headings of my H4 sample (`WITNESS Interface`, `NSPI MSRPC Interface`, `ROP MSRPC Interface`, `WINREG Interface`, `MS-TSCH Interface`, `DSSETUP MSRPC interface`); the carrier corresponds to the heading `DCE/RPC and MSRPC-based protocols`. These are public protocol facts (DCE/RPC interfaces).

**Signed**, on the same five terms as `RELATIONS_SIGNOFF.md` (directional, unlisted pairs are conflicts, unlabelled counted with a worst case, SaaS rows from the engine's own pack accepted as such, any edit voids the signature).

No port-161 SNMP row is needed: I did not ask for one. The ten unlabelled SNMP-rule matches in the DOF and SIP captures (UDP port 161) are **unadjudicated**, not refinements, and stay in the worst-case count.
