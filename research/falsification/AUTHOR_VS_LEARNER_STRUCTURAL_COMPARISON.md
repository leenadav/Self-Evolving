# Author spec rules vs learner frozen rules (structural, open data)

Status: ESTIMATED, empirical, null measured under the lab's coverage; no contract check applied. Not a blind result.

Order of custody: learner rules.json (sha256 0ca00ef6728c89bbbfc8bac7afc6f32ac67af3844e0fc54fdcfa3c2a787c2c30) and report.json (1605a0b4…) were verified against the hashes on PR #89 before I opened the author's file (echo_spec_rules_agent.json, 1f2cc458…; README 60a559a3…). Both hashes match those in PR #84.

The learner's S_learn is the open lab data, so the learner has seen it. Agreement on open data is therefore not evidence of generalisation. The sealed H set is the blind test, run once per engine version after the lab run ends.

| Family | Author (13 spec-derived rules) | Learner (3 rules) | Structural comparison |
|---|---|---|---|
| NTP | NTP-1: c2s@40 to s2c@24, 8 B | rr/echo, same placement | Placement identical. Claimed strength differs: author assumes 32 bits; learner measured 1.54 bits (12 constants). The learner's figure is the one with data behind it; the author's is an assumption. |
| STUN | 4..20 echo | 4..20 echo | Same placement. Author targets classic RFC 3489 (no cookie); learner covers cookie plus txid at 0.57 bits (7 constants, 3 client lineages). The engine misses classic STUN 0/40 and the learner saw only 3 client lineages, so classic STUN is not covered by the learner. |
| DTLS cookie | none | s2c@28 to c2s@61 | Learner-only rule. |
| IKEv2 | 5 rules + 1 note | none (control failed) | Author only. |
| Memcached | 4 rules | none (10 pairs, 30 needed) | Author only. |

Reading: the two sources agree where they overlap (NTP, STUN placement). They differ in coverage, not in placement, and in how the strength is claimed (assumed vs measured). Neither source's rule has been tested on held-out traffic yet.

Next: sealed H run per engine version, scored with the frozen mapping. Custody is by convention only.
