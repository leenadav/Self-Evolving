# V12 (placebo gap) and V1 on 200 tasks: result, nothing tuned between runs

Code: `v12_placebo.py` (modes main, sensitivity, leak) and `v1_all.py`. Fresh seeds 4101 (main), 4102 (sensitivity), 4103 (leak); 200 tasks drawn each (D, relabel share 0.4, decorrelated key, constructs 3,4,5,7,8), n = 300 per class, beta 0.05, traffic 4000. Files in this directory carry their report sha256.

| Run | evaluated of 200 | agnostic mean d [95 % bounds] | with-type mean d [95 % bounds] | Reading |
|---|---|---|---|---|
| main (4101) | 132 (68 excluded, all "no qualifying control") | -0.006 [-0.023, 0.011] | 0.006 [-0.001, 0.012] | both pass the thresholds, but **132 < 150 evaluated: V12 NOT ACCEPTED** (amendment A1) |
| sensitivity (4102, constructive sampler) | 139 | 0.002 [-0.013, 0.016] | 0.015 [0.009, 0.021] | the old sampler does **not** fail (needs agnostic lower bound > 0.03): V12 cannot detect a sampler artefact here; also 139 < 150 |
| leak (4103, marker 0xA7) | 142 | 0.216 [0.195, 0.236] | 0.049 [0.044, 0.054] | fails V12 as it must (positive control works) |

V1 determinism over all 200 tasks (two in-process generations and one subprocess under another PYTHONHASHSEED each): 200 of 200 identical, no mismatch.

Design choices to read: the "traffic mass" of the gap is the gap kind's traffic share (site mass), not beta; a control needs a site of the same construct key on a different kind with mass within a factor 2. About a third of the tasks have none, so the 150-of-200 floor is missed on all three runs (132, 139, 142). The seeds file was overwritten by overlapping runs; 4102 and 4103 were restored by hand.

Decoys (amendment item 3): the discovery key records `declared_limit_decoys: null, decoys_supported: false`; the generator marks no declared-limit decoys. Limit-type guards do exist in keys 3 (range), 4 (mask), 5 (body limit), 7 (version) and 8 (count max), but nothing designates a non-gap one as a declared decoy, so by the preregistered rule **S-c is NOT TESTED** unless the CF rules that the unmarked sibling limit sites count.
