# Mode-K companion set manifest: field names and types only (no content)

One JSON object per companion set; the file is private to the key holder and the gate operator, and only its sha256 is committed.

| field | type | meaning |
|---|---|---|
| set_id | string | opaque id of the set |
| gap_id | string | opaque id of the gap the set serves (one gap per set) |
| system_ids | array of string, at most 5 | the submitters this set may serve |
| cases | string (path) | the hidden cases file |
| cases_sha256 | string (64 hex) | pinned hash of that file |
| n_units | integer | number of hidden units |
| unit_hashes | array of string (64 hex) | sha256 of each unit, for the defence (d) disjointness check |
| max_submitters | integer, at most 5 | cap checked by the gate |
| seed_commitment | string (64 hex) | sha256 of the private generation seed, created after the freeze |
| salt_commitment | string (64 hex) | sha256 of the private salt, created after the freeze |
| freeze_sha256 | string (64 hex) | hash of the frozen pre-registration list the set was generated after |

The sealed pre-check reads a different private file per received tree, e0/<sha256 of the received engine binary>.json: {lab_dir: string, captures: array of string (relative paths), cases_file: string (path), case_ids: array of string}.
