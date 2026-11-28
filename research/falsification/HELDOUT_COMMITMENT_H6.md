# Commitment H-6 (hash only): larger negative corpus S6 from public captures, run under cgate-v2

Authority: Lee, 2026-11-28 (via coordinator): public Wireshark captures with unstated licences may be used, kept locally, only hashes committed. Captures are untrusted input. Nothing raw is committed. Published before any cgate-v2 number is computed on S6.

## Corpus
Source: wiki.wireshark.org SampleCaptures (the frame hash recorded in HELDOUT_COMMITMENT_4.md). Candidate set: all 653 unique links minus every link that belongs to an evaluated heading (the 40 H4 headings and the 8 fresh-slice headings), leaving 528 URLs. List sha256 5dc28510231696460b198c6ede2ab0fdb7ba1a222e191c0243f77adfda9a4084 (s6_urls.json). Retrieval registry (url, status, file sha256, message count; 258 usable captures, 175 without TCP/UDP flows, 82 unparsable or failed, 8 over 8 MB, 4 over 12 MB, 1 duplicate file) sha256 ca137019c3d3541b8ed24d666a88ffeb82d159a28660e62371d5560dae05e4b5.
Extraction as in H4: first in-order TCP message per side (c2s kept), first 2 client UDP datagrams per flow, cap 200 per file, within-file dedup on the first 64 bytes. Leak check: S rows identical (transport, first 64 bytes) to any H4 or fresh-slice test message are dropped (3 dropped). The 45 captures of the earlier H4 training pool are all contained in this set and were de-duplicated by file hash (the earlier pool is superseded).

| artefact | sha256 |
|---|---|
| S6-file (unit = capture file; 1277 messages; TCP 167 units, UDP 114) | 5ddd8560663297f73be3efc246c978d9dd61478a5a56f5e9fbfb71081c5c6ffe |
| S6-cluster (unit = wiki heading cluster; each General/Unsorted file its own cluster; TCP 91, UDP 88) | c434c5fd71dd810478a9c853c5392ceecc74900cc3577bd3b9b065e17625f6be |

Unit independence. A capture file is not an independent unit: 25 SIP captures are one protocol family. S6-cluster is the primary corpus (conservative); S6-file is secondary. General/Unsorted files are treated as separate clusters, which is optimistic; this is stated, not corrected.

## Frozen analysis plan (no gate edit; frozen cgate-v2 build 0bfb334a...917c; frozen specc)
1. Compile the converted H-2 description (fb25535f..., from f7aae570...) and the H4 minimal descriptions (68df4d28...) with `specc --gate v2` on S6-cluster and on S6-file. Report tier counts, verified rules, and the per-rule table.
2. Scaling: subsample S6-cluster deterministically (clusters ordered by sha256 of the cluster id) to N = 20, 40, 72 and all, per transport; report verified rules at each N. This is the independent cross-check of the E0 census (C-only = verified and listed in a_inexpressible).
3. Controls, run at each N: a planted 36-byte random constant must be verified, a planted 16-byte constant must reach the tier the formula predicts, a planted framing rule must be rejected at both tiers. If a control fails, no number is shown.
4. Matches of the verified oracle rules on the H4 messages (2551c5b8...). This is the third use of those messages and is labelled non-blind, no new-look credit. No fresh positives exist in this commitment; a recall or G-V2 claim is not made.
5. Segmentation 1, 7 and random; all 19 variants as before.
Anything else (H-N3 calibration, a fresh held-out) needs its own commitment.
