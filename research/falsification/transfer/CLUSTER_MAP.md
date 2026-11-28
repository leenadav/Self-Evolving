# Lineage and cluster map (committed before the KB is built)

Owner: Falsifier. Machine-readable twin: `cluster_map.json`. A change after the KB is built needs a dated amendment below, with its reason and approver. Cluster = unit of analysis; **hold-out rule: a target's whole cluster and every cluster it is adjacent to (below) are removed from the sources for that target.**

## Engine source families (11; from RESULT_STRUCTURE_SHARE.md)

| Cluster | Families | Basis |
|---|---|---|
| C-BER | ldap, kerberos | ASN.1 BER/DER encodings; Kerberos tokens ride inside LDAP (SASL/GSSAPI) |
| C-SMB | smb1, smb2 | one protocol lineage (SMB1 -> SMB2/3), shared authors and constants |
| C-RPCIDL | onc-rpc, giop | RPC/IDL encodings (XDR record marking; CDR); kept together as the design says, conservative |
| C-TPKT | rdp | TPKT/X.224 framing with T.125 MCS (ASN.1 PER) |
| C-DBWIRE | postgresql | typed-message framing (type byte + int32 length) |
| C-MBAP | modbus | MBAP header (fieldbus) |
| C-OPCUA | opcua | OPC UA binary (3-byte message type + size) |
| C-SOCKS | socks5 | RFC 1928 version/method bytes |

8 clusters. The statistical power consequences (about 8 units, exact minimum p = 1/256) are in the freeze.

## Adjacency (soft links; held-out target in one cluster excludes the others as well)
- C-BER <-> C-SMB <-> C-TPKT: embedded authentication (SPNEGO/Kerberos/NTLM) and the ASN.1 family (BER vs PER).
- C-SMB <-> C-RPCIDL: SMB carries DCE/RPC over named pipes (dcerpc itself is below the 10-message cut and not a source).
- C-BER <-> C-RPCIDL: only if the target is DCE/RPC or CORBA-over-LDAP style; treat as adjacent for any DCE/RPC target.
No other adjacency known. Unknown adjacency is a risk, not an absence; Tier 2 targets must also pass the audit in `DATA_GOVERNANCE_AND_LEAKAGE_AUDIT.md`.

## Rules for assigning new sources (loopback software, public captures)
The Falsifier assigns each new source before ingestion; a source without an assignment is not used. Assign to an existing cluster if any of these hold, else open a new cluster:
1. shared specification ancestry, authors or deliberate backward compatibility;
2. one protocol encapsulates or authenticates through the other;
3. shared encoding rules (BER/DER, PER, XDR, CDR, protobuf-style varint framing, etc.);
4. a shared implementation library or code generator for the wire format.
Implementation identity = product plus version line; two versions of one codebase are one implementation and must not straddle sources and held-out. Public captures are assigned by the protocol they contain, and their capture-session and archive source are recorded separately.

## Targets
- Tier 1 sealed sets v1 and v2 are synthetic and have no lineage; they are reported per generator, never pooled with clusters.
- Tier 2 candidates must lie outside every source cluster and its adjacency. Selection rule (registered now, applied before the KB is frozen, not after seeing results): protocols with at least two independent open implementations that can run on loopback (a server and an independent client), a cleartext first message, no encryption before the first message, and not a text-framed protocol unless the text share is itself the subject. Candidate pool, to be confirmed by feasibility, licensing and the audit: MQTT, AMQP 0-9-1, memcached binary protocol, ZooKeeper, MySQL client/server, TDS, Cassandra CQL native protocol. Note MySQL, TDS and CQL share a database-wire framing style with C-DBWIRE; they are allowed only as a labelled "framing-adjacent" tier and reported separately. The final list, with a hash, is committed by the Falsifier before the KB freeze.

## Amendments
None.
