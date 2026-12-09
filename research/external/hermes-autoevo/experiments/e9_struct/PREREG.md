# E9: structure-relative grammars (re-anchoring offsets by discovered lengths)

Frozen before any evaluation run. Date: 2026-12-04 03:xx IST. Host data: E1 probes + E8 guided Phase 1
(`results/e8_guided.jsonl`), protocol-detector `e5c0f90`. Offline only; no new host calls in the primary run.

## Prior art (brief)
Hierarchical/TLV format inference from passive traces exists (FieldHunter, He et al. 2014 TLV constraints, MDIplier
hierarchical delimiters, Netzob/NEMESYS alignment). Closest active one is DYNPRE. What I test that I have not seen:
oracle-derived length labels (E8, reason-guided) used to *parse unseen messages* and align them by structure for a
union constraint grammar, against matched wrong-knowledge controls and a ground-truth near-miss negative set.

## Question
E8/N20: the recall cap is the positional representation. If each sample's discovered lengths define a tree of
length-delimited elements, and a held-out x is parsed by following a sample's tree using *x's own* length values
(no host access for x), do per-offset constraints compared at structure-relative positions lift recall at equal FPR?

## Method (fixed)
Same E4c protocol as E8 Phase 2: 23 families with >= 4 fixtures, k = 3, 20 draws, seed 20261203, MAXO 64,
negatives = other families' fixtures + 2000 random datagrams.
Mapping x -> sample s (for a set Ls of length offsets of s):
- Each length offset o (merged with o-1 into BE16 if o-1 in Ls) gives a span end: e = o+1+v if <= len(s), else e = v
  ("absolute") if o < v <= len(s), else dropped. Spans that cross an earlier kept span are dropped (proper nesting).
- Walk s and x in parallel from (0,0) inside the root (end len(s), len(x)). At an element start in s, x's bytes at
  the mapped length positions give x's end by the same rule kind; if x's end exceeds its parent's x end or is <= the
  length position, mapping FAILS. Recurse into the content, then continue after the element in both. Other bytes map
  one to one. When x's element is shorter, the rest of s is unmapped; when longer, the rest of x is unconstrained.
- Constraint: x accepted iff all k samples map x successfully, and for every x offset mapped by all k samples to
  s-offsets < 64 that are not length bytes in any sample, x[o] is in the union of the samples' E1 accepted sets at
  their mapped offsets; and len(x) >= 4. Mapped length bytes are checked structurally only.
- With Ls empty for every sample this reduces exactly to the A1 positional union (sanity check required: S-empty arm
  must equal A1 bit for bit).
Arms:
- B0 seen-values, B1 positional oracle union (= E8 A1), B2 E4c relational-keep (= E8 A2): no-knowledge baselines.
- S-active: Ls = guided Phase-1 lengths of each sample (own oracle data, sample fixtures only).
- S-shuffled (wrong knowledge): same count per sample, random singleton offsets of that sample.
- S-c+1 (wrong knowledge): each active length offset moved to o+1 (if < len(s)).
- S-generic (heuristic, no data): every singleton o of s with o+1+s[o] <= len(s).
- S-transfer: no Phase-1 access to the held-out family; E8's P(length | passive feature bucket) table from the other
  22 families, computed per sample (k=1 features), relax iff P > 0.5.
- S-empty: Ls = {} (sanity).
Metrics: recall on held-out positives (overall and on the L-subset fixed in advance from Phase-1 data only:
bacnet, dns, kerberos, lifx-lan, llmnr, mdns, snmp; `results/e9_famstats.json`), FPR on other families, FPR on
random, and **FPR on near-miss negatives**: for each held-out x, up to 8 single-byte mutants (o < min(64,len(x)),
value v not in x's own E1 accepted set at o; seeded), i.e. host-verified rejects of the same family.

## Predictions (falsifiable)
P1 S-active recall on the L-subset >= B1 + 0.08, with FPR-fam <= 0.012, FPR-rnd <= 0.001.
P2 S-active near-miss FPR <= B1 near-miss FPR + 0.02 (the gain is not just loosening).
P3 Wrong knowledge: S-shuffled and S-c+1 each gain over B1 on the L-subset <= half of S-active's gain, or violate
   the FPR bounds of P1/P2.
P4 Generic: S-generic gain <= half of S-active's, or violates the FPR bounds.
P5 Off L-subset, S-active recall within 0.01 of B1.
P6 (transfer, Q1) S-transfer gain on the L-subset >= half of S-active's gain, within the FPR bounds.
If P1 fails, structure-relative alignment with oracle-found lengths does not lift the cap either, and the remaining
cap is in value constraints (enumerated values, XOR chains, names), not in alignment.
