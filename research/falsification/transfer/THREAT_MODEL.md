# Threat Model: experimental validity of the transfer comparison

Adversary = our own bias, not an attacker. Each leak is a way a scratch-vs-accumulated gap could be spurious.

| ID | Leak / confound | Mechanism | Control |
|---|---|---|---|
| T1 | LLM pretraining prior | Learner calls an LLM that already knows the target protocol | Held-out set is synthetic or private; closed-book probe attached to any public protocol; both arms use the identical model |
| T2 | Target in knowledge base | Target traces, parsers or fixtures reachable from K or the engine repo | Hash-based dedup of curriculum vs held-out; held-out stored outside the Engineer's workspace |
| T3 | Shared implementation | Curriculum and held-out use the same parser library or sample generator | A-priori family distance (E6); different implementations and generators |
| T4 | Evaluation criteria drift | Engineer tunes thresholds after seeing held-out results | Metrics and thresholds pre-registered before any run; Falsifier controls held-out and holds the only copy |
| T5 | Selection of curriculum order | Curriculum chosen to flatter the target | Randomized orders, k>=5, report variance |
| T6 | Unequal budgets | Accumulated arm gets more tuning, search or compute | Same budget accounting (CPU-seconds, bytes, observations) per arm; amortized cost reported |
| T7 | Metric leakage via compression | Reporting MDL/compression as success | Success is held-out detection accuracy and FP, not code length |
| T8 | Test reuse | Repeated looks at the same held-out set | Fresh held-out generations per round; commitment hash records each |
| T9 | Seed/instance fishing | Choosing favorable random seeds | Seeds fixed in advance; report all, not best |
| T10 | Capture contamination | Traces contain real third-party/user traffic | Synthetic loopback traffic only, per the engine repo's policy; no external capture |

Privacy/ethics: no external or user traffic is to be captured; held-out data is generated synthetic traffic.
