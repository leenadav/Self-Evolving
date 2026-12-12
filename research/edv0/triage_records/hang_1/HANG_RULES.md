# HANG-1 rules rev 2 (M1 lane, 12 Dec 2026, 13:4xZ; rev 2 CHANGED AFTER CELL c01 WAS SEEN). Rev 1 (4e5b6625) and rev 0 (cd59d1a5) stay on file.

Earlier header of rev 1: Fixed before any run. Rev 0 (cd59d1a5) was REVISED after the CF's review (12:55Z and 12:58Z): the section "CF conditions" below and the edits it names are new; nothing has run.

Report-only, dev, R, SELECTED-ON (the 13 candidates were chosen because they timed out), n = 13. Scope: the DK5 g05 (k6) gap, the 13 recorded replay_timeout candidates (content-hash ids, regenerated as in the g05 census regen.py on D0 tree 0b52fb42; 13 of 13 must rebuild, else the missing ones are reported "not rebuilt"). Dev inputs only (no holdout). Core and loop are not touched. No lever is picked.

## Per candidate, in order
1. **Build (B).** Build the candidate with the adapter's own `build(diff)` (as in census.py), with a 600 s wall cap. Record the build wall time and ok/failed.
2. **Hanging inputs (S).** One pass over the 2,304 dev inputs, single-case `replay` calls, per-input cap 5 s (census.py's `one()`). Record which inputs are over 5 s. The census found the same 64 for every candidate, and this pass checks that. For the probes below, take 3 hanging inputs mechanically: the hanging inputs in the loop's input order, 0-based indexes 0, n//2 and n-1, n = the count found here (`hang_census.pick_inputs`; an index picked twice counts once).
3. **Probes on each of the 3 inputs** (one `replay --cases` process per probe, env GOTRACEBACK=all):
   - **P-term:** run with a 50 s cap (10x the 5 s per-input cap). Terminated means exit within 50 s.
   - **P-stack:** a separate run. At t = 6 s, 12 s and 24 s, read the process CPU time (utime + stime from /proc/<pid>/stat) and, at 24 s, send SIGQUIT to get the goroutine dump (the Go runtime prints every goroutine's stack and exits). Record: the CPU share over 6 to 24 s (CPU seconds / 18 s), the dump's goroutine states, and for each goroutine whether any frame falls in the edited function (file plus the function's line range on the candidate tree) or in detector code at all (go/internal/, excluding the replay harness's case loading and JSON).
   - **P-baseline control:** the same input on the unmodified D0 build must finish under 5 s. Otherwise that input is dropped and noted.
4. **Class: first match in the order H4, H1, H2, H3, H5.** Each class needs 2 of the 3 inputs to agree, and a split is reported as H5 with the votes.
   - **H4 (build or harness hangs before candidate code runs):** the build did not finish within 600 s; or, on P-stack, no goroutine has a frame in detector code (only runtime, startup, case loading or JSON).
   - **H1 (patched code loops without end):** P-term did not terminate within 50 s, the P-stack CPU share is >= 0.8, and the running goroutine's dump has a frame in the edited function. The goroutine dump at 24 s is the "stack sample"; Go gives no step counter, so CPU share plus location stands in for the bounded step count.
   - **H2 (blocking I/O or a wait):** P-term did not terminate within 50 s, the P-stack CPU share is <= 0.2, and the detector goroutine is in a waiting state (IO wait, chan send/receive, select, sleep, semacquire, syscall).
   - **H3 (slow but terminates):** P-term terminated within 50 s.
   - **H5 (other):** anything else, including a CPU share between 0.2 and 0.8, a busy goroutine outside the edited function, or a 2-of-3 split. The evidence is recorded.
5. **Descriptive pre-screen columns** (static, on the candidate diff and the D0 file; no lever, no threshold chosen from results):
   - L1: the edited line is a `for` header line (init, condition or post);
   - L2: the edited line is inside the body of a `for` in the same function;
   - L3: the replaced literal is compared with a loop variable or an index in the same function (the `for` header's variable, or one assigned in its body), by text match.
   Reported per candidate as yes/no, with counts over 13. Not evaluated as a predictor (no negatives in scope).

## Reported per candidate (no constants)
Short id (c01..c13 in sorted id order, plus sha8 of the id), operator class, the line offset of the edit from the enclosing function's first line, the class, the evidence (P-term outcome, CPU shares, goroutine state and frame location as file basename plus offset, never source text or literal values), and L1 to L3. Totals: class counts with n = 13.

## Run conditions
Masked (mask_exec, MASK_LIST 7275647f), on a fresh D0 clone. Free GB is stated at the start of each candidate (cell) and the run refuses a cell below 40 GB; each cell needs <= 4 GB, and the build output is removed after the cell. One candidate at a time, launched detached, rc written by the launcher, polled in the foreground. A ledger line per cell gives start, end, free GB, rc and the clock. A failed or partial cell is reported as is, never repaired. Inputs, dumps and per-input data stay in the project files (INTERNAL-ONLY). The repository gets counts, classes and shapes only.

## Tool
research/edv0/tools/hang_census.py (classification, dump parsing, pre-screen columns, report), with tests on synthetic fixtures: a fake dump per class, a synthetic Go file for L1 to L3, and the order of first match. The run driver stays in the project files.

## CF conditions (added in rev 1, after the CF's review; binding)
1. Opaque file ids: in anything that goes to the repository, each Go file basename is replaced by an opaque id f01..fNN (`hang_census.opaque_files`); the map, raw dumps and per-input data stay in the project files, INTERNAL-ONLY. `report()` refuses a row that still holds a Go file name. Offsets and operator classes only.
2. Wording: "did not terminate within 50 s" is never written as "infinite loop" or "does not terminate". H1 means: no termination within 50 s, CPU share >= 0.8, a frame in the edited function. The rules cannot tell an endless loop from a very long computation; the report says so once, in the header of the table.
3. The thresholds (CPU share 0.8 and 0.2, 50 s, 600 s, samples at 6/12/24 s, load 3) are fixed now, before any run, and none changes after seeing counts. 2 of 3 agreement and a split reported as H5 with the votes stay. If every one of the 3 inputs is dropped by the baseline control, the class is "H5: no valid input". A candidate with fewer than 3 valid inputs reports the count (1 of 1 or 2 of 2 must agree).
4. Input selection as in step 2 (indexes 0, n//2, n-1), pinned in the tool with a test.
5. CPU share is read from /proc/<pid>/stat of the process that runs the detector (the replay executable itself, started directly, no wrapper). No other heavy job runs during a cell. The load average is logged at the start and end of each probe; if it is above 3 at the start or end of a P-stack, that CPU share is "load-affected" and not used for H1/H2 (the input falls to H5 with the evidence) and the probe is rerun once after the load is down, with the reason in the ledger.
6. A container restart or disk failure mid-cell makes that cell VOID: reported, rerun once with a reason, nothing read from the partial one. The 40 GB refusal stays.
7. n = 13, one gap, SELECTED-ON, dev, R. Class counts are not a ranking of causes; no lever is picked. If fewer than 13 rebuild, the report lists "not rebuilt" per candidate and the n actually classified.
8. L1 to L3 are descriptive only and are not described as predictors.

## Rev 2 (changed after c01 was seen; CF-accepted 13:25Z as one post-hoc change)
- H1 accepts a detector goroutine in the edited function in state "running" OR "runnable" (no other state), with the CPU share >= 0.8 and no termination within 50 s as before. Reason: Go's SIGQUIT handler preempts a CPU-bound goroutine to print the stacks, so it can show "runnable"; not a count. Wait states stay H2. Applies to all 13 cells alike.
- Tool defect found on c01: #451's dump parser did not match the pinned Go's traceback format (headers with gp/m/mp, frames with fp/sp/pc), so every dump parsed to 0 goroutines; fixed in #454. c01's H5 under the unfixed parser is a tool defect, not a finding; rev 1's all-H5 output is not reported as a count.
- Classes are computed at report time, after the run, with the merged tool (#454) and rev 2, from each cell's saved dumps and measured values (build, 5 s pass, controls, 50 s term probe, CPU share, load). Nothing is rerun. A cell whose saved dump is incomplete (partial or killed mid-run) is VOID, not a class.
