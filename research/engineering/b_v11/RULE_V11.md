# V11 numeric rule, rev 2 (amendments 1 to 3, CF ruling of 30 Nov; committed BEFORE the 200-task V11 run; the 84 Q-M-27 tasks are a first look, not the V11 test)

Baseline: B-V11 v1 (`b_v11.py`, sha256 35dc244f3d8b9539c2a5537ac77f0061d7679b1800b4ee81324dd500e22b7ad7), ascending order, frozen as run; no retuning.
A per-site variant (B-V11b) is allowed only if it is defined, with all constants, before it is scored.

**Rule.** On the 200 development tasks of the discovery variant, on the generator's own relabel stratum, with M and G (the number of g-sites) taken per task:
- recall is top-1 and top-10 of the gap site in B-V11's ranking;
- the chance level of each task is the expected recall of a uniformly random order of the site list: 1/M and min(10, M)/M;
- because the gap is always a g-site and the site-list ids reveal which sites are g-sites, the **g-site chance level** (1/G and min(10, G)/G, equal to the top-1 / top-10 recall of "g-sites first, then a salted hash order" averaged over at least 200 salts) is reported beside it, and **the V11 reading uses the g-site chance**;
- the 95 % interval of recall is a bootstrap that resamples families with their tasks (2000 resamples, as in Q-M-27);
- The report also gives the upper bound of recall and the number of tasks needed to exclude an excess of +0.10 over chance (with the design effect of the bootstrap), so a pass is read with its power.
- The random control is the mean over 200 salts, each a full re-rank by sha256(salt-i + site id); a single fixed permutation is never reported as the control.
- Reading on the 84 first-look tasks: "traffic statistics show no detectable recall above chance on these 84 tasks", never "a floor of x". It is not the V11 test.

## Amendments (rev 2, CF ruling relayed by the PI, 30 Nov 2026; replaces the FAIL sentence of the first rule)

1. **A second named baseline, B-V11g** (`b_v11g.py`, defined now, not tuned). It is B-V11's ascending order (`b_v11.py`, unchanged) restricted to the g-sites by a stable filter on ".g" in the site id, so ties and order among g-sites are B-V11's. Its chance level is 1/G for top-1 and min(10, G)/G for top-10. A gap that is not a g-site is a miss. **The V11 reading uses B-V11g against the g-site chance; B-V11 over all sites (against its all-site chance, 1/M and min(10, M)/M) is reported next to it. V11 FAILS if either one fails.** That is four tests (two baselines x top-1, top-10); the false-fail rate under the null is about 10% over the four, which errs on the conservative side.
2. **Paired statistic.** Per task, d_i = hit_i - chance_i (hit_i = 1 if the gap site's rank is at most k, else 0; chance_i as in amendment 1 for that baseline). The bound is the 95% family-bootstrap interval of mean(d_i) (2000 resamples, families resampled with their tasks, as in Q-M-27). **A test FAILS if the lower bound of mean(d_i) is above 0.** This replaces the comparison of a recall bound with a mean chance level. The scorer's `recall_minus_chance` is the point estimate of this statistic.
3. **Freeze order and reading.** `FREEZE_V11.json` holds the sha256 of this rule, `b_v11.py`, `b_v11g.py` and the changed scorer `bv11_score.py`; it is written and cleared before the 200-task bundles are scored. The report gives, per test, the number of tasks needed to exclude an excess of +0.10 (with the bootstrap's design effect, computed on the paired statistic). **If the observed excess is above +0.10 and the test does not FAIL, the reading is "not excludable", never "null".** A pass is otherwise read as "no detectable excess", with its n.

Known consequence, stated before any 200-task run: on the 84 first-look tasks (stored per-task ranks, relabel stratum), the paired statistic for B-V11 over all sites against the all-site chance gives top-10 excess +0.107, lower bound +0.008, which would be a FAIL under this rule, while the CF's reading against the g-site chance is +0.03. The B-V11g leg needs the g-site ranks (the scorer computes them on the bundles); they are not in the stored 84-task file. The 84 tasks are not the V11 test.
