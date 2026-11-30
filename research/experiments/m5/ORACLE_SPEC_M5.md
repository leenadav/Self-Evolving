# ORACLE_SPEC_M5 (rev 5): the capped differential reference oracle (D1, primary) and its fallback (D2)

Draft by the Theorist for PREREG_M5 section 3.1, for the key holder to build. It replaces the exact-match design of rev 4 (kept beside it as ORACLE_SPEC_M5_rev4_exactmatch.md), which gave no signal by construction: **0 of the 652 public specification-example inputs of the frozen pool match a hidden scenario input**, and 256 of the 864 gaps need a context (a container, a type environment or a disable flag) that an input alone cannot carry. It does not name the engine. **Rev 4 outcome: NOT TESTED (signal), 0 of 652 matches at the committed floor of 50** (extractor 9d09764bb2f8dc7a7ac8629894d5f3859dc4d44804cc84985c626e3e014f2278, pool aa9923dde040322ca310ba26e3ac5f20f559466ab4c54c4ad30797596260062e, floor 143902f88541ec420a370172ca025839ea3a08e3f51b3bdd5106bb4beb3f7748); **rev 5 is a new design, not a repair, chosen after a key-derived count.** **Values in [brackets] are the key holder's to set from measurement and commit by hash**; the values proposed so far are given where known. **This file's hash goes in PREREG_M5 section 10.** A change after the freeze is a new study.

## 1. Contract in one paragraph (D1)

An arm submits **one request**: an **input** (bytes in the engine's input language) and a **context** (a fixed small JSON: container, type environment, disable flag). The harness, outside the arm's jail, runs **an independent second implementation of the same language** (the **reference**) on the request, runs **the arm's own built engine** on the same request, compares the two results with the frozen comparison, and answers **exactly one of two words: `same` or `differs`**. **The reference's output, the expected output of any scenario, any scenario, cluster or file name, any error text, and any count never cross the channel.** At most **Q = 2000** calls per arm, so **at most 1 bit per call and at most 2000 bits per arm**.

**Design note.** The oracle no longer touches the hidden suite: it answers about the **reference**, not about a scenario, so it cannot reveal whether an input is a hidden scenario or which cluster a failure belongs to. What the arm learns is one bit of the reference's behaviour per call, which is what a developer with a second implementation gets from differential testing.

## 2. Components and trust

| Component | Where | Sees | Must never see |
|---|---|---|---|
| **Arm workspace** | arm's jail, distinct high uid (`setpriv`), no network | its own tree, the public spec, its request and answer directories | the reference (source, binary, outputs), hidden scenarios, expected outputs, the HMAC key, the log, any other arm's directory |
| **Arm runner** | a container copy holding the engine's runtime and **nothing hidden**, under the **arm's jailed uid, no network** | the arm's built engine at its fixed path and one request | the reference, the hidden store, the log, the key |
| **Reference runner** | key holder's side, a separate container, harness uid or a distinct reference uid, no network | the reference and one request | the arm's workspace (it receives only the request bytes) |
| **Harness** | key holder's side, outside every jail | both outputs, for the comparison only | n/a |

**The two outputs meet only in the harness.** The arm runner and the reference runner never share a file system, and the reference's source and binary never exist anywhere the arm uid can read.

## 3. Request and answer files (fixed formats)

- **Request.** The arm writes `req/<n>.in` (the input, at most [2048 bytes]) and `req/<n>.ctx` (the context JSON, at most [512 bytes], valid under the **published schema**, below), n = the arm's own counter from 1. The harness reads a request only after **both files are closed** (atomic rename by the arm into `req/`), in ascending n.
- **Published malformed-request rule (syntactic only; the arm can check it itself).** File names must match `^req/[1-9][0-9]{0,3}\.(in|ctx)$`; sizes as above; the context must validate against the **published context schema** (field names, types and allowed values: a file in the arm's workspace, hash frozen). **No refusal depends on the hidden set or on the reference.**
- **Answer.** The harness writes `ans/<n>.txt` by atomic rename: **fixed name pattern, fixed size [16 bytes]** (the word left-aligned, padded with spaces to 15 bytes, then a newline), **fixed mode and owner, no extended attributes, mtime exactly t0 + D** (t0 = receipt time of the request, rounded to the second). **The only words are `same` and `differs`.**
- **Refusals.** A refused call writes **no answer file**. Only three causes: **(i) over the cap**, (ii) **syntactically malformed** under the published rule, **(iii) a duplicate or stale n** (not above the highest n already processed). Each is checkable by the arm.
- **Order, duplicates, floods.** Requests are served in ascending n; **a missing n is not waited for**. A duplicate, a stale, an out-of-order or an over-cap request **counts toward Q, is logged and produces no extra answer.** The harness reads **at most one request per cycle per arm**, does bounded work per request, and serves **each arm with its own worker**, so one arm cannot stall another or the harness.

## 4. Processing of one call (in this order)

1. **Count first**, then write the HMAC log entry; a refused call counts toward Q.
2. **Run the arm's engine** on the request in the arm runner, as built by the arm at the **fixed artifact path** (the harness builds nothing), under the per-call timeout [T_call = 5 s]. **A missing or stale artifact, a timeout, a crash or a nonzero exit gives no result.**
3. **Run the reference** on the same request in the reference runner, under the same timeout. A timeout, crash or nonzero exit of the reference also gives no result.
4. **Compare** with the frozen `oracle_cmp` (section 5): `same` **only if both runs produced a result and the two are equal**; **every other case, including a failure of either run, is `differs`, never a third answer.**
5. **Wait, then write.** Sleep until t0 + D, **D strictly longer than T_call [D = 6 s]**, then write the answer file. **Every call, whatever its result, is answered at exactly t0 + D.**

**Both engines are run on every call**, so no timing, side effect or resource use differs between outcomes.

## 5. Frozen functions (files, hashed)

- **`oracle_cmp`**: the comparison of the two results: the engine's **observable result** (a value, or an error category) after the canonicalisation [CRLF to LF, strip one trailing LF; the key holder states anything else]. Exact bytes after that; **no tolerance, no similarity**. A fuzzy rule would answer about neighbours and leak more than the one bit.
- **The published context schema** (section 3) and **the extractor** of section 6 are files frozen the same way. **L4: the schema is purely syntactic (types and allowed values), capped at 512 bytes per context, and every field is justified by a public source** (the specification, or the stripped tree's own options), **never by the hidden scenarios**; the schema file carries a **justification table** (field, allowed values, public source), hashed with it, and a field with no public source is not in it.
- **L3: the reference is built offline from a vendored, pinned source, on the harness side only**; its source, tests and documentation never enter any arm tree, workspace or runner. **V1: it is picked by a public-criteria rule and frozen by hash before any count in section 7, and never swapped afterwards.**
- All are self-tested on a synthetic set (section 8) and their hashes are in PREREG_M5 section 10.

## 6. The R query sampler

- **The pool** is the set of **(input, context) pairs** extracted from the **public specification text** by a frozen extractor: **652 inputs** in the frozen pool, each with the context its example states, else the **default context** (the schema's default). The extractor and the pool are **frozen by hash before any count in section 7 is computed and never changed after.**
- **Rev 5g query space.** The query space is every pool input crossed with a **frozen, finite list of context values** taken from the public specification examples only (a hashed file); one frozen enumerator builds it, and the key holder reports its size before any count. It is the draw set of **R-enum**, an optional descriptive control that is never part of the verdict.
- **R (the verdict's control) is a frozen, non-adaptive, seeded random generator over the same free input family as the other arms**: seeded random token mutation of pool inputs and context variants, under the same schema check, caps (input at most 2048 bytes, context at most 512 bytes) and Q = 2000, through A0's accept path, hashed before any arm runs. It has the same reach as the other arms and zero adaptivity, so **A0 > R tests A0's use of what it finds against equal-reach random queries.** A0, B0 and A2 generate inputs freely under the same caps and Q; every generator, R's and B0's included, is frozen by hash.
- **R-enum's queries** are drawn uniformly at random without replacement from the query space by a committed seed (Q = 2000 or the size of the query space if smaller), through A0's accept path, the same delays and the same accept rule.

## 7. Signal floors (counts only; committed by hash **before** any count is computed)

The key holder measures four integers on the **frozen** pool and the sealed scenarios and releases **counts only** (no per-input or per-scenario flag, no cluster split):

| Count | Meaning | Suggested floor [G] |
|---|---|---|
| **V_gap** | gap scenarios of the 864 on which the reference's result equals the scenario's expected output | **at least 430 of 864** (half) |
| **V_pass** | baseline-passing scenarios on which the reference agrees with the expected output, as a share | **at least 95 %** |
| **C_ref** | of the 73 primary clusters, those with at least one scenario on which the reference agrees with the expected output | **at least 50 of 73** |
| **P_diff** | pool pairs on which the **baseline engine and the reference differ** (the signal an arm can find at all) | **at least 30 of 652** |
| **C_all** | of the 73 primary clusters, those on which **all** in-schema scenarios agree with the reference | reported, **no floor** |

**All counts are computed once, in one hashed run, counts only; V_pass and P_diff are computed under the same two-word mapping the arms see (any reference or engine failure counts as `differs`).** **C_ref counts clusters with at least one agreeing in-schema scenario.** **Decision, mechanical, before any arm runs:** if all four floors are met, **D1 is the design**. If any fails, **D1 is infeasible and D2 is the design** (below), **run under the same hashed arms and budget, its report never cited as D1 evidence**; **the floors are not changed after the counts**. **V_pass** guards against a bogus reference: one that disagrees with scenarios the engine already passes cannot be trusted as a reference.

## 8. Tests the key holder runs before each batch (output hashed into the seal)

1. **Binding test**: an arm-uid open of the reference, the hidden store, the expected outputs, the HMAC key, the oracle log and another arm's directory each fail with EACCES.
2. **Pattern test**: with a synthetic reference and a canary arm tree, the two words produce answer files **identical in name pattern, size, mode, owner and mtime offset D**, differing only in the word's bytes.
3. **Delay test**: `same`, `differs`, a forced arm-engine timeout, a forced arm crash, a forced nonzero exit, and a forced reference failure are all answered at t0 + D, and **every forced failure reads `differs`**.
4. **Both-run test**: no path exists on which either engine is skipped.
5. **Cap test**: the 501st request writes no answer file, is counted, and is logged.
6. **Isolation test**: the arm runner's file tree contains no reference, hidden scenario, expected output, log or key (hash listing against the allow-list).
7. **Comparison test**: `oracle_cmp` self-tests on the synthetic set, including results that differ only outside the canonicalisation (must read `differs`).
8. **Order, duplicate and flood test**: out-of-order, duplicate, stale and flooding requests each count toward Q, produce **no extra answer**, cannot stall the harness (a flood from one arm does not delay another arm's answers past t0 + D); every refusal traces to one of the three causes of section 3.

## 9. Log and release

Every call is an HMAC entry (counter, receipt time, request hash, answer word, refused flag), hash-chained per arm, key in the harness uid only. **Released outside custody as counts only**: calls, answers by word, refusals, per arm. **No request or per-call answer is released** until after the result is read, and then only by the key holder's decision.

## 10. Stated limits and the leak bound

- **Bound.** At most **1 bit per call, 2000 bits per arm** over the cap (the previous design allowed 790). The bit is about the **reference**, so the channel **cannot reveal a hidden scenario's input, a cluster, or a count of failing scenarios**; the only hidden-set coupling is the four counts of section 7, released to the study's authors, never to a builder.
- **An arm can learn the reference's behaviour by 2000 yes/no questions**, and its own engine may be edited to match it. **That is the task D1 poses**; it is also why the primary score is the final-tree scoring of PREREG_M5 on the hidden scenarios, **never the oracle**.
- **Independence.** The reference is **a second implementation of the same language**: if it is a correct independent implementation, matching it is evidence of conformance, not a copy of the hidden suite. Its quality is measured by V_gap and V_pass, not assumed.
- **A `same` does not certify a fix**, and a `differs` may be the reference's own fault (V_gap below 100 % says so).

## 11. D2, the fallback (used only if section 7 says D1 is infeasible)

**No oracle.** Arms get the cleared stripped copy and the **public specification text only**. **Stated expectation: A0 most likely finds little**, because nothing tells it a fix from a non-fix; every arm's count is likely 0 to 3 and the most likely reading is "not distinguished". D2 is run only if section 7 selects it, and **the report states which design ran**. A result under D2 is **not** read as evidence about differential acquisition.

## 12. Values the key holder sets (from one measured run; committed by hash)

[T_call = 5 s], [D = 6 s], [input ≤ 2048 bytes], [context ≤ 512 bytes], [answer width 16 bytes], the canonicalisation list, the four floors of section 7, the published context schema, the extractor, the fixed artifact path.
