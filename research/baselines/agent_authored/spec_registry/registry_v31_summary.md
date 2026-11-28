# Registry v3.1 results (independently agent-authored, not human-authored)

Method: REGISTRY_METHOD_V3_1.md + addendum A (registered before counts). Sources pinned as in v3, plus Suricata 2dd24e78.
Output: protocol_registry_v31.json sha256 860a646e1ec0cfd6172948f8d55821ada0c3a4dc825611c3149b547c7380573a. Counts: registry_v31_counts.json.

| Distinct flow-capable protocols | v3 | v3.1 |
|---|---|---|
| flow-capable | 888 | 892 |
| with a relation | 43 | 68 |
| with a placed relation (offset known) | 9 | 27 |
| with a wire constant, strict (>=2 B memeql/compare/tag) | n/a (150 loose) | 217 |
| with any constant, loose | 150 | 332 |
| relation or strict constant | n/a | 255 |

- The 2,000 bar is not reached: 892 distinct flow-capable protocols. Suricata adds only 4 that no other source has;
  the heuristic lists add 0 (v3's Wireshark flow rule already counted heuristic registrations).
- Relations: Wireshark member keys +9, Zeek binpac/Spicy records +29 (28 placed), Suricata 5 (all placed), Scapy unchanged by count.
- Port inheritance: 229 -> 240 IANA entries. The alias-aware rule keeps domain->dns, snmptrap->snmp, bootps/bootpc->dhcp
  (3 by alias, 85 by name containment, 152 by v3 rule). hkp and radanhttp remain excluded; 32 still dropped by the >4 port rule.
- Snort: not added (no pinned source and extractor).
- Caveats: constants are lexical (a literal compared at a visible offset), not proof the constant is a wire-level protocol constant; relations
  are name-family key fields, not verified request/response pairs. Neither is a traffic measurement.
