# What the proposer's author read (D-061 blindness record)

Written 2026-11-28, before any target data. The contract falsifier checks this list before any target data is read.

## Read

- PR #88 diff (head `0c740b1`): `contracts/falsification/PREREG_CYCLE2_3_JOINT.md` and its `.sha256`.
- PR #104 diff (head `a4e1a0d`), harness files only: `engineering/arm_harness/README.md`, `arm_harness.py`,
  `run_config.example.json`.
  - The diff also lists `engineering/k_bundle_cycle1/make_manifest.py` as modified, with no patch shown. I did not
    open it.
  - The harness README and example config name the forbidden markers and two post-hoc file hashes, so I saw those
    names and hashes. I did not see the files behind them.
- PR #105 diff (head `0e2f9c1`): `engineering/arm_sandbox/README.md`, `arm_sandbox.sh`, `selftest.sh`.
- The repository's CI guard `research/ci/check_no_hidden_data.py`: I ran it but did not read it.
- The directory names under `research/engineering/` (one `ls`). I opened none of them.
- The coordinator's brief for D-061, which gives λ = 0.5 for D-066. I did not read D-066 itself or the decision log.

## Not read

- No localisation and no first-failure sites.
- No IKE, OpenVPN, STUN or NTP results, and no falsifier result files.
- No traffic-lab data, PR #6 history, B-AGENT rules or handoff folders.
- No project memory files opened on purpose. Disclosure: the session loaded the memory index automatically, along
  with two memory notes it judged relevant (`transfer-harness-c1`, `pr-review-2026-11-28`).
  - The index names the detection-audit gap list as one line of target names: NTP dispatch, IKEv2 INIT, IKE 4500
    marker, Memcached text, OpenVPN server and classic STUN. It has no sites and no results.
  - The two notes give PR verdicts and the closed transfer-harness outcome. They contain no IKE, OpenVPN, STUN or NTP
    localisation.
  - None of this is used by the proposer, which contains no target name and no protocol constant.
- No K bundle contents, no S_learn and no D0 output.
- The proposer reads none of these at run time either; it reads only `TASK.md`'s space block, `bundle/` and the seed.

## Not touched

`protocol-detector` and `KidCarmi/Culvert`.
