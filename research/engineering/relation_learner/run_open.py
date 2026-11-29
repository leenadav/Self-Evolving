#!/usr/bin/env python3
"""Run the learner on M3 development-split tasks and on open lab sessions; write a relation-learner/1 report. Development data only; nothing sealed."""
import argparse, json, sys, time
import adapters, relation_learner as R

LAB_MANIFESTS = ["manifest_batch1_NTP_DTLS_QUIC.jsonl", "manifest_batch2_IKE_OpenVPN_RTMP_WireGuard.jsonl", "manifest_batch12_STUN_classic_open_dev.jsonl",
                 "manifest_batch4_misc_STUN_DB_LDAP_Syslog_CoAP_DHCP.jsonl", "manifest_batch24_stun3.jsonl", "manifest_batch6_IKE_lineages_v2.jsonl", "manifest_batch8_OpenVPN_lineages.jsonl",
                 "manifest_batch8b_OpenVPN3_open.jsonl"]
LAB_FAMS = ["IKE", "STUN/TURN", "DTLS", "OpenVPN", "WireGuard"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--variant", default="registered")
    ap.add_argument("--lab-cap", type=int, default=700); ap.add_argument("--m3-tasks", type=int, default=8); ap.add_argument("--skip-lab", action="store_true")
    a = ap.parse_args()
    R.set_variant(a.variant)
    ds = adapters.m3_datasets(tasks_per_layout=a.m3_tasks)
    if not a.skip_lab:
        ds.update(adapters.lab_datasets(LAB_MANIFESTS, LAB_FAMS, cap=a.lab_cap))
    rep = {"variant": a.variant, "datasets": {}}
    for name, (views, intra) in sorted(ds.items()):
        t = time.time()
        rep["datasets"][name] = {"views": len(views), "lineages": sorted(set(str(v[0]) for v in views))[:12], "n_lineages": len(set(v[0] for v in views)), "intra": intra,
                                 "relations": R.mine(views, intra, return_rejected=True), "secs": round(time.time() - t, 1)}
        print(name, rep["datasets"][name]["views"], rep["datasets"][name]["n_lineages"], [(r["status"], r.get("heldout") if isinstance(r.get("heldout"), str) else "", r["spec"]["type"], r["spec"]["target"], r["spec"].get("family"), r["constant"]) for r in rep["datasets"][name]["relations"][:4]], flush=True)
    rep["schema"] = R.SCHEMA
    json.dump(rep, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
