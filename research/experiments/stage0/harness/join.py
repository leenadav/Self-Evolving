import json,re,os,collections,sys
R='/tmp/ref/ndpi/tests/cfgs/default/result/'
pat=re.compile(r'^\s*\d+\s+(TCP|UDP)\s+(\S+)\s+<?->\s+(\S+)\s+\[proto: ([^\]]+)\].*?\[Confidence: ([^\]]+)\]')
labels={}
for fn in os.listdir(R):
    pc=fn[:-4]
    for line in open(R+fn,errors='replace'):
        m=pat.match(line)
        if not m: continue
        pr,a,b,lab,conf=m.groups()
        if a.startswith('[') or ':' not in a: continue  # skip ipv6 bracket forms handled below
        # label like 7.295/HTTP.1kxun ; master = name before first '.'
        name=lab.split('/',1)[1] if '/' in lab else lab
        master=name.split('.')[0]
        key=(pc,pr.lower(),)+tuple(sorted([a,b]))
        labels.setdefault(key,set()).add((master,conf))
n=m_=0;out=[];amb=0
for line in open('/tmp/ref/flows.jsonl'):
    f=json.loads(line); n+=1
    key=(f['pcap'],f['proto'])+tuple(sorted([f['client'],f['server']]))
    l=labels.get(key)
    if not l: continue
    if len(l)>1: amb+=1; continue
    lab,conf=next(iter(l)); f['label']=lab; f['confidence']=conf; out.append(f); m_+=1
print('flows',n,'labelled',m_,'ambiguous-label',amb,file=sys.stderr)
with open('/tmp/ref/labelled.jsonl','w') as fh:
    for f in out: fh.write(json.dumps(f)+'\n')
c=collections.Counter(f['label'] for f in out)
print(len(c)); print(c.most_common(40))
