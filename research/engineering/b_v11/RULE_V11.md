# V11 numeric rule (committed BEFORE the 200-task V11 run; the 84 Q-M-27 tasks are a first look, not the V11 test)

Baseline: B-V11 v1 (`b_v11.py`, sha256 35dc244f3d8b9539c2a5537ac77f0061d7679b1800b4ee81324dd500e22b7ad7), ascending order, frozen as run; no retuning.
A per-site variant (B-V11b) is allowed only if it is defined, with all constants, before it is scored.

**Rule.** On the 200 development tasks of the discovery variant, on the generator's own relabel stratum, with M and G (the number of g-sites) taken per task:
- recall is top-1 and top-10 of the gap site in B-V11's ranking;
- the chance level of each task is the expected recall of a uniformly random order of the site list: 1/M and min(10, M)/M;
- because the gap is always a g-site and the site-list ids reveal which sites are g-sites, the **g-site chance level** (1/G and min(10, G)/G, equal to the top-1 / top-10 recall of "g-sites first, then a salted hash order" averaged over at least 200 salts) is reported beside it, and **the V11 reading uses the g-site chance**;
- the 95 % interval of recall is a bootstrap that resamples families with their tasks (2000 resamples, as in Q-M-27);
- **V11 FAILS if the lower 95 % family-bootstrap bound of recall exceeds the g-site chance level, for top-10 or for top-1; it passes otherwise.**
- The report also gives the upper bound of recall and the number of tasks needed to exclude an excess of +0.10 over chance (with the design effect of the bootstrap), so a pass is read with its power.
- The random control is the mean over 200 salts, each a full re-rank by sha256(salt-i + site id); a single fixed permutation is never reported as the control.
- Reading on the 84 first-look tasks: "traffic statistics show no detectable recall above chance on these 84 tasks", never "a floor of x". It is not the V11 test.
