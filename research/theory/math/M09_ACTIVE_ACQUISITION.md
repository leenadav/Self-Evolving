# M09. Active acquisition: query models, a call budget and a predicted calls-to-site curve, for an ACQ-1 prereg

Mathematical research lane (Opus), 2026-11-29. This is agenda item R1 of `RESEARCH_RECORD.md`, written so that the PI's ACQ-1 track (revised plan v2) can be preregistered from it. Zero LLM spend. Public development (D) families only; no sealed data. Labels as in `README.md`.

## 0. Answer first

1. **The agenda's headline prediction (log₂M calls) was too optimistic for this generator, and is corrected here.** [T, N]
   - log₂M needs *group tests*, queries that split the hypothesis set. In this generator one input carries one value at one field, so each query tests one candidate. The optimal cost is then (H + 1)/2 calls under a uniform prior over H look-alike candidates (Prop 1), not log₂H.
   - Selecting traffic inputs by surface features (T's output, length, first byte) gives **no gain over passive labels**. Over 12 D tasks at β ∈ [10⁻², 5·10⁻²], with 170 to 930 cells per task, the median is 46 calls with a random cell order, against 44 for passive (1/β), and 260 with a rarest-first order (section 3).
2. **The corrected prediction.** Let H_eff be the number of candidates the traffic and the code cannot tell apart from the gap. With single-candidate queries, ordered by any prior that does not single out the gap:
   - P_active(found within k calls) = min(1, k/H_eff);
   - P_passive(k) = 1 − (1 − β)^k ≈ kβ.
   - Active wins at every budget **iff H_eff < 1/β**, about 20 to 100 at β ∈ [10⁻², 5·10⁻²], and the gain factor is about 2/(β·H_eff). (Prop 2)
3. **H_eff is a property of the generator, and V11 constrains it.**
   - If the gap value stood out in the traffic (for example, as the most frequent unhandled value at a site), a traffic-only arm would find it. V11 (the no-reference floor) would then fail and the generator would leak.
   - So on a V11-valid relabel build, H_eff is the number of unhandled values (or sites) whose traffic looks like the gap's. ACQ-1 measures it.
4. **ACQ-1 needs relabel tasks, and the public build has none.**
   - All 120 sampled D tasks are abstain-only (rev 4 of #206). T answers neutral on the gap, which finds it with zero oracle calls.
   - So ACQ-1 depends on the same generator precondition (f) as option C.
5. **The prereg is ready to write:** a query model, arms, a budget grid, readouts, sizing and dependencies (section 4).

## 1. Setting

- A relabel task: T answers a wrong label on gap inputs, which have mass β in the traffic.
- The system has the engine's code, the unlabelled traffic (20,000 messages) and an oracle that returns the correct label for an input.
- An oracle call is the unit of cost.
- **Hypotheses.** A candidate is a pair (site, value), meaning "at this site, inputs carrying this value are mishandled". The code and the traffic narrow the candidates to a set ℋ. **H_eff** is the size of the part of ℋ that the code and the traffic cannot separate from the gap.
- **Query models.**
  - **Q-pool:** the system chooses traffic inputs and asks the oracle for their labels. Its information is the same as R-label's; only the selection differs, so it adds no leak channel.
  - **Q-craft:** the system constructs inputs. This is development only, because crafted inputs can probe outside D.
  - In this generator a candidate's test input exists in the traffic whenever the candidate has traffic mass, so **Q-pool suffices**. Q-craft adds nothing except for candidates with no traffic mass.

## 2. Results [T]

**Prop 1 (single-candidate tests).** Suppose each query tests one candidate in ℋ_eff, answers without noise, and the prior is uniform over ℋ_eff. Then the optimal expected number of calls to find the gap is (H_eff + 1)/2, and P(found within k) = k/H_eff.
- *Proof.* Any adaptive policy with singleton tests is an order over ℋ_eff, since a negative answer only removes the tested candidate. Under the uniform prior the gap's position in any order is uniform. ∎
- With a non-uniform prior p, the optimum is E[rank of G under the order of decreasing p].
- **Group tests** (one query testing a set S ⊂ ℋ) bring this down to ⌈log₂H_eff⌉ by halving. That is the agenda's figure, available only where one input can exercise several candidates at once.

**Prop 2 (active against passive at equal budget).** Passive labels are i.i.d. traffic draws, each a gap input with probability β. So P_passive(k) = 1 − (1 − β)^k, and the expected number of calls to the first gap input is 1/β.
- With Prop 1's active policy, P_active(k) ≥ P_passive(k) for all k ≤ H_eff iff k/H_eff ≥ 1 − (1 − β)^k. This holds for every k when H_eff ≤ 1/β, because 1 − (1 − β)^k ≤ kβ.
- The ratio of expected calls is (H_eff + 1)/2 against 1/β.

**Prop 3 (pool selection by a partition: lift bounds the gain).** Partition the traffic into cells by features φ, and query one input per cell in some order. Let κ(c) = P(gap | c)/β be the lift of cell c. Then the expected number of calls to the first gap input is at least min over orders of [(position of the first cell visited with κ > 0) + 1/(β·κ_max)]. So the gain over passive is at most κ_max.
- With surface features, κ_max is small and the cells are many. A gain needs features aligned with the gap, such as the value at the field a candidate site tests (static analysis of T) or T's execution path.

**Information view.** In the discovery mixture a labelled gap input carries up to log₂M bits about the site (S_TH_THM2_FLOOR, section 2). Active selection raises the rate of gap inputs per call from β to about 1/H_eff. This is the whole gain, and it is bounded by what the traffic and the code reveal without labels, which is exactly what V11 constrains.

## 3. Measurement on D (pool selection by surface features) [N]

**Set-up.**
- 12 D tasks, `generate.draw("E1", 1, i, 5, "D")`, with β log-uniform in [10⁻², 5·10⁻²].
- Traffic of 2,000 inputs from `discover.mixture_sample`.
- Cells keyed by (T's output, length, first byte), or by (T's output, length).
- One random input per cell is queried, with the cells in random order or smallest-first.
- These tasks are abstain-type, so the gap inputs could also be found by T's neutral answer. That is ignored here, because the test is of selection alone.

**Results.**

| Features | Cells per task | Gap-containing cells | Median calls, random cell order | Median calls, rarest first | Passive median 1/β |
|---|---|---|---|---|---|
| (fT, length, first byte) | 168 to 926 | 7 to 25 | 26.5 | 394 | 44 |
| (fT, length) | 168 to 585 | 7 to 25 | 46 | 260 | 44 |

**Reading.** Surface-feature selection is no better than passive. Rarest-first is much worse, because gap inputs are not rare cells: their mass β exceeds that of most cells. This is a counterexample to H-M-01 as first stated, and the record is corrected.

The script is `acq/pool.py` in the lane's scratchpad. It reproduces with the public generator at main 26ef1fb.

## 4. ACQ-1, ready for a prereg (proposal; thresholds [G])

**Tasks.** Relabel tasks only, from the relabel-capable build (precondition (f)), development families, V11 passed on that build. At least 30 tasks from at least 30 families: one per family, so no clustering.

**Arms, at an equal oracle budget k:**
- **P:** passive, R-label with n_L = k, the frozen A0 pipeline.
- **A-pool:** a planner chooses k traffic inputs to label. The first planner is deterministic: rank candidates (site, value) by the static handled-value sets of T and the traffic mass of each value at that site's field, then query one traffic input per candidate in that order. After a disagreement, M1's localiser runs on that input; localisation uses T runs, not oracle calls.
- **A-rand:** the same planner with the candidate order shuffled. This is the placebo for the planner's prior; it should follow Prop 1's k/H_eff.
- Optional, development only: **A-craft**, crafted inputs for candidates with no traffic mass.

**Budget grid.** k ∈ {1, 2, 4, 8, 16, 32, 64}.

**Primary readout.** Calls to the first correct site: the first call after which M1 reports the key site in its top 10. Also P(correct site within k) for each k.

**Predictions** (to be frozen with the measured H_eff):
- P: P(k) = 1 − (1 − β)^k, about 0.16 at k = 8 and β = 0.022.
- A-rand: P(k) = min(1, k/H_eff).
- A-pool: at least A-rand; its excess over A-rand measures the planner's prior.
- ACQ-1 supported if A-pool's calls to site are below P's by the family-free paired bound, and A-pool ≥ A-rand. Falsified if A-pool ≤ P at k = 8.

**Sizing.** With 30 tasks, a paired difference in P(site within 8) of 0.8 − 0.16 has power ≈ 1.00. Even 0.4 − 0.16 has power about 0.8 (one-sided exact McNemar). 30 tasks are enough.

**What to measure first (development, before the prereg):** H_eff on the relabel build, and V11 on the same build. If the planner's prior finds the gap without labels (A-pool's top candidate is the gap on most tasks), V11 fails: the generator leaks, and ACQ-1 is void on it.

**Dependencies:** precondition (f) (relabel recipes) and V11. There is no dependency on sealed data.

## 5. What it changes in the engine

- M1 gains a candidate-level query planner. It ranks (site, value) pairs from T's code and the traffic, and spends oracle calls one candidate at a time.
- The interface's `active_query` slot becomes the reference channel. In Q-pool form it carries no new leak, because it asks labels for traffic inputs.
- The gain is bounded by 2/(β·H_eff). Where the code and traffic leave many look-alike candidates, active acquisition helps little, and the engine should know that before spending calls. H_eff is estimated from the planner's own candidate list, so the expected gain can be computed before any call.
- Group tests (log₂H) need hosts where one input exercises several candidates, such as multi-field guards. On such hosts Q-craft becomes worth its leak audit.

## 6. Prior art (status "mem", to be checked)

- Generalized binary search (Dasgupta 2005; Nowak 2011).
- Group testing (Dorfman 1943; Du and Hwang).
- Pool-based active learning and its label-complexity lower bounds (Hanneke 2014, survey).
- Adaptive submodularity (Golovin and Krause 2011).

Novelty is not claimed. Prop 1 is the textbook singleton-search result, and Prop 3 is a standard lift argument.

## 7. Open items

- **Q-M-25.** H_eff on the relabel build, and its relation to V11's margin.
- **Q-M-26.** Hosts where group tests exist (multi-field guards), and the leak audit Q-craft needs there.
- **Q-M-27.** Does a planner prior learned across tasks (R3's store) lower E[rank] below (H_eff + 1)/2 on unseen families? This links ACQ-1 to E-CUM.
