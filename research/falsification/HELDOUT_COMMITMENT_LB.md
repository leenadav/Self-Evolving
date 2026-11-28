# Commitment LB (hash only): loopback held-out cluster draw

Procedure: LOOPBACK_HELDOUT_PROTOCOL.md. Universe: `research/experiments/e1_inventory/inventory.csv` at cc73a92cfe0d2df4cf0700140eb12b04b0db60bb, sha256 2256f6cfa14a771cf1f3b425f80e88cc8f1624a4f02e34fddc7fc1fd0720fd91 (summary json 619806a4...f72). 58 unique clusters: TCP c2s 45, TCP s2c 41, UDP c2s 15. The universe is frozen at this commit; a later addition needs a new draw.

Seed: the commit SHA above (the commit that publishes the universe), not chosen by the falsifier. Rank: sha256(seed + cluster name), over the 58 unique clusters (a cluster is held out in every stratum at once, so client and server sides of one family never split). Greedy from the top until every stratum has at least ceil(0.4 x clusters) held out, and the same for clusters with a real session peer.

Result: F_V has 29 clusters (TCP c2s 24, TCP s2c 21, UDP c2s 6; real-session-peer clusters 22, 21, 6). F_S has 29 clusters (TCP c2s 21, TCP s2c 20, UDP c2s 9). Commitment to F_V: sha256(salt + "\n" + sorted F_V names joined by newline plus a final newline) = df44ff0ab4a7ff4f816b11efc4a34b55bfd62d4e0d83d8eb0298027e31e2e873; the 16-byte salt is private. F_S list (the released training clusters) sha256 e3e869335e05280359ea18662e026aa72e5c36a0aaf50df26b1bd892608adab9 (one name per line, sorted, final newline); it is published in the engineer-readable release note.

Custody: the F_V list, salt and any F_V bytes are in the falsifier workspace only. The F_V names are derivable by exclusion from the universe and the released F_S; this is accepted (names, not bytes, are shared). Convention only; no enforced store.
