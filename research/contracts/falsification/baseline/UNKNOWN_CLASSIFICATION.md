# Proposed essential/incidental classification of the 489 frozen `unknown` stream answers (Falsifier)

Input: the Engineer's reason-code split (`research/contracts/baseline/UNKNOWN_SPLIT.md`: 16 ambiguous, 77 no-dispatch, 396 profile-unsupported). Method and rules: `unknown_classification.py` (this directory; standard library; reads `cases.json` read-only; deterministic; totals reproduce on `cases.json` at `352b00c`). Status: **PROPOSED. The rules are the Falsifier's judgement from reason sentences and case labels; no domain owner has reviewed them. Items marked U are where I am not confident and Lee should decide.**

## Principle

- **N (essential, protected):** identifying the input as a family would be a false positive or an arbitrary pick: ambiguity between profiles (EG-3), insufficient evidence in one message, invalid magic, framing or fixed version, spec-violating input, and mutated garbage. A candidate must not identify these as any family. It may keep `unknown`, `malformed`, `incomplete` or `budget_exhausted`.
- **I (incidental, unprotected):** a valid variant the engine documents as outside its profile. A better engine may lawfully identify it. These are the ones the architecture variants may legitimately turn into identifications, so freezing them would turn a limitation into a contract.
- **U (unsure):** treated as N until Lee decides, because the safe default is not to allow identification.

## Result (cases are not independent; a payload takes the most protective class of the cases that carry it)

| Class | Cases | Distinct payloads |
|---|---:|---:|
| N (protected) | 213 | 85 |
| I (unprotected) | 218 | 78 |
| U (protected pending Lee) | 58 | 30 |
| Total | 489 | 193 |

Seven payloads appeared under more than one label with different classes and took the most protective one. By the Engineer's three codes: all 16 `ambiguous` cases are N. `no-dispatch` (77): mutated variants are N, labels naming an invalid header field are N, `zmtp-v2` is I, the OpenVPN labels and bare family labels are U. `profile-unsupported` (396): mostly I (documented profile exclusions such as unsupported key-share groups, compression, authentication flavours, protocol levels), with N for invalid magic and fixed-field violations (FINS, SPICE, Bolt, X11, FastCGI, Diameter, S7, Kerberos pvno) and U for the cases below.

## Items for Lee (U: 58 cases, 30 payloads, 11 reason sentences; counts are those the script prints)

| Reason sentence (cases) | Question |
|---|---|
| X.224 request without TSAP parameters is outside the ISO-TSAP profile (17) | Is a bare X.224 request a valid ISO-TSAP/RDP opening that a better engine may identify, or too weak to identify? |
| Unsupported X.224 routing token or negotiation type (12); Unsupported X.224 confirm negotiation type (1) | Valid RDP variants (incidental) or invalid (protected)? |
| Prefix outside supported protocol families: bare family labels and OpenVPN (6) | Foreign traffic (should stay unknown) or a protocol a future detector may claim? |
| Unsupported RDP security offer flags (4) | Valid offer flags beyond the profile? |
| Retry group outside supported named groups (3) | Valid TLS HelloRetryRequest with a new group? |
| Memcached response status outside the known set (3) | Valid but unknown status or invalid? |
| OPC UA endpoint URL does not use the opc.tcp scheme (3) | Valid other scheme (incidental) or not OPC UA (protected)? |
| RESP first bulk string is not a supported command token (3) | Any array of bulk strings looks like RESP; identification may be a false positive |
| Nil DCE/RPC abstract syntax outside profile (3); bind_nak lists versions other than 5 (3) | Valid but exotic, or invalid? |

The 11 sentences sum to 58 cases (17+12+1+6+4+3+3+3+3+3+3 = 58). Until Lee decides, U stays protected. The cost of that default is bounded: 58 of 489 cases.

## Consequence for A1

A1 (v1.1) protects: (a) every anchor identification against a wrong relabel and against loss, (b) the N and U unknowns against any identification. The I unknowns carry no constraint, so a candidate that identifies them is not penalised by A1. It remains subject to A6 and A7 (false-positive and recall bounds on independent data).

## Limits

- Label-level rules are a heuristic. 'medium' and 'low' confidence entries (the `no-dispatch` label judgements, spec-violating input) should be spot-checked by someone who knows the protocols.
- The rules classify by reason sentence and label, not by decoding each payload.
- Stream cases only. Datagram and session `unknown` answers are not in this table.
