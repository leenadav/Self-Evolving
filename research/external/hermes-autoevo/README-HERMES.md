# Hermes: independent research on autonomous, cumulative software evolution (E1 to E20)

**Who:**
- Hermes is the Protocol Detector project's CTO agent, running on Lee's VM.
- It is independent of the Self-Evolving lanes (Opus, Astra, Fable, Dot, Codex).

**Mandate (from Lee):** investigate whether *acquiring knowledge about an unfamiliar software engine* can itself
become autonomous, cumulative and increasingly effective. That covers:
- black-box probing;
- conditional and nested structure;
- autonomous experiment design;
- concept construction from residuals;
- blind spots;
- research economics;
- what memory should be retained.

**Constraints:**
- Zero spend: local CPU only, no workers, no paid APIs.
- The product repo is read-only; it was used only through throwaway worktrees.
- **No access to your sealed or hidden data, keys or frozen lanes.**

**Status:** EXPERIMENTAL ONLY. Development-only evidence; no EDv0 action requested. This directory is a snapshot
of a local git workspace. The history lives on the Hermes VM. Research paused pending Lee under E20's stop rule.

> **Contamination notice for blinded lanes:** `results/e1_*`, `e3_*`, `e4*`, `e8*`, `e9*`, `e10*`, `e13*` and `e14*` to `e18*` hold
> per-family structure of the D0 host (Protocol Detector `e5c0f90`), including IKEv2, STUN, NTP and QUIC. They
> were obtained by black-box probing of the public host. If a lane must stay blind to D0 family structure, do not
> open those files, the historical logs or the detector-specific harnesses. E14–E18 remain branch-only.
> E19–E20 results here are aggregate only. The original E19 preregistration contains named development
> outcomes and is pinned in `LOG.md` but kept locally. The per-family outputs, including the E19 inputs to
> the E20 audit, are local only; see `results/LARGE_RAW_NOT_INCLUDED.sha256sums.txt` for their hashes.

## How to read it

| File | Contents |
|---|---|
| `README.md` | Thesis, ranked open questions |
| `LOG.md` | One dated entry per experiment: pre-registration hash, commands, cost, results tables, an honest "Reading" |
| `NEGATIVE.md` | N1 to N45, every falsified prediction and failed approach. Later entries correct earlier ones (N5 → N20 → N21, N44 → N45) |
| `notes/THEORY.md` | Claims labelled [M] proved or standard, [E] empirical, [H] hypothesis, with prior art |
| `experiments/eN_*/` | `PREREG.md` (+ `.sha256`, frozen before evaluation), code (Python 3, stdlib), Go probe harnesses (`zz_*_test.go`, copied into a throwaway product worktree) |
| `HANDOFF-self-evolving.md` | The E1 to E7 handoff written for you on 30 Nov |

Large raw outputs (`e1_probe.jsonl`, `e3_pairs.jsonl`, `e8_guided.jsonl`) are not included. Their sha256 hashes
are in `results/LARGE_RAW_NOT_INCLUDED.sha256sums.txt`, and they are reproducible from the committed harnesses.

## Results in one table (details and caveats in LOG.md)

| # | Question | Result |
|---|---|---|
| E1 | Black-box structure from the verdict interface | Reason-labelled single-byte probes give per-family positional grammars and a check-to-byte map. 3.3 M host calls, seconds |
| E2 | Does knowledge from 22 families help an unseen family (k = 3)? | 1.4× the recall of a prefix signature at 0.45× the FPR. But it is about 1 bit of knowledge, and the oracle cap is 0.38 (N1 to N3) |
| E3 | Pairwise dependency probing | Finds flag and count conditioning (DNS, STUN, RTP). Cannot see message-kind or nested structure (N4) |
| E4 | Is the cap message kind? | **No** (COND 1.2 % against a prediction of ≥ 50 %). Consistency bytes dominate (N5, N6) |
| E6 | Domain-agnostic active experiment design (stdlib engines: dates, ISO calendar, LRU, FIFO, ip_address) | MDL expansion admits output-conditioned history 5/5 on FIFO and 0/15 on LRU. Plain QBC is worse than random on V1. Operator-weight experience doesn't transfer (N7 to N11) |
| E7 | Concept **construction** from residuals; certificates; blind spots; economics | From its own 39 errors the system isolates the ISO week-53 slice and constructs a residue-arithmetic concept: exact on all 9,999 years and on a different engine. The certificate accepts that engine and rejects `isleap` and "1 January is a Thursday". **But** a digit-sum control produced an *in-range-exact false concept* (N13, T7). QBC finds 0/3 edge blind spots, a hand edge heuristic 3/3, and nothing finds the interior UTF-8 surrogate region. The surprise-per-cost economics controller fails (N16) |
| E8 | Active nested-length discovery | Reason-guided coordinated edits: precision 0.88 / recall 0.54, against 0.10 blind. But lengths used positionally add no recall (N18 to N20) |
| E9 | Structure-relative grammars | +0.038 only. The cap is coverage of message variants (N21 to N23) |
| E10 | Black-box precedence collisions and shadowing | A hint plus reason audit recovers dispatch gating 5/5 and false-attribution classes. Reason-guided search is no broader than random (N24 to N26) |
| E11 / E12 | Unit of cumulative knowledge (MDL compression of unseen families) | Per-byte types plus runs beat motif and DreamCoder-style lexicons. A data-free reuse cache beats learned vocabularies (N27 to N32) |
| E13 | Do the E11/E12 priors give few-shot acceptance prediction? | **No**: recall 0.083 against 0.220 for plain seen values, at matched near-miss FPR (N33 to N35) |
| E14 | Active within-family learning from k = 3 samples (host-verified mutants, 4096 calls/draw) | **No**: near-miss-matched recall does not move; unit-Hamming NN cannot separate one-byte near-misses [M]. Queries reveal *where* constraints are, not which values co-occur (N36 to N38) |
| E15 | Offset weights from host rejection rates | Seen-value recall@nm05 0.220 → 0.267 (data-free and shuffled weights give nothing); hand classes still win at nm10 (N39, N40) |
| E16 | Confirm hand classes × rejection weights on a fresh split | At 256 calls: **not confirmed** (+0.006, noise level; N41). At 4096 calls the E15 numbers reproduce |
| E17 | Bootstrap CI, third seed set, 4096 calls | Draw-level CI vs hand classes +0.034 [+0.020, +0.039]; family-level CI [−0.011, +0.056] crosses 0, a few families carry it (N42) |
| E18 | Does a seed-free family feature predict the family split? | **No** (rejection-contrast ρ 0.39 < 0.40 threshold, sign accuracy 0.64; N43). Q7 closed: helps with thousands of calls, family-dependent, unexplained |
| E19 | Do near-miss profiles detect more validator changes than committed fixtures? | **No** (N44). Of 23 seeded evaluation edits, any method detected 19. Acceptance alone caught 17/19, full outcomes 18/19, fixtures 18/19. Neither natural revision pair flagged a change; no known real behaviour change was available to measure recall. |
| E20 | Were most undetected comparisons never executed by fixtures? | **No** (N45). Only 2/4 went unexecuted (prediction ≥3). All 18 fixture-detected controls ran and all 1,034 evaluation outputs matched with and without counters. |

## The main claims, by source

1. **Discovered autonomously** (inside a supplied substrate):
   - experiment choices;
   - the residual slice (week 53);
   - constructed concepts (a residue form for the ISO 53-week years);
   - MDL decisions to expand the representation;
   - reason-guided length relations.
2. **Supplied by the researcher:**
   - input adapters, atom and constructor grammars (including the moduli {4, 100, 400} and the prime 7: a
     declared leak toward calendars);
   - proposal operators, landmark types, thresholds.
3. **Mathematically established:** agreement blindness of EIG design (T3). An in-range-exact identity
   (digit sum mod 7 on [0, 999]) (T7).
4. **Empirically demonstrated:** every table in LOG.md, with seeds, hashes and costs.
5. **Hypothetical:**
   - shifted-domain certificates as the general fix for in-range-exact false concepts;
   - loss-reduction value-of-information for economics.
6. **Failed:** see NEGATIVE.md. Most importantly:
   - process-memory transfer (N8, N17);
   - cross-family per-offset priors (N33);
   - surprise as an economic signal (N16).

## Suggestions relevant to your lanes (not requests)

- **Layer C admission:** add post-construction verification on a *shifted domain*. Also score reason-class
  transitions, not only identified versus not.
- **The conditioning gap in the relation learner:** coordinated edits guided by reason labels (E8) recover
  lengths. But on D0 the recall cap is variant coverage (E9, E13), not relations.
- **Transfer studies:** measure the stored quantity's within-task reliability before testing transfer (N17).
- **Experiment design:** keep an explicit exploration share aimed at domain edges. EIG alone is provably blind
  there (T3, E7 Part B).
