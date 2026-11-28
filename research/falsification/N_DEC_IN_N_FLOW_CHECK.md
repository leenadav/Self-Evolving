# Is N_dec inside N_flow? (falsifier, R-5 against the v3.1 strata lists)

Inputs: `strata_v31_designs.json` (PR #86, head ac99522, sha256 789688ae… recomputed and matching; 520 UDP and 485 TCP design keys, 536 and 493 member names) and my R-5 per-file field extraction from the 660 Wireshark test captures (tshark PDML). A protocol counts as decided for a transport if some flow of that transport with packets in both directions carries a field of that protocol. This rebuild gives **150 UDP and 206 TCP** protocol names, one off from the 151 and 205 I reported earlier (a flow-key detail). Matching is by lower-cased name with separators removed, against the design keys and the member names; a prefix match (derivative) is counted separately. No contract check applied. ESTIMATED, not measured false-positive rates.

| Transport | Both-direction protocols | Exact name in the list | Prefix or derivative match | Non-flow names (icmp, ipv6, json, cbor, …) | Unmatched |
|---|---|---|---|---|---|
| UDP | 150 | 58 | 13 | 8 | 71 |
| TCP | 206 | 87 | 17 | 5 | 97 |

**Containment does not hold by name.** About half of R-5's decided protocols (71 of 150 UDP, 104 of 206 TCP) can be placed in the v3.1 lists by name or prefix.

What the unmatched ones are, from the first 50 of each list:
- **DCE/RPC and Microsoft RPC interfaces** (afs, butc, fldb, rs_*, epm, dtsprovider, drsuapi, eventlog, frsapi, …) and similar **sub-dissectors that ride a parent**: both lists carry `dcerpc`, so these collapse into one design. Collapsing would raise containment and lower N_dec at the same time.
- **Families with several protocol names** (gluster.*, glusterd.*, cip*, dect_*, bpv7 and bundle, giop-*), of which only some parents are in the lists; `cip` is in the UDP list, gluster is in neither.
- **Single designs I could not find in the lists**: dtls (UDP), afs, bacapp (TCP and UDP, while `bacnet` is listed), corosync_totemsrp, ams, daap, blip, among others. Some are probably registered by preference or heuristic, which the direct-registration rule excludes.
- Non-flow names (icmp, ipv6, json, cbor, conv, fake-field-wrapper), which are not designs.

## What this means for rev 3
- N_dec should be defined as **decided designs that are also in N_flow after the same collapse**, as I wrote in the rev 3 review; today the R-5 counts 151 and 205 overstate that number, probably by a factor of 1.5 to 2 before the dcerpc-style collapse and by less after it. I did not do the collapse of the unmatched names by hand.
- The mixture q_flow,up uses N_dec in a numerator against N_flow in the denominator, so a decided design outside N_flow would be counted in one and not the other; it should be dropped from N_dec, or added to N_flow.
- Registry side: at least dtls, gluster and afs are real flow-capable designs in the test captures that the lists do not carry. That suggests N_flow is an undercount on the Wireshark side too (a design with no direct port registration is not flow-capable under the lists' rule, but a capture shows it as a both-direction flow). Which definition wins is for the theorist and the registry author.

## Not done
The hand collapse of the unmatched names, and a check of the lists against nDPI, Zeek and Scapy names.
