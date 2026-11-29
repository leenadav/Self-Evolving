# Lab tools for active experimentation (M1/M2)

Approved by Lee 2026-11-29: querying loopback lab servers, and a second implementation (tshark) on loopback traffic only.

## mq.py: loopback membership-query harness
Starts one lab server (a scenario's own server command, in netns `lsrv`) and answers JSONL queries sent from netns `lcli`. Needs the lab host (`/tmp/lab`, not in this repository).

    python3 mq.py --server NTP/openntpd/ntpdig --budget 200 < queries.jsonl > answers.jsonl
    python3 mq.py --list

Query: `{"id":1,"port":123,"proto":"udp"|"tcp","payload_hex":"…","timeout":2,"max_replies":1}`; `{"restart":true}` gives a clean server state.
Answer: `ok`, `replies_hex`, `n_replies`, `ms`, `server_alive`, `n` (query count). Every query and answer is appended to `--log` for the query-count and provenance record. `--budget` caps queries.
Limits by construction: the worker refuses any destination except the lab server 10.77.0.1; no capture runs; sealed data is never involved.

## rlabel_rdiff.py: R-label and R-diff
`rlabel PCAP|DIR` returns the runner-manifest label (server and client lineage, app, version, transport). `rdiff PCAP` returns tshark 4.2.2 dissection per packet as JSON lines. Both refuse sealed paths and read files only.
