# Feasibility assessment: leave-one-protocol-out (LOPO) proof of concept

Author: Sonnet 3. Status: Phase A, for PI review. No implementation beyond one throw-away probe.
I did not read `research/theory/` or `research/falsification/`.

## 1. Short answer

A LOPO experiment is **technically feasible with small, additive engine hooks**, but the engine **as it stands cannot answer the research question on its own data**, for three reasons:

1. There is **no independent traffic**. Every fixture was written by the engine's authors. Any success on them measures how well a learner reconstructs *their* parsers, not protocol discovery.
2. The fixtures are **one short initial message per flow** (median ~12–200 bytes; 5–64 distinct valid messages per family). Automata learning or MDL on state transitions needs multi-message conversations, which exist for ~4 session cases per family only.
3. The detector has **no score** to extend: an open-set score and any synthesised module must be built outside it.

So I recommend a **narrow first POC on structure inference of a single message class**, not on state machines (§5).

## 2. Integration boundaries

| Boundary | What exists | Use for the POC |
|---|---|---|
| Held-out switch | `engine.Select` (`dispatch.go`) is the single dispatch call site (`inspector.go:675`). Routing a family to `Unknown` simulates "never taught". | A 10-line wrapper in a scratch copy worked (§3). Not to be merged. |
| Unknown output | Structured reason codes, `unknown-req-tcp/udp-payload` contexts, first `signature_bytes` (default 2000). | The natural input to a discovery stage. |
| Custom signatures | JSON conditions with regex/literal anchors, transaction scope, first match wins, only on unknown or after a profile. | The cheapest landing format for a *synthesised detector*: no Go change, built-in safety limits (literal-run ≥7 bytes, no nested quantifiers, ≤512 chars). Cannot express length fields, offsets or state. |
| Parser interface | `parsing.Parser`/`Result` plus `Select` rules. | The "full" landing format. Requires Go code and engine-lane review; out of reach for an autonomous loop in this phase. |
| Facade | `go/detector` admits only http/tls/ssh/smtp today. | Not a boundary for experiments. |
| Content pack | Versioned, digest-locked, history and rollback (`go/internal/content`). | Governance model for "verified improvements"; the research must not bypass it. |
| Gates | frozen answers, parity, budgets, security requirements. | The natural "does not degrade existing capabilities" check: `make go-check-parity`. |

## 3. What I measured: held-out family probe (throw-away)

Method: in a *scratch copy* of `go/` I wrapped `Select` so that a chosen family routes to `Unknown`, then fed that family's clean identified stream fixtures (and checked every other family's fixtures for change). Code: `feasibility/heldout.go.txt`, `feasibility/loo_test.go.txt`; result: `feasibility/data/leave_one_out.csv`. Sanity check: with nothing held out, 1828 of 1828 clean positives are identified correctly.

Result over **46 directly-dispatched families, 906 fixtures**:

| Outcome with the family removed | Count |
|---|---:|
| `unknown` (gap correctly detected) | 906 (100%) |
| identified as a different family | 0 |
| malformed / incomplete / budget | 0 |

Removing a family changed **0** of the other families' positive fixtures (46 runs).

Interpretation, and the limits of it:
- The engine's open-set behaviour on *these* fixtures is perfect: strict structural validators plus exact first-bytes routing almost never claim a foreign protocol. That means **gap detection is nearly free at step 1**; the research value starts at what happens to the `unknown` bytes next.
- This is an **easy** test: the held-out family is removed at the router, so a foreign parser must itself accept the held-out bytes to fail, and parsers are strict. It does **not** test unseen protocols that are structurally similar to known ones (e.g. a new TLV protocol), mutated variants, noise, or encrypted traffic. The authors-wrote-the-fixtures caveat applies in full.
- Not covered: the text-routed families (HTTP, SMTP, FTP, IMAP, POP3, SIP, RTSP, NATS, …), because their dispatch is the shared `text` route and cannot be removed with a one-line switch; datagram families (separate path); TLS-wrapped inner protocols.

## 4. Candidate protocols for LOPO

Criteria: binary and length/type-delimited framing (inferable), many distinct fixtures, not encrypted, directly dispatched, a structurally similar sibling in the engine (tests "generalise from relatives"), and public specs for later independent traces.

| Tier | Family | Stream fixtures / distinct | Why |
|---|---|---|---|
| Best | **ldap** (BER) | 219 / 64 | Largest; self-describing TLV; siblings: kerberos (ASN.1), snmp |
| Best | **smb2** | 223 / 58 | Fixed 64-byte header, magic, structure sizes; sibling smb1 |
| Good | **postgresql** | 50 / 14 | Type byte + length framing; sibling mysql/tds |
| Good | **kerberos**, **tacacs-plus**, **giop**, **cql**, **dcerpc**, **socks5** | 83/25, 23/7, 36/11, 41/9, 28/9, 34/12 | Fixed headers and version/type fields |
| Fair | **modbus, opcua, tns, kafka** | 37/12, 30/10, 35/9, 16/5 | Small headers; few distinct samples |
| Poor | text-routed families | | Cannot be held out with the simple switch; weak separation from HTTP |
| Poor | tls, ssh (after key exchange), quic, wireguard, openvpn, dtls | | Encrypted/high entropy; observable structure is tiny and already handled specially |
| Poor | s7comm (3 distinct), rfb (4) | | Too few samples |

A good pair for a "known sibling" design is **smb1 held out with smb2 known** (and the reverse), and **tacacs-plus** as an unrelated control. These are suggestions for the PI; I have not tried to infer anything.

## 5. Recommended minimal POC (for the PI to approve or reject)

Scope the first experiment to **one task**: from an unlabelled pool of initial messages containing a held-out family (plus known-family distractors and random bytes), (a) cluster/flag the held-out messages, (b) infer a field layout (magic/constant offsets, length fields, type enumeration), (c) emit a **custom signature JSON** (or a tiny detector spec) and (d) score it on **held-out data that the implementation agent has not seen**.

Baselines the PI should require, because the question is whether MDL/automata beats them: longest-common-prefix/n-gram signatures, entropy plus byte-position statistics, and a plain decision tree on the first 24 bytes. The engine already supplies the entropy/printable/zero heuristics as a free baseline.

Why this first: it is testable on what exists, needs no engine change (signatures are data), and exercises the full loop (gap → hypothesis → module → verification against the frozen-answer gate).

What it will **not** show: state-machine learning, multi-message protocols, encrypted protocols, commercial value.

## 6. Data needs and risks

- **Independent traces (blocking for any claim beyond "can re-derive a parser from its own fixtures")**: the repository rules forbid capturing real or user traffic; the corpus harness (`tools/evaluate_corpus.py`) is built and unused. A test bed that generates traffic from *real* clients and servers (e.g. `ldapsearch` against OpenLDAP, Samba, PostgreSQL, Kerberos KDC in containers on loopback, RFC 5737 addresses) gives labels by construction and is within the AGENTS.md rule ("synthetic local IPv4 loopback"). It needs approval from Lee. I did not attempt it; this VM may also lack the containers. Held-out cases for the falsifier should be generated this way and kept out of this branch.
- **Leakage**: engine fixtures were produced by mutating seeds; random splits will leak. Split by seed/distinct message, never by case.
- **Python reference**: tag `python-final` is not in my checkout (no tags fetched). Not needed for Go-side work; needed only to re-record answers, which this project must not do.
- **Governance**: Engine lane owns `go/`, `migration/` and product code; additions go through that lane. Never edit frozen answers.
- **Toolchain**: Go 1.27.4 via `GOTOOLCHAIN` (works here through the module proxy; blocked hosts: go.dev, dl.google.com).
- **Performance budget**: a detector module adds per-flow cost on the order of the existing 2–20 µs per initial message; this is the envelope to stay inside. Signature evaluation is bounded by the number of signatures and a literal prefilter.

## 7. Open questions for the PI

1. Is a *synthetic test-bed* of real client/server implementations acceptable as the independent corpus, and who authorises it?
2. Is the landing format custom-signature JSON (safe, weak) or Go parser code (strong, needs the engine lane)?
3. Is the first POC allowed to stay at single-message structure inference, given that conversation-level automata have almost no data here?
