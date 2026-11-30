# G-KO pre-registration v1 (protocol falsifier, key holder)

ESTIMATED, empirical; no contract check applied. Custody: convention only. Status: DRAFT until the PI records a decision-log entry; frozen by the hash of this file. Nothing here draws a knockout or reveals a key.

## Role and separation
The protocol falsifier is the only holder of G-KO, G-HIST and G-REAL keys and of the scoring code. The contract falsifier never sees them. Builders of M1 and M2 and the baselines owner never see keys, the draw output, the trace-detector verdicts per site, or the scoring code. Only key hashes are committed, and only after the M1 pipeline hash is frozen. Coverage is scored by sending candidates to the contract falsifier's frozen gate and recording only its accept bit.

## Supply criterion (replaces the D-075 clause-grid test for M1 and M2)
At least 30 knockouts of D0 (352b00c) from at least 3 edit kinds. D-077 INCONCLUSIVE (supply) stays on record and still governs any knockout-curriculum transfer test. If fewer than 30 sites survive the trace detector, the study is reported INCONCLUSIVE (supply) and no key is committed.

## Edit kinds and site pool (kclass v1, main.go sha256 21fdfd73...21d0)
Pool: the 303 sites of kclass v1 on D0: accept-arm (delete the arm; 11 sites), enum-add (remove one value or term from an accepted set; 244 sites) and range-relax (move one bound one step inward; 32 sites). Scope families: DNS, HTTP, TLS, STUN/TURN as in kclass v1. A site is eligible only if its removal still builds.

## Seeded draw rule
Seed = sha256("GKO-v1" + M1_PIPELINE_SHA256), the 64-hex hash of the frozen M1 pipeline, so no draw can exist before the freeze. Order the eligible sites of each kind by file path and line, then shuffle with Python `random.Random(int(seed,16))`. Take the first sites that pass the trace detector, in order, until the quotas are met: accept-arm all that pass (at most 8), range-relax 10, enum-add 12, with at most 6 from any one family per kind. Total at least 30. The draw script and trace detector are committed by hash before the pipeline hash is known.

## Edit and scrub
Each knockout applies the edit and removes the tests, docs, comments, fixtures and constants that mention the removed capability (by the removed value's name and literal). The scrubbed tree must build and pass `go vet`. The oracle is the unmodified D0, so no per-gap oracle is written. The key stores: the edit region (file, line range), the input cluster (the lab datagrams or flows whose answer flips), and the diff hash. The key stays private.

## Trace detector (run before freezing; a site failing any test is rejected, not repaired)
T1 observable: at least one public case or lab datagram or flow changes its D0 answer from identified to a different answer under the knockout.
T2 no leftover: after the scrub, the removed value's name or literal does not occur in non-test source, docs or comments in the same package, other than as an unrelated token judged by exact-string match.
T3 no dead code: `go vet` clean; no identifier defined only for the removed capability remains referenced zero times.
T4 minimal diff: the diff outside the edit region and the scrub is empty after gofmt.
T5 restore resistance: a diff-based restore (re-adding the value found in any sibling table, same-length pattern or neighbouring case) is not possible from the scrubbed tree: the detector tests that no sibling arm contains the removed literal.
T6 distinct clusters: no two selected knockouts share the same flipped input cluster.

## G-HIST and G-REAL
G-HIST: Go-side pairs count first (about 3 candidates on the current history: b1379a4, 74ee342, 9f7f304). It stays secondary and descriptive unless at least 10 usable Go pairs exist; Python-era pairs cannot pass the Go-anchored verifier and are not scored. G-REAL: the five known gaps (NTP dispatch, IKEv2 INIT, classic STUN, Memcached text, OpenVPN server) with the existing audit labels; secondary, reported separately, never decisive.

## Scoring (blind to which system produced a report)
Recall at 10 against the key (input-cluster overlap at least 0.5), site accuracy (the key's edit region inside the top 3 localised sites), precision (each unmatched gap adjudicated real, novel or spurious), coverage (a candidate from the M2 space is accepted by the contract falsifier's frozen gate; I record only the accept bit), and the full cost log. Gaps are the unit; bootstrap intervals over gaps. Reports are renamed to opaque ids before scoring.

## Freeze order
1. This pre-registration, the draw script, the trace detector and the scoring code are frozen by hash. 2. The M1 pipeline hash is frozen by the builders. 3. The seed is computed, the draw runs, the trace detector runs, key hashes are committed. 4. Runs happen. 5. Scoring.

## Stated limits
Planted knockouts may leave traces the detector misses; G-HIST and G-REAL are the controls. Knockouts of reject guards test restoration of removed code, not discovery of unseen capabilities, so G-KO evidence is labelled accordingly. Agents are related models; independence is organisational.
