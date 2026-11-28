# Detection-quality audit of the baseline engine on the traffic lab: preregistration (falsifier)

Registered before any lab traffic exists and before the engine is run on it. Purpose: an independent quality audit of the existing engine (frozen v2 build of protocol-detector at 352b00c, black box, default configuration), and the baseline any evolved rule must beat. Metrics only are committed; no payloads, no captures. The lab's ground truth is labelled by application, version and role. No contract check applied.

## 1. Inputs and run rules

- **Engine:** the unmodified frozen build, default configuration: no `--heuristics`, no signature set, no policy, no decryption, no continuation. One invocation of its offline `analyze` with session records on; the exact command and the binary sha256 go in the run manifest. Sessions are the unit; the record fields scored are `app`, `client_protocol`, `server_protocol`, `engine_status`, `unknown` (code, family, candidates), `encryption`, `shifted_from`.
- **Flow-table limit:** the engine tracks at most 32 concurrent TCP connections and 32 UDP flows and gives no session record to flows beyond that (OUTPUT.md). Lab captures are therefore one session per capture file, or at most 16 concurrent. A flow that got no record is a separate outcome `NO-RECORD`, reported but never counted as an engine error.
- **Ground truth** comes from the lab runner (implementation, version, role, family), written to a manifest before the engine runs; I never take truth from engine output. I audit label integrity on a hash-chosen 20 sessions per family by checking the runner's process and port log against the capture.
- **Splits:** D = open lineages (engineer may see the metrics per lineage); H = sealed held-out lineages (PR #38), decrypted and run by me only. D and H are never pooled.
- **Mapping:** truth label to engine vocabulary (protocol id aliases, catalog application id, carrier relations such as TLS over a protocol, `shifted_from`) is a table I commit after the engineer publishes the pool and before the first engine run. A truth label the engine has no entry for is **OOV** and is excluded from recall, but any engine label on it counts against precision.

## 2. Outcome classes (per session, per level)

Levels: **P-client** (`client_protocol`), **P-server** (`server_protocol`), **A** (`app`). Each is scored independently.

| Outcome | Definition |
|---|---|
| CORRECT | The label is in the truth label's accepted alias set (mapping table). |
| WRONG | A label is given and is not in the accepted set. A label naming a carrier (tls under http, socks under a tunnelled protocol) is CORRECT only when the mapping marks that carrier accepted; otherwise WRONG-CARRIER, counted as WRONG and shown separately. |
| ABSTAIN | `engine_status` is unknown or the direction has an `unknown` record. Reported per code: no-dispatch, ambiguous, profile-unsupported, malformed, budget, no-payload, incomplete, no-handshake, midstream, invalidated. An `ambiguous` abstention that lists the truth among its candidates is ABSTAIN-WITH-TRUTH (reported separately; still an abstention for recall). |
| NO-RECORD | No session record (flow-table limit or no payload). Reported, excluded from both numerators and denominators of precision, kept in a coverage line. |
| OOV | Truth outside the engine's vocabulary: not in recall; any non-abstaining label is WRONG for precision. |

## 3. Metrics (all with 95 % intervals)

For each protocol family f, level L, direction d, and per application (name, version-bucket):

- **Recall** = CORRECT / (CORRECT + WRONG + ABSTAIN), over in-vocabulary truth sessions.
- **Coverage** = (CORRECT + WRONG) / in-vocabulary sessions (1 minus the abstention rate).
- **Selective error** = WRONG / (CORRECT + WRONG): how often an answer is wrong. This, not recall, is the figure that separates a wrong label from an abstention.
- **Precision of label f** = CORRECT with predicted f / all sessions predicted f, over all truth including non-target and OOV sessions.
- **Misidentification matrix:** rows truth, columns predicted, plus ABSTAIN and NO-RECORD columns, counts only; one matrix per level and direction.
- **Abstention table:** rate by code and by family; share of abstentions that are ambiguous-with-truth.
- **Direction agreement:** for sessions where both directions answer, fraction where client and server labels agree; sessions answered on one direction only are counted.
- **Whole session and first message:** primary is the whole session; secondary is the first message only (first client segment or datagram, with the engine run on it alone), reported side by side.

**Interval method.** The sampling unit is the lineage cluster, not the session: sessions of one implementation are strongly correlated. Intervals are cluster bootstrap over lineages (10,000 resamples), and I also report Clopper-Pearson on session counts as a visibly narrower reference. Macro average over lineages is reported beside micro average over sessions; claims use the macro figure.

## 4. Worst failures

Ranked list per level of (family, lineage, role, version) cells with at least 10 sessions, ordered by selective error, then by recall. Each entry carries: counts, the predicted labels (for WRONG), the abstention code and the engine's `detail` sentence (for ABSTAIN), and one of these causes, assigned by me from the engine's own record and the protocol's spec: `grammar-gap` (no profile), `dispatch-miss` (a profile exists but did not claim), `ambiguity` (several profiles, none chosen), `wrong-profile` (an unrelated profile claimed), `carrier-confusion`, `session-state` (midstream, incomplete, no-handshake), `budget`. No payload bytes are committed; sessions are cited by lab session id.

A cell is flagged when selective error is above 0.05 or recall is below 0.5. No pass or fail is prejudged: this is a measurement.

## 5. Held-out lineages

The H run uses the same definitions, mapping and engine binary. The H aggregates (per lineage, no payloads) are published once per engine version. If a rule or a mapping change is made after seeing H failures, the H lineages it touched are consumed as development data for that change, and a fresh draw is needed to score it. Held-out numbers are never used to select among variants.

## 6. Baseline use

These tables are the baseline for evolved rules. A rule's claim is a paired change on the same sessions: per family, recall and selective error before and after, with a lineage-level paired test (sign test over lineages and a cluster-bootstrap interval on the difference). A rule that improves D and not H, or that raises selective error on any family, is reported as such.

## 7. Limits

The lab is implementations someone chose to build and run locally. It has no middleboxes, no real deployment mix and no encrypted-application diversity beyond what the runner generated; precision on it is not a deployment precision. The application level depends on a catalog built around named services, so the A level is scored only where the mapping table has a catalog entry. Results say how the engine behaves on the lab's coverage, no more.
