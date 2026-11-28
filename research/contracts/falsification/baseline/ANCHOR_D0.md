# Anchor D_0: Falsifier's independent record

Status: PROPOSED for custodian signature. Label: `custody: convention only`. Produced by the Falsifier from its own checkout of `leenadav/protocol-detector` (a container separate from the Engineer's; read-only use; `git status` empty before and after). Nothing in the original repository was changed.

## 1. Revision

| Item | Value |
|---|---|
| Commit | `352b00cce317ec513494ce4ce0e93fc25643ba63` ("Merge pull request #182 ...") |
| Tree | `502424a0b4e27313b445a64e21384949d6c7f7eb` |
| Toolchain | `go1.27.4`, `GOFLAGS=-mod=vendor`, `GOPROXY=off` (fetched by the toolchain mechanism; build 9 s wall with a warm cache) |
| Tags in the checkout | none (`python-final` is not present; the frozen answers are data, and must not be re-recorded) |
| Anchor binary (informational, built by the Falsifier from this tree) | sha256 `64606189f29a93a31e295b172d4212c0d7d3852b36300c5e68f7784cd719bdab`; a rebuild may differ byte-wise across hosts and is not part of the anchor |

The tree hash and commit equal the Engineer's (`BASELINE_INVENTORY.md`).

## 2. Frozen-answer and tooling digests (sha256)

| File | Digest |
|---|---|
| `migration/fixtures/cases.json` | `a8e34746940e8e2a575c9099247389760c0bfab91831cb727c7fad3a5440bdd7` |
| `migration/parity/deltas.json` | `abec900499395ca27e94273c06c184f7ea2df0947ffff0bd515fa80f4aa62f14` |
| `migration/parity/compare.py` | `7d68cb806ea2a10c84630d47f3ef062cbdc86c7b1a3ef5b9f621c78fef6884dd` |
| `migration/parity/gaps.json` | `71ebe743f532b786208ec86a8a55f0b33774ae07d38ea171047713e99567288a` |
| `migration/fixtures/golden/adversarial.json.gz` | `ec21d39fb35833a752ade772e4f31f17c7328d08e86b1f6dfd1fe5558adede43` |
| `.../golden/analyze.json.gz` | `c5efb024b5034907fce86fe45eb4845a61c0fd27e7974d1ca790eca831b96f1f` |
| `.../golden/control.json.gz` | `4858795a9d8db4f712e96ad353760a4748b4e609c8b56b1773604430a9493645` |
| `.../golden/decrypt.json.gz` | `435de16d2af86ec1f79d68921ce20d3f5947f915d7352d0dabe0d1651f6205a8` |
| `.../golden/live-decrypt.json.gz` | `cf3fd6315925f9e5f8eac016b96da2aff77ef59f865e3058bb4fee250eaaaf21` |
| `.../golden/live.json.gz` | `e5101c7a3e8ef0bea014a8f60dfab62f6a8b1ba4dd052a32e6aebd5540559152` |
| `.../golden/random.json.gz` | `689cd0253917c921cf8346905ba7b566feedee067e8eedd6c55c2eead2ebd225` |
| `.../golden/schema.json.gz` | `dfd8c52c213176478a48be41815a0bb4fc256f7d756aea6d296c42de668ede28` |
| `.../golden/server.json.gz` | `262453db5e9e979fed607dcbc533346678ac6453aa5d24da1feaf60bddd1f0bc` |
| `migration/fixtures/requirements.json.gz` | `1f1f405d720c24de3505f6a72add2c39570de9d6bafbb44075bd1be8a3cbd99d` |
| `migration/fixtures/content.json` | `8c14b627897d9bf3364d4b92257f25cbcfc94fb37d2f8c0398347737262d5f19` |
| `migration/fixtures/dispatch.json` | `9ad199d8cbb09fa3a0505ebff063e25c3768e4e542c36a9ef809bb8a4fd43198` |

The four parity files match the Engineer's digests exactly.

## 3. Parity reproduction (independent of the Engineer's run)

`protodetect replay --cases migration/fixtures/cases.json --out <file>` then `migration/parity/compare.py` with the Makefile's `GO_FAMILIES`:

- `parity: compared 7474, matched 7474, mismatched 0, missing 0, extra 0, exempted 144, unsupported 0 (unlisted gaps: 0, stale gap entries: 0, claimed families without a match: 0)`.
- Two replays of the 7,474 cases are byte-identical. The results file sha256 is `66c333abea14a1f06a65408ee679f56f8678ebd24741b9b9e55f5a9bfee94115`, equal to the Engineer's.
- The same engine replay of the Falsifier's hidden companion is deterministic (two runs identical).

Two containers have now reproduced the same revision, tree, input digests and output digest. A third party has not; the signature rule asks for a second party, and this satisfies it in the sense that the Falsifier (producer of the anchor) and the Engineer (separate reproduction) agree. It is still `custody: convention only` because both are agents in the same project.

## 4. Pinned exemption unit (the PRO-260 decision)

`migration/parity/deltas.json` holds 18 case keys (`stream/tls-32` to `tls-36` and `tls-38`, three chunkings each), each with 2 records `{path, go, justification}`: 36 records. Justification is one decision: PRO-260, Go-only by Lee's decision of 2026-11-23 (post-quantum hybrid TLS key-exchange groups). `compare.py` reports 144 as the number of differing leaf paths under those 36 records. **The anchor pins the 36 `(case id, path, sha256 of the canonical Go value)` triples, not the 144 leaf count.** The leaf count is reported, never pinned.

## 5. What the anchor does not contain

- The Python reference engine and the tag `python-final`: not present; the frozen answers are the only surviving reference behaviour.
- Resource baseline: measured at S2 by the Falsifier-side harness on the host that measures candidates (see `ACCEPTANCE_CRITERIA_v1_1.md` A8). The Engineer's one-run figure (1.28 s wall, 167,508 kB max RSS) is informational.
- Real-traffic accuracy: none exists (the frozen corpus is authored by the engine's authors).
- Datagram and session distinct-payload counts: not computed.

## 6. Distinct-evidence note

Per the Engineer, 5,297 stream cases carry 2,150 distinct payloads and the 2,184 stream cases expected `identified` carry 627. A memorising table that passes the public stream cases is therefore small, which is the reason for the hidden companion (A1h).

## 7. Signature

Not signed. Signing is the custodian's (Lee) and cannot be done by an agent. Proposed signing material: the commit SHA of the PR head containing this file and `ACCEPTANCE_CRITERIA_v1_1.md`, plus the digest table above.
