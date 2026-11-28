# Detection audit, lab batches 1 and 2, open lineages (falsifier)

Engine: protocol-detector frozen v2 build at 352b00c, built from a clean worktree with go1.27.4, `-trimpath -buildvcs=false`, `GOFLAGS=-mod=vendor`, `GOPROXY=off`; binary sha256 `fa75138c9d17d7472f24cbcfa74f0a8c60bf4f67de1ebade0c980f640888fc48`. I did not compare it with the engineer's own binary. Corpus: the open pcaps of batch 1 (manifest sha256 ddd10229…) and batch 2 (manifest sha256 f6a631c8…), one session per file, 1,038 pcaps. Mapping: `LAB_LABEL_MAPPING.json`, sha256 6af914ae…. Command per pcap: `protodetect analyze --sessions --json FILE`, no hint (the default). Sealed lineages were not touched and no held-out run has been made. No contract check applied. This is the engine's behaviour on the lab's coverage, not a deployment rate.

## What is and is not scored
- Whole-session verdicts only. The first-message-only variant of DETECTION_AUDIT_PREREG is not run yet.
- The claim set is the **both-direction** subset (packets in both directions > 0). One-sided stubs (60 DTLS client-only sessions, 28+ OpenVPN, and others) are excluded from the counts below.
- Each family has one or two lineages. A cluster bootstrap over lineages is not meaningful at this size, so **no interval is given**; the counts are exact for these files and say nothing about other lineages.
- RTMP is OOV (no engine profile): 80 both-direction sessions scored OOV, with no engine label on any of them. 40 librtmp sessions (3 client packets, 1 server) produced no session record at all (NO-RECORD) and are not scored.

## Results (CORRECT / total per direction; WRONG = 0 in every row)
| Family (both-direction sessions) | P-client | P-server | Engine reason for the misses |
|---|---|---|---|
| QUIC (160) | 160 / 160 | 160 / 160 | none |
| WireGuard (40) | 40 / 40 | 40 / 40 | none |
| DTLS (111; gnutls and OpenSSL servers) | 111 / 111 | 108 / 111 | 3 server messages with no code recorded |
| OpenVPN over TCP (172) | 77 / 172 | 24 / 172 | client 95 abstain, server 148 abstain |
| OpenVPN over UDP (74) | 57 / 74 | 2 / 74 | by variant: plain client 41 of 41 and server 1 of 41; tls-auth client 16 and server 1 of 16; tls-crypt 0 of 17 in both directions |
| IKE, strongSwan (120) | 0 / 120 | 0 / 120 | profile-unsupported and no-dispatch; unchanged with `--udp-hint ikev2` (0 / 121 client, 0 / 120 server) |
| NTP, ntpsec server with ntpdate, ntpdig and python-ntplib clients (60) | 0 / 60 | 0 / 60 | no-dispatch (client first byte 0xe3 is read as a malformed QUIC Version Negotiation); with `--udp-hint ntp` the engine identifies **all 120 client and 60 server messages as `ntp/4`** |

Precision: no WRONG verdict in 1,038 files; every miss is an abstain. Selective error is therefore 0 on this set; recall is the problem.

## Findings
1. **NTP is dispatch-gated, not mis-parsed.** The NTP profile runs only with a caller hint; the unhinted default never reaches it. On a real NTP request the dispatcher instead commits to a QUIC reading and reports MALFORMED. Recall without the hint is 0 of 60. Whether a production deployment supplies a port hint is outside this lab.
2. **IKEv2: 0 of 120 even with the hint.** On a 30-session sample the engine's own reasons are "Outside IKEv2 initial initiator header profile" on port 4500 messages and "IKE notification outside NAT-detection/cookie profile" on port 500. I read that as grammar-gap against the lab's strongSwan sequence (NAT-T moves traffic to port 4500 after the first exchange). I did not confirm with the engineer what the first datagram of each pcap is, so I cannot say if the unmatched message is IKE_SA_INIT or a later one.
3. **OpenVPN server first message is not identified (2 of 74 over UDP, 24 of 172 over TCP).** tls-crypt is not identified at all, as expected for an encrypted control channel; tls-auth and plain still miss the server side.
4. **Hint dependence for OpenVPN over UDP.** Hinted (`--udp-hint openvpn`): client 82 of 127, server 2 of 74 (all UDP sessions including one-sided ones), so the hint recovers little beyond the unhinted figure.
5. QUIC, WireGuard and DTLS are fully identified on this set, including DTLS from GnuTLS and OpenSSL.

## Corrections and disclosures
- **Mapping gap found after the first run:** the engine emits versioned labels (`ntp/4`). My mapping did not say how to compare them. I scored by the part before `/` and I say here that I found this from the output. It changes no unhinted result (no versioned label occurred in the unhinted run); it matters for the hinted NTP diagnostic only. The mapping file is unchanged; treat the rule as part of the scoring script.
- **Scoring bug fixed before reporting:** my first aggregation overwrote counts when a lineage had both-direction and one-sided sessions. I recomputed from the raw per-file records; the numbers above are from that recomputation.
- The hinted runs are a diagnostic and are not a second audit.

## Next
First-message-only variant; the same run on the breadth batch (non-target lineages: precision and misidentification), the OpenVPN variant breakdown on TCP, the engineer's first-datagram check for IKE, and the H run (once per engine version) after the sealed pipeline.
