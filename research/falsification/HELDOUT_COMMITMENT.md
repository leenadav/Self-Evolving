# Held-out commitment

The synthetic protocol spec, its two generators and all held-out data are kept **outside any repository**, in the falsifier's session workspace. Only this commitment and the category plan are published.

**SHA-256 commitment** (computed over the bytes of `SPEC_PRIVATE.md` followed by `gen.py`, in that order):

```
6def056839168e934e18eeb3f3e119ce3d840acbe801ebfe473a0cff1600ab2c
```

Committed: 2026-11-28, before any Stage 0, 1 or 2 result exists, and before the engineer has seen any held-out trace.

## Category plan (no specs)

Nine categories, all synthetic, all IPv4, one client first message per TCP flow or one datagram per UDP flow:

1. TCP, first byte routed straight to `Unknown`, with a long constant run (expected reachable and expressible).
2. TCP, printable first byte routed to the text parser (expected unreachable).
3. TCP, first byte routed to `Unknown`, with only a short constant prefix and typed fields (expected reachable, not expressible).
4. TCP, session-constant trap: a long run that is constant within a session and differs across sessions.
5. UDP, intended for the unknown datagram path (**unverified**: the UDP routing was not read; Stage 0 will measure it).
6. A second protocol whose first message is structurally identical to category 1 (observational-equivalence pair; the correct output is `ambiguous`).
7. Structured near-miss negative traffic that reaches the unknown path.
8. Encrypted-like negative traffic that reaches the unknown path.
9. A poisoned training variant of category 1.

Two independently written generators are used (different field helpers and payload idioms); the second supplies held-out sources. All reported results carry n_eff = number of distinct sessions/implementations.

## Known gaps in this set

- No UDP case with a long constant run yet. If Stage 2 needs one, a **second** commitment is published before it is used; this one is never edited.
- All generators are written by one author, so shared idioms are possible. Real loopback implementations (separate commitment) are the counterweight.

## Reveal protocol

After the engineer freezes Stage 2 results, the files are disclosed and anyone can recompute the hash. Any change to either file changes the hash.
