import json,sys
out=sys.argv[1]; seen=set(); n=0
with open(out,"w") as f:
    for p in sys.argv[2:]:
        for l in open(p):
            if not l.strip(): continue
            r=json.loads(l)
            if r["input_id"] in seen: continue
            seen.add(r["input_id"]); f.write(l if l.endswith("\n") else l+"\n"); n+=1
print(out.split("/")[-1],n)
