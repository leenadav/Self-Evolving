# Instrument sandbox (plan step 3): dev only, not counted

A generic instrument plus decoder for the protocol-detector Go code. It is a port of the sprint's w3 idea:

- one probe build;
- a reading of every term of every rejecting guard;
- forced relax/tight outcomes per guard.

The decoder then decides every single edit of ONE family from those readings, with no candidate build. The family is the
integer constant of one `LHS OP INT` term. The design is in the `instrument.py` docstring.

Scope:

- R&D only. Nothing in `research/evo` imports it, it is not part of the EDv0 loop or any SYSTEM closure, and no claim from
  it counts.
- It runs with labels supplied, on open dev sets only.

## Files it reads

`run_sandbox.py` reads only:

- the protocol-detector clone (`--repo` at `--base`, plus the `--knockout-patch` files, or the first dev set's built-in
  knockouts from `research/evo/edv0/dev_gaps/knockouts.py` with `--builtin-knockouts`);
- the dev traffic file (`--traffic`);
- the EDv0 adapter and run modules under `research/evo/edv0`.

It never reads a holdout, a sealed folder or a hidden draw.

## Usage

```
EVO_GOROOT=... python3 -B run_sandbox.py --work DIR --traffic T.jsonl --repo PD --base e5c0f90 \
    [--knockout-patch F ... | --builtin-knockouts] [--max-keep 0] [--only GAP] [--out result.json]
python3 -B instrument.py --self-test
```

## Claims

- **EXACT-on-dev (R):** the consistent edits form one behaviour on every replayed input, and that is one constant with no
  open side. It means dev-indistinguishable, not correct.
- **CLASS:** more than one behaviour is consistent. Each class records whether it is open above or below, meaning no
  observed value bounds it.
- **abstain:** no edit of this family is consistent.

## Soundness finding: the keep set must not be sampled

A constant edit can be wrong while matching every input in the keep set. Each correctly handled input that is left out
of that set is one the edit could break unseen.

- On dev set 1, with the keep set capped at 400 inputs, the decoder claimed EXACT-on-dev on gap g12. That edit would
  reject 8 correctly handled dev inputs outside the cap.
- With every correctly handled input kept, it abstains on g12. The base fix there is a two-term edit, outside the family.

The default is now `--max-keep 0`, which keeps every correctly handled input. That costs about 1,900 replays per gap
and still only one build.

## Dev results (keep-all, 5 Dec 2026)

Settings: base e5c0f90, labels supplied, tree scope.

| Dev set | Gaps | EXACT-on-dev | CLASS | abstain | probe outcome changes | replays | builds |
|---|---|---|---|---|---|---|---|
| set 1 | 15 | 0 | 1 | 14 | 0 | 28,480 | 15 |
| dk2 | 6 | 0 | 1 | 5 | 0 | 13,654 | 6 |
| dk3 | 5 | 1 | 1 | 3 | 0 | 11,248 | 5 |
| dk4 | 6 | 0 | 0 | 6 | 0 | 12,036 | 6 |

The claims were checked against the base tree (offline, labels supplied):

- **In-family knockouts (4):** every one got a sound claim.
  - The one EXACT-on-dev (dk3 g01) equals the base constant. It is dev-indistinguishable only: not a claim that the
    edit is correct beyond the dev inputs.
  - Each of the 3 CLASS claims (set 1 g02, dk2 g01, dk3 g02) contains the base constant.
  - In two of them the base constant lies in an open class. That is why those are not EXACT.
- **Out-of-family knockouts (4) and the residual base gaps:** all abstain. The out-of-family knockouts are a removed
  registration, a dropped second accepted value (twice) and a route swap.
- **False claims:** 0 in 4 in-family cases. That count is R and dev-selected: the keep-all default was chosen after the
  false EXACT surfaced on these same dev sets.

Result files (the dk3 result file included) stay outside git because they hold constants and input ids: `/mnt/project-files/edv0/instrument_sandbox/`.
