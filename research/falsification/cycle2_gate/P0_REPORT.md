# Cycle 2 P0: first-failure site on S_learn (falsifier)

ESTIMATED, empirical; no contract check applied. Engine D0 = frozen v2 build 352b00c (binary sha256 fa75138c0d17...; see pins).
S_learn = the 121 open strongSwan batch-2 sessions (manifest sha256 0d66188a9ba6258ec55f3ba1cb59aa86f0130a6eaebab632efcc013334806d04).
Only the port-500 datagrams reach ikev2Datagram: 80 datagrams (40 sessions, request and response), every one rejected by D0 with
r280 `IKE notification outside NAT-detection/cookie profile`.

First notify payload that D0 rejects, by an oracle independent of the engine (it re-implements the existing switch arms):
- type 16430 side request notify data length 0 payload no. 6: 40 datagrams
- type 16430 side response notify data length 0 payload no. 6: 40 datagrams

Result: first-failure type is 16430. P0 PASSES (type 16430).
Note: the engine reason string is identical at every notify, so the site is attributed by the oracle, not by the engine.
