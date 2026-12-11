# LOC_RANGE census, addendum: ordering key and a reproduction (report-only)

Answers CF point 1 via the PI. Refers to LOC_RANGE_CENSUS.md (sha before this addendum bcc3f78f…). Rules: FIXED_RULES.md af5e7a6b. All rows R, dev, SELECTED-ON. No run, no code change.

## 1. Correction to reading 4 (my statement was wrong as worded)
Reading 4 said widened sites are "appended after the existing ones" and so cannot outrank existing candidates. That is true only for candidates that were already in the list in the same tier. The loop's key (run/edv0.py:728-732) is
  key(c) = [1e17 if routed] + [-1e18 if vacuous] + (0 if family_site_rank is None else (nfs - family_site_rank) * 1e12) + 0.5e6-style rate term + lib_freq.
family_site_rank (run/localize.py:130-143) is the rank r of the first family site whose span holds the diff's first hunk; a diff in a family file outside every site gets rank len(sites) (tier 1e12, the lowest of the family tiers); a diff in a file with no family site gets None (tier 0).
Widening changes a site's span but keeps its rank r. So a candidate inside the widened span moves from the outside-site tier (1e12) up to site r's tier ((nfs - r) * 1e12), the same tier as E, and there it competes with E only by the rate term plus lib_freq (ties: generator order). It is not appended: it overtakes E when its lib_freq is greater than E's (or equal and generated earlier). That is why E's position moves in units that were already covered. Under W3 the new spans are inserted at the file's first site, which also shifts the ranks of later sites, and so their tiers. The tool applies exactly this key (key_of / tier in the tool); the explanation above is by the definition, and I did not trace individual promoted candidates (not recorded).

## 2. Reproduction against recorded loop positions (n = 4 units)
The tool, rule "none" (today's localisation), against the recorded loop position (1-based):
| unit | tool, none | recorded | source of the record | match |
|---|---|---|---|---|
| dk5:k3 | 12 | 12 | loop order, computed offline by the budget census | exact |
| dk5:k4 | 50 | 50 | same | exact |
| dk3:k1 | 48 | 50 (index 49, built at check 49 after 2 duplicate skips and 1 observation) | the real run ledger (ids verified 7 Dec) | 2 low |
| dk5:k5 | 144 | 296 | loop order, offline | 152 low |
Candidate totals also differ: tool K0 lists hold 1544 (dk3:k1) and 1304 (dk5:k3/k4) candidates; the loop's lists hold 3615 and 1955. The tool's list is the K0 operator subset only (no knowledge-value, value-set and mask candidates, empty rate history), so it is a subset of the loop's list.
Caveat on this reproduction: only dk3:k1 is a real ledger position; the dk5 positions come from an offline replay of the loop's ordering by the budget census, not a ledger. A ledger-based position for a dk5 unit is not available in this container.

## 3. What changes in the table
- dk3:k1: the "none" position is 2 low, not exact. The rows (48; 53/69/97/56) should be read as 50 plus the same deltas, i.e. about 50 / 55 / 71 / 99 / 58 (W1, W2-10, W2-30, W2-60, W3) if the 2 missing candidates sit ahead of E and do not change under widening; that shift is an assumption. The harm verdict is unchanged (W2-30 and W2-60 past 63; W1, W2-10 and W3 inside).
- dk5:k5: the tool position is not the loop's (144 vs 296); its widened row (168, 182, 27, 71) is unreliable and should be dropped. It was already past 63 and was never counted as harm.
- dk5:k3 and dk5:k4: unchanged (reproduced). Their harm verdicts stand: dk5:k3 inside 63 except W3; dk5:k4 past 63 for W2 and W3.
- dk5:k6 and set1:k1 (the loss units): their positions come from the same K0 tool list, so they are lower bounds in the same sense. dk5:k6 at 10 / 18 (W2-30 / W2-60) can rise by the number of non-K0 candidates that outrank E in the loop's list; the margin to 63 is 53 and 45. Not measurable from records.
- Harm count (n = 3 measurable): W1 0, W2-10 1, W2-30 2, W2-60 2, W3 2 stands, with the dk3:k1 shift above not changing it.

## 4. Not done
No loop run and no ledger replay; the position of E in a real ledger under a widened localisation cannot be reproduced without running the loop, which this task excludes.
