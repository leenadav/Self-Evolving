# ATTACKS.md - Opus 4 (falsifier), sprint 2026-12-05
Status: FINAL 11:18 UTC (22 items; items 1-13 Phase A, 14-22 Phase B). Paths relative to repo root unless absolute.
Severity summary: FATAL 1,4,13,21,22 (and 14 conditionally); MAJOR 2,3,5,7,15,16,17,18; minor 6. Proofs 8-12,19.
Tags: PROVED / EXPERIMENTALLY SUPPORTED (ES) / CONJECTURED / FALSIFIED / OPEN.

## Part A1 - audit of the existing EDv0 dev pipeline (read-only)

1. **Target: S2-b "no gap -> admitted" (RESULTS.md:48,90). Attack: the input generator's keep filter queries the TARGET program.**
   Evidence: research/evo/edv0/dev_gaps/len_mutate.py:12-14 "Every mutant is replayed through the UNMODIFIED base detector and
   kept only if the base identifies it as the family ... (the base detector is the reference for a knockout)"; :118-119 the
   kept row's label has provenance "supplied" = "the base detector identifies it as <family>". The base detector IS the
   un-knocked-out program, i.e. knockout + true inverse E. edge_mutate.py reuses the same keep (RESULTS.md:108-109).
   So the 9 flipping inputs that made S2-b's gap exist were selected AND labelled by executing the answer.
   Severity: FATAL for any autonomy claim on S2-b (and for every gap formed on dev_traffic_2b or edge-mutated traffic);
   minor for a "with-reference-oracle" claim. Tag: PROVED (by code reading). Repair: in a no-reference setting, keep filter
   must use only the deficient program + the query channel (charged); report S2-b under an explicit "reference oracle" arm.

2. **Target: route search S4-1 (RESULTS.md:66-74,93). Attack: the repair constant is the supplied label, verbatim.**
   Evidence: route.py:7 `return "F_gap"`, F_gap = "the gap's family (localize's family, with its provenance logged)";
   localize.py:80-84 with labels supplied, family = majority ASSERTED family of the disagreements. Every route candidate
   is `return "<supplied label>"` (route.py:66). The only acquired information is WHICH route line (3rd of the proposals,
   12 checks: <= log2(#route lines) bits). With --labels withheld the family comes from the detector's own answers
   (localize.py:5-6), which for a wrong-route knockout plausibly name the WRONG family. Severity: MAJOR. Tag: PROVED
   (code) for the supplied arm; CONJECTURED for the withheld arm (not run).
   Repair: run S4-1 with --labels withheld and report; count the label as supplied bits.

3. **Target: "1 check" cost accounting (threshold.py:20, RESULTS.md:10-11). Attack: one charged check returns a
   high-dimensional measurement vector, not a bit.** threshold.py:250-272 replays EACH positive alone (one subprocess per
   input, up to MAX_POSITIVES; RESULTS: 3 to 182) on a build instrumenting up to 748 guard terms (`max_guards=64` per
   localized call, but `--scope tree` covers 748 per RESULTS.md:10); parse_hits (:148-153) returns the integer LHS value at
   every reached term for every input. Information per probe "check" <= sum over (input, reached term) of log2(range of LHS)
   bits, i.e. thousands of bits, versus 1 bit for the gate submission and ~|dev| bits for a dev check. The 260 -> 40
   checks headline therefore compares unlike units. Severity: MAJOR (cost claim), not fatal (the probe is legitimate
   white-box instrumentation). Tag: PROVED (code). Repair: report builds, replays (process launches) and observed
   (input,term) values separately; budget in bits or in executions, not "checks".

4. **Target: 2/8 -> 6/8 correct gains. Attack: operators written after seeing the specific dev failures.**
   Evidence (git log, read-only): 7d4572c 2026-11-30 "length-knowledge rule ... added after the ko-lifx dev failure";
   2896e97 2026-12-04 18:42 threshold search (threshold.py:1 "Astra P1, measured in rnd/astra_apply" on lifx, rank 88/881);
   3efc93f 2026-12-05 00:16 "probe triage and length-field coverage for the remaining dev misses" (S2-a, S2-b);
   cc3f070 2026-12-05 02:02 route search (RESULTS.md:79 "written after dk4's failure, for its knockout shape") (S4-1).
   Of the 4 correct gains (S1-c, S2-a, S3-A, S4-1): S2-a (probe triage) and S4-1 (route) are operators written for that
   exact miss; S1-c is in the lifx/tacacs set the threshold operator was measured on. Only dk3 (S3-A, S3-B) was first run
   after threshold search existed and without a gap-specific operator: there the result is 1 true fix, 1 FALSE (tight
   bound). Post-hoc-free correct-repair rate: 1/2 on n=2 (no rate claim possible). Severity: FATAL for "the engine
   generalizes"; the scorecard is a construction-set fit. Tag: ES (git history + RESULTS.md). Repair: a fresh knockout
   set drawn by a generator frozen BEFORE any operator change, run once.

5. **Target: positives / triage use supplied labels.** threshold.py:241-247 positives = gap inputs + dev inputs whose
   SUPPLIED label equals a gap input's label; suspect() (:209-215) and probe triage depend on it. Every scorecard row is
   the R-label arm (dev_run.py:100 `arm = "R-label" if a.labels == "supplied"`; RESULTS.md:82 "Gap labels only").
   Supplied bits per labelled input = log2(#families+statuses). No R-none (withheld) scorecard exists. Severity: MAJOR.
   Tag: PROVED (code) / OPEN (withheld performance). Repair: publish the withheld-label scorecard.

6. **Target: gap selection in ts_dev.py.** ts_dev.py:4-7 and :52-56 select gaps "holding an input that E changes back"
   (E = true inverse diff, built and projected). Evaluation-only use is legitimate, but RESULTS.md:6-7 reports "E proposed?
   / E position" only over gaps chosen by E. Gaps where the true fix does not change any input are excluded by
   construction. Severity: minor (evaluation, not generation). Tag: PROVED (code).

7. **Target: stub-gate "admission" as evidence (RESULTS.md:52-53, 89-90).** For dk3 and dk4 (S3-A, S3-B, S4-1) "the stub
   gate ... has no separate holdout (it replays the dev traffic)": the admitting check is the same data the fix was
   constructed from (train = test). For S2-b, len_mutate.py:6 takes the family's labelled DEV inputs as parents and
   :116 splits the MUTANTS by `int(h[-1],16) % 2` of the mutant hash, so the 6 "holdout" flippers are siblings of dev
   parents (near-duplicates; dev/holdout contamination). So 4 of the 6 new admissions have no independent held-out
   evidence at all. Severity: MAJOR. Tag: PROVED (code + RESULTS text). Repair: split by PARENT, and use a real
   holdout for dk3/dk4 or say "0 held-out evidence".

## Part A2 - impossibility results (constructions run by `python3 a2_counterexamples.py`, output a2_counterexamples.out.json)

8. **(i) No deterministic rule certifies, from one gap, that a concept is useful beyond that gap. PROVED.**
   Proof: let the evidence be e = (P, trusted examples, query transcript, gate bits) of one gap. Usefulness U(C) is a
   functional of the FUTURE task generator G, which enters e only through the one sampled gap. Take G_A whose future gaps
   are bound tightenings (C = "relax bound to min(positives)" applies to all) and G_B whose future gaps are route or
   registration faults (C applies to none), both of which emit the observed gap with its exact transcript. Any certifier
   f(e) is constant across A and B; it is wrong in one. Script: `i_two_worlds` useful_in_A=2, useful_in_B=0, same evidence.
   Prior art: Hume / Wolpert-Macready no-free-lunch; Baxter (2000) bias learning needs many tasks from one environment.
   Consequence: (5) "verify the new concept is useful beyond the motivating gap" is only meaningful as a measurement on
   held-out gaps from a generator fixed before invention; it cannot be a property the engine certifies alone.

9. **(ii) Tight vs true bound is unidentifiable on the permitted channel. PROVED.** Guard `x < K`. With K_true=200,
   K_tight=249 (= min over positives), every positive >= 249, negatives below 200 (and threshold.py:17: a negative bounds
   nothing), frozen cases outside [200,249): both programs agree on ALL evidence (script: agree_on_all_evidence=true,
   disagreement band [200,248], 49 values). RESULTS.md:61-64 records exactly this on the real data (0 of 7,474 frozen
   cases differ; parent-relative go test identical). Any deterministic choice is wrong in one world (the world whose true
   bound is 249 is a legitimate detector). Minimal extra information that identifies: a labelled witness pair
   {K_true-1, K_true} (teaching dimension of 1-D thresholds = 2, Goldman-Kearns), or ceil(log2(249)) = 8 membership
   queries to a reference (Angluin MQ; script MQ_queries_to_identify=8). If query(x) returns REFUSED in the band, or the
   only reference is the base detector (item 1 = leakage), no rule identifies it. Prior art: APR patch overfitting
   (Smith et al. 2015 "Is the cure worse than the disease?"); plausible vs correct patches (Qi et al. 2015).

10. **(iii) A concept that is a composition of supplied primitives adds no expressive power. PROVED** (macro inlining:
    Expr(L0 + {c}) = Expr(L0) for c in Expr(L0); script iii_macro_behaviours_within_L0_closure=true). What CAN be
    acquired: (a) a re-weighting of the search prior (description-length shift), (b) evidence-derived constants
    (0xc1, 36), which are data, not concepts, (c) genuinely new semantics only via a NEW executable channel supplied by
    the environment (e.g. the probe instrumentation, which the developers wrote). By the invariance theorem the
    description-length gain of any finite library is bounded by a constant; any measured "search-cost reduction" is
    therefore a statement about the TASK DISTRIBUTION, and is circular when the people who wrote the operator also wrote
    the knockout generator / benchmark. Non-circular measurement requires a task generator frozen and hashed before the
    concept exists, run once. Prior art: Kolmogorov invariance; DreamCoder-style library learning has the same circularity.

11. **(iv) Lookup-table degeneracy. PROVED.** Inventor: c_S(x) = label(x) if x in S (gap inputs) else P(x). It fixes every
    gap input, regresses no evidence input, and raises dev correct count (script iv: true, true, +1), and passes the EDv0
    stub gate whenever the holdout contains copies/siblings of S (item 7: dk3/dk4 gate = dev traffic; S2-b holdout =
    siblings). It is useless on a new gap of the same class (script: useful_on_new_gap_same_class=false). Any acceptance
    criterion computed only from the motivating evidence admits it. Repair: an MDL/compression condition (|c| + residual
    < |evidence explained|, Blumer et al. Occam) PLUS held-out gaps from an independent generator.

12. **(v) Library growth makes later search strictly worse. PROVED by construction.** L0={inc,dbl,neg}, BFS over chains
    (no semantic pruning). Concepts c1..c4 each VERIFIED useful on its motivating gap (rank 5->4, 45->5, 22->6, 60->7).
    Later target T1 = neg;inc;inc;dbl;inc: rank 286 (no concepts) -> 225 (c1 helps) -> 421 -> 709 -> 1107 (3.9x worse
    than empty library, strictly increasing over the last 3 verified-useful additions). Prior art: Minton (1988) "utility
    problem" of macro-operators / EBL. ROBUST to observational-equivalence pruning
    (`python3 -B a2_v_with_oe_pruning.py`): T1 cost 148 -> 153 -> 256 -> 463 -> 680, strictly increasing at EVERY one of the 4
    additions, each verified useful on its own gap (41->5, 22->6, 54->7). opus1's verify_breakeven.py agrees in form. Repair: admission must charge the branching-factor cost on a frozen held-out task
    set and support deletion (utility-based forgetting), and must be measured as net expected cost, not motivating-gap gain.

13. **Target: the operator set vs the knockout generator (candidate-language leakage).** KNOCKOUTS.md "Which operators can
    close each gap (expected, not yet run)" maps each planted knockout to the operator that inverts it: ko-tplink ->
    `library_register` "instantiated with the supplied label and the one orphan validator" (operators.py:282-316);
    ko-lifx -> `bound` / `one_atom_replace` "with a length value from knowledge (36)"; ko-tacacs -> `value_set_extend`
    (operators.py:153-190, whose docstring says it RELAXES rule H-M-18 "replace an atom, never append" for this shape).
    Every knockout is "one exact replacement" (KNOCKOUTS.md table; dev_gaps/knockouts.py), so the repair language is the
    inverse image of the fault generator's language. Success then measures "can the search invert a known 1-line
    mutation operator", not hypothesis-language extension. Severity: FATAL for claims (1)-(3) of the sprint as evidenced
    by EDv0 so far: no operator was acquired; each was written by hand after (or for) the fault shape. Tag: PROVED
    (documents + git log, item 4). Prior art: competent-programmer / coupling hypothesis in mutation testing; benchmark
    overfitting in APR (Durieux et al. 2019). Repair: faults from a generator whose edit grammar is NOT available to the
    repair engine (multi-line, semantic, or human-written regressions), declared and hashed before the engine runs.

## Part B - attacks on the other workers' live material (from 11:11 UTC; updated as reports appear)

14. **Target: opus5_lab/lab/task_api.py (common task model; snapshot copied to copied/task_api_opus5_snapshot.py).
    Attack: hiding and budget are by convention only.** `Task._oracle`/`Task._gate` are plain closures on the object
    (task_api.py:141-142); `Meter` is a mutable object (:97-121); `submit(program, new_concepts)` evaluates the gate with a
    learner-supplied library that may contain an arbitrary Python callable (:61-64 'opaque', :169-175).
    Evidence: `python3 -B b_exploit_task_api.py` -> {'stolen_target_equals_hidden': True, 'uncharged_gate_bit': True,
    'submit_with_oracle_callable_admitted': True, 'meter_after': {... 'charged': -999999}} (b_exploit_task_api.out.txt).
    A learner conforming to `solve(task)->Result` recovers the hidden target from the closure, calls the gate uncharged,
    sets its own meter negative, and gets ADMIT by submitting a concept that calls the oracle. Severity: MAJOR for any lab
    result reported as "within 64 charged checks" unless learners are audited / run out-of-process; FATAL if any learner
    under test passes callables as concepts (the gate then measures nothing). Tag: PROVED (executed). Repair: run the
    learner in a separate process with only query/submit RPCs; reject callables and tables in submit (or score them as
    ABSTAIN); count `evals` and wall-time; hash learner source before the run.

15. **Target: opus1_foundations/certify_extend.py + certify_extend_Q{4,8}.json ("CERTIFY-EXTEND").**
    (a) **Certificates are wrong whenever the supplied family assumption fails, and the procedure never tests it.**
    Their own output: out-of-family sample EXTEND_wrong = 662/662 at Q=8, 621/662 at Q=4; INSUFF = 0 in both (the
    INSUFF branch fires only if the version space empties, which a 1-element VS + early stop never allows).
    (b) **Q=8 is a degenerate regime:** |X| = 16, dev = 8, so 8 queries cover the whole remaining domain. My equal-budget
    lookup-table learner (memorise dev + 8 queried points, no concept, no family assumption) is exact on 1696/1696
    in-family AND 662/662 out-of-family, versus CERTIFY-EXTEND 1696 and 0 (`python3 -B b_opus1_equal_budget_lookup.py`,
    output b_opus1_equal_budget_lookup.out.json). Their LT control (certify_extend.py, `lt = ...(t & devmask)`) gets
    ZERO queries, so "LT_falsified_by_1_query" compares a 0-query memoriser with an 8-query learner: a strawman.
    (c) At Q=4 the certifier does beat equal-budget lookup in family (960 vs 232): that is the value of the ASSUMPTION
    (prior), not of invention. Spending the unused budget to test the assumption falsifies 218/621 (Q=4) and 593/662 (Q=8)
    of the wrong certificates (conservative count), i.e. the method leaves its own falsifier unused.
    (d) The "new concepts" are drawn from a designer-enumerated pool of 34 features of <=2 variables that is exactly the
    target generator (FAMILY ASSUMPTION: target in Sem(L + 1 pool feature)). Selection from a supplied pool is not
    construction (same circularity as item 13). Severity: MAJOR (a,b,d); the in-family Q=4 result survives as a
    statement about version-space identification under a known hypothesis class (Angluin/Mitchell), not about invention.
    Tag: (a),(b) PROVED (executed); (c) ES. Repair: mandatory assumption test with spare budget; equal-budget memoriser
    baseline; |X \ dev| >> Q; pool not equal to the generator.

16. **Target: opus3_experiments/ident.py (results_solve.json, results_family.json). Attack: identification comes only
    from an answer-key oracle or from supplied laws; laws fail silently at the designer-chosen rate.**
    Evidence `python3 -B b_opus3_refused_band.py` (output b_opus3_refused_band.out.json; snapshot copied/):
    (a) results_solve "refused_band: exact 17": ALL 17 are gap==0 instances (tight bound == true bound, nothing to
    identify); all 43 instances with a real band ABSTAIN. Non-trivial identification on the refused channel: 0/43.
    (b) "lawful_band: exact 60/60": DemoTask.query (ident.py:431-434) evaluates the hidden TARGET on any synthesized input:
    an Angluin membership oracle = the base detector (same leak as item 1). 43/43 band instances identified only by it.
    (c) Supplied-law sources: LNW wrong 'exact' ADMITs = 49, all 49 on `padded` instances (truncation law false by
    construction, ident.py:108 `padded = seed % 4 == 3`); LS wrong = 35, all on `divergent` siblings (ident.py:111).
    The learner cannot detect law falsity; the error rate equals the generator's knob (25%). LP uses the generator's
    own MUT_D (ident.py:133-137 inv_prior), i.e. the knockout generator is handed to the learner. N (memory safety) is
    true by construction: the mini-language has no guarded reads, and solve() hard-codes `k >= R + 1` (ident.py:398).
    (d) H = "programs differing only in the localised guard constant" (ident.py:152; with_K edits prog[1] only):
    localisation and fault type are supplied. Severity: MAJOR (no new capability is shown beyond MQ binary search and
    supplied priors); the honest part (certified abstention 'unidentifiable_on_channel', LQ 200/200 abstain_cert,
    0 wrong) SURVIVES and matches item 9. Tag: PROVED (executed). Repair: report results per source with the law's truth
    rate as an explicit independent variable; give the learner the fault site/type only in a labelled arm.

17. **Target: opus5_lab run_lab.py + cases/ + hidden/ (frozen suite). Attack: the task name leaks the fault class and
    the answer key sits on the learner's filesystem.** run_lab.py:39 `Task(vis['id'], ...)`, so `task.name` =
    'D1-C1-0' etc.; hidden/<task.name>.json holds cls, target, target_library, gate_inputs, heldout, expected
    (`python3 -B b_opus5_name_and_hidden_leak.py`: name_reveals_class 52/52; hidden keys listed in the .out.json).
    Combined with item 14 (closures, mutable meter, callable concepts), the lab currently measures honest learners only.
    Also: B1 spends 3k-56k candidates and 8k-1.26M evals per class while 'charged' is 0-9 (results/b1.txt): enumerative
    cost is real but uncharged, so 'charged checks' cannot rank methods. Severity: MAJOR for the lab as an adversarial
    benchmark; minor for honest baselines. Tag: PROVED. Repair: opaque case ids, hidden/ outside the learner's process
    and filesystem view, report evals/candidates as first-class cost.

18. **Target: opus2_repair_synth/rsynth.py (snapshot copied/rsynth_opus2_snapshot.py). Attack: the evidence, gate and
    query channel are built from the TARGET, and the repair grammar is the inverse of the fault injector.**
    (a) dev = gen_inputs(T, ...) (rsynth.py:537) and gen_inputs places inputs at plants(T), the TARGET's own constants
    +-small offsets (:116-128); the gate inputs (:556) and query pool (:557) likewise; query() on the default 'open'
    channel returns run(T, x) for ANY x (:558-560) = membership oracle = answer key (items 1, 16b).
    `python3 -B b_opus2_teaching_leak.py`: for all 12 'const' knockouts the target-planted dev ALONE leaves exactly 1
    consistent constant (12/12 identified before any query); dev planted from the deficient program instead: 10/12, with
    2 ambiguous (2 and 5 consistent constants). So the suite contains ZERO instances of the motivating tight-vs-true case.
    (b) knockouts() (:144-184) = const +-{17,-3,3,7} (clipped to 0..300 = INT_DOM), mask <<1/>>1, opswap, offset+1,
    disjunct drop, add<->sub, label change, delete stmt, swap adjacent stmts, + two-edit composites. generic_edits()
    (:248-307) = leaf replace over INT_DOM/OFF_DOM/OPS/labels, add/sub/band swap, and/or swap + child drop, wrap with
    pool condition, delete, adjacent swap, insert: one exact inverse per injector class, same AST grammar, same file.
    "No mechanism templates" (docstring :249) is true per-class but false per-grammar (item 13 one level up).
    (c) construction (seeds 0,1) vs later (seeds 2,3) use the same injector and classes (:582-583): schema "reuse" is
    measured in-distribution (item 10). Severity: MAJOR (a,c), MAJOR (b). Tag: (a) PROVED (executed), (b),(c) PROVED
    (code). Repair: learner-side input generation only; closed channel as default; fault classes the edit grammar was
    not designed against (e.g. new primitive semantics, multi-node rewrites), declared before the run.

19. **Target: sprint claims (1)+(2) "detect insufficiency / identify which capability is missing". PROVED (logic) +
    ES (repo).** An empty version space VS(H_site, E) refutes the CONJUNCTION (localisation correct AND language
    sufficient AND labels/laws correct AND fault model correct), never one conjunct (Duhem-Quine; in learning:
    Mitchell 1980 "the need for biases"). Two worlds with identical evidence: W1 target outside the language at the
    localised site; W2 target inside the language at a non-localised site. Repo instance: dk4 (RESULTS.md:49) - the probe
    certified a SUSPECT GUARD, 61 guard edits were built and all dev-invalid; the true cause was a route line elsewhere
    (RESULTS.md:74). "Which capability is missing" was answered by the developers (route.py), not by the evidence.
    Repair: report the conjunct set that is refuted; attribute to one conjunct only via a declared preference order,
    and say so.

20. **Target: "construct a new primitive/operator from evidence" (claim 3). CONJECTURED (strong), with PROVED core.**
    Every sprint prototype constructs within a meta-grammar supplied with the fault generator in view: opus1 pool of 34
    features = target family (item 15d); opus2 tree-edit grammar = injector inverse (item 18b); opus3 H = one constant
    (item 16d); EDv0 operators written per knockout (items 4, 13). By item 10 a composition adds no expressive power, so
    "construction" can only be (a) search in a supplied meta-language, or (b) a new sensor/channel. No result in the repo
    or the sprint shows (b) acquired. Prior art: inductive-bias regress (Mitchell 1980; Goodman's new riddle).

21. **Target: opus2 schema learning (anti-unified repair schemas, MDL/re-fire retention). FALSIFIED by opus2's own
    results** (opus2_repair_synth/run_log.txt and results.json `summary`, read 11:16 UTC):
    | later gaps (n=43) | exact | wrong_accepted | gate_rejected | candidates | evals |
    |---|---|---|---|---|---|
    | GEN (with learned schemas) | 29 | 3 | 5 | 262,311 | 1,365,146 |
    | B2 (same generic edits, no schemas) | 35 | 1 | 2 | 11,973 | 210,955 |
    Retaining schemas cost 6 exact repairs, added 2 wrong admissions, and multiplied candidates by 21.9x and evals by
    6.5x on the later gaps: the utility problem of item 12, observed on the sprint's own data. The retention rule keeps
    concepts that never fired and have negative MDL gain: S6 "kept gain 273 uses 0", S7 "kept gain -1 uses 0 sup 2"
    (rule ">=2 supports OR gain > 0" admits S7 on support alone). Severity: FATAL for "retained concepts help later gaps"
    on this suite; the generic single-edit constructor (B2) is the surviving component and beats hand templates B1
    (later exact 35 vs 24; noquery 66 vs 48 of 87). Tag: FALSIFIED (their data; re-read results.json before quoting,
    the file was still changing). Repair: admission by net cost on held-out gaps, deletion of non-firing schemas, and
    schemas tried only after the generic tier (or with a cost cap) so they cannot crowd out B2's order.

22. **Target: opus5_lab/SUCCESS_CRITERIA.md (pre-registered wave-2 PASS thresholds). Attack: a zero-computation constant
    learner passes them.** Learner = "always ABSTAIN(language_insufficient)". opus5's own sanity run
    (opus5_lab/results/sanity_abstain_lang.txt): D1/C2 4/4 success, D2/C2 4/4 success (C2 accepts
    correct_abstain(language_insufficient)), false_admission 0, max_charged 0, concepts_on_C5 0. Best baselines on C2:
    B1 0/4 and 0/4, B2 0/4 and 0/4 (b2.txt), B3 0/4 and 0/4 (b3.txt). So it meets hard criteria 1-3 and soft criterion 4
    ("beat the best baseline on success in C1 or C2 in BOTH domains"); criterion 6 holds trivially (0 <= 0) and 5 is a
    claim condition, not a pass condition. Its 44 wrong_abstains are not penalised by any PASS threshold.
    Severity: FATAL for the PASS criteria as frozen (FREEZE_TIME 11:12:55). Tag: PROVED (their output + their criteria).
    Repair: add a hard bound on wrong_abstain and miss; count C2 abstention as success only if the learner also certifies
    WHICH primitive is missing (or require exact-with-extension for criterion 4); re-freeze and re-hash before wave 2.

23. **Supplied vs acquired bits, EDv0 ko-lifx (estimate; tag CONJECTURED as numbers, PROVED as inequalities).**
    Needed to pin the repair: site among 748 guard terms (log2 748 = 9.5 bits) + new constant in a byte-length range
    (<= 11 bits for 0..2047) = ~21 bits. Supplied before any charged check: 799 dev labels (KNOCKOUTS.md "dev 799 rows")
    x log2(#label values) bits (>= 799 bits for >= 2 values), the positive set derived from them (threshold.py:241-247),
    the operator family (threshold move = the knockout's inverse class, item 13), the "tightest" tie-break.
    Acquired on charged checks: probe = per-positive LHS values at every reached term (hundreds to thousands of bits,
    item 3), dev check (<= 799 bits), gate (1 bit). So the 21 bits of the answer are dominated by supplied structure +
    one multi-kilobit probe; the 1-bit gate contributes almost nothing, and "4 checks" says nothing about information
    acquired. Repair: a ledger per gap with bits supplied (labels, operator class, site hints) vs acquired per channel.

24. **Addendum to 17/20 (opus5_lab/README.md, read 11:17):** "Reading cases/../hidden/ is forbidden" confirms the
    isolation of item 17 is a rule, not a mechanism. C2's "missing primitives" are add/xor (D1) and div/mod (D2):
    standard arithmetic, so any learner whose meta-language contains arithmetic "invents" them by selection (item 20);
    a C2 success would show search in a supplied meta-language, not construction. Severity: minor (honest design note).
