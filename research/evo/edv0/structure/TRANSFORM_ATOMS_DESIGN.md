# Payload-transform validator atoms (design only, for CF review; candidate SYNTH extension; 14 Dec 2026)

Owner: Synthesis lane. Asked by the PI after the rev 2/3 result. Status: design ACCEPTED by the CF (14 Dec 17:02Z) with 4
conditions, folded in below. Stage: STRUCT-0 (the shared structure record), so every arm gets the same transform atoms.

**Every result that uses these atoms is reported with: "transform atoms: designer-knowledge menu, not discovered".**

## Why

After rev 2, the residue on set 1 is mutated messages that agree with real ones on every byte-position atom and that the reference
rejects only after it decodes the payload. On one set-1 family this is 22 of 22 leftover in-sample negatives (20 `!malformed`,
2 `!unknown`). Day 4 needs zero holdout false positives, so offset atoms alone cannot meet it there.

## The atom

`transform_valid(T, p, V)`: apply transform T with parameter p to the message (from a start offset s), then test validator V on the
result. It is true when V accepts. It joins a clause like any other atom (a clause is an AND), so it only ever removes matches.

## Bounded menu (fixed before any run; supplied, generic classes, no family names)

Transforms (T, parameter range), each from start offset s in {0} plus every start-anchored length-field end found by STRUCT-0:
1. identity (no parameter);
2. single-byte XOR, key 0..255;
3. autokey XOR (out[i] = in[i] XOR in[i-1], initial key 0..255);
4. base64 decode (standard alphabet, padding optional);
5. zlib / raw deflate decompress, output capped at 64 KiB.

Validators V:
a. strict JSON parse (UTF-8);
b. printable-ASCII share >= 0.9 AND balanced brackets/quotes;
c. the result starts with a const run that STRUCT-0 finds on the transformed positives (re-run of section 3 steps 2 and 5 on the
   decoded bytes, so all byte atoms become available after decoding).

Menu size: 1 + 256 + 256 + 1 + 1 = 515 transform settings x (number of starts) x 3 validators. Parameters are chosen from the
positives only: a setting is kept only when V accepts EVERY positive of the part (no majority vote). Among kept settings, ties go
by the fixed order above (T, then p ascending, then s, then V). Negatives decide only whether the atom is worth adding (the greedy
step of section 3 / the cover of section 12 already do that).

## Menu provenance and design disclosure (CF condition 1)

Each transform is a generic, widely used encoding or obfuscation, justified independently of set 1:
1. identity: the no-transform baseline (validators on the raw payload).
2. single-byte XOR: the most common trivial obfuscation of network payloads and file formats; a textbook first guess in protocol
   reverse engineering.
3. autokey XOR (ciphertext feedback): a common lightweight chained obfuscation in embedded and IoT protocols.
   **DISCLOSURE: this transform was included with knowledge of one set-1 family's encoding class.** It is designer knowledge,
   SUPPLIED (R), and every set-1 number it produces, including the 27/27 and 22 to 2 scratch result, is SELECTED-ON and in-sample.
4. base64: RFC 4648, the standard binary-to-text encoding in text protocols.
5. zlib / raw deflate: RFC 1950 / 1951, the standard general-purpose compression.

No transform was added because of code or documents of any family other than the 3 set-1 families: in this lane I have read no
detector code and no protocol documentation of other families; the classes come from general knowledge.

**Frozen menu:** `research/evo/edv0/structure/transform_menu.json` (copy in this folder), sha256
dcb2a227d37672ebe1ae4a6a1507677752a086e8c914d9b93d420e4aad36a7e7, frozen 14 Dec before the generator's eligibility count and
before any decision or counted data exists. A later addition is a new revision and re-freezes the arms.

## Selection and reporting (CF condition 2)

Parameters come from the positives only; every positive of the part must pass; >= 3 private NEAR-group units. Each kept atom
records `settings_searched` (515 transform settings x starts x 3 validators), its held-out neg_fp as counts with n, and the
per-NEAR-group permuted control runs on the transform search itself (labels shuffled per group, 3 fixed seeds), because a search
over about 1,545 settings can fit noise on small positive sets.

## Data-plane cost (CF condition 3)

The compiled atom respects the detector's parsing.Budget and bounded-allocation rules: zlib output hard-capped at 64 KiB, base64
bounded by the input, XOR loops bounded by the message length, no unbounded loops. SYNTH ships a test with a decompression bomb and
a length-probe input, and a benchmark note. The gate's vacuous guard and length probe still run.

## Cost and Go emission

Evaluation O((p + n) x L x 515 x starts) in Python, a few seconds on set 1. In Go each transform is under 20 lines with no
dependencies (base64 and zlib are in the standard library; zlib is bounded by the 64 KiB cap). JSON validation is
`encoding/json.Valid`. `needs_full_message` is true for every transform atom (it reads the whole payload), so SYNTH must place it
behind the detector's full-message path, never on the short lookahead.

## Evidence so far (scratch check, dev set 1, SELECTED-ON)

To test whether the residue really is "after decoding", I ran setting 3 (autokey XOR, s = 0) with validator a on that family's dev
rows, choosing the key from the positives only: 27 of 27 positives decode to valid JSON with one key; 20 of the 22 leftover
negatives fail it; over all 772 negatives 5 pass, 2 of them also pass the rev 2 conjunction. So the atom would cut that family's
in-sample residue from 22 to 2 here. This is one family whose decoding the designer knew in advance, so it shows the atom can
work, not that the menu generalises.

## Honest risks

- **Designer knowledge.** The menu contains the transform that the scratch check found, and I chose the classes knowing common
  protocol encodings. That is supplied domain knowledge (allowed, and recorded as supplied), but any set-1 number is SELECTED-ON.
  The fair test is the KH's decision families, where nobody on the builder side knows the encoding.
- **Menu false positives.** 515 settings x 3 validators gives many chances to fit noise. Guards: every positive must pass;
  >= 3 private NEAR units per part as in section 12; the per-NEAR-group permuted control must show no fit; held-out neg_fp is
  reported per atom.
- **Cost of a wrong decode in Go.** A transform runs on every candidate message on the full-message path, so data-plane cost
  goes into the economics record (`dataplane_perf`).
- **Not covered:** stateful ciphers, keys negotiated in the handshake, checksums over the decoded body, multi-message reassembly.

## Proposed next steps

1. CF ruling on this menu (and on whether it enters STRUCT-0 as atoms or SYNTH as a validator stage).
2. If accepted: add `transform_valid` atoms to the rev 2 greedy and the rev 3 cover as a tool PR (tier 1), with synthetic tests
   for each transform, the permuted control, and held-out neg_fp per atom.
3. The structure/1 schema gets one additive predicate kind, `{"pred": "transform_valid", "transform", "param", "start",
   "validator"}`, agreed with M1 and SYNTH-B before code.

## Addendum (15 Dec, CF note on #508): deflate maps to js but not to tv

Behaviour is unchanged; this addendum discloses it.

- SYNTH-1 maps a `transform_valid` atom to a profile/1 `tv` atom only for identity, xor1, autokey, base64 and zlib (`run/synth.py` TV_T).
  - A `transform_valid` atom on raw deflate is dropped. It is counted in the candidate's `dropped` list and in `dropped_why` as "transform deflate not in the profile/1 menu".
- The STRUCT-0 `js` predicate is offered by `compile.offer_js` over the whole compiler menu (`compile.menu_settings()`, deflate included; PI ruling, 15 Dec).
  - SYNTH-1 maps a deflate js predicate to a js atom.
  - So a raw-deflate JSON family can get a js atom, but never a tv atom.
- A js predicate whose start is above MAX_OFFSET (63) is dropped. It is counted as "js start above MAX_OFFSET 63".
- The same goes into the entrant declaration's list of supplied knowledge, next to the transform menu and js_menu_rev3.
