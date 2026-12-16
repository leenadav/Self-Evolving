# Reproduce the public ko-tplink repair on the product CLI

This development-only replay is based on Self-Evolving `0201b15af6c8ef386e27cc304a0f113bbf588f9b` plus the runner in this branch. The product input is `leenadav/protocol-detector` commit `e5c0f908c9e5d11252cc2683b68e2b2c4fe3031a`. The original already works. This deliberately removes a registration in a copy, not in the supplied repository. Prior open result: `research/rnd/candidate_expansion/RESULTS.md`, dev set 1. No product change is needed on main.

From this Self-Evolving checkout, with Git, Linux amd64, Python 3.13, the pinned Go 1.27.4 distribution on PATH, and a local detector repository containing the commit:

```sh
out=$(mktemp -d)/replay
EVO_GOROOT="$(go env GOROOT)" python3.13 -B research/evo/edv0/run/open_replay.py --repo ../protocol-detector --work "$out"
(cd "$out/gap" && git apply --check ../library_register.diff)
cmp "$out/base/go/bin/protodetect" "$out/library_register/go/bin/protodetect"
(cd "$out/library_register/go" && GOTOOLCHAIN=local GOPROXY=off GOFLAGS=-mod=vendor go test -short ./...)
```

Use an ordinary user and a fresh work directory outside both repositories. The report (`report.json`) records digests and stage wall times. `answers.json` contains aligned product projections in `edv0/dev_traffic/traffic_dev.jsonl` order. Set 1 retains the historical `352b00c` source annotations for the frozen fixture; the regenerated file must match the existing SHA-256 allowlist. Each replay uses all 799 dev rows, not the adapter's deduplicated inputs. No private suite is needed.

The runner invokes Python's staged STRUCT-0, `synth_loop` and the shared profile/1 compiler, taking only the first profile as a comparison. Separately the stock `library_register` operator infers the registration for a supplied label. This is not the full autonomous loop. Under R1a the label T is SUPPLIED. The catalog residue of the removed family is a known inflation. These are in-sample results, not generalization to an unknown protocol.

Both raw proposal digests are locked for this reproduction before applying either proposal. `library_register.raw.diff` contains an extra blank line; `library_register.diff` is its gofmt version. `synth.diff` is the comparison, not a recommended change. All diffs are against `gap/`, **not** the intact detector.

| Build | TP-Link hits / 27 | Other outputs changed vs gap / 772 | All differences vs intact / 799 |
|---|---:|---:|---:|
| Intact | 27 | 41 | 0 |
| Knockout | 0 | 0 | 68 |
| Registration restored | 27 | 41 | 0 |
| First profile/1 alone | 0 | 41 | 66 |

Of the 41 non-target changes in the registration repair, 39 return to malformed and 2 to unknown. No new target labels appear. After gofmt the restored binary is byte-identical to the intact build. The profile alone selects candidates but does not restore a missing validator: its 41 non-target changes all become unknown. It fails the product replay tests and is rejected for this case.

Example elapsed seconds, one fresh Go build cache shared across the four builds: intact 16.77, knockout 2.38, proposal 1.77, registration build 0.82, profile build 4.34, replays 0.64 / 0.51 / 0.79 / 0.62 respectively, total including setup 30.46. Not a performance benchmark.

This uses standard vendored product CLI builds with module downloads disabled, **not** a network-isolated gate. It runs `build.check_diff`, `diff_scope` and `vacuous_guard`, not the admission supervisor. No permission-isolated verdict, sealed evaluation, counted submission or admission is claimed. The development host lacks the operator setup and `unshare -rn` fails with `Operation not permitted`. Do not use this runner to evaluate untrusted inputs or new proposals.
