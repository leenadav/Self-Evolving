# Traffic lab (engineer): pool of non-target implementations

`POOL.json` is the non-target pool (family, lineage, role, version) of the lab, published with its sha256 before any non-target traffic is generated,
as `ECHO_NULL_PROTOCOL_AND_HOLDOUT.md` requires. The falsifier derives the skip list (held-out lineages and families) from it and its seed. An entry that
cannot be built is reported as "not built" and never replaced; nothing is added after the skip list is revealed. Target families (NTP, SIP, RTCP, DCE/RPC-UDP and the widened
echo set) follow the falsifier's own draw and are not in this pool.
`build_pool.py` regenerates it. Bytes are never in the repo: sessions go to `/mnt/project-files/e1_corpus/traffic_lab/` (one pcap per session, manifest of ground truth from the
runner: app, lineage, version, role, transport, packet and byte counts per direction); held-out lineages only through the encrypt-to-falsifier pipeline.
