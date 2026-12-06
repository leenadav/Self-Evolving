# OBS-1 Step A: what would reach the guard terms EDv0 cannot observe (dev only)

This step measures only. It makes no engine or adapter change, and its results are R, dev only and not counted. The plan
is `PLAN_OBS1.md` rev 2 (PI, 6 Dec 2026).

## Method (`obs_reach.py`)

1. One probe build of the base tree (e5c0f90, no knockout) instruments every eligible rejecting-guard term. That is 747
   terms, the same set as `research/rnd/candidate_expansion/reach.py`.
2. Every dev traffic row is replayed the way the EDv0 adapter replays it: adapter framing, default config. A term no row
   reaches is unreachable.
3. Every case of the frozen parity file (`migration/fixtures/cases.json` at the base) is replayed as is, alone, on the
   same probe build, with its own config, hint or session packets. Each term records which kinds of case reach it.
4. For a session case, packet prefixes are replayed to find the packet of the first hit. That packet's role is the
   server direction, a client packet after an earlier client payload, or the first client payload.
5. Each unreachable term gets the first class that reaches it, cheapest first:
   - **0a:** a default single-message case (stream/datagram, no config or hint) that is a dev traffic row. Such a term
     is lost by the adapter's own framing.
   - **0b:** a default single-message case, but only cases the dev traffic leaves out (make_traffic.py's deterministic
     holdout split). This class is HOLDOUT-INFORMED. The holdout traffic file was never opened, but these are the frozen
     cases that make_traffic.py puts in the holdout split, so knowing which terms they reach is holdout-derived. It is
     not a source for dev inputs.
   - **1:** a stream/datagram case with a non-default config or a hint. Config and hints are supplied knowledge (R).
   - **2:** a session case whose first hit is on a server-direction packet (two-way input).
   - **3:** a session case whose first hit is on a client packet after an earlier client payload (multi-message state).
   - **3b:** a session case whose first hit is on the first client payload.
   - **4:** no case of the frozen parity file reaches the term.

Classes say what WOULD reach a term, never which knockout or hidden gap needs it.

Reads only:

- the protocol-detector clone at `--base`, and its frozen `cases.json`;
- the dev traffic file;
- the `research/evo/edv0` modules.

It never reads a holdout traffic file, sealed data or a hidden draw.

```
python3 -B obs_reach.py --self-test
PYTHONHASHSEED=0 python3 -B obs_reach.py --work DIR --traffic /mnt/project-files/edv0/dev_traffic_full/traffic_dev.jsonl --out rows.json
```

## Result (6 Dec 2026, base e5c0f90, full-coverage dev traffic: 2,526 rows, 1,681 distinct inputs)

Both counts that Fable's scout quoted reproduce exactly:

- 608 of 747 terms are reached, so **139 are unreachable**;
- **1,374 parity cases** carry a non-default config or a hint. They split as stream 929 hint + 39 config + 5 both, and
  datagram 394 hint + 6 config + 1 both.

The parity file holds 7,474 cases: 5,045 default, 1,374 config/hint and 1,055 session.

| class | what would reach the term | unreachable terms |
|---|---|---|
| 0a | a default case already in the dev traffic (adapter framing loses it) | 0 |
| 0b | reached only by frozen cases outside the dev split (holdout-informed; not a source for dev inputs) | 17 |
| 1 | a config or hint case (supplied knowledge, R) | 88 |
| 2 | session, server-direction packet | 0 |
| 3 | session, later client packet | 0 |
| 3b | session, first client payload | 0 |
| 4 | no frozen parity case | 34 |
| | **total** | **139** |

Overlaps:

- 12 of the 17 class 0b terms are also reached by config/hint cases.
- 40 of the 88 class 1 terms are also reached by session cases. Their first hit is on client packets, never a server
  packet.
- No unreachable term needs a session alone. That holds for these 139 terms in this universe (this base, this term set,
  this parity file) only.

Total replays: 9,225 (1,681 dev inputs, 7,474 parity cases and the session prefixes). There was one probe build.

What this says for Step B:

- Replaying config/hint cases is the large class: 88 terms, 63 % of the unreachable ones. Step B is planned for
  classes 1 and 4 only.
- Class 0b is out of Step B. Neither Step B nor any new dev traffic may be built from the shapes of the class 0b cases.
  Doing so would tune dev material to the holdout split, and the gate scores gain on holdout rows. Using 0b at all
  needs a rule from Lee or the PI.
- For these 139 terms, session replay adds no term that config/hint replay does not already add.
- 34 terms have no input in the frozen fixtures at all.

Per-term rows name source lines, so they stay out of git, at `/mnt/project-files/edv0/observation_plan/step_a/`.
