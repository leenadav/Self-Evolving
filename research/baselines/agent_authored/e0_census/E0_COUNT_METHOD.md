# E0 structural census: count method (registered BEFORE any tally)

Independently agent-authored (not human-authored). Spec reader for E0 of `research/theory/NEXT_STEP_PLAN_NEGATIVES.md` (PR #14). Inputs: only my own spec-derived descriptions (`../descriptions/agent_descriptions.json`, sha256 f7aae5705ecaa17162998682556ec7056230100a243ad764054a09697a262a5c, written before this task) plus the supplement below. No B-AGENT rule files, no held-out data, no traffic. The frozen `specc` was not available to me; this is my own implementation of the plan's formulas, to be cross-checked by the engineer with `specc`.

## Population
The 40 H4 entries of the description file (`group == "H4"`). The 8 fresh-slice entries are reported separately and do not enter the 40.

## Constants and runs
1. A **constant** is a byte whose value the spec fixes for the initiating side's first message at a fixed offset from the message start (`kind: const`, or a `mask` field's fixed bits are NOT counted).
2. Adjacent constant bytes form a **run** (maximal contiguous interval). Fields of kind enum, range, any, mask, length_of and window are not constants. `from_end` constants and window literals are excluded from the primary count (sensitivity S2 includes them).
3. Per message type: the first-message types of the initiating side (each `messages[]` entry). A protocol is scored by its **best message type** (maximum m).

## Rare blocks (m_spec)
4. Cut each run greedily from its left end into disjoint 4-byte blocks; a leftover of fewer than 4 bytes is dropped. Blocks never span two runs.
5. **Strict** (primary): a block is rare iff at least 3 of its 4 bytes lie outside {0x00, 0xFF, 0x20, 0x0D, 0x0A}. **Lenient** (S1): rare iff not all four bytes are in {0x00, 0xFF}. These stand in for the plan's frequent-value rejection, which is data-dependent and cannot be known from a spec; the strict rule is the conservative one.
6. m_spec = number of rare blocks in the best message type. Blocks assume k* = 1 and p_a <= 2^-24 as in the plan.

## Verified-capable
7. With the plan's formula: a rule with m rare blocks is verified at N iff m * log2(N / 1.609) >= theta. Primary theta = 27.4 (R = 90); sensitivities 26.3 (R = 41) and 24.3 (R = 10). N_req = 1.609 * 2^(theta / m), reported per protocol (infinite when m = 0). Grid N in {20, 40, 72, 100, 190, 909}; capable at N iff N >= N_req.

## A coverage and C-only
8. **A-expressible** iff the best message type has a constant run of at least 7 bytes at a fixed offset from the start (the DSL's raw-context literal floor). **C-only** = verified-capable at N and not A-expressible.
9. "Best message type" for the A test is the same type used for m_spec.

## Reach
10. For each protocol report the end offset of the last counted block (the length a message must reach). It is not used in the go test; it matters for E1's length bins.

## Unknowns
11. Entries whose description is `undetermined` or marked low confidence for the structure are listed as **unknown**, never counted as capable. Report: k_known (count from confident entries) and u (number unknown), so the go test has a lower bound k_known and an upper bound k_known + u.

## Go test (plan, section 4)
12. Go iff (a) at least 3 of 40 are C-only and verified-capable at some N <= 190 (primary theta, strict), and (b) the median N_req over the protocols that A does not cover is <= 909. Report the bounds from item 11 and the S1/S2/theta sensitivities as secondary, not as a replacement.

## Supplement to the descriptions (spec-supported constants not in the file)
The description file under-describes one entry. I add, with the derivation shown, only for **Browser Elections** (offsets derived from the NetBIOS datagram and SMB sizes, confidence low): the mailslot name `\MAILSLOT\BROWSE\0` (17 bytes) at offset 151 (82 NetBIOS header and names + 32 SMB header + 1 word count + 34 parameter words + 2 byte count = 151), and the word count 0x11 at offset 114. No other supplements; an entry is not enlarged to make the count come out differently.

## What this method does not do
It does not measure N or check that a block is really rare in any traffic; it counts what a spec fixes. Reading the table: m_spec is an upper bound on what the gate can use, since the data may reject blocks my classification keeps.
