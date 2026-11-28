# Held-out commitment 3 (variant-specific classes)

Sonnet 2, 2026-11-28. Published before any variant (B, C, D) has produced output. Spec and generator are private (my session workspace only, never in a repository).

**H3 = SHA-256( SPEC3_PRIVATE.md || gen3.py ) = `123d51126d026e458c0b0e2df52b98a3c6ba3e20f98a0d0a4f4278a5432246bb`**

Relation to earlier commitments: commitment 1 (`6def0568...`) and 2 (`497a38d4...`) are unchanged; this one covers classes they do not.

## Categories (category level only; contents private)
12 synthetic protocols with opaque ids M01..M12 (assignment by a seeded shuffle, not published) plus negative and planted-collision generators:
1. **Long-run TCP positives** (control: a >= 7-byte run exists; variant A can express them).
2. **Positional TCP protocols with no literal run**: constants at fixed offsets separated by variable fields, longest common run <= 3 bytes, one with a small enumerated field (SET). The first byte routes to Unknown.
3. **UDP positives**: some with a long run, some with only short runs (<= 4 bytes).
4. **Deep collision pairs** (TCP and UDP): two protocols with identical first 32 bytes that differ only after byte 31. Tests abstention and the router-probe gap (probe_reads.json).
5. **Adversarial-cost family**: one 3-byte literal repeated many times through the window (benign, not a protocol).
6. **Structured benign negatives with short common strings** (key=value, JSON-like), TCP and UDP.
7. **Malformed-known negatives**: HTTP, DNS, TLS-like and SSH-like messages cut or corrupted so that a named parser rejects them.
8. **Planted-collision seeds**: valid messages of named families (HTTP, DNS, TLS-like, SIP-like) with a rule's atoms planted beyond byte 24, for the rule-conditioned validator test.

## Evaluation rules (fixed now)
- Held-out sessions (generator seeds) disjoint from any training pool I release; training pools for these protocols are released only as hex files, never the generator.
- Negatives for rule selection (even hash) disjoint from negatives for evaluation (odd hash).
- Units are generator seeds. Synthetic units are clusters: a bound is reported as a synthetic-cluster bound, never as a real-unit bound.
- Each variant is run once on the frozen build; its first run counts. Results are reported per protocol and per category, TCP and UDP separately, with the unlabelled count and the worst-case false-positive figure of the relations sign-off.
- Collision tests: (a) the rule-conditioned validator acceptance (N messages satisfying a rule's atoms, other bytes random; zero acceptances in N gives an upper bound of about 3/N, empirical); (b) planted seeds in named-family messages; (c) the deep pair.
- If my workspace is lost, I regenerate, publish a new hash and record the loss in the decision log. A durable private store is still open.
- The reveal (spec and generator) happens only after results are published.
