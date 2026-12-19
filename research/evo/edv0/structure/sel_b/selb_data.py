"""SEL-B loader: Fable's fdata.Data with the SEL-SPLIT refusal (SPLIT.md rev 2 s2 rule 6).
Design mode drops every row whose label token is one of the 7 SEL-FINAL tokens BEFORE grouping. The final pass
(--final-pass <RULE sha>) keeps the rows of ONE SEL-FINAL family at a time (MODE["keep"]) and still refuses the other six:
the universe of SEL-FINAL family F is the design universe plus F's rows, as in the pinned fable-b0 (PINS.md P1)."""
import hashlib
import json
import time

import fdata
from fdata import near_groups, tok

FINAL = ("0fb4af4a", "1f744acf", "30bc3e44", "31e14d41", "a478b456", "d3793acf", "f718933d")
DESIGN = ("0a12656f", "14df4932", "27db8e2f", "5804d612", "5a7b3d41", "6609654b", "878b041a", "9a881b9b", "a0680e7d",
          "ba7bfb15", "cbe2275d", "d6f84577", "dcc94faf", "f07ca109", "fa10610a")
assert len(FINAL) == 7 and len(DESIGN) == 15 and not set(FINAL) & set(DESIGN)
assert sorted(FINAL + DESIGN) == sorted(fdata.TARGET_TOKENS)
EXPECT_REFUSED = 77            # the 77 SEL-FINAL positives (SPLIT.md s1); tests set None
MODE = {"final": None, "keep": ()}  # final None: design (refuse SEL-FINAL rows); str: RULE.md sha of the one final pass.
                                    # keep: the SEL-FINAL token(s) whose rows the final pass loads (one family at a time)
LOG = []


def set_final(rule_sha, code_sha):
    MODE["final"] = rule_sha
    LOG.append({"final_pass": True, "rule_sha": rule_sha, "code_sha": code_sha,
                "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})


class SelData(fdata.Data):
    """fdata.Data.__init__ with the refusal; grouping, folds and permutation code copied unchanged."""

    def __init__(self, path, check_sha=True, permute_seed=None):
        raw = open(path, "rb").read()
        self.sha256 = hashlib.sha256(raw).hexdigest()
        if check_sha and not self.sha256.startswith(fdata.TRAFFIC_SHA_PREFIX):
            raise SystemExit("traffic file sha256 %s does not start with %s" % (self.sha256, fdata.TRAFFIC_SHA_PREFIX))
        rows, kept_lines, refused = [], [], 0
        for line in raw.decode("utf-8").split("\n"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if tok(r["label"]) in FINAL and tok(r["label"]) not in MODE["keep"]:
                refused += 1
                continue
            kept_lines.append(line)
            s = r["source"]
            rows.append({"i": len(rows), "msg": bytes.fromhex(r.get("hex") or ""), "transport": r["transport"],
                         "label": r["label"], "_stem": s.rsplit("/", 1)[0] if "id=" in s else s})
        self.refused = refused
        self.input_sha256 = hashlib.sha256("\n".join(kept_lines).encode()).hexdigest()
        if MODE["keep"] and MODE["final"] is None:
            raise SystemExit("SEL-FINAL rows are loaded only in the logged final pass")
        if not MODE["keep"]:
            assert EXPECT_REFUSED is None or refused == EXPECT_REFUSED, refused
        assert not any(tok(r["label"]) in FINAL and tok(r["label"]) not in MODE["keep"] for r in rows)
        near = near_groups([r["msg"] for r in rows])
        parent = {}

        def find(x):
            while parent.setdefault(x, x) != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for r in rows:
            a, b = find("n:" + near[r["msg"]]), find("s:" + r["_stem"])
            if a != b:
                parent[max(a, b)] = min(a, b)
        for r in rows:
            r["unit"] = find("n:" + near[r["msg"]])
            r["bang"] = r["label"].startswith("!")
            del r["_stem"]
        if permute_seed is not None:
            import random
            order = sorted(range(len(rows)), key=lambda i: (rows[i]["transport"], rows[i]["msg"], rows[i]["label"]))
            labs = [rows[i]["label"] for i in order]
            random.Random(permute_seed).shuffle(labs)
            for i, lab in zip(order, labs):
                rows[i]["label"] = lab
                rows[i]["bang"] = lab.startswith("!")
        self.rows = rows
        self.labels = sorted({r["label"] for r in rows})
        self._folds = {}
