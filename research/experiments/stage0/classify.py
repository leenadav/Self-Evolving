"""Stage 0 frame classification (frozen before any reach/expressibility measurement; see PREREGISTRATION.md).
Classes: IMPL (engine implements the protocol), EXCL (not a wire protocol: encoding/payload label, cloud/service name,
unknown), BROAD (proprietary application/game/messenger protocol: in T_broad only), STRICT (everything else:
a named, documented wire protocol the engine does not implement; in T_strict and T_broad).
Unlisted labels default to STRICT. Matching is on the nDPI master-protocol name."""
IMPL = """HTTP TLS DNS Kerberos STUN NetBIOS SSDP Radius LLMNR DCERPC MDNS LDAP BitTorrent SMTP IPSec DHCP SIP DTLS MQTT
HTTP_Proxy SSH FTP_CONTROL MsSQL-TDS Jabber SNMP SMBv23 Syslog OpenVPN RTP SRTP SOCKS NTP TPLINK_SHP TuyaLP BACnet DNP3
PostgreSQL RTSP TFTP IEC60870 WireGuard VNC IMAPS RDP POP3 POPS SMTPS FTPS Kafka Cassandra EthernetIP CIP L2TP MySQL S7Comm
Telnet BGP AFP AMQP FINS Git IMAP RSYNC WebSocket Corba Modbus Nats NetFlow sFlow OPC-UA PPTP RESP STOMP ZeroMQ Diameter
FastCGI Memcached IRC HTTP2 HTTP_Connect QUIC RTCP Oracle DoH_DoT""".split()
EXCL = """Unknown JSON MessagePack Protobuf SOAP JSON-RPC SimpleBinaryEncoding Google Facebook Azure DigitalOcean AWS_EC2 AliCloud
Xiaomi DingTalk Mining PowerShell Raft CustomProtocolB CustomProtocolC FTP_DATA""".split()
BROAD = """WhatsApp Telegram Discord Armagetron Blizzard TocaBoca Source_Engine CryNetwork LagoFast GearUP_Booster Mudfish Spotify
Zoom Viber Threema Nintendo RiotGames GenshinImpact LoLWildRift Activision EpicGames i3D IMO FreeFire GaijinEntertainment
GuildWars2 Heroes_of_the_Storm LineCall NetEaseGames Ookla KakaoTalk_Voice CoD_Mobile Dofus Nexon NordVPN Paltalk
TargusDataspeed TES_Online WorldOfWarcraft CloudflareWarp AmongUs Steam Sonos Webex Yojimbo iQIYI MerakiCloud EasyWeather
HomeRouter TencentGames PathofExile Crossfire OICQ AVAST AVASTSecureDNS SD-RTN VMware MSDO Dropbox AVASTSecureDNS
Syncthing Tailscale Nebula Hamachi NetMotion SteamDatagramRelay Meshtastic RakNet Iris Roughtime Citrix TeamViewer TeamSpeak
Mumble NoMachine Radmin Kismet Xiaomi UBNTAC2 NestLogSink EAQ ZUG GearUP_Booster""".split()
def klass(label):
    if label in IMPL: return "IMPL"
    if label in EXCL: return "EXCL"
    if label in BROAD: return "BROAD"
    return "STRICT"
