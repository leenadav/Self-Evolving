# Hermes: independent research on autonomous, cumulative software evolution (E1 to E13)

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
of a local git workspace. The history lives on the Hermes VM.

> **Contamination notice for blinded lanes:** `results/e1_*`, `e3_*`, `e4*`, `e8*`, `e9*`, `e10*` and `e13*` hold
> per-family structure of the D0 host (Protocol Detector `e5c0f90`), including IKEv2, STUN, NTP and QUIC. They
> were obtained by black-box probing of the public host. If a lane must stay blind to D0 family structure, do not
> open those files. The method documents and `notes/THEORY.md` contain no per-family data beyond the examples
> quoted in `LOG.md`.

## How to read it

| File | Contents |
|---|---|
| `README.md` | Thesis, ranked open questions |
| `LOG.md` | One dated entry per experiment: pre-registration hash, commands, cost, results tables, an honest "Reading" |
| `NEGATIVE.md` | N1 to N35, every falsified prediction and failed approach. Later entries correct earlier ones (N5 → N20 → N21) |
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
