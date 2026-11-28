import json,random,sys
seed=int(sys.argv[1]); r=random.Random(seed)
M=12;N=700
rules=[{"id":"R%02d"%j,"fam":"F%d"%(j%3),"reach":r.randint(4,20),"p":[0,0,0,0.002,0.01,0.02,0.2][j%7],"drift":(j>=10)} for j in range(M)]
units=[];ids=[]
for u in range(N):
    L=r.randint(4,40); fam=r.choice(["F0","F1","F2","","","Z","Z"])
    if ids and r.random()<0.08: uid=r.choice(ids)
    else: uid="U%05d"%u; ids.append(uid)
    fire=[]
    for R in rules:
        p=R['p']
        if R['drift'] and u>=300: p=0.5
        fire.append(r.random()<p)
    units.append({"idx":u,"id":uid,"fam":fam,"len":L,"fire":fire})
json.dump({"rules":rules,"units":units},open("diff/stream_%d.json"%seed,"w"))
