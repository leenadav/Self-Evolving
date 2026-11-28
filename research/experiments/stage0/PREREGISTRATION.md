# Stage 0 pre-registration: coverage of the signature landing format (H-COV, gate G0)

Author: Sonnet 3. Committed **before** any reach or expressibility measurement was run. This file, `classify.py`,
`gen_frame.py`, `frame.json` and `FRAME.sha256` are frozen by that commit; later changes need a dated amendment
section below, made before results are seen.

## Disclosure of what I had seen before freezing
I had extracted flows from the public captures and joined them to nDPI's labels, and I had seen the list of labels
with flow counts and transport letters. I had **not** run the engine on any of those flows, so I had seen no reach,
dispatch or expressibility outcome. Class assignment (below) is by protocol name and nature only. I could not read
`research/falsification/MVE_REVIEW.md` (the tool refused access); I follow the coordinator's summary of its items
1-3 and 6 (pre-registered frame of at least 30 real unimplemented protocols or an exact binomial interval).

## Reference set (the sampling frame)
- **Source:** the public nDPI repository `ntop/nDPI` at commit `8e2077388b6817876ddd2f2899c4c4da56ff317d`,
  `tests/cfgs/default/pcap/*` (687 files) with their `result/*.out`. These captures were contributed to a different
  project, and labels are nDPI's, not Culvert's authors'. They are **not ground truth**: nDPI can be wrong.
- **Flow inclusion:** IPv4 TCP or UDP flows that the engine's own `capture` + `transport` decoders read (files
  with unsupported link types are dropped and listed in the results); flow joined to nDPI by (file, transport,
  unordered endpoint pair); nDPI `Confidence` starts with `DPI` (flows labelled by port, IP, custom rule or left
  Unknown are not used as labels). The label unit is nDPI's **master protocol** (text before the first `.`).
- **Classes** (`classify.py`, by label name only; unlisted labels default to STRICT):
  - `IMPL`: the engine implements the protocol (85 declared families, aliased). Not in T.
  - `EXCL`: not a wire protocol (encoding/payload label, cloud or service name, data channel, Unknown). Not in T.
  - `BROAD`: proprietary application, game or messenger protocol. In `T_broad` only.
  - `STRICT`: a named, documented wire protocol the engine does not implement. In `T_strict` and `T_broad`.
- **Primary target set `T` = `T_strict`**: STRICT labels with at least 2 DPI-confident flows (**52 protocols**,
  see `frame.json`; `gen_frame.py` prints the counts). `T_broad` (STRICT + BROAD with at least 2 flows) is a
  sensitivity analysis. 52 is at least 30, so the interval below is also reported but is not the only statement.
- **Known weaknesses of the frame, stated in advance:** most protocols come from a single capture file (11 of
  the 52 have 2 or more files; `gen_frame.py` prints it), so within-protocol generalisation is not tested and the traces are not
  independent samples; the frame is what nDPI's authors chose to test, which favours widely documented protocols;
  nDPI's label can be an artefact of its own port or pattern rules.

## Measurements (no learning)
For each flow and each direction that has bytes (TCP: up to the first 2000 reassembled bytes, one chunk, then
`End(eof)`; UDP: the first datagram), with the engine built unmodified, default `Config` plus `retain_contexts`:
1. **Dispatch stratum** (TCP only): `Select(first 24 bytes)` in {`unknown`, `text`, `ambiguous`, named family,
   wait}. UDP stratum: outcome of the unmodified datagram inspector (`unknown` / validator accepted /
   malformed / budget).
2. **reach(flow, direction)** is true iff, with a catch-all probe set installed (one signature,
   `unknown-req-{tcp,udp}-payload-length greater-than 0`), the inspector ends with scope `signature_match`. This
   measures the real signature path end to end. A flow reaches if either direction reaches.
3. **reach(p)** is true iff at least 50 % of p's flows reach.
4. **expr(p)** over the distinct reaching first messages (by payload hash) of p, needing at least 2 distinct
   payloads: a byte string of length at least 7 occurs as a substring in at least 80 % of them (**literal**; the
   strict variant at 100 % is also reported); or at least 90 % of them share one exact payload length (**length**).
   Literal or length counts toward coverage; literal-only is also reported. The longest common substring is
   computed exactly (suffix-automaton or DP over the samples). Specificity (does the literal also occur in other
   protocols or random data) is **not** tested in Stage 0 and so coverage is an upper bound.
5. **Coverage** = |{p in T: reach(p) and expr(p)}| / |T'|, where T' is the protocols with at least 2 distinct
   reaching-or-not payloads (others reported as "insufficient"; worst-case coverage counts them as uncovered).
   Reported with the exact (Clopper-Pearson) 95 % interval, flow-weighted coverage, and the strata table.
   Strata: TCP direct-Unknown / TCP text / TCP ambiguous / TCP named / UDP unknown path, each by literal run yes/no.

## Decision rule (G0), fixed now
- Point estimate of primary coverage (T_strict, worst-case denominator including insufficient) **below 10 %**:
  G0 fails, stop the signature-landing line.
- Point estimate at least 10 % but the 95 % interval's lower bound below 10 %: **inconclusive**, reported as such.
  Lower bound at or above 10 %: G0 passes.
- The prior (0.3 coverage at least 30 %) is scored against the point estimate.

## What would invalidate this run
A bug in extraction (flows mis-assembled), mislabelled flows, the catch-all probe not reaching what a real rule
would reach. The probe is cross-checked: reach must be false for every IMPL-class fixture flow that the engine
identifies (a sanity check on the same extractor, reported), and the extractor's TCP bytes are compared with the
engine's own `analyze` output on a sample of captures.

## Amendment 1 (before any measurement)
Typo correction only: the primary target set has **52** protocols, not 51 (the text said 51; `frame.json`, its hash in `FRAME.sha256` and `gen_frame.py` output were already 52 and are unchanged). The count of 11 protocols with two or more capture files is also from the frame, unchanged.
