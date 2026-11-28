import json,math,sys
EPS=[0,5e-2,1e-2,1e-3]; AL=0.1; H1=1e3;H2=1e5
def T0(eps,delta):
    p1=eps/10; return math.ceil(math.log(1/delta)/math.log((1-p1)/(1-eps)))
class EP:
    def __init__(s,eps,p1): s.eps=eps;s.p1=p1;s.le=0.0;s.n=0;s.h=0
    def upd(s,hit):
        s.le+= math.log(s.p1/s.eps) if hit else math.log((1-s.p1)/(1-s.eps)); s.n+=1; s.h+=hit
    def E(s): return float('inf') if s.le>700 else math.exp(s.le)
    def reset(s): s.le=0.0;s.n=0;s.h=0
def mon(eps): d=2*eps; return EP(d,3*d)
def ebh(es,m):
    idx=sorted(range(len(es)),key=lambda i:(-es[i],i));k=0
    for j,i in enumerate(idx,1):
        if es[i]>=m/(AL*j): k=j
    return idx[:k]
class Rule: pass
def run(path,S=None):
    S=S or json.load(open(path)); rules={}
    entered=[0]*4; events=[];snaps=[]
    for r in S['rules']:
        q=Rule();q.id=r['id'];q.fam=r['fam'];q.reach=r['reach'];q.tier=0
        q.up=[None]+[EP(EPS[k],EPS[k]/10) for k in (1,2,3)];q.mon=None;q.seen=set();q.minfresh=0;q.dem=0;q.ret=False;q.perm=0;q.tp=0;q.miss=0
        rules[q.id]=q;entered[0]+=1;events.append(('admit',q.id,0,0,0,0,0))
    ids=sorted(rules)
    def promote(r):
        nxt=r.tier+1
        if r.up[nxt].n<r.minfresh: return
        pool=[rules[i] for i in ids if rules[i].tier==r.tier and not rules[i].ret]
        es=[0.0 if q.up[nxt].n<q.minfresh else q.up[nxt].E() for q in pool]
        m=max(entered[r.tier],len(pool)); rej=ebh(es,m)
        for i in rej:
            if pool[i] is not r: continue
            events.append(('promote',r.id,r.tier,nxt,r.up[nxt].n,len(rej),m))
            r.tier=nxt;r.minfresh=0;r.mon=mon(EPS[nxt]);entered[nxt]+=1;return
    def demote(r):
        e=r.mon.E()
        if e>=H2: to=0
        elif e>=H1: to=r.tier-1
        else: return
        frm=r.tier
        events.append(('demote',r.id,frm,to,r.mon.n,0,0))
        r.tier=to;r.dem+=1;entered[to]+=1
        r.minfresh=2*T0(EPS[to+1],AL/max(1,entered[to]))
        for k in (1,2,3): r.up[k].reset()
        if to>0: r.mon=mon(EPS[to])
        if r.dem>=2: r.ret=True;r.tier=0;events.append(('retire',r.id,to,0,0,0,0))
    def apply(r,fam,fire,key):
        if fam!="" and fam==r.fam:
            if fire: r.tp+=1
            else: r.miss+=1
            return
        if fam=="" and not fire: return
        hit=fire
        if key in r.seen: return
        r.seen.add(key)
        for k in (1,2,3): r.up[k].upd(hit)
        if hit: r.perm+=1
        if r.tier>0:
            if r.mon.le<0: r.mon.le=0.0
            r.mon.upd(hit); demote(r)
        if r.tier<3 and not r.ret: promote(r)
    for u in S['units']:
        out=[]
        for i in ids:
            r=rules[i]
            if r.ret: continue
            if ('elig' in u and not u['elig'][int(i[1:])]) or ('elig' not in u and u['len']<r.reach): continue
            out.append((r,u['fire'][int(i[1:])]))
        for r,f in out: apply(r,u['fam'],f,(u['keys'][int(r.id[1:])] if 'keys' in u else u['id']))
        snaps.append({i:[rules[i].tier,rules[i].up[1].n,rules[i].up[1].h,rules[i].perm,rules[i].up[1].le,rules[i].up[2].le,rules[i].up[3].le,rules[i].dem,1.0 if rules[i].ret else 0.0,rules[i].tp,rules[i].miss] for i in ids})
    return snaps,events
if __name__=='__main__':
    for s in sys.argv[1:]:
        G=json.load(open('go_%s.json'%s)); snaps,events=run('stream_%s.json'%s)
        ge=[(e['kind'],e['rule'],e['from'],e['to'],e['units'],e['k'],e['m']) for e in G['events']]
        evdiff=0 if [tuple(x) for x in ge]==[tuple(x) for x in events] else 1
        sd=0;maxd=0.0
        for a,b in zip(G['snaps'],snaps):
            for i in b:
                for x,y in zip(a[i],b[i]):
                    d=abs(float(x)-float(y)); maxd=max(maxd,d)
                    if d>1e-9: sd+=1
        print("seed",s,"units",len(snaps),"events go/port",len(ge),len(events),"event-list identical" if not evdiff else "EVENT DIFF","snapshot fields differing:",sd,"max abs diff %.2e"%maxd)
