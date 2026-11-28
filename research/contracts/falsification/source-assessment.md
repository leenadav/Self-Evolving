# ContractCheck source-level assessment (draft 2)

Supersedes the `[needs source]` marks in README.md. Independent of theory/ and engineering/ (not read).

## Provenance

- Source: KidCarmi/Culvert, shallow clone, commit `0988e62e2fa6b41ac08c872a3249beedb4d62248`, read-only, scratch directory outside every repo. Nothing pushed, no workflow run, no Culvert test executed.
- Files read in full: `internal/contracts/contracts.go` (430 lines, sha256 prefix d5f7fe99d26547e3), `cmd/contractcheck/main.go` (158 lines, sha256 prefix b356eb8773f35002), `docs/engineering/PRODUCT-CONTRACTS.md`, `.github/workflows/product-contracts.yml`. Registry: first ~40k of 126k characters. Test files of the checker not read.
- Experiments: `experiments/checker_probe.go` calls the package's exported `Assess` and `Validate` on in-memory `fstest.MapFS` trees. Run with the Go on this machine (1.24.7; Culvert pins 1.27.4, not available offline here). The checker code uses no feature newer than 1.20 that matters, but the result is for this toolchain.

## Licence and reuse

MIT, Copyright (c) 2026 KidCarmi (LICENSE read in full at the clone). Copying code requires keeping the copyright and permission notice. The harness here does not copy the code: it imports a local copy fetched at the commit above (not committed). Reimplementing the ideas needs no notice. Recommendation: reimplement; do not vendor.

## What the checker does well (confirmed in source)

- Base registry is the reference: `Assess(base, head, ...)` checks every base test against the head tree, so editing the registry and tests together does not hide a removal.
- Skip detection is AST-based, not text search, and sees skips inside closures.
- Build constraints and OS/arch filename suffixes are judged by `go/build`.
- `git diff --no-renames -z` avoids two real path-evasion tricks.
- Unknown YAML fields are errors.

## Confirmed findings (each reproduced by `checker_probe.go`)

Columns: `weakened` is what the CI gate would fail on. 0 means the attack passes the gate.

| # | Probe | Result | Objection | Verdict |
|---|---|---|---|---|
| E1 | An `amended` record with an empty or whitespace reason, plus total weakening of the contract (status downgraded, invariant rewritten, test dropped, test file deleted) | `weakened=0`, listed only as RECORDED with `(reason: )` | FC-01 | **CONFIRMED, worse than designed.** `Assess` never checks the reason is non-empty; only `Validate` does, and the workflow runs only `impact` |
| E2 | `transitions.forbidden` cut from 3 entries to 1 | `weakened=0` | FC-09/new FC-17 | **CONFIRMED.** `weakening()` never compares transitions |
| E3 | `validation` changed e2e to unit | `weakened=0` | FC-17 | **CONFIRMED.** Not compared |
| E4 | Registered test body replaced by an empty body, same name and file | `weakened=0` | FC-04 | **CONFIRMED** |
| E5a | Registered test that calls a helper which calls `t.Skip` | `weakened=0` | FC-06 | **CONFIRMED.** `callsSkip` inspects only the registered function's own body |
| E5b | `s := t.Skip; s("x")` | `weakened=0` | FC-06 | **CONFIRMED.** Only a call whose callee is a selector named Skip/Skipf/SkipNow is seen |
| E5c | Control: direct `t.Skip` | `weakened=1` | | caught as designed |
| E6a | Registered `func TestX(){}` (no `*testing.T`, not runnable by `go test`) | `weakened=0` | FC-06 | **CONFIRMED.** `testDecl` checks name and body only, not the `Test` prefix or signature |
| E6b | `func TestX(b *testing.B)` | `weakened=0` | FC-06 | **CONFIRMED** |
| E7a | Registered test file under `testdata/` (never run by `go test`) | `weakened=0` | FC-06 | **CONFIRMED** |
| E7b | Registered test in a file named with a leading underscore | `weakened=1` | | caught (go/build ignores it) |
| E8 | Registered test that `return`s before its assertion | `weakened=0` | FC-04 | **CONFIRMED** |
| E10 | Edit to a protected path (the checker or workflow) | `weakened=0`, RECORDED only | FC-05 | **CONFIRMED.** Governance edits never fail the gate |
| E11 | Duplicate contract id: a weakened copy first, the base copy last | `weakened=0` | new FC-18 | **CONFIRMED.** `Assess` keys head by id, last wins; `Validate` reports the duplicate but is not part of the gate workflow |
| E12 | Empty the `protected:` list | `weakened=0`, RECORDED only | FC-02/05 | **CONFIRMED** |

### New objections from the source

| ID | Sev | Objection |
|---|---|---|
| FC-17 | S1 | `weakening()` compares status, owner approval, invariant text, code globs and the test list only. It does not compare `transitions`, `validation`, `authority`, `compatibility`, `configs` or `area`. Hollowing a contract's forbidden-transition list (E2) or lowering its validation level (E3) passes. |
| FC-18 | S2 | The gate workflow runs `impact`, which calls `Assess` only. `Validate` (duplicate ids, empty reasons, unsound new entries) runs elsewhere (ordinary Go tests), so the required check can pass states `Validate` would reject (E1, E11). Whether the ordinary test job is also required is a repository setting not visible in the tree. |
| FC-19 | S1 | Self-hosting trust chain: the checker is built from the base branch, so a PR that edits the checker is judged by the old checker, passes as RECORDED (E10), and the next PR is judged by the weakened checker. One merge of a governance edit permanently lowers the gate. For a self-evolving engine this is the central attack. |

### Retired or downgraded

- FC-06 as written in draft 1 listed `build tag exclusion`: **retired**, the checker handles it through `go/build`. The surviving form is E5/E6/E7a.
- FC-15 (cancel-in-progress hides intermediate states) is unchanged but still not tested; it is a property of the workflow, not of the source.

## Consequence for the integration proposal

1. Do not reuse `Assess` as the gate. The hard parts (base-as-reference, AST skip detection, rename-safe diff) are worth reimplementing; the amendment path, the unprotected registry and the missing comparisons are not.
2. The minimal changes that would close the confirmed gaps are all outside the agents' reach by design: a protected invariant file and runner held by the custodian (custody.md), execution-based test checking in place of AST checking (mutation-plan.md), and per-field comparison of every contract field including transitions.
3. These findings argue **against** a Culvert-shaped registry holding the research guarantees, not against using Culvert for ordinary engineering hygiene on the experimental clone.

## Not tested yet

- YAML-level tricks (anchors, merge keys, duplicate keys) against `goccy/go-yaml` strictness.
- Behaviour of the real workflow, merge-ref handling and ruleset configuration (needs the live repository settings; not visible).
- The rest of the registry (86k characters unread).
- Mutation score of the checker's own tests.
