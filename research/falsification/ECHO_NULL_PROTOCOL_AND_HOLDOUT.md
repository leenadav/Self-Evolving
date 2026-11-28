# Traffic lab: held-out draw and the measured null for the echo atom (falsifier, registered before any lab traffic exists)

Context: Lee has no real-traffic access; the engineer builds a local lab (real implementations, both directions, full sessions). This document fixes, before generation, (1) which implementations are held out, (2) how held-out traffic reaches me without the engineer reading it, (3) the measured-null protocol and its thresholds. Not a certification claim; no contract check applied. The echo path stays "empirical, null measured under the lab's coverage", never mechanism-bound.

## 1. Held-out draw

Custody is by convention and hashes. The engineer must know the names of held-out implementations (to skip them in the open lab), but never sees their traffic.

**Commitments (published now).** Seed sha256 `2c6574dbb64e437350e3dd8928a6a32d8bb45b5cb31ffa07b0bc5577419b675d` (seed revealed with the non-target skip list, below). Sealing public key: `sealkey_pub.pem`, sha256 prefix `cb36c446b1e8ec6d` (key text at the end of this file). The private key stays with the falsifier.

**Lineage, not product.** A lineage is a code ancestry (forks, ports and rebrands are one lineage, e.g. ntp.org ntpd, ntpdate, sntp and ntpsec are one; Kamailio and OpenSIPS are one SER lineage). The held-out unit is the lineage, in both roles (client and server), so a held-out client is paired with open servers and the reverse.

**Target families: held out by name (my choice, not seeded; pools are small and known).**

| Family | Open lab (engineer may build, see, tune) | HELD OUT: build only through the sealed path |
|---|---|---|
| NTP | ntp.org lineage (ntpd, ntpdate, sntp, ntpsec), OpenNTPD, busybox ntpd, library clients (Python ntplib, Go beevik/ntp) | **chrony**, **systemd-timesyncd** |
| SIP | Asterisk (PJSIP and chan_sip), PJSIP/pjsua, Linphone (belle-sip), SIPp, library clients | **FreeSWITCH (Sofia-SIP)**, **baresip (re)**, **the SER lineage (Kamailio, OpenSIPS)** |
| RTCP | GStreamer rtpbin, ffmpeg libavformat, PJMEDIA, Asterisk res_rtp | **live555**, **Linphone mediastreamer** |
| DCE/RPC over UDP | the first two lineages the engineer can obtain (e.g. a DCE 1.2.2-derived or FreeDCE stack) | **every further lineage**; if only one lineage exists, nothing is held out and the engineer says so |

If an implementation cannot be built offline, the engineer reports it; I do not substitute silently.

**Non-target families: seeded rule.** The engineer publishes the pool (family, lineage, role, version) and its sha256 *before* generating. Then I reveal the seed and the skip list computed as: per family, lineages sorted by `sha256(seed || family || lineage)`; the lowest ceil(n/3) are held out. Additionally a family is held out entirely if the first byte of `sha256(seed || family)` is below 64 (about 25 %). Families with a single lineage follow the family rule only. Anyone can re-derive the list from the revealed seed.

**Sealed path for held-out sessions.** The lab script writes held-out sessions only through this pipeline, so the engineer never sees payloads (logs may show counts and sizes):
```
k=$(openssl rand -hex 32)
tar c <heldout_dir> | openssl enc -aes-256-cbc -pbkdf2 -pass pass:$k -out H.tar.enc
printf %s "$k" | openssl pkeyutl -encrypt -pubin -inkey sealkey_pub.pem -out H.key.enc
sha256sum H.tar.enc H.key.enc   # publish these two hashes; hand me the files
```
The engineer must not use held-out traffic to tune any rule, gate or threshold.

## 2. What is measured

Unit: a **session** = both directions of one flow, full length (not only first messages). Cluster: lineage x protocol family x role pair (L1 A-rules: own family excluded, global cluster map). Relation r with placement (offset a in client message, offset b in server message, width w; SIP: the Call-ID value). **Non-degenerate** event: the compared value has more than 2 distinct bytes, is not all-zero, and for NTP is not an all-zero transmit timestamp.

For each non-target lineage L and relation r, compute three numbers:

1. **Structural echo S(L, r).** Fraction of sessions in L whose *own* pair satisfies the relation (true pairs). A lineage that echoes by design (mirrored headers, copied IDs) has S near 1 for every session. S is a property of the implementation: it is 0 or about 1, and a handful of sessions decides it.
2. **Shared-value term C(L, r).** Collision rate among *cross-session* pairs (client message of session i, server message of session j, i != j) at the placement. This is chance equality caused by constants and low-entropy values shared across sessions (the term that makes 2^-w wrong).
3. **Random term.** The analytic 2^-w for values that are uniform (reported only where the value's observed entropy supports it), shown beside C(L, r), never added into S.

Per-message false-fire probability of the atom in L is bounded by `S(L, r) + C(L, r)`; they are reported and bounded separately because they scale differently.

## 3. Does session volume help?

- **Random / shared-value term: yes, quadratically.** With n sessions in a lineage there are n(n-1) cross-session pairs, so the collision rate is resolved to about 1/n^2 (birthday-style: zero collisions in n draws indicates a collision probability of order 6/n^2). Showing 2^-24 for this term needs about 6,000 sessions with distinct values across the lab, which loopback automation can reach. The rigorous bound uses disjoint pairs (rule of three on n/2 pairs); the birthday figure is reported as an estimate, not a bound. Within-lineage dependence (counters, time-seeded generators) makes values cluster, so the effective n is the number of distinct, non-adjacent values, and I report that count.
- **Structural term: no.** More sessions in a lineage do not help; the lineage is the unit, and an implementation either echoes at the placement or not. Only more **lineages** help, by rule of three: 0 structural echoes in k non-target lineages bounds the structural lineage mass by 3/k at 95 % (k = 40 gives 7.5 %). That cannot reach 1e-6; it is the P1 limit. The lab's job on the structural term is to find collisions and turn each into an enumerated exclusion or an extra conjunct (header grammar), not to prove a small mass.

## 4. Locked criteria (before data)

- Supply: at least 40 non-target lineages per relation (at least 10 of them in held-out), at least 30 sessions per lineage with at least 25 distinct non-adjacent values, both directions kept, full sessions. A relation below supply is INCONCLUSIVE, not passed.
- A structural echo in any non-target lineage (S above 0.05 with non-degenerate values) is a **finding**: the relation is not unique at that placement. The rule then needs a conjunct that excludes it, and I re-run with that lineage as dev, so the exclusion is not scored on the lineage it was fitted to.
- Bits credited to the echo atom = min(w-bits of the value's measured entropy, -log2 of the upper 95 % bound of C) and zero if any held-out non-target lineage has S above 0.05. 24.3 bits needs the bound on C at or under 2^-24.3 (6,000 distinct values) and zero structural echoes.
- Label on every statement: "empirical, null measured under the lab's coverage; mechanism-bound only for integrity checks". A lab of implementations I chose to include is not a sample of deployed traffic; this reaches ε only on the random term.
- NSDP is dropped (unverified layout, relation fires in 30 of 115 non-target test captures).

## 5. Sealing key (public)

```
-----BEGIN PUBLIC KEY-----
MIIBojANBgkqhkiG9w0BAQEFAAOCAY8AMIIBigKCAYEAyTG3Ba5xbz3PpyZUCBAD
VUYcWaETOYWbfk08K4rpbW0TJXpotyT3vLwa9ImOfK2sMjtG6g5+0P5sMXwu+7rO
hGmWBJ7RVivzIZiyzLFAKSnQU2cl9VMr6kTOpxSB6I/m9RtzorBaVrVjvFlCBqve
mu86MbxnVn39t3+CcYiO0JFR8AAGNF8nKEcEGcNySIzHLbB3IC78fOIasrA0Ss+t
C+UXpe88gPAl08mHReHGJVxsVWdYz32rdQ/fzoTJ+TiupTbL5BwWSsq+b5BNqHYH
tEPSILauQ40SxyxyC5iX2ahlWpPkiuiHIQofcEEeS93wBreGbhZwbPC0eTp2l66K
T46jPUyQfl/LUu0xxadpf0ICTKunu9pj/n+mn0jOmywT+8MJ7l2EAFJh1sHpGPUb
QJgDek6SkaQM8o4pQs/QcjDH1a610hFvrkLCf2J/gBsVe/i2MWabN1j8KNEV3kjE
MHf3YP+lajyARXh9eLt78pTA11DUTgfKbpGet4Z84SzJAgMBAAE=
-----END PUBLIC KEY-----
```
