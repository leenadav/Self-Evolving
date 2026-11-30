#!/usr/bin/env python3
"""Pre-freeze gate for the E-CUM store representation the pilot picks (independently agent-authored, not human-authored).
Public M3 dev tasks only, fresh seeds given on the command line; no sealed data, no LLM. One call runs, for ONE representation:
  1. the guard audit (rep_audit.audit_rep): integer cost <= 2r, the full 2p guard, empty-log store and b"" = COLD, on 100 public dev tasks x 3 COLD orders x
     decoy/cover-all/trained/shuffled stores, with interleave.py pinned by hash;
  2. the SHUFFLED decomposition (decomp_rep.run) on the given seeds: SELF, SHUFFLED (20-seed mean and the committed seed), IRRELEVANT (E5 chain), EMPTY, with
     SELF - SHUFFLED and IRRELEVANT - FRESH reported side by side (CF, 30 Nov);
  3. the harm line: a flag if the 95% bootstrap lower bound of the IRRELEVANT cost increase over FRESH (-gain of IRRELEVANT, in bits) is above 1 bit (the guard's proven worst case).
GATE OK iff (1) passes and (3) does not flag. The decomposition numbers are reported, never thresholded (the choice rule is the prereg's, not this script's).
  python3 -B prefreeze_gate.py --rep kentries/1 --audit-seed 31 --decomp-seeds 31,32,33 --out DIR
  python3 -B prefreeze_gate.py --self-test
The seeds must be fresh: not 5, 11, 17 (earlier audit and decomposition), and not a seed of the pilot or the sealed run; the caller states them and they are written into the report.
"""
import argparse, hashlib, json, os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "ecum_placebo_decomp"))
import audit as A, rep_audit as RA, decomp as D, decomp_rep as DR

USED = {5, 11, 17}
HARM_BITS = 1.0


def gate(rep_name, audit_seed, decomp_seeds, conds=("E1", "E2", "E3", "E4"), idxs=tuple(range(10)), stages=(1, 2, 3, 4), trials=6):
    clash = sorted(({audit_seed} | set(decomp_seeds)) & USED)
    if clash:
        raise SystemExit("seeds %s were used in the earlier audit or decomposition; give fresh ones" % clash)
    R, AL, files = RA.load(); rep = R.get(rep_name); K = A.load_kp()
    tasks = A.kp_tasks(K, audit_seed, ["E1", "E2", "E3", "E4", "E5"], [1, 2, 3, 4], [0, 1, 2, 3, 4], accept_cap=0)
    audit, _, viol = RA.audit_rep(R, AL, rep, tasks, audit_seed, trials)
    audit_ok = not viol and audit["full_guard_violations_2p"] == 0 and audit["empty_not_cold"] == 0
    rows = DR.run(R, AL, rep, list(decomp_seeds), list(conds), stages=stages, idxs=idxs)
    dec = DR.summarise(rows)
    rng = random.Random(D.BSEED)
    harm_xs = [-r["IRRELEVANT"] for r in rows]                       # extra cost of the unrelated store over FRESH, bits
    lo = D.boot(harm_xs, rng)[0]
    harm = lo > HARM_BITS
    out = {"representation": rep_name, "interleave_py_sha256": RA.PIN, "ecum_files_sha256": files, "audit_seed": audit_seed, "decomp_seeds": list(decomp_seeds),
           "guard_audit": audit, "guard_audit_ok": audit_ok, "decomposition": dec, "irrelevant_minus_fresh_bits": dec["IRRELEVANT"],
           "harm_line": {"lower_bound_of_irrelevant_cost_increase_bits": lo, "line": HARM_BITS, "flag": harm},
           "reading_notes": ["H-CUM-1 is read beside this representation's own IRRELEVANT - FRESH (above), not a fixed smoothing floor.",
                             "If the SELF - SHUFFLED CI overlaps another representation's, D2 says 'not separated' and the smaller store wins (rev 5)."],
           "gate_code_sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
           "note": "GATE OK is a diagnostic flag (the guard holds and the harm line is not crossed). It is not evidence for H-CUM or D2.",
           "GATE": "OK" if audit_ok and not harm else "NOT OK"}
    return out


def self_test():
    R, AL, files = RA.load()
    out = gate(sorted(R.REGISTRY)[0], 31, [31], conds=("E1",), idxs=(0, 1), stages=(1, 2), trials=2)
    assert out["GATE"] in ("OK", "NOT OK") and out["guard_audit"]["store_arm_order_checks"] > 0
    try:
        gate(sorted(R.REGISTRY)[0], 5, [31])
        raise SystemExit("a reused seed must be refused")
    except SystemExit as e:
        assert "fresh" in str(e)
    print("self-test ok:", out["GATE"])
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true"); ap.add_argument("--rep"); ap.add_argument("--audit-seed", type=int)
    ap.add_argument("--decomp-seeds"); ap.add_argument("--out")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    out = gate(a.rep, a.audit_seed, [int(x) for x in a.decomp_seeds.split(",")])
    os.makedirs(a.out, exist_ok=True)
    json.dump(out, open(os.path.join(a.out, "gate_%s.json" % a.rep.replace("/", "_")), "w"), sort_keys=True, indent=1)
    print(json.dumps({k: out[k] for k in ("representation", "guard_audit_ok", "harm_line", "GATE")}, sort_keys=True))
    d = out["decomposition"]
    print(out["note"]); print("gate code sha256 %s, interleave pin %s" % (out["gate_code_sha256"], out["interleave_py_sha256"]))
    print("SELF %.3f  SHUFFLED %.3f  SELF-SHUFFLED %.3f %s  IRRELEVANT-FRESH %.3f" % (d["SELF"]["mean_bits"], d["SHUFFLED"]["mean_bits"], d["SELF - SHUFFLED (20-seed mean)"]["mean_bits"], d["SELF - SHUFFLED (20-seed mean)"]["ci95"], d["IRRELEVANT"]["mean_bits"]))
    return 0 if out["GATE"] == "OK" else 1


if __name__ == "__main__":
    sys.exit(main())
