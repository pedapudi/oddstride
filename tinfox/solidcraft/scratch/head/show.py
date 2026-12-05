import json,sys
d=json.load(open(sys.argv[1]))
r=d["results"] if isinstance(d,dict) else d
for x in r:
    if not isinstance(x,dict): continue
    if "interferences" in x:
        print("interference count",x["count"])
        for i in x["interferences"]: print("  ",json.dumps(i)[:300])
    if "near" in x:
        for n in x.get("overlaps",[]): print("overlap",json.dumps(n)[:300])
        for n in sorted(x.get("near",[]),key=lambda n:n["distance_mm"]):
            print("near", n["a"],n["b"],round(n["distance_mm"],2), [round(v,1) for v in n["from"]], [round(v,1) for v in n["to"]])
        if x.get("nearest"): print("nearest:",json.dumps(x["nearest"])[:3000])
