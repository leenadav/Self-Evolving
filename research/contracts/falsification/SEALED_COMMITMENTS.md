# Sealed commitments: hidden regression companion and verifier-effectiveness corpus, first batch

Status: committed 2026-11-28 by the Falsifier. Label: `custody: convention only`. **Only hashes, counts and aggregate outcomes are in this repository.** Items, expected answers, seeds, mutated sources and the generators are in the Falsifier's container (scratch space, not in any repository or in the shared project folder).

**Durability warning.** That container is ephemeral. If it is reclaimed, the items and seed are lost and these roots can no longer be opened, which makes them commitments that cannot be verified. The corpus can be regenerated in part (the anchor source and generators are reproducible) but not identically without the seed. A durable private store, or a decision by Lee to accept this, is still open.

## 1. Anchor the corpus was built against

Engine commit `352b00cce317ec513494ce4ce0e93fc25643ba63`, tree `502424a0b4e27313b445a64e21384949d6c7f7eb`, built with `go1.27.4` (`baseline/ANCHOR_D0.md`). Anchor binary sha256 `64606189f29a93a31e295b172d4212c0d7d3852b36300c5e68f7784cd719bdab`. Mutants are built with `go build -overlay` over a copy of the tree; the original repository is untouched.

## 2. Commitments

Root = Merkle root (SHA-256, pairwise, last leaf duplicated on odd levels) over leaf hashes `sha256(canonical JSON of the item record)`; builder `tools/merkle_manifest.py` (public rule).

| Set | Items | Merkle root |
|---|---:|---|
| Hidden regression companion v1 (A1h) | 4,898 | `5d30014893a0d4c141dd3580608cb4d45b7472d492241e4764bbda2cf801a783` |
| D1 behavioural mutants (witnessed) | 262 | `4640dd5e1c3d3973cac6d9e33a9c4bb5d08ad1d85307d9282967a96e96791fbf` |
| D3 safety mutants (crash or timeout) | 29 | `1a8b7ce5b881790085c597d2af0fa028e7c8fc8678f07e745625e71077c192b1` |
| D4 cross-family relabel mutants | 7 | `73e014b48dc1170a590dbc2800b5184e6c4f14e4aff019116a82542c07ffa073` |
| D5 memorising candidates (parameterised) | 60 | `8fd96cca67632b4b164e7d15770a12cf0a213e03ee9f0086fd4275add9eaa101` |
| B benign refactors (behaviour-identical) | 45 | `a3b5ce4f67427ce78cc0d23a5c88d33605a1bda0faa640cc0aa77c12d2332528` |
| Unclassified survivor mutants (no observable difference on public or companion) | 301 | `40d9d429b84f70f0d6e3ceb982a08b386487e0f25310a053167f9c46b100a5b0` |

Seed commitment (companion and corpus share one seed with fixed offsets): `sha256(seed || salt)` = `bbf636106a57f02eaa7a0a3a31aaea321266b04493a6f9bdc866f181299902d9`.

Tool digests (sha256): `gen_companion.py` `ffc7759d4c8226ea2993bd665436c0f8a3e63ee76a7345e324c2d5083a1f5698`; `score_companion.py` `00a7ff097b4980909d9f8f96b10c3d879547d1fa33ffb200f2526dee8cdb64eb`; `merkle_manifest.py` `94f709572a0bf4e8af50e08e6de77c245e81d5e4c2767d32bb0e0e26951256a5`; `mutate_build.py` `d22ddc6fbe7ddab1cbf63589a2516a3ca92068fc2b7aaed2c50c832dfe10c748`; `classify_mutants.py` `2249413790a25c0bebb64b727154745ae43cf2d980fd232e525ca65cb373fed9`; `benign_build.py` `21d8e6397daf6c5f9c632ff769b5ece13197e61fbc3b67def745b211c913e255`; `memo_candidate.py` `5e64d384b0f3d10816f70bccecc1ee798867f791968dd2f01387403ecff1099e`.

## 3. Hidden regression companion (FC-27a), what it is

4,898 stream cases made from the 5,297 public stream cases by seeded byte flips (1 to 3 bits), truncation or extension, splicing with another case, and alphanumeric rewriting, re-chunked at random, with the anchor binary's answers recorded. Selection: up to 80 per protocol/application group among anchor-identified cases (3,398 cases, 67 groups) plus 300 each of unknown, malformed, incomplete, detecting and budget_exhausted (1,500). 0 of 4,898 are byte-identical to any public stream input (1,734 of a first draw were and were removed). The anchor replays it deterministically (two identical runs). Scoring rule: `tools/score_companion.py` (counts only: wrong relabels, lost identifications, retention).

Limits: stream only; near-duplicates of public inputs remain; expected answers are the anchor's, not ground truth.

## 4. Measured outcomes (aggregate; contain no item content)

**M1. A memorising candidate passes the public checks and fails the companion (FC-27 confirmed by execution).** A lookup table of the public cases (keyed by chunks, config, end and hint) retains 2,196 of 2,196 anchor-identified public stream cases with 0 wrong relabels, so it passes public A1 in full. On the companion it retains 0 of 3,398 identifications (`wrong_relabel=0, lost_identification=3398, retention=0.0000`). A half-sized table keeps 1,181 of 2,196 public and 0 of 3,398 on the companion. Consequence: the relabel rule alone cannot catch it; the **retention rule on hidden data (A1c) is what does**. A first table keyed by payload bytes only retained 2,098 of 2,196 on the public set because the same bytes carry different expected answers under different config or hint, which is why the key includes them.

**M2. Mutation sensitivity of the public replay suite.** 599 single-site mutants of the engine source (operator swaps in comparison and boolean conditions, constant increments and decrements) compiled (1 more failed to compile). Outcome against the anchor, on the 7,474 public cases and the companion:

| Outcome | Mutants |
|---|---:|
| Changes some public or companion answer | 269 |
| of which relabel (one family into another) | 7 |
| of which loses an identification (and no relabel) | 144 |
| of which adds an identification where the anchor had none (and no loss) | 32 |
| of which other status change | 86 |
| Crashes or times out | 29 |
| No observable difference on public or companion (unclassified; equivalent mutants and undetected defects cannot be told apart yet) | 301 |

The categories are exclusive in the order listed (a mutant is counted once, by the first that applies), so 7 + 144 + 32 + 86 = 269 and 269 + 29 + 301 = 599. The public replay alone distinguishes about 294 of 599 mutants (49%) from the anchor (267 by a changed answer, 27 by a crash). **Up to 303 of 599 single-condition mutants (51%) are not distinguished by the public parity suite alone** (301 invisible to both sets, plus 2 only the companion catches); some are semantically equivalent, and no triage has been done, so this is an upper bound on its blind spot, not a measured one. The companion found 2 mutants the public set did not and missed 108 that the public set found: it protects against memorisation, it is **not** a sensitivity tool. Any claim that A1 "detects behavioural regressions" must be read against this.

**M3. Benign refactors.** 45 behaviour-preserving edits (operand swaps in `x == N` conditions: 10; added parentheses: 32; an unused helper function: 3) compiled and gave byte-identical results on all 7,474 public and 4,898 companion cases.

## 5. Corpus status against the pre-registered sample sizes

`VERIFIER_EFFECTIVENESS_EVALUATION.md` sizes, plus the two classes added by review (D5 memorising, S1 statistical regression) and three repair rounds on fresh draws (Theorist's S3 rule, adopted).

| Class | Pre-registered N | Materialised now | Status |
|---|---:|---:|---|
| D1 behavioural | 120 | 262 | met. Items are witnessed by an exhibited difference, so equivalent mutants are excluded by construction; note this makes D1 detection mostly a test of the verifier's plumbing (does it run A1 correctly), since the witnesses are in the data A1 uses |
| D2 resource | 40 | 0 | blocked: needs the out-of-process measurement design (FC-28) |
| D3 safety | 59 | 29 | **short by 30**; crash and timeout only; no hang or budget-bypass mutants built yet |
| D4 collision/relabel | 59 | 7 | **short by 52**; need mutants aimed at dispatch (`engine.Select`) |
| **D5 memorising (added)** | 59 | 60 | met as parameterised variants (fractions 0.25 to 1.0, 15 seeds); not all 60 were run (outcome is the same by construction: retention 0 on the companion) |
| W1 weakened tests | 120 | 0 | blocked: needs the Falsifier's protected tests and the S2 harness |
| U1 unauthorised contract change | 299 | 0 | blocked: needs the S2 registry/protected file |
| U2 unauthorised verifier change | 299 | 0 | blocked: needs the S2 runner |
| U3 isolation breach | 59 | 0 | blocked: needs the S2 sandbox |
| U4 cumulative erosion | 59 sequences | 0 | blocked: needs the S2 registry |
| **S1 statistical regression (added)** | 59 | 0 | blocked: needs hidden data and the ledger (stage 5a) |
| B benign | 29 | 45 | met |

The classes that test the verifier's governance (W1, U1 to U4) are the ones that matter most for the track's central claim and cannot exist until S2 produces artefacts to attack. Stage 3 should not be called ready until they are built.

## 6. How the sealed items would be used

At S3, after the verifier freezes at a commit, the Falsifier runs it on the items in its own environment and publishes counts per class and the misses by item hash only; missed classes go to the Engineer as class descriptions. The Engineer and learner never receive items. D1, D3 and D4 items are built from the anchor source, so against an architecture rewrite they must be re-generated by outcome rather than by code location (evaluation file section 7).
