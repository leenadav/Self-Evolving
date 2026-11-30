"""Descriptive holdout error split (false positives / false negatives) of rule_induce3 full vs rule_induce4, on the tasks both fit. Run from this directory."""
import json, ast, sys
sys.path.insert(0,'.')
import rule_induce as R, rule_induce3 as R3, library as L, cross_donor as CD
TA=R.TA; pool='/mnt/project-files/t_public/demo_pool/'
eng=L.engines(pool[:-1])
def errs(t,m):
    chain=next(ch for x,ch,_ in eng if x==t); lib=R3.library_atoms(eng,chain)
    T=TA.task(pool+t)
    src=R.insert(T.src,list(zip(m['labels'],[x.split(' and ') for x in m['rules']])),m['pos'])
    tree=ast.parse(src); have={f.name for f in tree.body if isinstance(f,ast.FunctionDef)}
    for c in m['rules']:
        for at in c.split(' and '):
            for a,_,dh in lib:
                if a==at:
                    CD.add_helpers(tree,have,CD.calls(ast.parse(at,mode='eval')),dh); have={f.name for f in tree.body if isinstance(f,ast.FunctionDef)}
    fn=TA._classify(ast.unparse(tree)); fp=fnn=0
    for msg,lab in TA.read_probes(pool+t,'probes_holdout.jsonl'):
        g=fn(msg)
        if g==lab: continue
        if g in m['labels'] and lab not in m['labels']: fp+=1
        elif lab in m['labels']: fnn+=1
    return fp,fnn
d3=json.load(open('results/rule_induce3.json'))['tasks']; d4=json.load(open('results/rule_induce4.json'))['tasks']
tot=[0,0,0,0]
for t in d4:
    if d4[t]['train'] and d3[t]['full']['train']:
        a=errs(t,d3[t]['full']); b=errs(t,d4[t]); print(t,'r3',a,'r4',b)
        tot[0]+=a[0];tot[1]+=a[1];tot[2]+=b[0];tot[3]+=b[1]
print('common FP r3,FN r3,FP r4,FN r4',tot)
