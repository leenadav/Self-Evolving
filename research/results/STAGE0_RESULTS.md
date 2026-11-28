# Stage 0 results: coverage of the signature landing format (unmodified engine, variant A)

Sonnet 3, 2026-11-28. Engine: `protocol-detector` `352b00c`, unmodified (analysis ran in a scratch copy with only
test files added). Pre-registration, frame and decision rule: `research/experiments/stage0/PREREGISTRATION.md`
(committed in `e2996fc`, before any reach measurement). Data: `stage0_results.json` (per protocol),
`stage0_reach.jsonl.gz` (per flow and direction), `stage0_split_by_transport.json`.

## Result

| Target set | n protocols | reach (>= 50 % of flows hit the unknown path) | covered = reach and expressible | 95 % exact interval | flow-weighted |
|---|---:|---|---|---|---:|
| **T_strict (primary)** | 52 | 40 (76.9 %) | **17 (32.7 %)** | **20.3 % to 47.1 %** | 4.1 % |
| T_broad (sensitivity) | 110 | 91 (82.7 %) | 40 (36.4 %) | 27.4 % to 46.1 % | 20.4 % |

**G0 passes.** The point estimate (32.7 %) and the interval's lower bound (20.3 %) are both above the 10 % stop
threshold. The prior "coverage at least 30 %" (0.3) is met on the point estimate, but the interval straddles 30 %.
By transport (units = protocol x transport with at least 2 flows; same rules): **TCP 6 of 21 (28.6 %, 11.3 % to 52.2 %)**,
**UDP 13 of 31 (41.9 %, 24.5 % to 60.9 %)**. Literal-only coverage equals the combined figure on T_strict (the length
rule added nothing); allowing either direction instead of the best one gives 19 of 52 (36.5 %).

## What this does and does not say

- It is a measurement of **reach and a necessary condition for expressibility**, with no learning and **no specificity
  test**: a protocol counted as covered has some 7-byte string common to at least 80 % of its reaching first messages,
  but that string may also occur in other traffic, and for many protocols it comes from one capture file with 3 to 12
  distinct messages (it can be a header, address or session constant). Treat 32.7 % as an **upper bound** on usable
  signature coverage.
- **Flow weight is very different from protocol count.** Flow-weighted coverage is 4.1 %: the high-volume protocols are
  not covered (Gnutella 631 flows, Service Location Protocol 622, DNScrypt 236, Ethereum 71, TriStation 11). Reasons:
  text framing (Gnutella TCP, Zabbix, FIX, Elasticsearch, Munin: routed to the `text` parser, never reach signatures);
  UDP messages without a 7-byte constant run (SLP, RMCP, TriStation, GLBP, SOMEIP); UDP messages the engine rejects as
  `malformed` rather than `unknown` (Teredo, UFTP, WSD).
- **Strata of the T_strict first messages:** `udp-unknown` 1472, `udp-malformed` 48, `udp-validated` 338, `tcp-unknown` 161,
  `tcp-text` 214, `tcp-named` 32. Of the 407 TCP first messages, 214 (53 %) go to the text route, 32 (8 %) to a named family and 161 (40 %) to `Unknown`.
- **Open-set false identifications on independently labelled traffic.** 227 of the 1822 DPI-labelled flows of
  unimplemented (STRICT-class) protocols are **identified by the engine as some implemented family**: 337 UDP messages of
  DNScrypt are validated as DNS, plus a handful of TCP messages (ISO9506-1-MMS, S7CommPlus, SMPP, Usenet, MELSEC). These
  labels are nDPI's and I did not verify them by hand, so some may be nDPI errors or genuine DNS on that port. This is
  the first measurement of open-set behaviour outside the engine authors' fixtures. It contradicts the earlier
  throw-away "0 misidentified of 906" (which held a family out at the router on the engine's own fixtures).
- **Sanity check passed:** among 4769 first messages of implemented-class flows that the engine identifies by profile,
  **0** reach the signature path (as P-ORD predicts). 673 implemented-class messages that the engine does not identify
  (server direction, truncated or mislabelled) do reach it.

## Weaknesses of the frame (stated in advance, still true)
Most protocols come from one capture file (11 of 52 from two or more; 3 of those 11 covered, so no cross-capture
generalisation can be claimed); nDPI labels are not ground truth; the frame is what nDPI's authors chose to test;
flows from the 9 files the engine's decoders reject (unsupported link types, odd pcap versions, fuzz files) and non-IPv4 traffic are not in it. Direction choice for expressibility (best direction of the
protocol) is my reading of the pre-registered text, which does not say; the any-direction variant is reported above.
