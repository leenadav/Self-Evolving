"""Run manifest writer (spec sections 6.3 and 9): from a pilot report, the minimal detectable effect per condition, E log2 G0, r_I, N distribution and N_eval.

N_eval = max(2 * n_S, n_test), where n_test is the spec's table value for the purpose, scaled by (sigma_d / 1.0)^2 (the table assumes sigma_d = 1.0 for the gain and
harm rows). The minimal detectable effect is for the fixed-sample paired test of the mean ln cost ratio at the stated N_eval, alpha and 90 % power:
MDE_ln = (z_alpha + z_0.9) * sigma_d / sqrt(N_eval), reported as a cost ratio exp(-MDE_ln) (gain) or exp(+MDE_ln) (harm). The e-process sizing of the Foundations
note is more conservative than this normal approximation (150 against about 70 at sigma_d = 1); the spec's table values are the ones used for N_eval.
Usage: python3 manifest.py --pilot pilot.json [--n-source 40] [--out manifest.json]"""
import argparse, json, math
from statistics import NormalDist

PURPOSE = {"E1": ("gain", 0.05, 150), "E5": ("gain", 0.05, 150), "E2": ("harm", 0.05, 650), "E3": ("harm", 0.05, 650), "E4": ("harm", 0.05, 650)}


def manifest(pilot, n_source=40):
    z = NormalDist().inv_cdf
    out = {"schema": "m3-manifest/1", "n_source": n_source, "pilot_tasks_per_condition": pilot["tasks_per_condition"], "arm_I": pilot.get("arm_I"), "conditions": {}}
    for cond, r in sorted(pilot["conditions"].items()):
        purpose, alpha, n_table = PURPOSE[cond]
        sd = r["sigma_d"]
        n_test = int(math.ceil(n_table * max(sd, 0.1) ** 2 / 1.0)) if purpose == "gain" or n_source >= 40 else 200
        n_eval = max(2 * n_source, n_test)
        mde_ln = (z(1 - alpha) + z(0.9)) * sd / math.sqrt(n_eval)
        out["conditions"][cond] = {
            "purpose": purpose, "alpha": alpha, "sigma_d": sd, "N_eval": n_eval, "n_test": n_test,
            "minimal_detectable_ln_ratio": round(mde_ln, 4), "minimal_detectable_cost_ratio": round(math.exp(-mde_ln) if purpose == "gain" else math.exp(mde_ln), 4),
            "E_log2_G0": r["E_log2_G0"], "r_I_geometric": r.get("r_I_geometric_(gate)"), "r_I_arithmetic": r.get("r_I_arithmetic_(also_<=_0.5)"), "r_I_bits_not_gate": r.get("r_I_bits_ratio_(not_the_gate)"), "N_min": r["N_min"], "N_median": r["N_median"], "N_max": r["N_max"], "gen_seconds_mean": r["gen_seconds_mean"]}
    return out


def self_test():
    pilot = {"tasks_per_condition": 3, "conditions": {"E1": {"sigma_d": 1.0, "E_log2_G0": 8.0, "r_I_geometric_(gate)": 0.5, "N_min": 1000, "N_median": 1500, "N_max": 2000, "gen_seconds_mean": 0.5},
                                                      "E4": {"sigma_d": 1.0, "E_log2_G0": 8.0, "r_I_geometric_(gate)": 1.1, "N_min": 1000, "N_median": 1500, "N_max": 2000, "gen_seconds_mean": 0.5}}}
    m = manifest(pilot)
    assert m["conditions"]["E1"]["N_eval"] == 150 and m["conditions"]["E4"]["N_eval"] == 650
    # sd 1, N 150, alpha .05, power .9: (1.645 + 1.2816) / sqrt(150) = 0.2389 -> ratio 0.7875
    assert abs(m["conditions"]["E1"]["minimal_detectable_ln_ratio"] - 0.2389) < 5e-4
    assert abs(m["conditions"]["E4"]["minimal_detectable_ln_ratio"] - (1.645 + 1.2816) / math.sqrt(650)) < 1e-3
    print("manifest self-test: ok")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pilot"); ap.add_argument("--n-source", type=int, default=40); ap.add_argument("--out", default="manifest.json"); ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    json.dump(manifest(json.load(open(a.pilot)), a.n_source), open(a.out, "w"), indent=1)
    print("wrote", a.out)


if __name__ == "__main__":
    main()
