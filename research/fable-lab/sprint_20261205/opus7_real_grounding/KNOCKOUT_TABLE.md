# Open EDv0 dev knockouts: exact edits, mechanism, covering operator, minimal generic edit (Opus 7, 5 Dec 2026)
Sources are open dev records only (paths relative to repo root). No Go source in this container: where the exact text is
not in an open record, the row says so. Abbreviations: R = research/rnd/candidate_expansion/RESULTS.md,
A = research/rnd/astra_apply/RESULTS.md, P = research/rnd/astra_apply/RESULTS_PROPOSALS_7357062198.md,
K = research/evo/edv0/dev_gaps/KNOCKOUTS.md, KP = research/evo/edv0/dev_gaps/knockouts.py, LM = research/evo/edv0/dev_gaps/len_mutate.py.

## Generic typed edit grammar G (one edit, no mechanism-specific operator)
- RL-int(site, K'): replace one integer literal of a comparison by K' from F = int library L (679 values, P:13,21) U probe-observed values X (and X+-1).
- RL-str(site, S'): replace one string literal by S' from the tree's string literals U supplied labels.
- IC(term t, v): insert conjunct/disjunct = copy of a sibling comparison term t with its literal replaced by v in F (two-step = dup + RL).
- IS(template T, fillers): insert a statement that is an instance of a template anti-unified from >= 2 existing statements of the tree, holes filled by in-scope identifiers / literals / labels.
- (also in G, unused by these 8: DS delete statement, RO replace operator, RI replace identifier by in-scope identifier, SC swap call target, MV move statement.)

## Table
| id (scorecard) | file / site | before (knocked-out) -> after (true) | mechanism class | covering hand-written operator | minimal G edit | sources |
|---|---|---|---|---|---|---|
| ko-tplink (S1) | go/internal/protocols/framed/kasa.go | `` (deleted) -> `func init() { datagramValidators["tplink-smarthome"] = kasaDatagram }` | missing registration | operators.library_register (1 candidate on the KO tree) | IS(T = `func init() { TABLE[S] = F }`, TABLE=datagramValidators, S=supplied label, F=the one orphan) | KP:14-17; K:7,50; R:75 |
| ko-lifx (S1) | go/internal/protocols/framed/datagram_wire.go, lifxDatagram | `if len(data) < 37 {` -> `if len(data) < 36 {` (message string still says "requires 36 bytes") | over-strict lower bound | threshold_search (tight = 36, 1st of 9); before: M2 bound or one_atom_replace with knowledge value 36 | RL-int(`len(data) < K`, 36) | KP:18-21; K:8,51; R:15 |
| ko-tacacs (S1) | go/internal/protocols/framed/sessions.go, NewTACACS | `if h[0] != 0xc0 {` -> `if h[0] != 0xc0 && h[0] != 0xc1 {` | dropped accepted value (version set) | threshold_search value_set (1st of 1); before: M2 disjunct with traffic value 0xc1 | IC(t=`h[0] != 0xc0`, v=0xc1) | KP:22-25; K:9,52; R:16 |
| ko-rip-version (S2-a) | RIP parser (file not in open records) | `version != 2` -> `(version != 1 && version != 2)` inside `!ok || ...` | dropped accepted value | threshold_search value_set + --probe-triage (1st of 1) | IC(t=`version != 2`, v=1) | R:17,47; test toy research/evo/edv0/tests/test_threshold.py:21-29,113 |
| ko-rpc-opaque-bound (S2-b) | ONC RPC opaque_auth length guard (exact text NOT in open records) | tightened upper bound on an opaque length -> true bound (value not recorded) | over-strict upper bound, unobservable on parity traffic | threshold_search on len_mutate traffic: admitted TIGHT bound (false under criterion v2) | RL-int(guard, K_true) | LM:5-6; R:18,48,57-64,90 |
| dk3 gap A (S3-A) | [redacted-dk3]:[redacted-dk3-const] ([redacted-dk3], range [redacted-dk3-const]-[redacted-dk3-const]) | `len(data) != [redacted-dk3-const]` -> `len(data) != [redacted-dk3-const]` | wrong equality constant | threshold_search (probe: library 679 -> {[redacted-dk3-const]}) | RL-int(`len(data) != K`, [redacted-dk3-const]) | A:30; P:15-21; R:45,91 |
| dk3 gap B (S3-B) | [redacted-dk3]:[redacted-dk3-const] ([redacted-dk3], range [redacted-dk3-const]-[redacted-dk3-const]) | `len(line)+2 > [redacted-dk3-const]` -> `len(line)+2 > [redacted-dk3-const]` | over-strict upper bound | threshold_search: admitted TIGHT 249 (false); [redacted-dk3-const] would be position 7 | RL-int(`len(line)+2 > K`, [redacted-dk3-const]) | A:47-53; P:18-22,64-68; R:46,92 |
| dk4 ko-[redacted-dk3-const] (S4-1) | a dispatcher (exact text NOT in open records) | `return "F_wrong"` -> `return "F_gap"` | wrong route (dispatcher returns wrong family) | route_search (3rd route proposal; 5 built, 12 checks) | RL-str(`return "..."`, supplied label) | R:49,67-74,93 |
| toy (tests) | test_route.py:15-20 | `return "alpha" // knocked out: should name beta` -> `return "beta"` | wrong route | route_search | RL-str | research/evo/edv0/tests/test_route.py:15-20,48-51 |
| toy (tests) | test_threshold.py:13-46 | lifx `< 37`, rip `version != 2`, tacacs `!= 0xc0`, rpc `n > 64` ("opaque_auth too long") | shapes of the dev knockouts | threshold_search | RL-int / IC | research/evo/edv0/tests/test_threshold.py:1-2,13-46 |

Every true fix of the 8 open dev knockouts is ONE edit of G (4 RL-int, 2 IC, 1 IS, 1 RL-str), given fillers from the
tree's literal library, the probe's observed values, and the supplied gap label. Status: EXPERIMENTALLY SUPPORTED on 6
rows with recorded text, CONJECTURED for S2-b and S4-1 (exact text not in the open records; class taken from R:48,67-69).
