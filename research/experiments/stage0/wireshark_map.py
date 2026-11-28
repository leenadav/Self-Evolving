"""Second labeller (Wireshark dissectors via tshark): nDPI master label -> Wireshark protocol names (as listed in frame.protocols).
Written from knowledge of Wireshark's protocol names before running tshark on these captures. Labels with no Wireshark
dissector are absent and are not assessed by this labeller. A flow 'agrees' if any listed name appears in the flow's
frame.protocols for any packet."""
WS={
'ANSI_C1222':['c1222'],'BFCP':['bfcp'],'BITCOIN':['bitcoin'],'BJNP':['bjnp'],'BeckhoffADS':['ams'],'CAPWAP':['capwap-control','capwap-data','capwap'],
'Ceph':['ceph'],'CiscoSkinny':['skinny'],'DICOM':['dicom'],'DLEP':['dlep'],'DRDA':['drda'],'FIX':['fix'],'GLBP':['glbp'],
'GTP':['gtp','gtpv2'],'Gearman':['gearman'],'Gnutella':['gnutella'],'H323':['h225','h245','q931'],'HART-IP':['hartip'],'HL7':['hl7'],
'HSRP':['hsrp'],'HiSLIP':['hislip'],'IAX':['iax2'],'IEEE-C37118':['synphasor'],'ISO9506-1-MMS':['mms'],'JRMI':['rmi'],'KNXnet_IP':['knxip'],
'LDP':['ldp'],'LISP':['lisp'],'MELSEC':['slmp'],'MGCP':['mgcp'],'Megaco':['megaco'],'Mikrotik':['mndp'],'NAT-PMP':['nat-pmp'],
'OpenFlow':['openflow'],'PFCP':['pfcp'],'RMCP':['rmcp'],'RSH':['rsh'],'RTMP':['rtmpt'],'RTPS':['rtps'],'RX':['rx'],'S7CommPlus':['s7comm-plus'],
'SMPP':['smpp'],'SOMEIP':['someip'],'Service_Location_Protocol':['srvloc'],'TRDP':['trdp'],'Teredo':['teredo'],'Thrift':['thrift'],
'UFTP':['uftp'],'Usenet':['nntp'],'XDMCP':['xdmcp'],'Z3950':['z3950'],'Zabbix':['zabbix'],'collectd':['collectd'],'eDonkey':['edonkey'],
'Lustre':['lnet'],'HAProxy':['pp'],'FLUTE':['alc'],
}
