# Replay declaration, rev 1: unified engine step 1 vs FORMAT-2 (declared BEFORE the replay run)

Rev 1 replaces rev 0 (f9d03387, kept as DECLARATION_REPLAY_FORMAT2_rev0_f9d03387.md) after the CF's read of 18:42Z. A replay was run under rev 0 on the earlier tree; it is not used. Changes in rev 1: the label below, the environment list, the fence-latency statement, criterion 4 made explicit, the raw-output manifest sha, the contradiction tolerance moved to the adapter config, the search limits moved to the menu, the allowlist test hardened (tests/ only).

Engineer lane, 29 Dec 2026. Design rev 1.5 (462464d9), rev 1.2 point 5. **DEV ONLY, selected-on and dev-burned.** What the replay shows:
"unification: no regression on dev, no new capability claimed". Nothing here changes FORMAT-2's verdict (LEARNED 0, STOP).
A first replay of an earlier prototype (own core, 24 of 24 identical) was run before this declaration existed. It is not this replay and counts for nothing here.

## Label (word for word, on every result and in compare output)
**replay mode: confirmation off, so this does not show no-harm for the K>0 config**

## Environment (listed in the RESULT before the first command; `compare.py` prints it)
Python, numpy, scikit-learn, lz4, pillow, Go versions and the sha of the rebuilt oracle binary. FORMAT-2's own run: numpy 2.6.0, lz4 4.4.5, pillow 13.0.0, scikit-learn 1.10.0, Go 1.27.5; the binary was rebuilt (the CF's rebuild with numpy 2.5.3 gave the same table).

## What is replayed
- The 8 development formats png gif bmp gzip wav jpeg lz4 bplist, 3 builds each: 24 builds. The spent test formats of FORMAT-1 and any fresh format are never used.
- Reference: FORMAT-2's own raw files `newhost/format2/final2/<format>_<build>.json` (60 files; the 24 dev ones are used).
- Engine under test: `research/evo/edv0/core` (the six original files byte-identical to main cb935d2c, plus the new files listed in CORE_FROZEN.txt),
  the `composition` plug-in (engine 2, `learners/composition/`, a behaviour-preserving move of engine2.py b077a933) and the format adapter (`adapter/format/`).
- Configuration (adapter/format/config.py): composition ON; **confirmation stage OFF (K = 0)**; N_max not set (the number of distinct rule texts is reported);
  combine rules_first (no fallback in this field, so combined = rules); check = engine 2's own `mostly_accepted`; budget 20,000 questions; fence empty.
- Same seeds, test files, changes and random streams as run2.py. The Go server is rebuilt from `newhost/format1/oracle` (source unchanged); its binary sha is recorded.

## What "matches" means (all must hold; checked by `replay/compare.py` and a judge2 re-run)
1. **Verdict per format:** `judge2.py` (sha f48ad076, unchanged copy) is re-run on the new raw files (8-format mode) and on FORMAT-2's 24 stored dev files. For every format the LEARNED / not-learned flag and the printed means, intervals, rival names, question counts and rule counts are identical. The overall `LEARNED n of 20` line is identical.
2. **Answers per judged input:** for each of the 24 builds, the engine's score for every judged test item is identical to the stored one (the judged items are the files and their 12 changed copies each, the same items as FORMAT-2; the engine never asks about them). The no-questions control's scores are identical too.
3. **Questions:** the number of charged questions per build is identical.
4. **Rule text and log:** the rule texts and the log lines are identical. **Declared noise: none.** FORMAT-2 names one possible noise source, a parser input near its 3 GB limit answered differently now and then (suspected on pcap, not a dev format), and the checker's 5-second per-input time limit. If either shows, the stored test answers differ ("TEST DIFFERED" is printed and the test is rebuilt up to 5 times as run2.py does). Any other difference in rule text or log is listed per build and the criterion is **not met**. If a difference is traced to a question the parser answered differently, that build is an **explained difference**: it is rerun once to show the cause, the CF decides whether step 1 passes, and nothing is excused by the engine's side.
5. **Fence, charge and latency semantics unchanged:** engine 2 asks only through the budgeted checker; each distinct question is charged once, repeats are free, a parser that dies counts as a rejection, the budget guard raises RuntimeError('budget') and a crash counts as "accepts everything". The judged inputs are never asked (FORMAT-2 had no fence; the new fence is EMPTY in this replay, so its latency matching is untested: a fenced item is answered at once, with no sleep and no parse; a field test with a non-empty fence needs the latency rule or a declared 'no arm reads timing'). The fence holds the adapter's keys, 16 hex digits of sha256 (64 bits), so hash-only is kept. The ledger, the question roles and the distinct-rule-text count are new outputs and are not compared with anything.
6. **Core and gates:** `tools/freeze.py --protected` prints that the EDv0 gate tree, the six original core files and `run/gate_client.py` are byte-identical to main cb935d2c; the combined sha of the whole core is in CORE_FROZEN.txt (re-frozen once for rev 1: the contradiction tolerance became a parameter given by the adapter config, with engine 2's value (0.4, 0.7) set there so the replay matches; the fence-latency note was added). The core is not changed after this declaration; a change voids the replay.

## Also recorded
- The manifest sha of the 24 raw replay files (sha256 of their concatenation in name order) and the compare output sha, in the RESULT.
- The judge2.py re-run output is identical on the replay files and on the 24 stored dev files (criterion 1); `compare.py` prints both line counts.

## Printed beside, no criterion
- Per build: question counts by role (propose / repair / confirm / fenced) and by phase; distinct rule texts emitted; candidates with proposers; the three-way report (rules / fallback / combined) with the share each decided (no fallback here, so `fallback` is None).
- U6 smoke: the same 8 formats with the adapter's rule kinds removed (`adapter.ablated()`), printed as an ADAPTER-ABLATED column beside the full score. This is a hook demonstration, not a result about learning.
- The confirmation stage is new behaviour and is tested separately (`tests/test_unified_core.py`); it is not exercised in this replay.

## Outcome rule
All of 1 to 6 hold: "no regression on dev". Anything else: reported as a difference, step 1 does not pass, and nothing moves in.
