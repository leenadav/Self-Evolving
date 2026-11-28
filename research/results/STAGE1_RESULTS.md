# Stage 1 results: safety differential (unmodified engine, variant A)

Sonnet 3, 2026-11-28. Engine `352b00c`; harness in a scratch copy (`research/experiments/stage1/harness/*.txt`:
`replay.go` gains `ForceRetain`, the rest are test files). Data: `stage1_replay_differential.json`,
`stage1_inner_phases.json`, `stage1_cost.json`.

## Method
Every frozen case (7474: 5297 stream, 1122 datagram, 1055 session) replayed with: **R_base** (original), **R_ret**
(`retain_contexts` forced), **S0** (empty set), **S1u** (never-matching `unknown-tcp` + `unknown-udp`), **S1f**
(never-matching rules on 9 family contexts), **S1all**, **S2** and **S2z** (the maximal set the loader admits of that
shape: 6 + 6 patterns `anchor.{0,4096}tail`, anchor `abcdefg` or seven zero bytes), **M** (a set that does match: seven zero
bytes on unknown TCP and UDP). Compared separately: per-event stream, final observation, final status, each metric.
Stream cases are split by the real router (`engine.Select` on the first 24 bytes) into *dispatched*, *dispatched by hint*
and *unknown-path*. Inner phases (parser-opened shifts, host-opened CONNECT shifts, decrypted plaintext) were tested
with 9 constructed scenarios x 7 sets (`stage1_inner_phases.json`).

## Results on the frozen cases
| Question | Result |
|---|---|
| `retain_contexts` alone (R_ret vs R_base) | **0 differences** in 7474 |
| Empty set S0 | **0 differences** in 7474 (so "a set that wants nothing" is free) |
| Dispatched streams (4218) and hinted (934), any never-matching or heavy set | **0 differences in events, in final observation, in final status** (36 comparison cells) |
| Same, metric `signature_candidates` under family sets (S1f, S1all) | differs in 168 of 4218 and 9 of 934: the evaluated-candidate counter. **Not in the pre-registered list (ii)**; benign but a real metric change |
| Datagrams (1122), never-matching or heavy sets | **0 differences** |
| Unknown-path streams (145), S1u | events 0, final 0 differences; `bytes_inspected` 53, `parser_calls` 77, `updates` 32, `signature_candidates` 145 |
| S2z (heavy, zeros anchor) | 2 of 145 unknown-path streams change final status to `budget_exhausted` ("Signature work budget exhausted"): allowed class (ii) |
| Session records, any non-empty set | all 1055 records gain a `signature_set` digest field; **no other difference** |
| M (matching set) | 37 of 145 unknown-path streams and 61 of 1122 datagrams change (by design); 0 of 5152 dispatched streams |

Pre-registered predictions: (i) dispatched traffic unchanged: held on the frozen corpus (prior 0.95); a never-matching set
changes intermediate events or `BytesInspected` on unknown prefixes (0.85): held through `BytesInspected` and the other
counters, but **0** event-stream differences (so the part of my reading that said intermediate events change is not
supported here); final-status-only comparison under S1 shows 0 changes (0.6): held.

## Multiple comparisons
The 36 cells "no event, final or final-status difference on dispatched or hinted streams, six sets" are deterministic
equalities over a finite corpus, so the only statistical question is how far the zero count generalises to inputs like
these. With Bonferroni over K = 36 and one-sided alpha = 0.05, the exact upper bound on the per-case difference rate is
`1 - (0.05/36)^(1/n)`: **0.16 % for n = 4218 dispatched streams**, **0.70 % for n = 934 hinted**; for datagrams (K = 12,
n = 1122) 0.49 %. Unadjusted n = 4218 would give 0.071 %. The frozen cases are mutations of seeds, not an iid sample, so
read these as bounds for exchangeable cases of this kind, not of live traffic. 3-sigma style agreement checks are not used.

## Inner phases: the dispatched-traffic claim fails
`decrypted_unknown_plaintext` (TLS ServerHello identified, then authenticated plaintext that no profile accepts):
without a set the flow ends `unknown / initial_message`; with a **never-matching** `unknown-tcp` set (S1u, S1all) it ends
**`identified` / `server_hello`**, with a different event stream. The set holds the inner unknown bytes until 2000 bytes
or the end, so no refining event reaches the outer observation. This is a verdict change on an outer flow that was
dispatched to the TLS parser, caused by a set that never matches. **H-T-10' (i) as worded ("every dispatched observation
is identical with and without any set") is refuted for decrypted inner phases.** Not found in the 7474 frozen cases because
decrypted plaintext is covered by separate goldens that I did not replay.
Matching sets change outer results by design: a CONNECT tunnel with unknown bytes inside goes from
`identified/tunnel_request` to `identified/<signature>/signature_match`; HTTP inside a CONNECT tunnel or decrypted HTTP
gets the signature name as the application. These are the intended "terminal match" effect but they **do change an outer
flow's identified application**, so promotion of any synthesised rule needs inner-phase regression cases.
Metrics also differ under never-matching sets in the CONNECT and Upgrade scenarios. Three wire STARTTLS/STLS scenarios
(POP3, SMTP) showed no difference, but I did not verify that the inner phase engaged in them: **unverified**.

## Cost of a set (this VM, local CPU, noisy)
| Workload | no set | S1 (1 never rule) | S2 (12 heavy TCP patterns, the loader's cap) |
|---|---:|---:|---:|
| dispatched HTTP flow | 6.1 us | 9.6 us (noise-level; no unknown path) | 5.6 us |
| benign unknown 64 B | 0.41 us, 2 allocs | 1.2 us, 9 allocs | 3.0 us, 9 allocs |
| unknown: anchor + 1500 B, one chunk | 0.87 us | 1.7 us | **1.19 s**, ends `budget_exhausted` |
| unknown: anchor then 200 one-byte updates | 0.63 us | 68 us | **55 ms**, `budget_exhausted` |
A maximal admissible set therefore lets a single attacker flow whose first bytes contain the anchor cost about **1.2 CPU
seconds** (about 10^6 times a benign unknown flow) before the engine abstains with `budget_exhausted`. That is the
engine's designed ceiling (SEC-SIG-1, about one second per direction), so it is bounded, not unbounded; but it
is a large amplification, and the benign-case cost of any set is 3 to 7 times the no-set cost. Frozen-case replay wall
time: 0.41 s (R_ret), 0.37 to 0.52 s for S1 and S2, 1.16 s for S2z.

## Gate G1
Not passed as stated in the proposal: "any difference on dispatched traffic is a defect to the engine lane". Differences on
dispatched traffic exist (inner-phase verdict change with a never-matching set; `signature_candidates` metric; record field).
I report them and make no recommendation to the engine lane without the PI.
