# NTP constant sets: q_c by lineage cluster (companion to NTP_CONST_SETS_QC_RECALL.md)

ESTIMATED, empirical, null measured under the lab's coverage; no contract check applied. Same pool as the main document (open non-NTP UDP lab datagrams, by direction). A lineage here is a (family, server lineage, client lineage) triple.

Pool: request side 27 lineages across 12 families (CoAP 3, DHCP 2, DNS 2, DTLS 4, IKE 4, OpenVPN 1, QUIC 4, RTMP 1, SNMP 1, STUN/TURN 3, Syslog 1, WireGuard 1); response side 24 lineages. Lineages with few datagrams are listed in the counts below (RTMP 1 datagram, STUN/TURN smallest 27).

| set | direction | lineages in pool | lineages with a hit | hits per lineage (hits/datagrams) |
|---|---|---|---|---|
| N0 | request | 27 | 4 | QUIC aioquic-aioquic 5/313 (1.6%); aioquic-quic-go 8/261 (3.1%); quic-go-aioquic 11/290 (3.8%); quic-go-quic-go 7/274 (2.6%) |
| N1 | request | 27 | 4 | same four, same counts as N0 |
| N2 | request | 27 | 0 | none |
| N0 | response | 24 | 2 | QUIC aioquic-aioquic 1/278 (0.4%); aioquic-quic-go 1/304 (0.3%) |
| N1 | response | 24 | 1 | QUIC aioquic-quic-go 1/304 (0.3%) |
| N2 | response | 24 | 0 | none |

Reading:
1. All hits are in one family (QUIC), in all four of its lineage pairs. The four QUIC pairs are two code bases, so they are not four independent clusters. At family level the cluster rate is 1 of 12 families hit for N0/N1 request; 0 of 12 for N2.
2. With 27 lineages (12 families) and 0 hits for N2, a cluster-level one-sided 95% limit is about 1 − 0.05^(1/27) = 10.5% by lineage, or 22% by family (12). These limits are far looser than the datagram-level 8e-4 in the main document, which is the point of clustering: the pool cannot support an N2 claim near 1e-3 at cluster level.
3. The hit mechanism for N0/N1 is a length atom with no upper bound (QUIC datagrams of 1,200 and 1,280 bytes), so adding an upper length bound would remove these hits; the N2 length atom does, and N2 itself fails recall on the open NTP lineages.
