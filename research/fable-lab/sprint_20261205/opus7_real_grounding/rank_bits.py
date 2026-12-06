#!/usr/bin/env python3
"""Rank-in-bits table for the 8 open EDv0 dev knockouts (read-only; numbers transcribed from open records, each with
file:line). No Go source is available in this container, so ranks under the GENERIC grammar are computed from recorded
space sizes, not by enumerating the tree. Deterministic, stdlib only.  python3 rank_bits.py > results.json"""
import json
import math

R = "research/rnd/candidate_expansion/RESULTS.md"
A = "research/rnd/astra_apply/RESULTS.md"
P = "research/rnd/astra_apply/RESULTS_PROPOSALS_7357062198.md"
K = "research/evo/edv0/dev_gaps/KNOCKOUTS.md"
# recorded space sizes
GUARD_TERMS = 748          # eligible guard terms in go/internal, one probe build (R:11); 747 rejecting terms (R:104)
INT_LIB = 679              # distinct integer literals in go/internal (P:13, P:21)
BOUND_TERMS = 464          # bound terms among them (R:105)

def b(x):
    return None if x is None else round(math.log2(x), 2)

rows = [
 # id, generic edit, frozen-list rank (src), hand-op rank of TRUE fix (src), generic space if site unknown, if site known
 dict(id="ko-lifx (S1)", edit="RL-int: 37->36 in `len(data) < K`", frozen_rank=88, frozen_list=881, frozen_src=R + ":22",
      op="threshold_search", op_rank_true=1, op_list=9, op_src=R + ":15", true_in_lib="yes (36 = knowledge value, " + K + ":51)",
      generic_site_unknown=GUARD_TERMS * INT_LIB, generic_site_known=INT_LIB),
 dict(id="ko-tacacs (S1)", edit="IC: insert conjunct `h[0] != 0xc1` (copy of sibling term, new literal)", frozen_rank=None,
      frozen_list=None, frozen_src=R + ":16 (not reached), " + R + ":88 (62 built, dev-invalid)", op="threshold_search (value_set)",
      op_rank_true=1, op_list=1, op_src=R + ":16", true_in_lib="0xc1 from traffic (" + K + ":52); in int library: not recorded",
      generic_site_unknown=GUARD_TERMS * INT_LIB, generic_site_known=INT_LIB),
 dict(id="ko-tplink (S1)", edit="IS: insert `func init() { datagramValidators[S] = F }` (instance of the tree's most frequent statement template)",
      frozen_rank=None, frozen_list=None, frozen_src=R + ":75 (admitted, 4 checks, routed first)", op="library_register",
      op_rank_true=1, op_list=1, op_src=K + ":50", true_in_lib="label supplied; F = the one orphan",
      generic_site_unknown=None, generic_site_known=None),
 dict(id="ko-rip-version (S2-a)", edit="IC: `version != 2` -> `(version != 1 && version != 2)`", frozen_rank=None,
      frozen_list=None, frozen_src=R + ":17 (triage stop)", op="threshold_search (value_set) + probe triage", op_rank_true=1,
      op_list=1, op_src=R + ":47", true_in_lib="1 (trivially in library)", generic_site_unknown=GUARD_TERMS * INT_LIB,
      generic_site_known=INT_LIB),
 dict(id="ko-rpc-opaque-bound (S2-b)", edit="RL-int: knocked bound -> true bound (exact text not in open records)",
      frozen_rank=None, frozen_list=None, frozen_src=R + ":18 (no gap)", op="threshold_search + len_mutate traffic",
      op_rank_true=None, op_list=None, op_src=R + ":48,90 (tight bound admitted first; true rank not recorded)",
      true_in_lib="not recorded", generic_site_unknown=GUARD_TERMS * INT_LIB, generic_site_known=INT_LIB),
 dict(id="dk3 gap A (S3-A)", edit="RL-int: `len(data) != [redacted-dk3-const]` -> `!= [redacted-dk3-const]` ([redacted-dk3]:[redacted-dk3-const], [redacted-dk3])", frozen_rank=51,
      frozen_list=3615, frozen_src=A + ":25,30", op="threshold_search", op_rank_true=1, op_list=1, op_src=R + ":45; " + P + ":21",
      true_in_lib="yes; probe cuts library 679 -> 1 (" + P + ":21)", generic_site_unknown=GUARD_TERMS * INT_LIB,
      generic_site_known=INT_LIB, local_sites=None),  # [redacted-dk3-const]
 dict(id="dk3 gap B (S3-B)", edit="RL-int: `len(line)+2 > [redacted-dk3-const]` -> `> [redacted-dk3-const]` ([redacted-dk3]:[redacted-dk3-const], [redacted-dk3])", frozen_rank=None,
      frozen_list=717, frozen_src=A + ":25,31 (inverse not in list)", op="threshold_search", op_rank_true=7, op_list=None,  # [redacted-dk3-const]
      op_src="derived: tight 249 first, then library order; [redacted-dk3-const] is 6th among k>=249 (" + P + ":22) -> position 7 (threshold.py:185-193)",
      true_in_lib="yes, 6th by frequency among k>=249 (" + P + ":22)", generic_site_unknown=GUARD_TERMS * INT_LIB,
      generic_site_known=INT_LIB, local_sites=2, survivors_after_probe=472),
 dict(id="dk4 ko-4 (S4-1)", edit="RL-str: `return \"F_wrong\"` -> `return \"F_gap\"` (exact text not in open records)",
      frozen_rank=None, frozen_list=None, frozen_src=R + ":49 (triage stop / 61 built all dev-invalid with threshold search)",
      op="route_search", op_rank_true=3, op_list=None, op_src=R + ":74", true_in_lib="F_gap = supplied label",
      generic_site_unknown=None, generic_site_known=None),
]
for r in rows:
    r["bits_frozen"] = b(r["frozen_rank"])
    r["bits_op"] = b(r["op_rank_true"])
    r["bits_generic_site_unknown"] = b(r["generic_site_unknown"])
    r["bits_generic_site_known"] = b(r["generic_site_known"])
    if r.get("local_sites"):
        r["bits_generic_local_range"] = b(r["local_sites"] * INT_LIB)
    if r["op_rank_true"] and r["generic_site_unknown"]:
        # bits of search-order knowledge = log2(worst-case generic rank) - log2(operator rank); expected rank ~ space/2
        r["bits_saved_vs_generic_worst"] = round(math.log2(r["generic_site_unknown"]) - math.log2(r["op_rank_true"]), 2)
        r["bits_saved_vs_generic_expected"] = round(math.log2(r["generic_site_unknown"] / 2.0) - math.log2(r["op_rank_true"]), 2)
probe = {"site_bits_guard_terms": b(GUARD_TERMS), "value_bits_library": b(INT_LIB),
         "gapA_value_bits_after_probe": round(math.log2(INT_LIB / 1), 2),
         "gapB_value_bits_after_probe": round(math.log2(INT_LIB / 472), 2),
         "note": "probe = 1 charged check (" + R + ":11) but 1 build + replay of 3..182 positives; gap B value info 0.52 bits"}
print(json.dumps({"rows": rows, "probe_information": probe, "constants": {"GUARD_TERMS": GUARD_TERMS, "INT_LIB": INT_LIB,
                  "BOUND_TERMS": BOUND_TERMS}}, indent=1))
