# A2-agent mapping table (F-7 condition 4)

Made by the Falsifier, before any Experiment E run, from the A2 codebook as published in PR #6 (`research/baselines/agent_authored/primitives/codebook.json`, git blob `35ed06cc99c3af1bb0a31d52999b6c0f4f9a4b75`, branch head 706fb6e). The engineer's copy at `baselines/a2_agent_codebook.json` must be byte-identical to that blob; I did not hash it. The table covers the codebook only: A2 is not edited, and the label stays "independently agent-authored, not human-authored". The class definitions are v2c (CONST, VAR, one LEN field of width 1/2/4 with delta in [-16,16], window 24, no SET) and E (T-1 section 3: E1 LENREL, E2 TLV, E3 VARINT, E4 COUNTED; no SET, no bit fields, no checksums, no content prior). v1 (SET allowed) is shown for reconciliation only.

## Rule (mechanical, fixed before any run)
A primitive **maps** to a class iff its declared parameter space contains an assignment, using only values of the declared types, whose accept predicate over first messages equals that of a template of the class, and the primitive still exposes its main parameters (offset, width, adjust). A parameter that is a pure restriction (for example `max`) may be set to a vacuous value; a parameter whose effect is a constraint the class cannot express (a set of allowed values, a bit mask, a character class, a terminator) is **not** vacuous. A restriction of a parameter's range (adjust beyond +-16) does not stop mapping. Where the A2 text does not determine the accept predicate, or the class would need a feature it excludes, the primitive is **borderline and counts as not mapped**. Combinators (`sequence`, `alternation`) are reported separately.

## Table
| # | A2 primitive | v1 (SET allowed) | v2c | E | Reason |
|---|---|---|---|---|---|
| 1 | magic-prefix | map | map | map | CONST at offset 0 |
| 2 | magic-at-offset | map | map | map | VAR run then CONST |
| 3 | version-byte | map | no | no | needs SET (allowed-byte set) |
| 4 | length-prefix-u8 | map | map | map | one LEN, width 1; max set vacuous |
| 5 | length-prefix-u16be | map | map | map | LEN, width 2, big endian |
| 6 | length-prefix-u32be | map | map | map | LEN, width 4, big endian |
| 7 | length-prefix-u24le | no | no | no | width 3 is not in {1,2,4} |
| 8 | length-prefix-varint | no | no | borderline | A2 text gives no "value equals remaining length" rule, only the varint shape; counts as not mapped. E3 would cover it if the text said so |
| 9 | tlv | no | no | map | E2 with the tag set vacuous (SET off); "lengths stay in bounds to message end" read as exact tiling |
| 10 | type-code-enum | map | no | no | needs SET |
| 11 | flag-bitfield | no | no | no | bit mask |
| 12 | ascii-token-start | no | no | no | word set plus delimiter (text, SET) |
| 13 | crlf-lines | no | no | no | text structure |
| 14 | key-colon-value | no | no | no | text structure |
| 15 | resp-array | no | no | no | digit classes and delimiters |
| 16 | null-terminated-string | no | no | no | character class and terminator |
| 17 | fixed-total-length | no | no | no | no payload-length predicate in the classes |
| 18 | length-range | no | no | no | no payload-length predicate |
| 19 | ascii-printable-run | no | no | no | character class |
| 20 | zero-padding-run | map | map | map | CONST of zero bytes |
| 21 | session-constant-field | map | map | map | reduces to VAR (the "constant within a flow" part is outside first-message scope) |
| 22 | echo-field | no | no | no | reply field; A2 itself says not evaluable on the first message |
| 23 | checksum-field | no | no | no | computation |
| 24 | sequence (combinator) | map | map | map | concatenation is native to templates |
| 25 | alternation (combinator) | no | no | no | only byte-level alternation (SET), disabled |

## Counts
| Class | Primitives that map | of which combinator | Without the combinator |
|---|---|---|---|
| v1 | 10 | 1 | 9 |
| v2c | 8 | 1 | 7 |
| E | 9 | 1 | 8 |

Borderline (counted as not mapped): length-prefix-varint under E. If it were mapped E would reach 10 of 25.

## Consequences
- **P-E2 (at least 12 of 25 map to the v3 class) is false**: 9 of 25 (10 at best). The fixed design of E excludes SET, bit fields, text classes and checksums on purpose, and 14 of the 25 A2 primitives need one of them. Per the T-1 consequence for P-E2, A2-expr is too thin to be a fair comparator and **H-X-10 is reported as not testable with E**. The same holds under v2c for the same reason (8 of 25).
- **Reconciliation with the engineer's counts.** The engineer's table (`arms.py` A2_MAP) maps 7: the three length prefixes, the two magics, and the two SET primitives (type-code-enum, version-byte). The two SET primitives are inert under v2c and E because SET is disabled; the engineer's "7" is a v1 count. My table adds zero-padding-run, session-constant-field and the combinator `sequence`, which are instances of base-vocabulary constructs and change no costs. Where the two disagree, this table governs (F-7). For P-E2 and the A2 arm the effective content is magic, magic-at-offset and the three length prefixes (plus tlv under E).
- Most of the mapped primitives are the base vocabulary itself (CONST, VAR, LEN). That explains the engineer's observation that A2 is within 0.001 of A0 on dev, and it is a reason to read any A1 vs A2 comparison with the vacuity guard (F-4).

## Provenance deviations in the A2 authoring record (for the record, not a rejection)
F-7 and `DATA_GOVERNANCE_AND_LEAKAGE_AUDIT.md` section 5 require that the A2 author has no access to the learner, the track's conclusions, `research/falsification/` or held-out data. `PROVENANCE.md` in PR #6 records that the author read: (1) `research/falsification/STAGE2_BASELINES.md` from the earlier Phase A falsification branch (original POC, not this track); (2) the original POC's B-HUM training pools under `/mnt/project-files/heldout_training/`, for the signature rules, not for the primitive codebook; (3) the Go engine's signature library, run on a scratch copy, for compile checks; (4) the API listing of pull requests (titles, not used). None of these is this track's theory, learner, held-out data or falsification material, and the codebook itself is recorded as written from general protocol knowledge, so I do not treat the library as contaminated. It is a deviation from the letter of the rule and is recorded here. Two further notes: the codebook README says the library is also "the transfer-track vocabulary", so the author knew the track existed; and the `examples` fields name real protocols that coincide with the Tier 2 pool (MQTT, Kafka, DNS over TCP, among others). Those are the author's general knowledge, but **arms must not read the `examples`, `description` or `dsl_limits` fields**: only `id`, `params` and `cost_bits` may be used, and `cost_bits` are the author's frozen guesses, not to be tuned.
