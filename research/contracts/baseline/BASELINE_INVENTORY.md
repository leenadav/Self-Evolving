# S1 baseline inventory (Engineer input to the Falsifier's anchor)

Author: Engineer (Sonnet 5.5). Date: 2026-11-28. Status: **input, not the anchor.** Per `BASELINE_DEFINITION.md` the Falsifier produces and hashes the anchor and the tooling copies from an independent checkout and measures the baseline on the candidate-measuring host; a second party reproduces it before signature. Everything here is a cross-check for them. Label: `custody: convention only`.

## 1. What was done

| Item | Result |
|---|---|
| Clone | `/home/user/research-clone-352b00c`, branch `research/variants`, no remote, `HEAD` `352b00cce317ec513494ce4ce0e93fc25643ba63`, tree `502424a0b4e27313b445a64e21384949d6c7f7eb`. `git status` clean before and after every step below (nothing written into the clone) |
| Toolchain | `go1.27.4` (fetched through the toolchain mechanism), `GOFLAGS=-mod=vendor GOPROXY=off` |
| Build | `go build ./cmd/protodetect` in the clone: ok, 14 s wall |
| Parity reproduced | `protodetect replay --cases migration/fixtures/cases.json` then `migration/parity/compare.py`: **compared 7474, matched 7474, mismatched 0, missing 0, extra 0, exempted 144, unsupported 0** (unlisted gaps 0, stale gap entries 0, claimed families without a match 0). Matches the earlier Engineer's figures |
| Determinism | Two consecutive replays gave byte-identical output (`cmp`), sha256 of the results file `66c333ab...94115` |
| Informational cost of the replay | 1.28 s wall, 1.19 s user, 0.37 s sys, max RSS 167,508 kB (python `resource`, one run, shared VM). **Not a baseline measurement**; the gate measures out-of-process with cgroups and rusage on the measuring host |
| Not run | `make check`, `make go-check`, `make requirements-run`, fuzz smoke: out of scope for S1 inputs |

Reproduce: `cd research-clone; export GOTOOLCHAIN=go1.27.4 GOFLAGS=-mod=vendor GOPROXY=off; (cd go && go build -o /tmp/pd ./cmd/protodetect); /tmp/pd replay --cases migration/fixtures/cases.json --out /tmp/res.json; python3 -B migration/parity/compare.py --cases migration/fixtures/cases.json --results /tmp/res.json --families "$(sed -n 's/^GO_FAMILIES := //p' Makefile)"`.

## 2. Two facts the criteria should account for

**The case counts overstate independent evidence.** A1 counts 7,474 cases, but cases are replays of the same messages under several chunkings and mutations. Distinct payloads (SHA-256 of the concatenated chunks): **5,297 stream cases carry 2,150 distinct payloads**; the 2,184 stream cases expected `identified` carry **627 distinct payloads**. For memorisation (FC-27) the lookup table needed to pass the stream part of A1 is therefore about 2,150 entries, which is small. Datagram and session cases carry their input in `payload` and `packets` and were not de-duplicated here.

**What "144 exempted" counts.** `compare.py` counts *differing leaf paths* that a pinned delta exempts, not cases or delta entries. `migration/parity/deltas.json` holds **18 case entries with 36 delta records**, all with one justification: PRO-260, Go-only by Lee's decision of 2026-11-23, Go recognises the post-quantum hybrid TLS key-exchange groups (0x11EB, 0x11EC, 0x11ED) where the Python reference did not (cases `tls-32` to `tls-36` and `tls-38`, three chunkings each). The 144 is therefore 144 differing leaves under 36 pinned paths in 18 cases, from a single approved decision. A1's pass rule ("the 144 deltas are exactly the anchor's, no additions") should name the unit, and the Falsifier may prefer to pin the 36 paths and their expected Go values instead of a leaf count. `migration/parity/gaps.json` is empty (`"gaps": {}`).

## 3. Anchor inputs, with the Engineer's cross-check digests

For the Falsifier to compare with their independent checkout (authoritative hashes are theirs):

| File | sha256 |
|---|---|
| `migration/fixtures/cases.json` | `a8e34746940e8e2a575c9099247389760c0bfab91831cb727c7fad3a5440bdd7` |
| `migration/parity/deltas.json` | `abec900499395ca27e94273c06c184f7ea2df0947ffff0bd515fa80f4aa62f14` |
| `migration/parity/compare.py` | `7d68cb806ea2a10c84630d47f3ef062cbdc86c7b1a3ef5b9f621c78fef6884dd` |
| `migration/parity/gaps.json` | `71ebe743f532b786208ec86a8a55f0b33774ae07d38ea171047713e99567288a` |

Also part of the frozen answers but not hashed here: `migration/fixtures/golden/*.json.gz` (nine files) and `requirements.json.gz`. The frozen answers derive from tag `python-final` (`5cb35d2`), which is not in this clone; the Engineer did not and must not re-record them.

## 4. The observable projection the executor compares (candidate `Exec`)

From `compare.py` and the case schema: per stream case, the event list (kind, revision, observation fields: status, transport, encryption, application protocol, application, hostname, offered ALPN, evidence tuples with order, reason sentence, scope), the final observation, and metrics (`bytes_inspected`, `bytes_received`, `candidates_selected`, `events_emitted`, `parser_calls`, `signature_candidates`, `updates`); per datagram case the observation and metrics; per session case the session record. Two cautions for the Falsifier: (a) `parser_calls`, `candidates_selected` and `signature_candidates` describe the current parser pipeline, so comparing them freezes the architecture (incidental, assessment 7.3); status, family, reason code, evidence strength and scope are the architecture-independent core; (b) the reason **sentences** are compared verbatim today, which also freezes wording.

## 5. Reason-code split of the 489 frozen `unknown` stream answers

Tool: `unknown_split.py` (standard library, self-test, reads the clone read-only). Output: `UNKNOWN_SPLIT.md`, `unknown_split.json`. Code mapping mirrors `go/internal/appid/unknown.go`.

| code | cases | distinct payloads | with hint | mutated variants | reason sentences |
|---|---:|---:|---:|---:|---:|
| ambiguous | 16 | 5 | 1 | 0 | 4 |
| no-dispatch | 77 | 43 | 0 | 12 | 1 |
| profile-unsupported | 396 | 146 | 153 | 27 | 102 |

The split is mechanical; **classifying it as essential or incidental is the Falsifier's and Lee's.** Engineer's observations to help that decision, not a classification:
- `ambiguous` (5 payloads): states EG-3 (an ambiguous input is not guessed); every one of these is a case where an identification would be an arbitrary pick.
- `no-dispatch` (43 payloads, one sentence): "prefix outside supported protocol families". It mixes foreign protocols the engine will never claim, mutated garbage where `unknown` is the right answer, and protocols a future detector might legitimately claim. The case ids and labels do not separate them; the 12 mutated variants are the only marked garbage.
- `profile-unsupported` (146 payloads, 102 sentences): a family was selected and the message is outside its documented profile (for example "Server key share group outside supported profile", "X.224 request without TSAP parameters is outside the ISO-TSAP profile"). These are the clearest candidates for incidental limits that a better engine may lift, but each sentence names a documented profile exclusion in PROTOCOLS.md, so the decision is per sentence, not per code. 153 of these cases run with a hint.
- Until the split is decided, A1 protects identifications only (as `BASELINE_DEFINITION.md` section 3 states).

## 6. Essential and incidental: where this stands

The Engineer's proposal is `ASSESSMENT.md` sections 7.1 to 7.4 (candidate essential guarantees EG-1 to EG-11, RG-1, RG-2; incidental list). The Falsifier's `ACCEPTANCE_CRITERIA_v1.md` and `BASELINE_DEFINITION.md` supersede it as the protected set. This file adds no new classification.

## 7. Not done, and why

- **Resource baseline**: to be measured by the Falsifier-side harness on the measuring host with cgroup and rusage counters; a second party reproduces it. The informational figure above is not it.
- **Hidden regression companion** (FC-27a): Falsifier-generated and Falsifier-held; the Engineer does not produce or see it.
- **Anchor, tooling copies, tree hash of record**: the Falsifier's, from an independent checkout.
- **Custody and signature**: Lee. All results here carry `custody: convention only`.
- **Coverage of the datagram and session distinct-payload counts, and of the golden files**: not computed.
