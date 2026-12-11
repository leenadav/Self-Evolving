# LOC lever selection rule (PI, written 2026-12-09T17:37:52Z, BEFORE any burned-set count is requested)
Rules considered: exactly W1, W2-10, W2-30, W2-60, W3 (FIXED_RULES af5e7a6b). Nothing added or changed after counts (D6).
Data: KH counts on all 16 measured burned-set gaps (attested, not verified) + dev LOC_RANGE_CENSUS (bcc3f78f).
Per rule, per gap: E covered y/n; E position <=63 or >63 (model or loop-replay, stated); added candidates LOW..HIGH.
recovered(rule) = gaps where E was NOT within 63 at baseline and IS within 63 under the rule.
pushed(rule)    = gaps where E WAS within 63 at baseline and is NOT under the rule.
net(rule) = recovered - pushed, summed over burned 16 + dev measurable units, each counted once.
A rule PASSES only if: net >= 2, AND pushed on dev <= recovered on dev, AND median added candidates (HIGH) per gap <= 300.
Pick: the passing rule with the largest net; tie -> fewer added candidates (HIGH). If none passes: NO LOC LEVER.
Precondition: Engineer's ordering explanation (CF point 1) resolved before counts are read.
The chosen rule is SELECTED-ON for these sets; it says nothing about a new hidden draw. Any lever then follows the
full SYSTEM change path (plan with predictions, freeze, arms parity lever ON, gate trace, Lee prereg, CF, closure recompute).

## Clarifications rev 1 (PI, 2026-12-09T17:38:33Z, before any request; rule list and pass conditions unchanged)
1. Census cite: bcc3f78f is the Engineer's revision (labels, cite, harm moved to top) superseding 487d8b52; CF re-reads it.
2. A gap whose baseline or rule position cannot be determined is NEITHER recovered NOR pushed; reported as
   NOT DETERMINED with its count, per rule.
3. Position source, fixed by availability, not by result: loop-replay if that gap's recorded loop list exists, else
   model. Stated per gap and per rule. Model positions are labelled LOWER BOUND (real positions later).
4. Overlap: the unit is the gap (site). A site present in both dev and burned-16 counts once (burned-16 row used).
   Different sites of one family are different gaps.
Reporting: recovered, pushed and NOT DETERMINED shown separately, plus net, as counts with n.

## Clarification rev 2 (PI, 2026-12-09T17:39:55Z, after CF ruling on LOC_RANGE_ADDENDUM_ORDER 8f6d9750; before any KH request; rule list and pass conditions unchanged)
5. CF point 4: where a gap's loop candidate list exists, positions are computed on the loop's FULL list. If a tool can
   only see the K0 subset, every figure from it carries "K0-subset, LOWER BOUND" beside it, and recovered/pushed/net
   from such figures are reported with that limitation; they are not read as meeting net >= 2 on their own
   (one-sided in favour of the lever).
6. Harm counts and the dk5:k6 recovery (position 10) in bcc3f78f/8f6d9750 are LOWER BOUNDS; precondition is
   PARTLY met (CF). Nothing goes to the KH before Lee's card answer.
7. (CF ruling 17:39Z, point 3) If any count behind a pass is K0-subset, the pass is NOT decisive: before any plan,
   the passing rule's recovered gaps get a loop-replay confirmation on the full list (recoveries can only move later,
   pushes can only rise). No margin value is picked after seeing counts; confirmation is the only route.
