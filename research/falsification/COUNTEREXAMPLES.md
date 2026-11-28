# Counterexamples

All are constructions, not measurements. Each is meant to be turned into a test in the held-out set.

**CE-01, off-trace branches (F-01).** Protocol A and B both start `HELO <name>\n` then reply `250 ok\n`. A continues with `DATA` handling; B treats a never-observed `XFER` verb differently. Every trace in D is consistent with both. Any inferred M is correct for A or B with probability set by the prior, not the data. Required behaviour: report coverage < 1.

**CE-02, encoding dependence of MDL (F-02).** A protocol with a 2-byte big-endian length field. Encoding 1 prices length-field models cheaply and selects "length-framed". Encoding 2 prices literal-prefix models cheaply and selects a 12-string dictionary. With N=50 the two-part totals differ by fewer bits than the encoding-constant uncertainty. Test: vary the code of L(M) within reasonable alternatives and measure rank flips.

**CE-03, prefix collision (F-03).** Existing engine resolves families by a fixed first-byte table and fixed-position probes with at most 24 bytes lookahead [ARCHITECTURE.md]. A learned family whose first byte is 0x00 or 0x01 competes with the length-prefixed frames the engine already disambiguates by fixed-position tests. If the new rule fires first, existing traffic is relabelled. If it fires second, it never fires. If it fires on both, the engine's one-family-per-stream invariant breaks.

**CE-04, three kinds of unknown (F-04).** (a) a novel plaintext protocol, (b) a known protocol with a one-byte corruption, (c) an obfuscated known protocol. The first message of each is rejected by every existing parser. A gap detector based on parser rejection flags all three identically.

**CE-05, trivial protocol (F-05).** A text protocol whose every message begins with a fixed 8-byte magic. `bytes.startswith` reaches F1 = 1.0. Any learner that does as well adds nothing; a learner that does worse is a regression.

**CE-06, poisoning by mimicry (F-07).** 2% of training flows begin with a TLS record header plus the novel protocol's magic. Naive generalization yields a rule that matches a prefix of TLS records. With a support threshold of 1% the poison is accepted.

**CE-07, compression and encryption (F-10).** A protocol that gzips each message, or XORs with a per-session key from the first 4 bytes. Observed D has high entropy fields at every position; MDL assigns them to the residual L(D|M), which is the correct answer for the data and useless as a detector.

**CE-08, observational equivalence (F-11).** Two protocols with identical first-message grammar and different semantics later (a retry counter versus a sequence number). First-message detection cannot separate them; the correct output is `ambiguous`, mirroring the engine's DNS/CoAP rule.

**CE-09, multiplexing.** Two protocols interleaved on one stream with length-prefixed envelopes. Per-message clustering recovers message types but not the envelope-and-payload nesting, unless the learner models nesting. The engine's shift mechanism [ARCHITECTURE.md v0.28] handles one boundary per direction only, so a learned two-level protocol exceeds the engine's own representation.

**CE-10, budget gaming.** A synthesized regex that is correct but whose worst-case input costs far more than the engine's bounded-parser budget. Hard constraints must be checked on adversarial inputs, not average ones.
