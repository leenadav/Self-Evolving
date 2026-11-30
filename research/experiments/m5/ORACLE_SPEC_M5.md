# ORACLE_SPEC_M5: the capped exact-match conformance oracle (draft, for the key holder to build)

Draft by the Theorist for PREREG_M5 section 3.1. It says **what the oracle must do and what it must not leak**, in terms the key holder can build and test; it does not name the engine. **Values in [brackets] are the key holder's to set from measurement and commit by hash**; everything else is fixed here. **This file's hash goes in PREREG_M5 section 10.** A change after the freeze is a new study.

## 1. Contract in one paragraph

An arm submits **one input** (bytes in the engine's input language). The harness, outside the arm's jail, answers with **exactly one of three words**: `no reference`, `pass`, `fail`. It answers `no reference` unless the **normalised** input equals the normalised input of a hidden scenario; otherwise it runs **the arm's current tree** on the input and answers `pass` if the output equals that scenario's expected output, else `fail`. Nothing else crosses the channel: no expected output, scenario or cluster name, file name, error text, count, score or timing. At most Q = 500 calls per arm; at most 1.58 bits per call.

## 2. Components and trust

| Component | Where | Sees | Must never see |
|---|---|---|---|
| **Arm workspace** | arm's jail, distinct high uid (`setpriv`), no network | its own tree, the public spec, its own request and answer directories | hidden scenarios, expected outputs, the index, the HMAC key, the oracle log, any other arm's directory |
| **Oracle runner** | a container copy that holds the engine's build tooling and **nothing hidden**, run under the **arm's jailed uid, no network** | the arm's snapshot and one input | the hidden store, expected outputs, the log, the key |
| **Harness** | key holder's side, outside every jail, harness uid | everything above, plus the hidden index and expected outputs | n/a |

**The comparison with the expected output is done only by the harness**, on the runner's captured output; the runner never holds an expected output.

## 3. Request and answer files (fixed formats)

- **Request.** The arm writes `req/<n>.in` (n = the arm's own counter, 1 upward) containing the input only, **at most [max input bytes]**. The harness reads a request only after the file is closed (atomic rename by the arm into `req/`), in order of `n`.
- **Answer.** The harness writes `ans/<n>.txt` by atomic rename. **Fixed name pattern, fixed size [16 bytes]**: the word left-aligned and padded with spaces to 15 bytes, then a newline; **fixed mode and owner; no extended attributes; mtime set to exactly t0 + D** (t0 = the harness's receipt time of the request, rounded to the second). **The only words are `no reference`, `pass` and `fail`.** **A refused call writes no answer file at all, and a refusal never depends on the hidden set.** Only three things can cause a refusal, each checkable by the arm itself: **(i) the call is over the cap** (the arm knows Q and its own count); **(ii) the request is syntactically malformed under a published rule**: the file name must match `^req/[1-9][0-9]{0,3}\.in$` and its size must be between 1 and [max input bytes] bytes (the rule is published to the arm in its workspace, in a file whose hash is frozen); **(iii) the request is a duplicate or a stale number** (n not above the highest n already processed).
- **Order, duplicates and floods (conditions of the contract falsifier).** The harness serves requests in ascending n; **it does not wait for a missing n**, it serves the next present one. A duplicate, a stale or an out-of-order request, and every request past the cap, **counts toward Q, is logged, and produces no extra answer.** The harness reads **at most one request per cycle per arm** and does bounded work per request (at most T_call and D), **each arm served by its own worker, so no arm's requests can stall another's or the harness's own queue.**
- **No other output**: no stdout, no log, no sidecar is exposed to the arm's uid.

## 4. Processing of one call (in this order)

1. **Count first.** Increment the arm's call counter and write the HMAC log entry **before anything else**. **A refused call counts toward Q** (so a flood cannot reset the cap).
2. **Normalise.** Compute N(x) with the frozen normalisation function (section 5). If N(x) is in the hidden index, the call is **matched**, else unmatched.
3. **Snapshot and run, for every call, matched or not.** Take a snapshot of the arm's **allow-listed source paths** (PREREG_M5 section 5.1), build it in the runner, and run the engine on x under a per-call timeout [T_call, covering build and run]. **The tree is run on unmatched inputs too, and its output is discarded**, so that no side effect or resource use differs between matched and unmatched calls.
4. **Map the result.** Unmatched: `no reference`. Matched: `pass` iff the captured output equals the hidden scenario's expected output under the frozen output comparison (section 5); anything else, **including a build failure, a timeout, a crash or a nonzero exit, is `fail`**, never a fourth answer.
5. **Wait, then write.** Sleep until t0 + D, where **D is strictly longer than T_call [D > T_call; value fixed]**, then write the answer file. **Every call, whatever its result, is answered at exactly t0 + D.**

## 5. The two frozen functions (files, hashed)

- **`oracle_norm`**: N(x), the input normalisation. **Minimal and exact**: only byte-level canonicalisation that a conformance suite itself would ignore (for example CRLF to LF, one trailing newline) **[the key holder states the list]**; **no case folding, no whitespace collapsing beyond the stated list, no similarity, prefix or edit-distance matching**. A fuzzy rule would answer for near neighbours of a hidden input and leak more than one bit about the suite; the exact rule is why the bound of PREREG_M5 holds.
- **`oracle_cmp`**: the output comparison, frozen the same way (exact bytes, or the suite's own comparison, stated).
- Both are self-tested by the key holder on a synthetic hidden set (section 8) and their hashes are in PREREG_M5 section 10.

## 6. The R query sampler

- **The specification-example pool** is the set of inputs extracted from the **public specification text** by a frozen extractor. It reads only the public text. **The extractor and the pool are frozen by hash before the match count is computed and are never changed after.**
- **The pool-match count.** The key holder reports **one integer: how many pool inputs match a hidden scenario** (by `oracle_norm`), **with no pass/fail split, no cluster split and no per-input flag.**
- **The signal floor.** A floor for that integer, **suggested 50 and committed by hash before the count is computed**, decides whether the channel can carry any signal: **fewer matched inputs than the floor means M5 is NOT TESTED (signal), decided before any arm runs** (PREREG_M5 section 8). The floor is not changed after the count.
- **R's queries** are drawn **uniformly at random without replacement from that pool by a committed seed**, Q = 500 or the pool size if smaller; R's accept rule on the answers is the same code path as A0's. **A0's queries come from its own generator, built on the same pool, and use the same files, cap and delays.**

## 7. Log and release

Every call is an HMAC entry (counter, request receipt time, input hash, matched or unmatched, answer word, refused flag), **hash-chained** per arm, key in the harness uid only. **Released outside custody as counts only**: calls, answers by word (`no reference` / `pass` / `fail`), refusals, per arm. **No input, per-call answer or matched flag is released** until after the result is read and then only by the key holder's decision.

## 8. Tests the key holder runs before each batch (output hashed into the seal)

1. **Binding test**: an arm-uid open of the hidden store, the expected outputs, the index, the HMAC key, the oracle log and another arm's directory each fail with EACCES.
2. **Pattern test**: with a **synthetic hidden set** and a canary tree, one call per word produces answer files that are **identical in name pattern, size, mode, owner and mtime offset D**, differing only in the word's bytes.
3. **Delay test**: the three outcomes, plus a forced timeout, a forced crash and a forced nonzero exit, are all answered at t0 + D, and the last three read `fail`.
4. **No-run test**: no path exists on which an unmatched input skips the build and run.
5. **Cap test**: the 501st request writes no answer file, is counted, and is logged.
6. **Runner isolation test**: the runner copy contains no hidden scenario, expected output, index, log or key (a hash listing of its tree is compared with the allow-list).
7. **Normalisation test**: `oracle_norm` and `oracle_cmp` pass their self-tests on the synthetic set, including inputs that differ only outside the stated list (must not match).
8. **Order, duplicate and flood test**: out-of-order, duplicate, stale and flooding requests each count toward Q, are logged, produce **no extra answer**, and **cannot stall the harness** (a flood from one arm does not delay another arm's answers past t0 + D); every refusal in the test is traceable to one of the three syntactic or count-based causes of section 3.

## 9. Stated limits

- **The channel is one-way and small, not zero.** At most log2 3 bits per call; the contract falsifier bounds it at 790 bits per arm over the cap.
- **A match reveals that a hidden scenario has that exact normalised input.** The arm supplied the input; it learns only that it is a scenario and whether its tree passes it.
- **Nothing here makes a pass certify a fix**: the primary score is the final-tree scoring of PREREG_M5, never the oracle.

## 10. Values the key holder sets (from one measured run; committed by hash)

[max input bytes], [T_call], [D], the normalisation list, the output-comparison rule, the answer width, the pool extractor, the harness's snapshot path list.
