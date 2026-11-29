# Practice on an M3 development-split task

The development split of the M3 toy-engine generator (#158) gives practice tasks that are not part of any draw. One was run end to end through the frozen M1 pipeline and then M2, outside the jail. Only the visible part of the bundle was read; its `.hidden` directory was not.

The task was generated with `generate.py --condition E1 --stage 1 --index 17 --seed 5 --part D --with-labels`. Its `engine.py` sha256 is `5e7852dba53a1846bcb4a6ceb9e741adf9449292d9be509e0cb38d3b78174754`.

`practice/m3_to_iface.py` turned it into interface/1. That gave 2,540 inputs: 40 symptom, 500 ordinary and 2,000 labelled examples. 2,500 of them carry labels.

## What happened

1. **M1.** The frozen M1 pipeline (`4d17b18b…`) found one gap holding exactly the 40 symptom inputs. Its sites were lines 43 to 49 and 19 to 25. The faulty check sits on line 13, in the function before the second site, so the sites were off by one function. That line is still inside M2's ±6 line window.
2. **First M2 run: no space.** The gap is a length bound. The symptom inputs carry no unusual field value, only a body one byte longer than a bound allows. Traffic knowledge reads fixed fields only, so it found no value, and M2 dropped the gap without saying why.
3. **Two changes to M2.**
   - **Length knowledge.** Gap-input lengths minus 0 to 16 header bytes are kept as values when they sit just past a bound at the site, nearest first. Among candidates with equal harm, gain and edit size, the search now prefers the smallest move of a bound.
   - **Skipped gaps are reported.** A gap that gets no space is written to `gaps_without_space.json` with its reason (`no_known_inputs`, `no_editable_site`, `no_candidate_value` or `no_template_applies`).
4. **Second M2 run.** It built 46 candidates. Rank 1 is `bound` on line 13: `len(q6z) <= 29` becomes `<= 30`, with gain 40 of 40 and harm 0 on the 200 sampled inputs. Checked afterwards on visible data:
   - all 2,000 labelled examples are right;
   - no symptom input is still unrecognised;
   - none of the 500 ordinary answers change.

Nothing was submitted, and the hidden part was not used to judge. Whether this candidate is the sealed answer is for the task's own `submit` to say.

## Limits

- **Known limitation, where ordinary inputs have no labels (as in R-none).** The converter labels ordinary inputs with the engine's own answer, which the task text allows. Without those labels, the frozen M1 flagged ordinary inputs that answer "none" as gaps (three gaps of 60, 30 and 11 ordinary inputs) and never reached the symptoms. M1 has no way to tell an input that rightly answers "none" from one that should be recognised. This is recorded, not changed: M1 rev 3 is frozen before the draw. It is what H-M1-ref's abstain stratum and the trivial baseline measure.
- The run used the jail-free path. The harness v2 run is next.
