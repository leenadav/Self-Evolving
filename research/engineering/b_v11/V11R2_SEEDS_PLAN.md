# V11 rev 2 rerun on the independent kind-share mode: seed registration (independently agent-authored, not human-authored)

Written, committed and ledger-registered BEFORE any draw. Nothing is generated, drawn or scored by this file.

- **Seeds: 20001 to 20240 (240 seeds).** One seed per draw. They are disjoint from `m3_generator/results/v12_seeds_used.jsonl` (3, 5, 11, 31, 4101-4103, 4201-4203, 9001-9002, 10001-10200), from dev seed 11,
  from the offset-5000 images (seed +/- 5000 is not used in any registry and not in 4301-4302, the V12 reservation on this mode, nor in this block), and from the V12 reservation 4301-4302 itself. Checked by script before registering.
- **Budget.** The mode can refuse a whole draw (about 12.5 percent at beta 0.01, per the Engineer). 240 seeds give a mean of about 210 accepted draws (sd about 5); the target is 200.
- **Draw order and stop rule.** Seeds are drawn in ascending order, once each, no skipping and no selection. A refused draw is logged with its seed and consumed. Drawing stops at the 200th accepted draw (or at seed 20240).
  If fewer than 200 are accepted among the 240, the shortfall is reported and no seed is added without a new registration entry. The ledger records the draw order and each refusal count at the end.
- **Mode and pin.** Bundles are built with the discovery CLI and `--independent-kind-share --beta 0.01` (`G.draw(..., kind_share_beta=0.01)`). The pin is the merge commit of #330, recorded in the ledger BEFORE the first draw;
  the CF names the commit once it clears. No draw happens before that entry.
- **Rule and code unchanged.** V11 rule rev 2 (`RULE_V11.md`, FREEZE_V11.json: rule b6c14ad0, b_v11 35dc244f, b_v11g 62149978, scorer a02ac46f). No change to the rule, the code or the chance values.
  Tasks selection: the discovery tasks with min kind share >= beta whose gap kind has a gap-input rate in (0, 0.95], as the Engineer states; the task file is committed with its sha256 before the scorer runs, as `tasks200.json` was.
- **What I do after the pin.** Register the pinned commit (the Engineer draws, I score): run `bv11_score.py` on the Engineer's bundles with the frozen rule and report both legs (B-V11 and B-V11g), the family bootstrap and the verdict line, and the draw log.
