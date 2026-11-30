"""SUPPLIED knowledge: the detector protocol name expected for each traffic-set family name. It was written by hand before any run
(provenance "supplied") and is the only place where a corpus family meets a detector name. A family mapped to None has no detector
family at the pinned base (the detector should not identify it as anything else: an identification there is a collision).
Families absent from this table get no label at all."""

FAMILY_TO_PROTOCOL = {
    # e1_corpus/loopback_FS
    "AMQP_0-9-1": "amqp", "CoAP": "coap", "D-Bus_(TCP)": None, "DICT": None, "DNS": "dns", "DRb_(Ruby)": None, "Gopher": None,
    "HTTP_1.x": "http", "HTTP_2": "http2", "Java_RMI_(JRMI)": None, "LDAP": "ldap", "Memcached": "memcached", "Modbus_TCP": "modbus",
    "MySQL": "mysql", "NTP": "ntp", "NetBIOS_name_(NBNS)": "netbios-ns", "RADIUS": "radius", "Redis_(RESP)": "resp", "SMTP": "smtp",
    "SNMP": "snmp", "SSH": "ssh", "STUN_TURN": "stun", "Syslog_(TCP)": "syslog", "Syslog_(UDP)": "syslog", "TFTP": "tftp",
    "Telnet": "telnet", "ZeroMQ_(ZMTP)": "zmtp", "iSCSI": None, "rsync_daemon": "rsync",
    # e1_corpus/traffic_lab (manifest "family")
    "STUN/TURN": "stun", "HTTP": "http", "OpenVPN": "openvpn", "TLS": "tls", "WebSocket": "websocket", "Redis": "resp", "IKE": "ikev2",
    "FTP": "ftp", "DTLS": "dtls", "QUIC": "quic", "RTMP": None, "MQTT": "mqtt", "Syslog": "syslog", "rsync": "rsync", "DHCP": "dhcp",
    "IRC": "irc", "WireGuard": "wireguard",
}

# Detector names that count as the same family for label matching (a version suffix such as "mqtt/5.0" is cut first).
ALIASES = {"http/1.1": "http", "http/1.0": "http", "h2": "http2", "http/2": "http2", "ike": "ikev2", "redis": "resp"}


def norm(name):
    """Detector protocol name -> family name used for matching (None stays None)."""
    if not name:
        return None
    n = str(name).lower()
    if n in ALIASES:
        return ALIASES[n]
    n = n.split("/", 1)[0]
    return ALIASES.get(n, n)


def expected(family):
    """(known, protocol): known is False when the family is not in the table. A family "label:<name>" carries the detector name
    itself (development rows labelled by their author); "label:none" expects no identification."""
    if family and family.startswith("label:"):
        name = family[6:]
        if name == "!identified":
            return False, None
        return True, (None if name == "none" or name.startswith("!") else norm(name))
    if family not in FAMILY_TO_PROTOCOL:
        return False, None
    return True, FAMILY_TO_PROTOCOL[family]


def expected_projection(family):
    """The label in the observer's projection form, or None when no label is written: "identified <family>" for a family the detector
    should identify, "!<status>" for a development row labelled "!<status>" (e.g. "!malformed"), as the projection writes it."""
    if family == "label:!identified":
        return None  # identified with no application protocol in the stream path; the session analyzer names the layer (tls, quic): no label
    if family and family.startswith("label:!"):
        return family[6:]
    known, proto = expected(family)
    return "identified " + proto if known and proto else None
