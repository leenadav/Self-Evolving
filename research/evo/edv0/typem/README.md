# typem: Type M near-miss mutants for a new data source (NEXTSRC-TYPEM, dev only)

`typem.py` is the reusable, tested form of TYPEM-1, the DATA-2/DATA-3 mutation script (typem.py 5fd201e7, recipe
de7f4a92, RT-9 OK and CF tier-1 OK on 21 Dec). The key holder runs it on real rows. Builder lanes write and test it
on invented rows only.

## What is the same as TYPEM-1
- The mutation algorithm, the recipe and the seed are copied verbatim, so `RECIPE_SHA256` is still de7f4a92:
  - 8 generic byte operators, uniform: bitflip, byte_replace, byte_insert, byte_delete, byte_swap, truncate, extend,
    range_dup;
  - 1-3 operators per mutant and 4 mutants per seed row;
  - the seed is sha256 of a fixed string.
- `tests/test_typem.py` checks that `mutate` gives byte-identical mutants to the frozen copy
  `tests/frozen/typem_5fd201e7.py`, row by row and operator by operator. The only difference is the `script_sha256`
  field, which names the file that produced the row.
- The refusals are the same: a seed of the other split, an origin other than "C", an empty payload or a duplicate id
  refuses the whole run. Nothing is filtered or dropped. Mutants count as rows, never groups: each keeps its seed's
  lineage group and has `counts_as_group` false.

## What is new
- **`label`** takes the pinned reference build's session-record answers. Each answer is one
  `{"mutant_id", "outcome", "family"}` per mutant:
  - `outcome` is `identified` or the reference's closed unknown code;
  - `family` is the reference's family string, or null.

  A key-holder-supplied `--family-map` (`{"<reference family string>": [labels]}`) maps family strings to labels. Each
  mutant then falls into exactly one class of DATA-3 RULE §2:

  | reference answer | family string maps to | class |
  |---|---|---|
  | identified | exactly the seed's label | kept-valid |
  | not identified ("!") | exactly the seed's label | kept-! |
  | either | exactly one other label | unused-other |
  | either | no label (ref_family null) | unused-other; if the string is missing from the map, also flagged `unmapped` and counted on its own line, so a gap in the map shows (RT N2) |
  | "!" | no family string | unused-unattributed |
  | either | more than one label (ambiguous, RT-11 K8; never resolved by the seed family) | unused-unattributed, flagged `ambiguous` |

  `label` also refuses in these cases:
  - an identified answer has no family string (RT N3);
  - `--reference-sha` is not a full sha256;
  - the mutants were made with another recipe;
  - any mutant is missing an answer, or has an extra or duplicate one.

  Every row is kept and tagged "labelled by the reference detector, not by construction".
- **`counts`** writes the DATA3_COUNTS tables, as Markdown and JSON:
  - mutants by class and family (seeds, mutants, kept-!, kept-valid, unused-other, unused-unattributed, identical to
    parent);
  - the unused-other count whose family string is missing from the map;
  - labels by reference code (outcome x carries a family);
  - with `--dev-rows`, the number of mutants byte-identical to an existing dev row.

  Families are named by the key holder's `--d-index` file, which is required. A hash of a label would not be opaque,
  because the label list is small and known (RT N1), so there is no fallback name. The per-fold table of DATA3_COUNTS needs the cluster file and the arm's training sets, so it stays with the
  key holder.
- **Shas for the ledger.** Every step prints the shas of its input and output files: the mutants file before labelling
  (CF note a on TYPEM-1), the reference answers, the family map and the labelled file.

## Use (key holder)
```
python3 -B typem.py mutate --rows SEEDS.jsonl --split DEV2 --out MUTANTS.jsonl [--origin-field F --split-field F ...]
python3 -B typem.py label  --mutants MUTANTS.jsonl --labels REF.jsonl --reference-sha <64 hex> --family-map MAP.json --out LABELLED.jsonl
python3 -B typem.py counts --labelled LABELLED.jsonl --out-md COUNTS.md --out-json COUNTS.json --d-index D.json [--dev-rows DEV.jsonl]
python3 -B typem.py --self-test | --print-recipe
```
Ledger the Python version too (RT-9 M4). The tests' golden shas pass on Python 3.11, 3.12 and 3.13 (CI runs 3.13). Python
3.9 and 3.10 were not available to test here; the syntax is 3.9.

## Tests
`python3 -B -m unittest discover -s tests` runs 13 tests on invented rows:
- parity with 5fd201e7 (the recipe, every operator, whole mutant files);
- fixed-seed byte identity (golden sha256 of the mutants file and of the counts Markdown);
- the class table, every refusal, and a CLI round trip through all three steps.

No family name, value or rule-code constant is in this directory. The family map, the D-index and the rows are custody
files and never enter the repository.

## Notes for ledgers and consumers (CF tier-1, 283a4880)
- **New file sha.** This module's typem.py has its own sha, and mutant rows carry it in `script_sha256`. The key holder
  ledgers that sha before any run (GATE rev 2 G1). In a ledger, "typem.py 5fd201e7" now names the algorithm and recipe,
  not the file that ran.
- **Which field holds the family.** In a labelled row, `label` is the reference's answer: "identified", or "!" plus its
  code. It is NOT the family. The seed's family is in `seed_label`, and the reference's mapped family is in
  `ref_family`. Consumers should read `class` and `seed_label`.
- **Non-hex input.** A seed row whose `hex` is not valid hex stops `mutate` with a Python traceback (ValueError from
  bytes.fromhex) rather than a refusal message. Nothing is written in that case either.
- **Equivalence check (key holder, ledger seq 174/175).** At typem.py 7bede210, running `label` + `counts` on the
  DATA-3 mutants and the b31a7afa answers reproduced DATA3_COUNTS v2 (9b04d99d) exactly. Class totals were kept-! 167,
  kept-valid 153, unused-other 7 and unused-unattributed 429, a total of 756. 0 of 756 rows differed in class. The
  per-family table, the per-code table and the counts file bytes were identical, and no family string was unmapped.
  Caveat: the key holder built the family map. Identified answers map to their own label; a "!" string maps to every
  label that shares its base, and one such string is ambiguous; a string that matches no label maps to an empty list.
  So the match shows that the class logic equals the key holder's, given that map. It does not show that the map
  itself is right.
