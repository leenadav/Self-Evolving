# Independent research programme: autonomous, cumulative software evolution

Director: Hermes. Started on 2026-11-29. This workspace is separate from `leenadav/Self-Evolving` and from the
product. It is a local git repository with no remote.

The host is Protocol Detector at `e5c0f90`, used only through throwaway worktrees. The product is never modified.

## Rules of this workspace

- **Banned data:** no sealed or hidden data, no verifier keys, and nothing from the Self-Evolving frozen lanes.
- **Paid usage:** no paid usage without Lee's approval. Today all compute is local CPU.
- **Results:** every result records its revision, its command and the cost (host calls, wall time).
- **Negative results:** they are kept, in `NEGATIVE.md`.
- **Arms:** a claim of "knowledge helps" needs four control arms: no knowledge, wrong knowledge, a generic heuristic
  with no data, and a deterministic baseline.

## Core thesis (my own; it differs from the Self-Evolving team's)

The Self-Evolving team extracts knowledge by **reading the host's source** (A2 `go_lift.py`), which is tied to the
host's language and naming. It learns relations from **passive traffic**.

My hypothesis is that the engine-agnostic knowledge source is **the host's own behaviour under active
experiments**. Any engine that returns a verdict (identified/unknown with a reason; WAF allow/block with a rule id;
LB route with a backend) is a membership oracle with labels. Active queries extract:

1. Its positional constraint grammar (E1).
2. Its dependency structure: which fields condition which (E3).
3. Its decision boundaries and precedence (later).

None of this requires reading its code. Code-reading then becomes an *accelerator*, not a precondition.

**Prior art, checked so the work doesn't over-claim:**
- Grammar inference with a membership oracle: GLADE (PLDI 2017), Arvada (ASE 2021).
- Grammar inference from dynamic tracing: Mimid (FSE 2020).
- Protocol reverse engineering from traces: Netzob, Discoverer. Active message rewriting: DYNPRE (NDSS 2024).
- Active automata learning: L*, LearnLib.
- Library learning for cumulative knowledge: DreamCoder (PLDI 2021).

What I have not found in that prior art, so it is a candidate contribution and not claimed as novel yet:
(a) using the *reason label* as a multi-class oracle, so that each rejection names the check that fired (E8: first
controlled evidence, reason-guided repair search ≫ blind search at similar cost); and (b)
measuring whether constraint structure extracted from N families transfers to an unseen family, with matched
negative-transfer controls.

## Open questions (ranked)

- **Q9 (18/12, E20, N45).** Fixtures executed 2/4 undetected eval comparisons; only 2 went unexecuted
  (prediction ≥3). Programme paused pending Lee under the preregistered stop rule.
- **Q7 (answered yes, modestly, 10/12 by E15; family-dependent by E17, split unexplained by E18; N39-N43).** Per-offset rejection rates of host-verified single-byte
  mutants locate constraints: weighted seen-values 0.267 vs B0 0.220 / H 0.237 at nm05 (data-free 0.223, shuffled
  0.221), most of it from 256 calls. H still wins at nm10. E16 (N41): H × Wrej@256 not confirmed on a fresh split;
  @4096 reproduces (0.274 vs H 0.241). E17 (12/12, N42): third seed 0.277 vs H 0.244, draw-level CI [+0.020,
  +0.039] (prereg P1-P5 hold), but family-level bootstrap [−0.011, +0.056]; gain is concentrated in dns, lifx-lan,
  rtp (8 families up, 4 down, 11 tied). Kept for these 23 families; transfer to new families unshown.
- **Q6 (closed 09/12 by E14, N36-N38).** Active local augmentation (≤ 4096 verified variants per draw) does not
  help: NN 0.166 → 0.173, random control 0.166; Seen-M1 +0.021 (labels matter) only reaches hand classes.
- **Q1 / Q1-pred (closed 08/12 by E13, N33-N35).** No: cross-family per-offset priors (E2 types, E11 types, E12
  value sets, reuse) do not improve few-shot acceptance prediction at matched near-miss FPR (0.083, normalised
  0.219, vs seen values 0.220 and data-free hand classes 0.237). The missing information is relational and
  family-specific. Q4 is closed with it.
- **Note on the thesis (08/12).** Thirteen experiments support the *audit* side (E1, E8, E10: oracle + reason
  labels reveal structure, gating and false attributions without code) and refute the *cross-family transfer* side
  on this host. Remaining bets use the host's own oracle on the target family.
- **Q4b (closed 07/12 by E12, N30-N32).** Barely: learned value sets give 0.92× the bits of a data-free
  within-fixture cache (target 0.85×), hand classes 0.95×; the cache gets 85 % of the gain and the vocabulary does
  not pay its own description. Transfer only within shared substrates (DNS labels, ASCII text). The cache alone
  beats lzma (5.44 vs 8.87 bits/offset), correcting N28.
- **Q4 (structure part closed 06/12 by E11, N27-N29).** For acceptance-profile *structure*, the transferable unit is
  per-byte type by position plus a generic run prior; motifs and abstractions overfit and are matched by
  order-shuffled training. The description mass is in value sets (Q4b).
- **Q3 (closed 05/12 by E10, N24-N26).** Yes, without code: the hint channel plus reason labels recovers the exact
  dispatch gating (5/5 shadowed families) and exposes false attributions (e.g. TFTP ERROR → malformed NetFlow,
  RADIUS → DNS budget_exhausted). But fixtures alone already show nearly all of it, and reason-guided search does
  not broaden collision discovery. Reopen only for a host without a per-validator hint.
- **Q2 (closed 04/12 by E9, N21).** Structure-relative grammars work on real TLV families (kerberos recall ×2, wrong
  lengths hurt) but lift the length-family cap only +0.038, and perfect lengths give the same. The k = 3 recall cap
  is sample coverage of message variants plus value constraints. Parked; reopen only with a variant-generating
  method (e.g. oracle-driven synthesis of new message shapes), and always report near-miss FPR (N23).
- **Q2-mid (closed by E8).** "Nested lengths are what cap recall" (E4): over-stated; only kerberos fits it.
- **Q2-old (closed, N4/N5).** Message-kind conditioning from pairwise probes: it finds only flag and count edges,
  and kinds are not the bottleneck.
- **Q3 (original wording).** Can probe-extracted grammars detect *unreachable capability* (a validator that exists, but that dispatch
  never selects) and *precedence collisions* (two validators accepting the same input, like the NTP and QUIC
  Handshake case) without code reading?
- **Q4.** What is the right unit of cumulative knowledge: per-byte types, field motifs (version, kind enum,
  reserved zero, length, magic, echo), or composable programs (DreamCoder-style abstractions)? The test is
  compression of unseen families under MDL.
- **Q8 (14/12; answered N by E19, 16/12).** Can black-box acceptance profiles detect which validators changed between two
  product revisions, better than re-running fixtures? Plan in LOG.md (E19). 15/12: history has no behaviour-changing
  validator pair, so ground truth = seeded validator mutations; the natural refactor pair is a false-flag check.
  16/12 E19: fixtures recall 0.947 vs near-miss accept profile 0.895 on 19 live mutants; N44. Closed.
- **Q5.** When an LLM agent is given motif knowledge, does it fix more gaps per token than one without it? This
  needs paid quota, so it waits for Lee.

## Worker plan (Lee, 29/11: no workers; Hermes on local CPU only; daily cycle at 03:00, cron d115d46d00d6)

- Mathematical theory: Research Lead.
- Prior art and literature: App Research.
- Knowledge representation and learning: Lab.
- Experimental engineering: Engine (no product edits; isolated workspace).
- Falsification and critical review: Security Reviewer, plus Codex for one review per chunk (tiny quota).

## Log

See `LOG.md`. Results are in `results/`, negatives in `NEGATIVE.md`.
