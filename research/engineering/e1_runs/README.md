# E1 per-tree jail driver (non-decisive, M1 only)

`e1_runner.py` prepares and launches nothing by itself on the real trees: the PI says when. It exists so that each E1 arm run sees exactly one received tree (contract falsifier's four requirements).

| Requirement | How it is met |
|---|---|
| 1. One tree per run, read-only, in the jail | `prepare` uses one fresh work dir per tree (it refuses an existing one) with its own extracted tree, own copy of the inputs, own `engine.json`, built by `lab_engine_adapter.build_target` (tree made read-only, built as uid 65534-class build uid). `config` writes one `arm-run/2` config per tree, arm and reference arm; the harness mounts only the engine descriptor's paths. `check-isolation` fails if the descriptor names any path outside the work dir or the Go toolchain, or any path of another tree or the release folder. |
| 2. No base source or tree in A1/A2 knowledge | The program dir is the frozen A0 or A2 include-filtered copy; this driver adds nothing. |
| 3. No diffs | There is no diff code. `prepare` only extracts one archive (refusing `..`, absolute paths, `.git`, devices and links that leave the tree), hashes the archive and lets the adapter copy it into the jail. |
| Binding check | `check-eacces --uid U --path P ...` runs as a distinct high uid (setpriv, no groups) and requires every path to fail with EACCES; `prepare` leaves the work dir 0700 root. |
| 4. Reports and logs to the falsifier | `manifest --out DIR` writes `MANIFEST.sha256` over a copied outputs directory. |

Jail canary (toy trees, not G-KO): two toy trees were prepared side by side; an arm in the harness jail listed `/tmp/e1toy`, `/mnt/project-files` and the other tree's work dir. It saw only its own tree's work dir; the other tree, the release folder and `/mnt/project-files` raised `FileNotFoundError`.

Open points, all for the PI or falsifier: the inputs, labels, spec and second-implementation references for these trees (the release holds only the trees); the frozen budget and seeds (the driver never defaults the budget); and whether "arms A0, A2, R-none, R-all" means the two systems A0 and A2, each under the two reference arms (what this driver builds, 48 runs), M1 only through the pipelines' own `m1.py` / `a2.py` so the program tree hash differs from the pinned A0/A2 tree hash that includes `run_arm.py` and M2 (the M1 report's `pipeline_sha256` is still the frozen 4d17b18b / 703c685b).
