# Dated addendum to CLARIFICATION_PRIMITIVE_SET.md §2: derivation of the four MF4 id values (DRAFT, not committed)

Dated 2026-11-30, theorist. It adds a derivation that the clarification (sha d1a73aa4…) and PREREG_E_CUM MF4 leave open. It changes none of rev 5's hypotheses or thresholds and no earlier definition. The facts about taskgen/1 are the key holder's (message of 2026-11-30 10:52 UTC): nothing in a pool is stored under these four names, and the generator's own site identity is the triple (rule, tag, edit).

A task's `ids` set is exactly the output of `mf4_ids.py` (sha256 given below), computed from the pool files only:
1. engine hash `eng:` = sha256 of the bytes of engine.py.
2. hidden-set id `hid:` = sha256 of the bytes of probes_holdout.jsonl.
3. site ids `site:` = one per entry of claims.json `planted_sites`: sha256 of the UTF-8 text "rule|tag|edit". The rule alone is not used, because it is shared vocabulary and would collide across unrelated tasks; the full triple is the generator's own site identity.
4. gap id `gap:` = sha256 of the diff BODY of engine.py to oracle.py: the "+" and "-" lines of difflib.unified_diff(n=0, splitlines(keepends=True)), without the "---"/"+++" file lines and without any "@@" header (the header carries line numbers, so the same edit at another position would otherwise get another id; the self-test checks this). It is the divergence the probes witness.

Effects, measured on the PUBLIC dev pool only (160 tasks), after the diff-body fix: 33 site ids and 23 gap ids are each shared by more than one task (a gap id by 2 to 7 tasks); no engine hash or hidden-set id is shared. Unit sizes (tasks that must enter one cycle together): 53 singletons, 14 pairs, 3 triples, 3 fives, 2 sevens, one of 17 and one of 24; none above one cycle of 32. Before the fix (diff with headers) only one gap id was shared and the largest unit was 6. The fix therefore makes gap ids collide across unrelated tasks that carry the same edit text, and the units are larger: this reduces the usable supply and is disclosed here, not tuned away. This choice is conservative (a single shared site triple or an identical edit already joins two tasks).
Read first by the key holder: it computes nothing on a sealed pool until the CF OKs this file and `mf4_ids.py`; it then runs `assemble()` once.

Files: `mf4_ids.py` sha256 b71812da3be57b3aacd8e4a9c7a08c17e3d4c5a684e2a6509707f764d1b00961; `primset.py` 2d54c564…abdfc; `mf9_label.py` d37294a9…4822.
