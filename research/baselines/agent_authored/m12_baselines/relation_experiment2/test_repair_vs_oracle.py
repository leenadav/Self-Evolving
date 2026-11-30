#!/usr/bin/env python3
"""Round-trip test that would have caught the REL-2 defect: every learned relation is (1) checked on valid wire messages with an independent evaluator
(relation_experiment3/checks.holds), then (2) the repair code is applied to a message whose target byte was corrupted and must make the relation hold again.
A relation that repair silently skips fails the test. Run: python3 -B test_repair_vs_oracle.py   (uses the post-hoc flag F.FIELD_END = True; with the registered default
the skipped relations are listed as the known defect)."""
import json, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ENG = os.path.join(HERE, "..", "..", "..", "..", "engineering")
sys.path.insert(0, os.path.join(ENG, "m3_generator")); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "relation_experiment3"))
import generate as G
import family as F
import checks as C


def dev_messages(kind, layout, tasks=2, msgs=25, seed=3):
    out, idx = [], 0
    while idx < 300 and tasks > 0:
        idx += 1
        try:
            t = G.draw("E1", 1, idx, seed, "D")
        except Exception:
            continue
        if t.family[0] != layout:
            continue
        tasks -= 1
        out += [w for w in (F.wrap(kind, x) for x in list(t.ordinary)[:msgs]) if w is not None]
    return out


def main():
    rl = json.load(open(os.path.join(HERE, "results", "learned_wrapped.json")))["datasets"]
    rng = random.Random(5)
    skipped_default, bad = [], []
    for key, ds in sorted(rl.items()):
        kind, layout = key.split("|")
        msgs = dev_messages(kind, layout)
        for r in ds["relations"]:
            if r.get("status") != "admitted" or r["spec"]["type"] not in ("length", "checksum"):
                continue
            if r["spec"]["type"] == "checksum" and r["spec"].get("family") not in ("sum8", "xor8"):
                continue
            t0 = r["spec"]["target"]
            inr = [w for w in msgs if (t0["offset"] + (len(w) if t0["offset"] < 0 else 0)) + t0["width"] <= len(w) and t0["offset"] + (len(w) if t0["offset"] < 0 else 0) >= 0]
            if not inr or sum(C.holds(r, w) for w in inr) / float(len(inr)) < 0.9:       # the learner admits at support >= 0.9 on the messages where the target exists
                bad.append((key, "relation does not hold on valid messages", r["spec"])); continue
            msgs_r = inr
            for flag in (False, True):
                F.FIELD_END = flag
                fixed = 0
                for w in msgs_r[:10]:
                    t = r["spec"]["target"]; off = t["offset"] + (len(w) if t["offset"] < 0 else 0)
                    b = bytearray(w)
                    for i in range(t["width"]):
                        b[off + i] = (b[off + i] + 7) % 256
                    fixed += C.holds(r, F.repair(bytes(b), [r]))
                if flag and fixed != min(10, len(msgs_r)):
                    bad.append((key, "repair does not restore the relation", r["spec"], fixed))
                if not flag and fixed == 0:
                    skipped_default.append((key, r["spec"].get("span"), r["spec"].get("family")))
    F.FIELD_END = False
    print("relations skipped by the registered repair (the REL-2 defect): %d, e.g. %s" % (len(skipped_default), skipped_default[:2]))
    if bad:
        print("FAILED:", bad[:5]); sys.exit(1)
    if "--registered" in sys.argv and skipped_default:
        print("FAILED (registered repair behaviour): %d admitted relations are silently skipped" % len(skipped_default)); sys.exit(1)
    print("test_repair_vs_oracle ok")


if __name__ == "__main__":
    main()
