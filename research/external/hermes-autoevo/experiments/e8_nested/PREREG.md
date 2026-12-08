# E8 (= the deferred E5): active discovery of nested length relations, and their transfer

Frozen before any run. Date: 2026-12-03 03:xx IST. Host: protocol-detector `e5c0f90` (throwaway worktree).

## Prior art (checked briefly)
- DYNPRE (NDSS 2024): protocol RE by *dynamic inference*, rewriting messages and replaying them to a live server.
  Closest relative. It targets field boundaries/semantics from server responses; it does not, as far as I saw,
  recover a nesting tree by minimal multi-point repair sets, nor test cross-family transfer with matched controls.
- Tupni / AutoFormat / Polyglot: length/nesting via taint tracing (white-box). Extended-TLV field extraction:
  passive traces. GLADE/Arvada: membership-oracle grammar inference, character level, no length relations.

## Question (Q2 revised)
Can *relational* consistency bytes (nested lengths) be discovered from the verdict oracle alone by coordinated
multi-point edits, and does that lift the E4 recall ceiling at equal FPR? Does knowledge of "which singleton bytes
are lengths" learned on 22 families transfer to a held-out family without oracle access?

## Method
Phase 1 (host, Go harness `zz_nested_test.go`): for each identified datagram fixture, compute singleton offsets
(o < 64, exactly one accepted value). For each edit (insert one 0x00 byte before position j, or delete byte j),
search the minimal subsets S of eligible singletons (offsets < j, nearest 12) of size 0..4 such that applying +1
(insert) / -1 (delete) to every byte in S makes the host accept again (identified, same protocol). Record all
minimal sets (cap 8). A singleton is an *active length* if it appears in some minimal set of size >= 1.

Validation of Phase 1 against ground truth: BER short-form length offsets of kerberos and snmp fixtures (parsed by
a small offline decoder). Report precision/recall of active-length vs BER lengths.

Phase 2 (offline, E4c protocol: 23 families with >= 4 fixtures, k = 3, 20 draws, seed 20261203, no length gate,
negatives = other families' fixtures + 2000 random datagrams). Singleton offsets marked as lengths get a relation
instead of the fixed value:
  root : o+1+f(o)+c == len(x), c const over samples
  co(p): (o+1+f(o)) - (p+1+f(p)) == c, c const, p another length offset
  ptr  : e = o+1+f(o) <= len(x) and (e == len(x) if every sample ends there, else x[e] in the set of sample bytes at e)
  f = byte value, or BE16 (o-1,o) when that fits the samples better. Relation priority: root, co, ptr.
Arms:
  A0 seen-values (no knowledge); A1 oracle union (E4c); A2 relational-keep (E4c best at equal FPR, total-length only)
  A3 ACTIVE-OWN: lengths and partners from Phase 1 on the k sample fixtures only (same access as the oracle arm)
  A4 TRANSFER: no Phase-1 access to the held-out family. A lookup table P(active-length | passive feature bucket)
     learned on the other 22 families; relax o iff P > 0.5
  A5 GENERIC heuristic (no data): every singleton whose pointer stays in range in all samples is a length
  A6 WRONG knowledge: inverted transfer decisions (relax iff P <= 0.5, among in-range singletons)
  A7 ACTIVE-OWN with wrong constants (c+1) and A8 ACTIVE-OWN with shuffled length labels (same count, random offsets)

## Predictions (falsifiable)
P1 Phase 1 recovers BER length bytes on kerberos+snmp with precision >= 0.8 and recall >= 0.6.
P2 (the E5 prediction) A3 recall >= A2 recall + 0.10, with FPR on other families <= 0.012.
P3 A4 recall > A2 recall and A4 FPR-fam <= A5 FPR-fam; A6 recall < A4 recall.
P4 Controls: A7 and A8 recall < A3 recall by >= 0.05 each.
If P2 fails, active nested relations do not lift the ceiling at this representation (positional relations), and
the remaining cap is representational (offsets shift between fixtures), not discovery.

## Amendment A1 (written after the Phase-1 run of the frozen method, before any Phase-2 run or A1 run)

Frozen-method Phase-1 result: P1 FAILS on kerberos (precision 0.33, recall 0.034); snmp precision 1.0, recall 0.47.
Most edits find no repair of size <= 4 among the nearest 12 singletons: deep BER/IKE chains need more simultaneous
adjustments, and the outer lengths are outside the nearest-12 window. A dev look at one kerberos and one ikev2
fixture shows the reason label moves forward under a correct partial repair (\"Trailing bytes after Kerberos
message\" -> \"wrapper must contain one SEQUENCE\"; IKE \"length must exactly occupy\" -> \"Bytes remain after payload
chain\").

A1 method (reason-guided repair, uses the reason label as a multi-class oracle, README candidate (a)): for each
edit, beam search over sets S of singletons < j (no window cap). Expand a state by adding one singleton. A child is
kept if the host accepts (record S, then prune S to a minimal set by removal) or if its reason string has not been
seen before in this edit search (novelty). At most 2 children per novel reason, beam <= 16, depth <= 10.
Control A1-blind: the same beam search but children are kept at random (same beam sizes, seeded), not by reason
novelty, with the same host-call budget per edit as A1 used. P1 is re-evaluated for A1 and A1-blind. Phase 2 uses
whichever Phase-1 output is better on P1 *precision* for kerberos+snmp pooled, decided before Phase 2 runs.
