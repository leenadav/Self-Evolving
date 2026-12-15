# v8 freeze tooling

Tools for the v8 freeze of SYSTEM and the arms (the new-protocol run). No file here is on a run path, and
nothing here changes the gate, the edv0 tree or the arms. `CHECKLIST_V8.md` is the item list (draft v2, with the CF rulings of 14 Dec). Review tiers (CF): `trace_operator.py` is custody machinery for counted runs, so tier 2 (KH + CF); the two record tools are tier 1.

| File | What it does | Checked against |
|---|---|---|
| `../tools/freeze_record.py` | closure rows (`closure`), tree ids (`trees`), dev_run option inventory (`flags`) at one git revision | at 3cf192db: the 29 rows of `freeze_3cf192d_shas.txt`, sha for sha, plus M1/M2 (addendum rows there) |
| `../tools/determinism_pair.py` | ledger identity of two or more runs through `dev_gaps/ledger_norm.py` | the 3cf192d B6 pair (b6a, b6b): identical, 146 records |
| `trace_operator.py` | one dev run through the real isolated gate, operator side (root). The f4/dk3 operator, with base, patches, traffic, code dirs and dev_run options as inputs and a forbidden-path check on the learner clone | the dk3 operator, whose layout and launch it keeps |
| `fan_watch.py`, `read_diff.py` | fanotify read trace and its diff against the freeze closure + addendum (copies of the project-folder f4 tools; `read_diff.py` adds only `--learner-uid`) | the copy reproduces the recorded dk4 read diff exactly |

## Trace run (E1-E2 of the checklist)

```
G=research/evo/gate; E=research/evo/edv0; TOP=/srv/edv0-v8
python3 -B research/edv0/freeze_v8/trace_operator.py prepare --edv0 $E --gate $G --top $TOP --base <commit> \
    --traffic-file <dev traffic> --holdout-file <gate holdout> [--patch <knockout> ...] [--code-dir research/<synth tree>]
python3 -I research/edv0/freeze_v8/fan_watch.py $TOP/reads_raw.tsv / $TOP /home /mnt /root/go &   # BEFORE provision
python3 -B research/edv0/freeze_v8/trace_operator.py provision --gate $G --top $TOP --scrub-config <custody SCRUB-1 config> [--forbid-list <custody file>]
python3 -B research/edv0/freeze_v8/trace_operator.py rehearse  --gate $G --top $TOP
python3 -B research/edv0/freeze_v8/trace_operator.py run --gate $G --top $TOP --base <commit> --cand-cap <registered cap> \
    --gate-worst-case-s <gate lane's measured worst case> --gate-timeout-s <at least 2x> --run-arg=--<synthesis flag> ...
kill %1
python3 -I research/edv0/freeze_v8/read_diff.py $TOP/reads_raw.tsv --closure <v8 shas> --addendum <v8 addendum> --top $TOP
```

The v8 addendum must list the operator's launcher `code/v8_entry.py` (the f4-era records list `f4_entry.py`) and
`root/SETUID_LIST`, each by sha. Raw traces and ledgers stay in the project folder, never in git: witnesses carry raw
traffic.

Stated limits (from the f4 records, still true): reads inside the learner's tmpfs (its clone copy, /tmp, /dev/shm) and
system files are not traced. uid -1 rows are attributed by path and process, not proven by uid.

## Learner visible set (H11, RT-2 P2f)
`provision` runs `visible_set.PROBE_SRC` as uid 62200 through `supervisor.run_as_learner`, i.e. the same `nsjail.wrap()` call (root,
uid, mode `learner`, code dirs) as the run, and refuses unless the learner's view equals the host-side expected set: no extra or
missing path, equal hashes, nothing writable outside `learner/`, `spool/` and `/tmp`, the mode-000 mounts as `wrap()` makes them,
and no `/mnt`, `/home`, `/root`, `/opt`, `/var` (or `/srv` beyond the path to the root). The record is `op/<name>_visible.json`
(outside the learner's view); the freeze record cites its sha256 and `visible_set.py`'s. `run` refuses unless that record passed,
the run's namespace configuration (`wrap_config`) equals the recorded one, and the expected set re-hashed at launch is unchanged.
Order: `prepare -> provision -> [rehearse -> visible] -> run` (a rehearse writes into `learner/`, so re-prove with `visible`).
`rehearse` compares the mount table of a real learner launch (`learner_main.py`, gate and broker running) with the probe's
(`op/<name>_rehearse_mounts.json`; 14/15 Dec rehearsal: 55 mounts, equal). Writability is checked with `os.access(W_OK)`, not
a write attempt (the tracer counts a write attempt as a breach); the freeze record says "no write permission by access()
outside learner/, spool/ and /tmp", not "writes fail". Not covered: files the learner creates after the probe in `learner/`, `spool/` and `/tmp` (the fanotify trace and the KH scan at
the end cover them). The probe's own reads appear in the fanotify trace before the launch line of `op/<name>_run.log`.
