# Cycle-1 K bundle and the proposer's gap localiser (K1), ready to hash at close-out

Author: Engineer, for the proposer side (PI D-054; `contracts/falsification/PREREG_CYCLE2_3_JOINT.md` §10 and §11; `theory/CYCLE2_K_BUNDLE_AND_HEADROOM.md` §3 and §6). Status: **draft for the close-out. Not yet hashed into the record.** `MANIFEST.json` is written by `make_manifest.py`. The bundle hash is the sha256 of the canonical manifest. Today it is `cf788b92…12d70`, but it changes once the harness costs are filled in, so the final hash is the one taken at close.

## What cycle 1 actually produced

| Item | Content | Real content? |
|---|---|---|
| K1 | `k1/gap_localiser.py` and its output on S_learn | **Yes, but built at the close-out, not during cycle 1.** In cycle 1 the NTP gap was localised by hand, by reading reasons and measuring on the public cases. This tool automates that work and extends it to every family. |
| K2 | the localisation order and the counts that decided it | Small. It was learned on a dispatch gap, and IKEv2 is a parser/profile gap. |
| K3 | template heuristics: exact constants rather than masks, `len_in` as a set, a loose positive control beside every rule | Small, and for datagram constants rules only. |
| K4 | queries, timings and resource ratios | Partial. There is **no verifier run on the authoritative NTP binaries yet**. |
| K5 | rule-level and mechanism-level failures and their fixes | Real for the mechanism. Little at rule level. |

**Production cost.** Every item reads `PENDING harness log`. #88 §10 item 6 says the costs come from the harness's logs, not from the arm itself, so I did not fill them in. Each item does carry a git-timestamp proxy, labelled as such. K1's proxy is about 26 minutes of wall time (22:09 to 22:35 UTC) plus one 121-second run. Token counts are not available to me. The harness owner fills them in with `make_manifest.py --costs COSTS.json`.

## K1: what it does

`gap_localiser.py` uses two inputs only:
- **D0:** a rebuild of 352b00c, sha256 `d832e16c…`. This is not the verifier's pinned D0 binary.
- **S_learn:** the `sealed:false` rows of lab manifests 1–6, 8 and 8b. Manifest 7 is refused by name. That is 3,658 open sessions, and the manifest hashes are in the output.

For each session it runs `D0 analyze --json` twice, once unhinted and once with the family's hint, and records whether D0 identifies the manifest's family:
- **UDP:** the answer on the first datagram of each direction.
- **TCP:** the connection's final classification.

Each failure is localised to the D0 reason and to the source lines that emit it. Failures are clustered by (family, direction, mode, status, reason) and ranked by lineages, then sessions. A family that fails unhinted but passes with the hint has a **dispatch** gap. One that still fails with the hint has a **parser/profile** gap.

It refuses sealed, custody, held-out, handoff, baseline and annotation paths. It never reads the falsifier's first-failure recorder or anything the recorder produced. Python 3.9, stdlib, with a `--self-test`. The run took 121 s with 16 jobs.

**Checks against what is already known:**
- NTP client: 0 of 120 identified unhinted, 120 of 120 with the hint. That is a dispatch gap: 80 sessions get the QUIC-VN reason and 40 get no-dispatch. This agrees with D-049 and the B1/B2 audit.
- IKE: 0 of 221 client messages and 0 of 220 server messages are identified, with or without the hint, so it is a parser/profile gap. Ranked sites:
  - `framed/ikev2.go:198`, "Outside IKEv2 initial initiator header profile": server 140 sessions over 2 lineages, client 121.
  - `ikev2.go:280`, "IKE notification outside NAT-detection/cookie profile": server 80, client 60.
  - `ikev2.go:124`, "IKE encryption offer outside AES-CBC/GCM profile": client 40.

**Things found on the way (all on open data):**
- D0 misidentifies a few sessions unhinted: 6 STUN/TURN client messages as DHCPv4, and 1 OpenVPN and 1 Syslog message as other families. These are D0's own answers, so they set the zero-misidentification baseline.

**Limits:**
- A reason string is a proxy for a site. Two code paths that share a message are merged.
- The WebSocket hint makes D0 parse the HTTP upgrade as frames. Its "hinted" row is not meaningful.
- TCP is judged on the whole connection, not on one direction.
- How well K1 localises is checked by the falsifier against their independent recorder. A disagreement there is a K1 defect, not a gate failure.

## Not done here

- The predicted saving: the PI writes it from this manifest before cycle 2.
- The token and wall costs: these come from the harness logs.
- The close-out hash itself.
