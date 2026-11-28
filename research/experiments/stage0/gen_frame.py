"""Builds frame.json from /tmp/ref/labelled.jsonl (flows joined to nDPI labels). No engine is run here."""
import json,collections,sys
sys.path.insert(0,'.')
from classify import klass
DPI=lambda c: c.startswith('DPI')
fl=collections.defaultdict(lambda:{'flows':0,'pcaps':set(),'tcp':0,'udp':0})
for l in open(sys.argv[1]):
    f=json.loads(l)
    if not DPI(f['confidence']): continue
    x=fl[f['label']]; x['flows']+=1; x['pcaps'].add(f['pcap']); x[f['proto']]+=1
rows=[]
for k,v in sorted(fl.items()):
    rows.append({'label':k,'class':klass(k),'flows':v['flows'],'pcaps':len(v['pcaps']),'tcp':v['tcp'],'udp':v['udp']})
json.dump(rows,open('frame.json','w'),indent=1)
def n(cls,minflows=2): return sum(1 for r in rows if r['class'] in cls and r['flows']>=minflows)
print('labels',len(rows),collections.Counter(r['class'] for r in rows))
print('T_strict >=2 flows:',n({'STRICT'}),' T_broad >=2 flows:',n({'STRICT','BROAD'}))
print('T_strict >=2 flows >=2 pcaps:',sum(1 for r in rows if r['class']=='STRICT' and r['flows']>=2 and r['pcaps']>=2))
