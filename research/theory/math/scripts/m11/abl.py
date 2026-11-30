"""M11 (math lane): abl.py, the layer ablation of the E1-learned K-prior store and the store-first interleave. Public development data only (the committed K-prior rows and store under
research/rnd/knowledge_store/kprior, and the public M3 generator tables). No key, sealed table or *.hidden is read.
Usage: python3 -B abl.py E1|E2|E3|E4
The proxy cost is the 1-based rank of the true fix in each order; gains are log2(rank_COLD) - log2(rank_arm), bits."""
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
import json,math,sys,os,random,statistics as st
sys.path.insert(0,ROOT+"/research/rnd/knowledge_store/kprior")
import kp_common as K
S=json.load(open(ROOT+"/research/rnd/knowledge_store/kprior/store.json"));C=S["counts"]
A=1.0
Vt=K.vocab_template()
def lt(c):
    ct=C["template"];return math.log((ct.get(c["template"],0)+A)/(sum(ct.values())+A*len(Vt)))
keyc={}
for t,n in C["template"].items():
    k=t[1:].split(".")[0];keyc[k]=keyc.get(k,0)+n
keys=sorted({t[1:].split(".")[0] for t in Vt})
def lkey(c):
    k=str(c["shape"]);return math.log((keyc.get(k,0)+A)/(sum(keyc.values())+A*len(keys)))
def lkind(c):  # kind | key
    k=str(c["shape"]);V=[t for t in Vt if t[1:].split(".")[0]==k]
    return math.log((C["template"].get(c["template"],0)+A)/(keyc.get(k,0)+A*len(V)))
def lv(c):
    cv=C["vrule_given_shape"].get(str(c["shape"]),{});V=K.vocab_vrule(c["shape"])
    return math.log((cv.get(c["vrule"],0)+A)/(sum(cv.values())+A*len(V)))
def lo(c):
    co=C["off"];return math.log((co.get(c["off"],0)+A)/(sum(co.values())+A*len(K.VOCAB_OFF)))
F={"full":[lt,lv,lo],"offset":[lo],"template":[lt],"key":[lkey],"kind|key":[lkind],"vrule":[lv],
   "no-offset":[lt,lv],"recipe(kind|key,vrule)":[lkind,lv],"key+offset":[lkey,lo],"recipe+offset (no key)":[lkind,lv,lo]}
def order(c,fs):
    s=[sum(f(x) for f in fs) for x in c];return sorted(range(len(c)),key=lambda i:(-round(s[i],12),i))
def interleave(a,b):
    out=[];seen=set()
    for x,y in zip(a,b):
        for z in (x,y):
            if z not in seen: seen.add(z);out.append(z)
    return out
cond=sys.argv[1]
R=json.load(open(ROOT+"/research/rnd/knowledge_store/kprior/results/rows%s.json"%("" if cond=="E1" else "_"+cond)))["rows"]
res={k:[] for k in list(F)+["interleave store-first","interleave cold-first"]}
meas=[]
for r in R:
    t=K.draw(r["index"],13,cond)
    c=K.candidates(t.space());texts=[x["text"] for x in c];j=texts.index(r["true_fix"])
    pc=j+1
    meas.append(math.log2(r["arms"]["COLD"][0]["check_calls"])-math.log2(r["arms"]["KPRIOR"][0]["check_calls"]))
    for k,fs in F.items():
        o=order(c,fs);res[k].append(math.log2(pc)-math.log2(o.index(j)+1))
        if k=="full":
            cold=list(range(len(c)))
            res["interleave store-first"].append(math.log2(pc)-math.log2(interleave(o,cold).index(j)+1))
            res["interleave cold-first"].append(math.log2(pc)-math.log2(interleave(cold,o).index(j)+1))
    nk=len({x["shape"] for x in c})
print(cond,"n",len(R),"measured d(COLD,KPRIOR) check calls %.3f"%st.mean(meas), "keys per space (last)",nk)
for k,v in res.items():
    m=st.mean(v);se=st.stdev(v)/len(v)**.5
    print("  %-26s gain %+.3f  se %.3f  min %+.2f"%(k,m,se,min(v)))
