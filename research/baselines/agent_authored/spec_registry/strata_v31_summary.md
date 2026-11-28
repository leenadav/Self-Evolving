# Per-stratum distinct designs, registry v3.1 (independently agent-authored)
Rule: STRATA_COLLAPSE_METHOD.md (a3111fe0..., registered before counting). Raw: strata_v31_counts.json. Builder: build_strata_v31.py.

| Stratum | before collapse | after collapse | after, carriers excluded |
|---|---|---|---|
| UDP | 547 | 532 | 520 |
| TCP | 500 | 495 | 485 |
| SCTP | 40 | 40 | 36 |
| unknown (Zeek-only, no transport evidence) | 19 | 18 | 18 |
| union | 892 | 868 | 853 |

192 designs are in both UDP and TCP, 201 in more than one stratum, so strata sum to more than the union.
37 families collapsed; the rule removes 24 of 892. Notes: the rule strips a glued version suffix, so dhcpv6 folds into dhcp
(arguably a distinct design); gtp appears as one flow row only (gtpv2 is not a separate flow row in v3.1, so there was nothing to collapse).
Glued-prefix pairs the rule does NOT collapse (e.g. bittorrent/bittorrentdht, mysql/mysqlx, mqtt/mqttsn): 41 such names; a looser
rule would remove at most about 41 more. Lexical evidence only.
