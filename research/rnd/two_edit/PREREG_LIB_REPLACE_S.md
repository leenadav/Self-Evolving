# PREREG_LIB_REPLACE_S: a host site prior for one-atom replacement (math lane, M12)

Frozen 2026-11-30T11:17:34Z before any run. Script `lib_replace_s.py` sha256 `5a82dc4e02de7c9fe8c979b8d7fdf2785adeef92d80d917add045bdb7743d2ea`. It imports lib_replace.py (76c300fe…) and
changes only the order of sites. Public demo pool only. LLM off. No oracle, claims, INDEX or sealed data.
Holdout probes only score.

## Question
Does a host-knowledge prior make replacement cheaper? The prior reads only the target engine: an atom text held by
many rules of the host is protocol-wide, and it is tried first. The demo fixes motivated it (RESULTS_LIB_REPLACE.md:
the length-field atom shared by every rule), so the step is exploratory. The comparison is against lib_replace on
the same 33 tasks, the same candidates and the same cap.

## Predictions (written before the run)
- P1: covers (train and holdout) between **7 and 9** of the 33 (lib_replace: 8).
- P2: on the tasks both runs fit in training, the median of log2(checks lib_replace / checks lib_replace_s) is **at
  least 1 bit**.
- P3: the holdout pass rate is **at least 0.8**.
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
Three disjoint shards of the 33 ids (the same shard files as lib_replace), merged:
`python3 -B lib_replace_s.py run --pool /mnt/project-files/t_public/demo_pool --open-from results/lib_replace_shardK_in.json --out ...`
