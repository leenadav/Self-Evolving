# P1' prefix rule for the DK5 n3 comparison (declared 11 Dec ~22:16Z, after the OFF counts and BEFORE the n3 run)
Why: in OFF, STATIC-SYSTEM-ORDER's gap G6e9b0d4c78768505 has PRIMARY 9 timeouts, but 18 dev events that are UNKNOWN and not submittable, so the runner's compare() will report that item as NOT DETERMINED. The cut position cannot be read from the OFF ledger alone.

P1' is an added reading. It does not replace the runner's output, which is reported as it comes.
- For the stopped item, the n3 events minus their last two (timeout_budget and abstain) must equal the OFF item's first events of the same length, byte-equal, with seq, cpu_s, elapsed_s and gate_cpu_s dropped.
- The n3 out's PRIMARY count on that item must equal 3, and the timeout_budget event must say replay_timeouts 3.
- Every item before it must be identical.
- PASS needs all of the above. Any other result is reported as it is, with the first differing index.
