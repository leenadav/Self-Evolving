# E0-E headroom census for variant E (K-E1): count method (registered BEFORE the tally script is run)

Independently agent-authored (not human-authored). Spec reader for E0b/E0-E of `research/theory/REDIRECT_PROPOSAL.md` (PR #14, 57885d3). Spec-only: no B-AGENT rule files, no held-out data, no traffic, `specc` not used. Inputs: my spec-derived descriptions (`../descriptions/agent_descriptions.json`, sha256 f7aae5705ecaa17162998682556ec7056230100a243ad764054a09697a262a5c) for turn 1, and a new structure file `e0e_structures.json` (written after this registration) for turns 2-4. Disclosure: while planning I had already thought through roughly which protocols would score; the numbers below were set before the script was run and the structure file was written afterwards, but the order of thought was not blind.

## Population and units
The 40 H4 headings. Scored per sub-protocol (for example SIP, RTP and RTCP separately); a heading qualifies if any sub-protocol does. The 8 fresh-slice headings are not tallied.

## Turns
A turn is a maximal run of bytes in one direction between direction changes, in capture order, starting with the initiator's first message as turn 1; turns 1 to 4. For UDP a turn is a run of datagrams in one direction. Only the first message of a turn at offset 0 is described (conservative: later pipelined messages are ignored). Repetition between consecutive datagrams or messages of the same direction is not evidence (it is an intra-turn relation, candidate C+).

## Components (what can add to m_eff)
1. **Rare constant blocks**, as in E0 (strict rarity: at least 3 of 4 bytes outside {00, FF, 20, 0D, 0A}; greedy disjoint 4-byte blocks within a run of fixed-offset constant bytes). In any turn, either direction. **Merge rule:** a block whose 4-byte value already appeared in an earlier turn or in turn 1 counts once only.
2. **Relation components** (echo or sequence): a field of at least 4 bytes in turn j that the spec requires to equal (echo) or to be a fixed offset of (sequence) a field in an earlier turn i, where the source value is chosen by a party and not fixed by the spec. Fields under 4 bytes count 0. Offsets must be fixed (a text-header echo such as a SIP Call-ID counts only in sensitivity S2).
3. **Merge rules for dependence (conservative):** at most ONE relation component per ordered turn pair (i to j), however many fields are copied; and at most one per (protocol, field name) across all pairs. Constants that are functions of an earlier constant or of the request type are not new blocks. Relations inside one message are not counted here.
4. **Confidence:** components I recall with high or medium confidence count in the primary; low-confidence ones count only in sensitivity S3.

## m_eff, thresholds, capability
5. m1 = E0 strict rare blocks of the sub-protocol's best turn-1 initiator message (from the description file, same method as `E0_COUNT_METHOD`). m_other = number of components from item 1 (turns 2 to 4, after merging) plus item 2. **m_eff(kappa) = m1 + kappa * m_other**, kappa in {1, 0.5, 0}.
6. A rule is verified-capable at N iff m_eff * log2(N / 1.609) >= theta. Primary theta = 27.4 (R = 90, eps = 1e-6). Policy sensitivities: theta = 17.6 (R = 10, eps = 1e-4) and 11.0 (R = 1, eps = 1e-3), as in the REDIRECT_PROPOSAL table. Grid N in {20, 40, 72, 100, 190, 909}; the test is N <= 190.
7. **C-only, primary:** no constant run of at least 7 bytes at a fixed offset in the best turn-1 initiator message (the E0 definition). **C-only, strict (S4):** additionally no such run in any of turns 1 to 4 in either direction (A is a per-direction detector, so a server banner can be an A rule too).
8. Unknown sub-protocols (no usable spec structure) are listed, never counted as capable; report k_known and k_known + u.

## K-E1 test (REDIRECT_PROPOSAL 4.5)
9. Go iff at least 3 of 40 headings are C-only (primary) and verified-capable at N <= 190 at kappa = 0.5 with theta = 27.4. The proposal's second clause is also reported: fewer than 6 at kappa = 1 is a kill. Sensitivities (theta 17.6 and 11.0, S2 text-header echoes, S3 low-confidence components, S4 strict A) are reported alongside and do not replace the primary.

## What this does not do
It counts what a spec fixes in the first four turns. It does not measure the dependence factor kappa (the proposal's test H-R2 does), the real rate of a relation in negatives (accidental equality is measurable only with traffic), or whether implementations add constants.
