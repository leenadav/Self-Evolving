# NTP constant sets N0/N1/N2: measured q_c and recall (open lab)

ESTIMATED, empirical, null measured under the lab's coverage; no contract check applied. No hold-out data used.

Subject: author's `ntp_constant_sets_rfc5905.json` sha256 33402071047d7516acf7f8d59fe7b6c229d2273d47765d07d142695a96c6d6eb (md 33772196…); both hashes verified before reading, copied to private custody. Predicates implemented by me from the atom table, as written, with the sets' own atom lists.

Pool for q_c: every UDP datagram of every open non-NTP lab session (manifest batches 1-6, open rows only; the 80 libreswan-initiator sessions are encrypted and excluded), by direction from the manifest `client_side`. Request atoms on client-to-server datagrams (n = 3,722), response atoms on server-to-client datagrams (n = 3,677). Upper limits are one-sided 95% Clopper-Pearson, datagram-level (datagrams within a session are dependent, so these are optimistic).

| set | direction | stated bits (independent-field null) | hits / pool | q point | q upper 95% | bits at upper limit |
|---|---|---|---|---|---|---|
| N0 | request | 7.91 | 31 / 3,722 | 8.3e-3 | 1.12e-2 | 6.5 |
| N0 | response | 8.09 | 2 / 3,677 | 5.4e-4 | 1.71e-3 | 9.2 |
| N1 | request | 12.82 | 31 / 3,722 | 8.3e-3 | 1.12e-2 | 6.5 |
| N1 | response | 18.79 | 1 / 3,677 | 2.7e-4 | 1.29e-3 | 9.6 |
| N2 | request | 17.39 | 0 / 3,722 | 0 | 8.0e-4 | 10.3 |
| N2 | response | 22.36 | 0 / 3,677 | 0 | 8.1e-4 | 10.3 |

Reading:
1. The pool cannot confirm bit counts above about 10.3 (zero hits at n = 3.7k). N1 and N2 stated bits of 13 to 22 are not testable here; only "no hit at 8e-4" is. The pool is dominated by QUIC (1,138 request datagrams), SNMP, STUN/TURN and DTLS.
2. All N0/N1 request hits (31) are QUIC datagrams of 1,200 or 1,280 bytes: N0/N1 accept any length of 48 or more that is divisible by 4, with no upper bound, so large QUIC Initials with matching header bits pass. At first-datagram level, 7 of 161 QUIC sessions. N0 and N1 request therefore do not meet "0 wrong family" on this pool; the stated 7.9 bits is not met (measured about 6.9 at the point estimate). N2's length atom (48, 68, 72) removes them. Response-side hits: 2 QUIC datagrams (N0), 1 (N1).
3. Measured against the null: N0 request is higher than the uniform null (8.3e-3 vs 4.2e-3), because real traffic is not uniform random (large datagrams with free header bits).

## Recall on open NTP lineages (requests and responses)

Open NTP set: one server lineage (ntpsec ntpd 1.2.2) and three client programs (ntpdate, ntpdig, python-ntplib): 120 sessions, 120 requests and 60 responses counted per direction. All three clients are SNTP-style.

| set | request recall | response recall |
|---|---|---|
| N0 | 120/120 | 60/60 |
| N1 | 120/120 | 60/60 |
| N2 | 0/120 | 0/60 |

N2 fails on every open NTP packet. Observed header values: requests poll 0, precision 0, length 48 (ntplib leap 0, the others leap 3); responses stratum 0 with leap 3, poll 0 (echoed), precision -23. So C-POLL-N2 (poll 4..17) and C-PREC-N2 (-30..-3) fail all 120 requests, and S-POLL-N2 (4..17) fails all 60 responses. This is exactly the SNTP caveat the author flagged on poll, plus precision 0 for SNTP clients, which the author's note does not mention. N2 fails the 90% recall requirement on the open lineages.

N1 passes recall because its poll bound is [0,17] and precision bound is <= 0; those two atoms are the ones that keep N1 usable for SNTP clients. They also are the atoms the open data exercises at their edges (poll 0, precision 0), so the pass is at the boundary.

## Limits
- One server lineage and three SNTP clients: recall is not evidence for ntpd-to-ntpd, chrony or Windows traffic. N2's practice atoms are exactly what this set cannot test.
- The responses are all unsynchronized (stratum 0, leap 3), so S-ROOT, S-TS-REF, S-TS-REC, S-REFID-SEC were not exercised on a synchronized reply.
- Dependence within sessions makes limits optimistic.
- The s_lo spec readings (about 30 at the NTP placement, mandatory per #96) are not done here.
