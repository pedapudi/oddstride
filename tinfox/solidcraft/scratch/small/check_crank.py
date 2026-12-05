import json, subprocess, math, sys
ROOT="/home/sunil/git/oddstride/tinfox/solidcraft"
phi=math.radians(78); px,pz=28*math.cos(phi),28*math.sin(phi)
def xz(u,v): return (u*math.cos(phi)-v*math.sin(phi), u*math.sin(phi)+v*math.cos(phi))
def probe(name, pts, y0, y1):
    return [{"command":"sketch.create","params":{"plane":"XZ","offset":y0,"name":name+"Sk"}},
            {"command":"sketch.line","params":{"points":[[x,-z] for x,z in pts],"closed":True}},
            {"command":"sketch.finish","params":{}},
            {"command":"solid.extrude","params":{"distance":y1-y0,"operation":"new","body_name":name,"name":name+"F"}}]
bridge=[xz(20,-11.5),xz(36,-11.5),xz(36,-8.5),xz(20,-8.5)]
# BridgeProbe = the built bridge footprint (overlaps the crank by design); BriefArcWall = the arc wall of the brief: arc wall R36.5..40, +-25 deg about the pin angle (polygon approx, 2 deg steps)
outer=[(40*math.cos(phi+math.radians(a)),40*math.sin(phi+math.radians(a))) for a in range(-25,26,2)]
inner=[(36.5*math.cos(phi+math.radians(a)),36.5*math.sin(phi+math.radians(a))) for a in range(25,-26,-2)]
arc=outer+inner
def run(delta, side="L", with_orig=True):
    crank=f"{ROOT}/build/input_crank{'' if side=='L' else '_R'}.sc"
    cmds=[{"command":"component.insert_design","params":{"path":crank,"name":"Crank"}},
          {"command":"component.insert_design","params":{"path":f"{ROOT}/build/pushrod.sc","name":"Rod","axis":[0,1,0],"angle":f"{delta} deg","origin":[px,0,pz]}}]
    cmds+=probe("BridgeProbe",bridge,68.625,77.375)+probe("BriefArcWall",arc,68.625,77.375)
    cmds+=[{"command":"inspect.interference","params":{"pairs":[["InputCrank","Pushrod"],["BridgeProbe","Pushrod"],["BriefArcWall","Pushrod"]]}},
           {"command":"inspect.clearance","params":{"pairs":[["InputCrank","Pushrod"],["BridgeProbe","Pushrod"],["BriefArcWall","Pushrod"]],"clearance":50}},
           {"command":"inspect.measure","params":{"bodies":["Pushrod"]}}]
    open(f"{ROOT}/scratch/small/chk.json","w").write(json.dumps({"commands":cmds}))
    r=subprocess.run([f"{ROOT}/bin/sc","run",f"{ROOT}/scratch/small/chk.json","--results","--quiet","--json-out","/dev/stdout"],capture_output=True,text=True)
    if r.returncode: return {"err":r.stderr[-800:]}
    res=json.loads(r.stdout)
    i=[x for x in res if "interferences" in x][0]; c=[x for x in res if "near" in x][0]; m=[x for x in res if "total" in x][0]
    bb=m["bodies"][0]["bbox"]
    return {"delta":delta,"overlaps":[(o.get("a"),o.get("b"),round(o.get("volume_mm3",0),2)) for o in i["interferences"]],
            "near":{(n["a"],n["b"]):round(n["distance_mm"],3) for n in c["near"]},"rod_bbox_min_x_z":[round(bb["min"][0],1),round(bb["min"][2],1)],"cl_overlaps":len(c["overlaps"])}
if __name__=="__main__":
    side="L"
    angs=[0,48,102,156]+(list(range(15,181,15)) if "--dense" in sys.argv else [])
    for a in angs:
        print(run(a,side))
