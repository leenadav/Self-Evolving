"""DEV-ONLY regression, run by hand (needs the project-folder dev set 1 file, which CI does not have): check_setup's
checker-side staging of dev set 1 gives 799 rows -> 711 inputs -> 703 read, 8 left out (conflicting labels), as recorded
15 Dec on the b6 workdir. Not a counted check.

    python3 -B tests/envcheck_staged_devset1.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import check_setup as C   # noqa: E402

DEV1 = "/mnt/project-files/edv0/dev_traffic/traffic_dev.jsonl"

if __name__ == "__main__":
    with open(DEV1) as f:
        n_rows = sum(1 for line in f if line.strip())
    got = C.staged_set(DEV1)
    print(json.dumps(dict(got, n_traffic_rows=n_rows), sort_keys=True))
    ok = (n_rows, got["n_inputs"], got["n_rows_read"], got["n_left_out"]) == (799, 711, 703, 8)
    print("envcheck staged dev set 1: %s" % ("ok" if ok else "FAILED"))
    sys.exit(0 if ok else 1)
