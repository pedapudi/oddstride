"""Installed and service clearances, vertical beam check, and standing loads."""
import json
import math
import sys
import numpy as np
import aft_clearance as a
from overhang_bounds import read_parts
import overhang as design
from study import HERE, ROOT, build, cmd, HALF, R2, DECK, PACK_BASE, PACK_TOP, PACK_Y, SEAT_X

def boxes():
    c=design.CENTER
    x0,x1=c-67.3,c+67.3
    installed={"tail deck":np.array([[design.TAIL,-89.2,design.TAIL_BOTTOM],[-HALF,89.2,DECK]]),
               "root blend":np.array([[-HALF,-96,design.TAIL_BOTTOM-R2],[-HALF+R2,96,DECK]])}
    service={}
    for s in (-1,1):
        y=s*PACK_Y
        installed[f"case {s}"]=np.array([[x0,y-43.2,PACK_BASE],[x1,y+43.2,PACK_TOP]])
        installed[f"rail {s}"]=np.array([[c-32.5,y-23.5,DECK],[c+32.5,y+23.5,PACK_BASE]])
        installed[f"lead {s}"]=np.array([[c+32.5,y-8,DECK-12],[c+48,y+8,PACK_BASE]])
        service[f"case pull {s}"]=np.array([[x0-135,y-43.2,PACK_BASE],[x1,y+43.2,PACK_TOP]])
        for j,k in enumerate((-1,1)):
            ly,hy=sorted((y+k*43.2,y+k*(43.2+22)))
            service[f"finger {s} {j}"]=np.array([[x0+8-135,ly,PACK_BASE+4],
                                                      [x0+28,hy,PACK_BASE+14]])
    return installed,service

def minimum(kin,env,q,zones,full):
    D=kin.deltas(q)
    d={"moving":(float("inf"),"",""),"fixed":(float("inf"),"","")}
    for part,(o,v,f) in env.items():
        mat=D[o]
        p=v@mat[:3,:3].T+mat[:3,3]
        k="fixed" if o in kin.fixed else "moving"
        leg=kin.occ[o][:2]
        y=kin.J[leg+"_roll"]["origin"][1]
        ang=(-math.radians(62),math.radians(62)) if full and k=="moving" else (0,0)
        vlo,vhi=a.part_bounds(p,y,*ang)
        lb,hb=vlo.min(axis=0),vhi.max(axis=0)
        relevant=[]
        for name,b in zones.items():
            box_gap=np.linalg.norm(np.maximum(0,np.maximum(lb-b[1],b[0]-hb)))-a.CHORD
            if box_gap<d[k][0]:
                relevant.append((box_gap,name,b))
        if relevant:
            lo,hi=vlo[f].min(axis=1),vhi[f].max(axis=1)
        for _,name,b in relevant:
            sep=np.maximum(0,np.maximum(lo-b[1],b[0]-hi))
            distance=float(np.sqrt((sep*sep).sum(axis=1).min()))-a.CHORD
            d[k]=min(d[k],(distance,name,part))
    return d

def motion():
    kin,poses,env=read_parts()
    installed,service=boxes()
    answers={}
    for name in ("Stand","Sit","Tuck"):
        q=poses[name]
        drives={leg:(0,q[leg+"_hip"],q[leg+"_knee"]) for leg in kin.legs}
        answers[name]=minimum(kin,env,drives,installed,True)
    q=poses["Stand"]
    drives={leg:(0,q[leg+"_hip"],q[leg+"_knee"]) for leg in kin.legs}
    answers["Level stand withdrawal"]=minimum(kin,env,drives,service,False)
    answers["Finger lanes"]=minimum(kin,env,drives,{k:v for k,v in service.items() if "finger" in k},False)
    kits=json.loads((ROOT/"checks/fastcheck-sweep-asm_lite_p1.json").read_text())["rows"]
    for motion in ("sit","self-right"):
        best=(float("inf"),)
        count=0
        for p in kits:
            if p["motion"]!=motion: continue
            q={leg:kin.clamp(leg,kin.sc_values(leg,v))[0] for leg,v in p["joints_deg"].items()}
            pair=minimum(kin,env,q,installed,False)["moving"]
            best=min(best,(*pair,p["n"],p["phase"]))
            count+=1
        answers[motion+" cached"]={"poses":count,"moving":best}
    print(json.dumps(answers,indent=1))
    (HERE/"overhang_verified.json").write_text(json.dumps(answers,indent=1)+"\n")

def static():
    path=HERE/"OverhangStanding.sc"
    build("OverhangNames",[cmd("inspect.measure",names_only=True)],path,keep=False,results=True)
    names=[x["name"] for x in json.loads((HERE/"OverhangNames_out.json").read_text())[-1]["bodies"]]
    moving=[n for n in names if n.startswith((
        "EndFrame","RollHousing","RollRetainer","Carrier","Thigh","KneeStator","Shin",
        "Foot","Pushrod","InputCrank","RS02","HeadCradle","SensorFascia"))]
    n=[b for b in names if b.startswith(("CrownWithTail","OverhangReceiver","OpticalCollar","Pack","LidarPuck"))]
    p=[cmd("inspect.clearance",bodies=n,against=moving,clearance=0),
       cmd("inspect.clearance",pairs=[["OpticalCollar","LidarPuck"],
                                      ["CrownWithTail","OverhangReceiver"],
                                      ["CrownWithTail","OverhangReceiver (2)"]],clearance=0)]
    build("OverhangStandGate",p,path,keep=False,results=True)
    for r in json.loads((HERE/"OverhangStandGate_out.json").read_text()):
        print("Standing",r["overlaps"],"unchecked",r["unchecked_count"])

def beam():
    force=1.08*3*9.80665
    length=-HALF+R2-design.RAIL_REAR
    t=DECK-design.TAIL_BOTTOM
    width=47
    I=width*t**3/12
    return dict(force_N=force,span_mm=length,wall_mm=t,width_mm=width,
                stress_MPa=force*length*t/(2*I),
                deflection_mm=force*length**3/(3*69000*I))

def mass():
    ledger=json.loads((ROOT/"scratch/top/mass.json").read_text())
    today=json.loads((ROOT/"scratch/top/MassToday_out.json").read_text())[-1]["bodies"]
    pos={r["name"]:r["center_of_mass"][0] for r in today}
    pos["Cameras"]=274.4
    common=[[n,m,pos.get(n,0)] for n,m,_ in ledger["common"]]
    shared=common+[[r["name"],r["mass_g"]/1000,r["center_of_mass"][0]]
                   for r in today if r["name"].startswith(("EndFrame","HeadCradle"))]
    shared += [["Optical puck",.230,SEAT_X],["Motor core",.23,-36.2],
               ["Logic",.12,-39.2],["Breakout boards",.16,59.7],["Harness",.23,0],
               ["Board mounts",.18,0]]
    old=["Pan","CrownAft","RampCover","RampTray","Receiver"]
    new=["Pan","OverhangCrown","OverhangReceiver","OpticalCollar"]
    shape={}
    for name in dict.fromkeys(old+new):
        label="OverhangMass_"+name
        build(label,[cmd("inspect.measure")],HERE/(name+".sc"),keep=False,results=True)
        rows=json.loads((HERE/(label+"_out.json")).read_text())[-1]["bodies"]
        shape[name]=[r for r in rows if r.get("mass_g")]
    totals=[]
    for names,battery_x,pdn_x in ((old,-60.9,102.7),(new,design.CENTER,0)):
        entries=shared+[["Packs",2.16,battery_x],["Power board",.25,pdn_x]]
        for name in names:
            multiplier=2 if "Receiver" in name else 1
            for row in shape[name]:
                x=row["center_of_mass"][0]+(battery_x if "Receiver" in name else 0)
                entries.append([name,row["mass_g"]/1000*multiplier,x])
        m=sum(r[1] for r in entries); x=sum(r[1]*r[2] for r in entries)/m
        support_x=221.9-(170-148)*math.sin(math.radians(30))
        totals.append(dict(mass_kg=m,com_x=x,rear_share=(support_x-x)/443.8,entries=entries))
    result={"old":totals[0],"overhang":totals[1],"delta_x":totals[1]["com_x"]-totals[0]["com_x"],
            "beam":beam()}
    print({k:v for k,v in result.items() if k not in ("old","overhang")})
    print([(r["mass_kg"],r["com_x"],r["rear_share"]) for r in totals])
    (HERE/"overhang_loads.json").write_text(json.dumps(result,indent=1)+"\n")

if __name__=="__main__":
    {"motion":motion,"stand":static,"mass":mass}[sys.argv[1]]()
