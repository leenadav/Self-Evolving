"""M11 (math lane): inf.py, the factorised store at infinite data (E1 tables, and the condition's own). Public development data only (the committed K-prior rows and store under
research/rnd/knowledge_store/kprior, and the public M3 generator tables). No key, sealed table or *.hidden is read.
Usage: python3 -B inf.py E1|E2|E3|E4
The proxy cost is the 1-based rank of the true fix in each order; gains are log2(rank_COLD) - log2(rank_arm), bits."""
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
import json,math,sys,statistics as st
sys.path.insert(0,ROOT+"/research/rnd/knowledge_store/kprior")
import kp_common as K
def inf_counts(cond,N=10**6):
    tb,kw=K.G.condition_tables(cond);z=sum(kw.values());c=K.empty_counts()
    for k,P in tb.items():
        if k not in kw: continue
        for (kind,v),p in P.items():
            t="s%d.%s"%(k,kind);c["template"][t]=c["template"].get(t,0)+N*kw[k]/z*p
            d=c["vrule_given_shape"].setdefault(str(k),{});d[v]=d.get(v,0)+N*p
    c["off"]={"0":0.96*N,"1":0.04*N};return c
def il(a,b):
    out=[];s=set()
    for x,y in zip(a,b):
        for zz in (x,y):
            if zz not in s: s.add(zz);out.append(zz)
    return out
cond=sys.argv[1]
stores={"E1-inf (factorised)":inf_counts("E1"),"own-inf (factorised)":inf_counts(cond)}
R=json.load(open(ROOT+"/research/rnd/knowledge_store/kprior/results/rows%s.json"%("" if cond=="E1" else "_"+cond)))["rows"]
g={k:[] for k in stores};gi={k:[] for k in stores}
for r in R:
    t=K.draw(r["index"],13,cond);c=K.candidates(t.space());j=[x["text"] for x in c].index(r["true_fix"]);cold=list(range(len(c)))
    for k,s in stores.items():
        o=K.order_prior(c,s);g[k].append(math.log2(j+1)-math.log2(o.index(j)+1));gi[k].append(math.log2(j+1)-math.log2(il(o,cold).index(j)+1))
for k in stores: print(cond,"  %-22s pure %+.3f se %.3f | interleave %+.3f se %.3f"%(k,st.mean(g[k]),st.stdev(g[k])/10,st.mean(gi[k]),st.stdev(gi[k])/10))
