#!/usr/bin/env python3
"""CONSERVATIVE miner set: the plug-in miners without the menu items that the knowledge-leak audit flags as possibly
suggested by a known format or motivated by a single development family (see RULE.md / RESULT.md):

  * nested records: only fixed-width length fields (1, 2, 4 bytes, both byte orders) - the "top-bit escape" variable-length
    length code is not searched - and no record start keyed by the transport;
  * text structure: only the payload itself is read as text - no XOR / chained-XOR / difference view is fitted;
  * keyed invariants: no key on the transport (byte keys only).

Everything else (the base miner, the reliability prior, rule construction, the nested protocol) is unchanged.
"""
import m_rel
import m_text
import m_tlv

FIXED_LES = ("1", "2b", "2l", "4b", "4l")


def mine_tlv_plain(task):
    return m_tlv.mine_tlv(task, None, FIXED_LES, False)


def mine_text_plain_all(task):
    return m_text.mine_text_all(task, False)


def mine_rel_plain_all(task):
    return [(a, meta) for a, meta in m_rel.mine_rel_all(task) if not (a[0] == "kif" and a[1][0] == "ktr")]
