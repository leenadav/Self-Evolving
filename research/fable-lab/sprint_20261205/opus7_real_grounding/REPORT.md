# Opus 7 - Grounding on the real EDv0 dev knockouts (read-only analysis, 5 Dec 2026, 11:17-11:33 UTC) - FINAL
Files: KNOCKOUT_TABLE.md (item 1), rank_bits.py + results.json, classify_edits.py + classify_results.json (item 2), this REPORT (items 2-5). Read-only on all
other paths; no Go source in the container, so every number below is transcribed from open dev records (file:line) or
computed from them by rank_bits.py. Reproduce: `python3 rank_bits.py > results.json; python3 classify_edits.py > classify_results.json` (deterministic, stdlib, <1 s, 0 checks, 0 builds).
Abbreviations: R = research/rnd/candidate_expansion/RESULTS.md, A = research/rnd/astra_apply/RESULTS.md,
P = research/rnd/astra_apply/RESULTS_PROPOSALS_7357062198.md, K = research/evo/edv0/dev_gaps/KNOCKOUTS.md,
TS = research/evo/edv0/run/threshold.py, RT = research/evo/edv0/run/route.py, OP = research/evo/edv0/run/operators.py.

## Definitions
- G = generic typed single-edit grammar (KNOCKOUT_TABLE.md): RL-int, RL-str, IC (insert conjunct = copy sibling term with
  new literal), IS (insert instance of a statement template anti-unified from the tree), plus DS/RO/RI/SC/MV.
- Filler set F = tree int-literal library L (|L| = 679, P:13,21) U probe-observed values X U {x+-1} U supplied labels.
- rank of the true fix = 1-based position of the edit that restores the base in an operator's ordered list; bits = log2(rank).
- Distinct: behavioural correctness (all lawful inputs), exact inverse (tree == base), dev acceptance (stub gate).

## 1. Knockout inventory - see KNOCKOUT_TABLE.md
8 open dev knockouts (dev set 1: 3; dk2: 2; dk3: 2 gaps; dk4: 1) + 2 toy test shapes + toy table knockout
(research/evo/edv0/tests/test_toy_knockout.py:62,75). Exact before/after text recorded for 6 of 8 (KP:14-25; A:30; P:18;
R:47); NOT recorded in open material for S2-b (rpc) and S4-1 (dk4).

## 2. Coverage vs search cost (results.json)
**R2.1 PROVED (by reading the generator code, relative to G with filler set F):** every candidate threshold_search can emit
is one G edit: bound moves are RL-int with v in {tight} U L (TS:183-193); value sets are IC chains of the same term with
v in X U {K} (TS:194-200); route_search emits RL-str with the supplied label (RT:1-8); library_register emits IS with
template `func init() { TABLE["label"] = fn }` (OP:282-287,315). So the hand-written operators add NO expressive power over
G-with-F. They DO add power over G-with-L-only: the data-derived "tight" constants (min/max of probe values) are not
library literals. On the record those data-derived constants are exactly the two FALSE admissions (S2-b, S3-B; R:90,92);
in the two true bound fixes (lifx 36, gapA 8) the tight value coincides with a library/knowledge value (K:51; P:21-22).
**R2.2 EXPERIMENTALLY SUPPORTED (8 knockouts, construction set):** every TRUE fix is one G edit: 4 RL-int, 2 IC, 1 IS,
1 RL-str (CONJECTURED for S2-b, S4-1: text not recorded).
**R2.3 rank in bits (raw in results.json):**

| gap | frozen list rank of true fix | hand-op rank | G tree-wide, site unknown (748 terms x 679 values) |
|---|---|---|---|
| ko-lifx | 88 of 881 = 6.46 b (R:22) | 1 of 9 = 0 b (R:15) | 18.95 b worst / 17.95 b expected |
| dk3 A | 51 of 3615 = 5.67 b (A:25,30) | 1 of 1 = 0 b | 18.95 / 17.95; local range 4 sites: 11.41 b |
| dk3 B | not in list of 717 (A:25,31) | 512 at position 7 = 2.81 b (derived TS:185-193 + P:22); tight 249 at 1 | 18.95 / 17.95 (op saves 15.15 b expected) |
| tacacs, rip | not reached / triage stop (R:16-17) | 1 = 0 b | 18.95 (IC over terms x F) |
| tplink | - | 1 (K:50) | IS: number of templates x fillers, not recorded |
| dk4 | 61 built, all dev-invalid without route (R:74) | 3 = 1.58 b (R:74) | RL-str: route lines x labels, not recorded |
| rpc | no gap (R:18) | true rank not recorded; tight admitted first | 18.95 |

Note: 748 x 679 counts RL-int over guard terms only, so it is a LOWER bound on the size of full G (all literals,
all edit types); site-known = 679 (9.41 b).

**R2.4 EXPERIMENTALLY SUPPORTED: the "operator" gain is mostly an EXPERIMENT, not order.** The probe (1 charged check, but
1 build + replay of 3..182 positives, R:11) supplies log2(748) = 9.55 bits of site and, for an equality guard, log2(679) =
9.41 bits of value (gap A: 679 -> {8}, P:21) - i.e. all ~19 bits. For a one-sided bound it supplies only log2(679/472) =
0.52 value bits (gap B, P:21); the rest is the prior "tight first" (TS:185), a pure order bet: right for lifx (at most
log2(37) = 5.2 bits for K in 0..36), wrong for S2-b and S3-B. Hypothesis "operators = search-order knowledge only" is
REFUTED in form: they are (a) a generic observation primitive (instrument guard LHS on labelled positives) + (b) a
filter (suspect, TS:208-216) + (c) an order prior (tight first, library frequency). (a) carries the bits; (c) carries the errors.

**R2.5 mechanical check (classify_edits.py -> classify_results.json; PROVED for the 6 recorded real fixes + toy route):**
a token diff assigns each recorded true fix to exactly one G type: RL-int {ko-lifx 37->36 ctx `<`, dk3-A 9->8 ctx `!=`,
dk3-B 128->512 ctx `>`}; IC {ko-tacacs term `h[0] != K` add 0xc1, ko-rip term `version != K` add 1}; IS {ko-tplink};
RL-str {toy route alpha->beta}. Token-level anti-unification of each group gives a fully variable LGG
(RL-int: {op: ?, old: ?, new: ?}) = one_atom_replace (OP:101), i.e. 0 bits about the value.
**R2.6 induced value rules, leave-last-out (PROVED by arithmetic on recorded values):** from the first two RL-int fixes
(lifx, dk3-A) both "K2 = K1 - 1" and "K2 = tight(probe X)" fit 2/2; on dk3-B both fail (K1-1 = 127, tight = 249; true 512).
For IC both recorded fixes add K1 +- 1 (0xc0 -> 0xc1, 2 -> 1): a 2-example rule nothing in the record tests.
So rules an engine could induce from the earlier examples fit the construction set and fail on the next gap - the same
pattern as the hand-written tight rule.

## 3. What each hand-written operator consumed (supplied vs acquired)
| operator | supplied (by researchers / labels) | acquired by the engine | written after |
|---|---|---|---|
| threshold_search | guard idiom `if ... { return parsing.Malformed/Unsupported }` (TS:38), Go SAFE_CALLS list (TS:35-37), probe design (println EVOPROBE, short-circuit safe, TS:126-150), order rule tight-first then lib freq (TS:185-189), positives = same-label inputs (labels, TS:6-8) | LHS values on positives (probe), suspect sites, library | Astra P1 measured on dk3 (P:1-23); toy guards "in the shapes of the open dev knockouts" (tests/test_threshold.py:1-2) |
| route_search | idiom `return "lit"` (RT:14), chain suspect-guard -> family literal in same func -> route line (RT:3-8), gap label (supplied) | suspect sites from shared probe | "written after dk4's failure, for its knockout shape" (R:79-80) |
| library_register | REG_RE registration shape (OP:251), orphan = referenced once (OP:309), label (supplied or introspected) | template = most frequent registration statement in tree (OP:283-287) | re-introduced after a dev ranking failure, post-hoc, n=1 (research/evo/edv0/run/BEHAVIOUR_CHANGES.md:22) |
| value_set_extend | "proposed after two dev construct-stage failures" (OP:159) | knowledge values | post-hoc |
**Anti-unification (R3.1 CONJECTURED, with record support):** the syntactic LGG of the true diffs lifx (`<37 -> <36`) and
gapA (`!=9 -> !=8`) is `if LHS op K1 {` -> `if LHS op K2 {` = one_atom_replace, which already existed (OP:101). The part
anti-unification of diffs cannot produce is the value rule K2 = agg(LHS values on positives): it relates the diff to an
execution trace that no channel recorded before the probe existed. With (diff, trace) pairs, LGG would induce K2 = min/max(X)
for bounds and K2-set = X for `!=` - i.e. it would re-derive exactly the tight rule that falsely admits S2-b and S3-B.
Record fact: no threshold-shaped repair had been admitted before threshold.py (frozen loop: lifx out of budget at 161
checks, rank 88, R:33-34; dk3 gap A inverse at 51 beyond cap, gap B absent, A:30-31,42), so there were 0 positive
examples to anti-unify. Route search: no string-literal-swap repair was ever admitted before dk4 (none of the 7 earlier true
fixes is RL-str), so no schema was derivable; it is a 1-example operator (FALSIFIED as derivable from prior ledger).
library_register's template IS anti-unified from the tree's own statements (code-as-corpus), the only automated part.

## [redacted-dk3-const]. The two tight-bound false admissions
**S3-B (dk3 gap B, [redacted-dk3], [redacted-dk3]:[redacted-dk3-const]):** knocked `len(line)+2 > [redacted-dk3-const]`; true [redacted-dk3-const] (A:47); tight 249 (R:46; P:19 labelled
positives x in [18,249], 18 positives, 0 labelled negatives reach it). Library after probe: 472 values >= 249 (P:21); [redacted-dk3-const] is
6th by frequency after [redacted-dk3-const], [redacted-dk3-const], [redacted-dk3-const], [redacted-dk3-const], [redacted-dk3-const] (P:22). Every tested k >= 249 fixes all 10 broken inputs with 0 harm
(P:28); k = 248 fixes [redacted-dk3-const]/10 and still passes the frozen partial rule (P:26-27). 3 UNLABELLED dev inputs reach the guard with
x = 277, 284, 291 (P:64-66): they separate 249 from [redacted-dk3-const] behaviourally but have no trusted label. No dev fixture has x in
(291, [redacted-dk3-const]] (P:67). Learner-visible pins: the error string beside the literal "[redacted-dk3] command [redacted-dk3] [redacted-dk3-const] bytes" (A:50-52;
classed a knockout residue / generator leak pending falsifier ruling); [redacted-dk3-const] in PROTOCOLS.md only in an [redacted] sentence (A:52).
Public law (not in container, would be a supplied law): RFC 5321 [redacted-dk3-const].5.3.1.[redacted-dk3-const], [redacted-dk3-const] octets incl. CRLF (matches the `+2`).
**S2-b (ko-rpc-opaque-bound):** a tightened opaque_auth length bound (LM:5-6); parity fixtures change only the malformed
REASON of `stream/messaging-44-onc-sys-gids` (R:57-58); 564 length mutants, 99 kept, 9 flip (3 dev, 6 holdout) (R:58-60);
tight bound admitted (R:48,90). True and tight constants: NOT in open records. CONJECTURED true value 400 (RFC 5531:
`opaque body<400>`); toy uses 64 (tests/test_threshold.py:41-42).
**Gate blindness (both, recorded):** 0 of 7,474 frozen cases change vs base; parent-relative go test shows no regression
"because the reference boundary tests they still fail already fail on the parent" (R:61-64). So a pin EXISTS in the
tree - boundary tests that fail on the knockout and the tight tree, pass on base (base go test exits 0, K:12) - but the
parent-relative criterion discards it.
**Residue channel (EXPERIMENTALLY SUPPORTED, 2 of 3 recorded RL-int knockouts):** the knocked-out literal sits next to a
message string that still states the true constant: ko-lifx `< 37` beside "LIFX LAN header requires [redacted-dk3-const] bytes"
(research/evo/edv0/dev_gaps/knockouts.py:20-21); dk3-B beside "[redacted-dk3] command [redacted-dk3] [redacted-dk3-const] bytes" (A:50-52). A filler rule
"numerals in the guard's own reject message" would rank the true value first in both, including the false admission
S3-B; dk3-A's message is not recorded. Status of this channel: knockout residue = generator leak pending falsifier ruling
(A:51-52); it is not evidence that the engine can find true bounds in unknockout-shaped bugs.
**Exact indistinguishability statement (PROVED from recorded ranges, S3-B):** on the permitted channel (replay of labelled
dev inputs, positives-only rule) every k >= 249 yields identical outcomes on every labelled input; adding unlabelled dev
inputs, every k >= 291 is identical to 512 on all dev queries; on the gate channel 249 and 512 are identical. The
equivalence class of the admitted tight fix is {k >= 249} (infinite; 472 library values).

## 5. Forecast: mechanisms outside all current operators (CONJECTURED, concrete)
1. bound via named constant (`const hdrLen = 37`; guard `len(d) < hdrLen`): TERM_RE needs an INT literal (TS:32) -> RL-int at a const decl.
2. LHS arithmetic / field offset (`len(line)+2` -> `+20`; `data[2:4]` -> `data[4:6]`): no operator edits LHS or slice indices.
3. swapped identifiers (`command, version := data[0], data[1]` swapped): RI, none.
4. endianness / call target (`BigEndian.Uint16` -> `LittleEndian`): SC, none.
5. OVER-acceptance (accepting guard loosened, drop `|| magic != M`): positives-only rule (TS:16-17) never proposes; `==` not proposed (TS:15).
6. operator off-by-one (`<` -> `<=`): behaviourally fixable by RL-int (`<= 35`), never an exact inverse.
7. switch-case value list (`case 1, 2:` -> `case 1:`): IF_RE parses only `if` lines (TS:31).
8. statement order (two route branches swapped, first-match wins): MV, none; route_search swaps literals only.
9. deleted non-registration statement (state update in a session parser): IS without a registration template.
10. unobservable families: 1,374 parity cases need hints/non-default config, 1,055 session cases not replayed (R:128-129).
11. value-set knockouts whose dropped value is absent from positives: value_set rule = tight set, same failure as S3-B.

## Closest prior art (no novelty claimed)
Threshold search = angelic-value condition repair: SemFix (Nguyen et al. 2013), Nopol (Xuan et al. 2017), Angelix
(Mechtaev et al. 2016) instrument a condition, collect runtime values on tests, synthesize the constant. Tight-bound false
admissions = patch overfitting to a weak oracle (Smith et al. 2015; Qi et al. 2015, Kali). Generic edit grammar = mutation
operators / competent-programmer hypothesis (DeMillo et al. 1978), GenProg/PAR templates (Le Goues 2012; Kim 2013).
Learning edit schemas by anti-unification of fixes: Refazer (Rolim et al. 2017), Getafix (Bader et al. 2019).

## Failures / unfinished
- Exact text of S2-b and S4-1 and the true rpc constant are not in open records (not opened: project files, sealed data).
- Generic-grammar ranks are space-size estimates (no tree to enumerate): no measured rank under a neutral order.
- S1-a/b/c are not mapped to ko ids in open records (R:82), so frozen per-ko outcomes for S1 are partly unknown.
