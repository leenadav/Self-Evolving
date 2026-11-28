"""Runs tshark on the captures of STRICT-class flows; per nDPI-labelled flow, checks that a Wireshark dissector of the mapped name fired."""
import json,subprocess,collections,sys,os
sys.path.insert(0,'.')
from classify import klass
from wireshark_map import WS
D='/tmp/ref/ndpi/tests/cfgs/default/pcap/'
fl=[json.loads(l) for l in open(sys.argv[1])]
pcaps=sorted({f['pcap'] for f in fl if f['confidence'].startswith('DPI') and f['label'] in WS})
agg={}
for p in pcaps:
    out=subprocess.run(['tshark','-r',D+p,'-T','fields','-e','ip.src','-e','ip.dst','-e','tcp.srcport','-e','tcp.dstport','-e','udp.srcport','-e','udp.dstport','-e','frame.protocols','-E','separator=/t'],capture_output=True,text=True,errors='replace')
    for line in out.stdout.splitlines():
        a=line.split('\t')
        if len(a)<7: continue
        s,d,ts,td,us,ud,pr=a[:7]
        tr='tcp' if ts else 'udp'
        sp,dp=(ts,td) if ts else (us,ud)
        k=(p,tr)+tuple(sorted([s+':'+sp,d+':'+dp]))
        agg.setdefault(k,set()).update(pr.split(':'))
res=collections.defaultdict(lambda:{'flows':0,'agree':0,'seen':collections.Counter()})
for f in fl:
    if not f['confidence'].startswith('DPI') or f['label'] not in WS: continue
    k=(f['pcap'],f['proto'])+tuple(sorted([f['client'],f['server']]))
    prs=agg.get(k)
    r=res[f['label']]; r['flows']+=1
    if prs is None: r['seen']['<no tshark flow>']+=1; continue
    if prs & set(WS[f['label']]): r['agree']+=1
    else: r['seen'][':'.join(sorted(prs-{'eth','ethertype','ip','tcp','udp','data'}))[:40] or 'data-only']+=1
out={k:{'flows':v['flows'],'agree':v['agree'],'frac':round(v['agree']/v['flows'],3),'other':dict(v['seen'].most_common(3))} for k,v in sorted(res.items())}
json.dump(out,sys.stdout,indent=1)
