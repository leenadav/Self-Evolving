"""Classifies engine identifications of unimplemented-protocol flows (STRICT class) as carrier/refinement or real error.
The carrier table is fixed here, from protocol knowledge, and is the only judgement involved:
 DNScrypt->dns (certificate fetch is a DNS TXT exchange for <n>.dnscrypt-cert.<provider>: verified per message below),
 ISO9506-1-MMS, S7CommPlus -> iso-tsap (both ride TPKT/COTP)."""
import json,collections,struct,sys
sys.path.insert(0,'.')
from classify import klass
CARRIER={('DNScrypt','dns'),('ISO9506-1-MMS','iso-tsap'),('S7CommPlus','iso-tsap')}
fl=[json.loads(l) for l in open(sys.argv[1])]; rs=[json.loads(l) for l in open(sys.argv[2])]
def qname(d):
    if len(d)<13: return None
    i=12;labels=[]
    while i<len(d):
        l=d[i]
        if l==0: i+=1;break
        if l&0xc0 or i+1+l>len(d): return None
        labels.append(d[i+1:i+1+l].decode('latin1')); i+=1+l
    return '.'.join(labels)
byflow=collections.defaultdict(list)
for r in rs: byflow[r['idx']].append(r)
cls=collections.Counter(); msgs=collections.Counter(); cert=0;tot=0;flows_total=0
for i,f in enumerate(fl):
    if not f['confidence'].startswith('DPI') or klass(f['label'])!='STRICT': continue
    flows_total+=1
    ids=[r for r in byflow[i] if r['base_status']=='identified' and r.get('base_scope')!='signature_match']
    if not ids: continue
    kinds=set()
    for r in ids:
        d=bytes.fromhex(f['c2s'] if r['dir']=='c2s' else f['s2c'])
        if (f['label'],r.get('app')) in CARRIER:
            ok=True
            if f['label']=='DNScrypt':
                n=qname(d); tot+=1; ok=bool(n and 'dnscrypt-cert' in n); cert+=ok
            k='carrier_refinement' if ok else 'real_error'
        else: k='real_error'
        kinds.add(k); msgs[(f['label'],r.get('app'),k)]+=1
    cls['real_error' if 'real_error' in kinds else 'carrier_refinement']+=1
print('flows of unimplemented (STRICT) protocols:',flows_total)
print('flows the engine identifies:',sum(cls.values()),dict(cls))
print('DNScrypt messages identified as DNS:',tot,'of which dnscrypt-cert names:',cert)
print(dict(msgs))
