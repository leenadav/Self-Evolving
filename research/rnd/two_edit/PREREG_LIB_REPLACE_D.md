# PREREG_LIB_REPLACE_D: label-decomposed replacement (math lane, M12)

Frozen 2026-11-30T12:02:34Z before any run. Script `lib_replace_d.py` sha256 `361b093ddfe6ce46bf128c5f98f4ced21dce6e50afc82cc8217ba086a7e33ea6`. It imports lib_replace.py (76c300fe…) and
lib_lift.py unchanged. Public demo pool only. LLM off. No oracle, claims, INDEX or sealed data. Holdout probes only
score. Exploratory.

## Motivation (disclosed)
A descriptive pass over the 18 tasks lib_replace_t left open used **training probes only**
(`open_anatomy.py`, `open_block.py`, outputs in results/open_anatomy.json). 9 tasks have only false positives
and 9 have false negatives. In 5 of the latter (t3ec6f18d1272, t614b4cf4bb72, t68f9f1e7cf22, td73e9e529efc,
te253fe94fe1b), the missed probes of **two** labels are each blocked by exactly one atom, the same length relation
(e.g. `_u16be(m, 4) + 6 == len(m)`), in each label's own rule. A one-site replacement cannot fix two rules. Whether
the library holds a fitting atom was **not** checked before this prereg.

## Hypothesis (M12)
When training errors factor by label, the repair search factors too: fix each label's rule separately with a clean
complete fix, so the cost is the sum of per-label searches, not their product.

## Predictions (written before the run)
- P1: at least **2** of the 8 tasks whose errors involve two labels are covered.
- P2: the 10 tasks whose errors involve one label stay open (their candidate set is a subset of lib_replace's).
- P3: the holdout pass rate on the tasks that pass training is **at least 0.7**.
- P4 (a guess): at least 1 of the 5 length tasks is fixed by a verbatim length relation with another constant.
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
On three disjoint shards of the 18 open tasks (results/lib_replace_d_shardK_in.json, 6 each), merged afterwards:
`python3 -B lib_replace_d.py run --pool /mnt/project-files/t_public/demo_pool --open-from results/lib_replace_d_shardK_in.json --out results/lib_replace_d_shardK.json`
