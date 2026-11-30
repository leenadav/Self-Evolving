# Directional contract reader: detection numbers on what this container can reproduce (30 Nov, ~21:20Z)

`run/contract.py` classifies each observation as agreement, contract_disagreement, expected_abstention or insufficient_evidence. Only a disagreement opens a gap. The comparison is unknown-clustering: an alert for every group of 2 or more abstaining observations with the same direction, outcome and 2-byte input prefix. `contract_eval.py` reproduces the numbers below.

| Source | Observations | Gaps opened | False opens | Unknown-clustering alerts (false) |
|---|---|---|---|---|
| Culvert lab `results` | 168 | 0 | 0 | 3 (3) |
| Culvert lab `results-a0aecf8` | 148 | 0 | 0 | 3 (3) |
| Culvert lab `results-ef94311` | 148 | 0 | 0 | 3 (3) |
| dev traffic, base 352b00c | 799 | 0 | 0 | 67 (67) |
| dev traffic, ko-tplink | 799 | 1: tplink-smarthome, datagram, unsupported, n=27 | 0 | 66 (66) |
| dev traffic, ko-lifx | 799 | 1: lifx-lan, datagram, malformed, n=19 | 0 | 68 (67) |
| dev traffic, ko-tacacs | 799 | 1: tacacs-plus, client, malformed, n=12 | 0 | 65 (65) |

Notes:
- **Lab archives:** the assertions are the runner's own expectations for build D. These are the `SCENARIOS` of `lab/culvert/tools/runner.py` at 352b00c, parsed with `ast` and never executed. Other builds and the policy scenarios carry no assertion, so they count as insufficient evidence. On build D, 21 observations agree and none disagree.
- **Dev traffic:** the assertions come from the frozen parity reference, which is supplied knowledge.
  - The base gives 144 expected abstentions. All of them are reference `incomplete` against Go's final `detecting` on truncated streams.
  - Each knockout's disagreements are exactly the inputs it flips (27, 19 and 12; see KNOCKOUTS.md).
- **Not reproduced:** Codex's TLS server-direction incident (2 flagged runs, 0 FP). Its archive is not in protocol-detector at any commit (`git log -S "KNOWN GAP"`). Once the archive arrives, it is used as an external/historical detection check only, never as a repair candidate.
- **Cache:** contract versions are keyed by the sha256 of `runner.py` or of the traffic file. Across the three archives there were 3 hits and 1 miss. A hit returns parsed assertions only; every observation is still compared.

## How much the 3/3 shows (PI 21:06Z, Theorist's conditions)
- **Detection 3 of 3 has a 95% Wilson lower bound of 0.44.** Three gaps are too few to state a detection rate.
- **The dev traffic contains the flipped inputs by construction.** `make_traffic.py` takes the parity cases that name a dev family, so every knockout is exercised by labelled rows. If the rows a knockout flips are removed, the reader opens nothing (Theorist M1). Detection depends on the contract's coverage, and this set says nothing about gaps in unlabelled behaviour.
- **Minimum n.** The pre-stated value is `MIN_N = 2` distinct witnesses, set before any result was computed with it. A smaller disagreement group is held, not discarded, and `disagreement_groups()` shows it. One wrong label therefore no longer opens a gap. The table above is unchanged under MIN_N = 2: the smallest opened gap is n = 12, and 0 groups are held.
- **Crash or missing replay.** This now gets its own class, `stage_failure`, instead of "traffic failed, no gap". There are 0 stage failures on every dev source above.
- **The Theorist's conditions are tests** (`tests/test_contract.py`, `TheoristConditions`). They use synthetic rows and cover:
  - M1 (no exercising row, so 0 opens);
  - M2 (a crash is a stage_failure);
  - M3 (abstention to abstention is expected_abstention, a documented miss);
  - M5 (an over-permissive gap opens with an empty family, a documented limit);
  - M6 (one cause with two outcomes opens two gaps, a documented limit);
  - F1 (one wrong label is held);
  - F3 (a change in the reason text alone opens a lab gap, a documented false-open risk).

  Not yet on real Go knockouts: a panic knockout (M2) and an over-permissive knockout (M5).
