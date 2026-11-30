"""M11 (math lane): oracle.py, the per-layer rank ceilings (order by the true table probabilities; site layer left in COLD order). Public development data only (the committed K-prior rows and store under
research/rnd/knowledge_store/kprior, and the public M3 generator tables). No key, sealed table or *.hidden is read.
Usage: python3 -B oracle.py E1|E2|E3|E4
The proxy cost is the 1-based rank of the true fix in each order; gains are log2(rank_COLD) - log2(rank_arm), bits."""
import os as _os
ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
import json,math,sys,statistics as st
sys.path.insert(0,ROOT+"/research/rnd/knowledge_store/kprior")
import kp_common as K
G=K.G
EPS=1e-9
POFF={"0":0.96,"1":0.04}
def scorer(tabcond,layers):
    tb,kw=G.condition_tables(tabcond)
    def s(c):
        v=0.0
        if "key" in layers: v+=math.log(kw.get(c["shape"],EPS))
        if "recipe" in layers: v+=math.log(tb.get(c["shape"],{}).get((c["kind"],c["vrule"]),0)+EPS)
        if "off" in layers: v+=math.log(POFF.get(c["off"],EPS))
        return v
    return s
def rank(c,j,s):
    sc=[s(x) for x in c];o=sorted(range(len(c)),key=lambda i:(-round(sc[i],12),i));return o.index(j)+1
cond=sys.argv[1]
R=json.load(open(ROOT+"/research/rnd/knowledge_store/kprior/results/rows%s.json"%("" if cond=="E1" else "_"+cond)))["rows"]
V={}
specs={"oracle all layers (own tables)":(cond,("key","recipe","off")),"oracle recipe only (own)":(cond,("recipe",)),
       "oracle key only":(cond,("key",)),"oracle offset only":(cond,("off",)),"oracle key+offset":(cond,("key","off")),
       "E1 tables, all layers (inf-data E1 store)":("E1",("key","recipe","off")),"E1 tables, recipe only":("E1",("recipe",))}
S={k:scorer(*v) for k,v in specs.items()}
offs={}
for r in R:
    t=K.draw(r["index"],13,cond);c=K.candidates(t.space());texts=[x["text"] for x in c];j=texts.index(r["true_fix"])
    offs[c[j]["off"]]=offs.get(c[j]["off"],0)+1
    for k,s in S.items(): V.setdefault(k,[]).append(math.log2(j+1)-math.log2(rank(c,j,s)))
print(cond,"true-fix offsets",offs)
for k,v in V.items(): print("  %-44s gain %+.3f se %.3f"%(k,st.mean(v),st.stdev(v)/len(v)**.5))
