"""Analytic roll support bounds for installed packs and their rearward slide."""
import ast
import json
import math
from pathlib import Path
import sys
import numpy as np
from study import HERE, ROOT, build, cmd, DECK, HALF, WALL, R3, SADDLE, PACK_BASE, PACK_TOP

SOURCE=ROOT/"build/asm_lite/tinfox.sc"
RAIL_RUN=65
BEFORE=-45.1
PACK_HALF_LENGTH=134.6/2
PACK_HALF_WIDTH=86.4/2
PACK_CENTER_Y=(86.4+22)/2
SLIDE=135
CHORD=.045
# The rail mortise must stop before the axial wall, still on the body
# side of the rear motor-back reveal. Its two ends allow a slip fit.
CENTER=-HALF+WALL+RAIL_RUN/2+R3
REAR=CENTER-PACK_HALF_LENGTH
NOSE=CENTER+PACK_HALF_LENGTH
PARTS_DIR=HERE/"aft_mesh"

def cached_fn(path,wanted,**bindings):
    tree=ast.parse(path.read_text(),filename=str(path))
    tree.body=[n for n in tree.body
               if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in wanted]
    exec(compile(tree,str(path),"exec"),bindings)
    return bindings

def sources():
    here=cached_fn(ROOT/"checks/fastcheck.py",{"read_stl","rotm","trans","Kin"},
                   np=np,Path=Path,math=math)
    poses=cached_fn(ROOT/"scratch/massing/massing.py",{"poses"},
                    ROOT=ROOT,LEGS=("FL","FR","RL","RR"),json=json)["poses"]()
    return here,poses

def load_geometry():
    PARTS_DIR.mkdir(exist_ok=True)
    nuts=[cmd("component.list",compact=True,bodies=True),cmd("joint.list")]
    build("AftKinematics",nuts,SOURCE,keep=False,results=True)
    cl,jl=json.loads((HERE/"AftKinematics_out.json").read_text())
    occ,bodies,grounded={},{},[]
    for part in cl["components"]:
        for o in part["occurrences"]:
            if o["parent"]!=0: continue
            occ[o["id"]]=o["name"]
            if o.get("grounded"): grounded.append(o["id"])
            if o["name"].startswith(("RL_","RR_")):
                bodies[o["id"]]=part["bodies"]
    commands=[]
    for i,(o,names) in enumerate(bodies.items()):
        for j,line in enumerate(names):
            path=PARTS_DIR/f"{i}_{j}.stl"
            commands.append(cmd("file.export",path=str(path),bodies=[line],chord=CHORD))
    build("AftMesh",commands,SOURCE,keep=False)
    joints=[{"name":j["name"],"type":j["type"],"a":j["a"],"b":j["b"],
             "origin":j["frame_a"]["origin"],"origin_b":j["frame_b"]["origin"],
             "z":j["frame_a"]["z"],"suppressed":j.get("suppressed",False),
             "values":[[v["value"],v.get("limits")] for v in j.get("values",[])]} for j in jl["joints"]]
    (HERE/"AftScene.json").write_text(json.dumps({"occurrences":occ,"grounded":grounded,
                                                  "bodies":bodies,"joints":joints},indent=1))

def part_bounds(v, yaxis, lo, hi):
    """Exact coordinate support in a roll interval for each vertex.
    A rigid X-axis roll is affine on each triangle, so extrema are at vertices.
    """
    y,z=v[:,1]-yaxis,v[:,2]
    # Y = y*cos(a) - z*sin(a); Z = z*cos(a) + y*sin(a).
    low=np.empty_like(v); high=np.empty_like(v)
    low[:,0]=high[:,0]=v[:,0]
    for i,(c,s,o) in enumerate(((y,-z,yaxis),(z,y,0)),1):
        m=c*np.cos(lo)+s*np.sin(lo)
        n=c*np.cos(hi)+s*np.sin(hi)
        amp=np.hypot(c,s)
        phase=np.arctan2(s,c)
        has_hi=(lo<=phase)&(phase<=hi)
        anti=phase-np.copysign(math.pi,phase)
        has_lo=(lo<=anti)&(anti<=hi)
        low[:,i]=np.where(has_lo,-amp,np.minimum(m,n))+o
        high[:,i]=np.where(has_hi,amp,np.maximum(m,n))+o
    return low,high

def bound(vertices,faces,axis,angle_range,box):
    low,high=part_bounds(vertices,axis,*angle_range)
    low=low[faces].min(axis=1)
    high=high[faces].max(axis=1)
    sep=np.maximum(0,np.maximum(low-box[1],box[0]-high))
    return float(np.min(np.linalg.norm(sep,axis=1))) - CHORD

def check():
    functions,poses=sources()
    scene=json.loads((HERE/"AftScene.json").read_text())
    kin=functions["Kin"](scene)
    packs={}
    for side in (-1,1):
        ymin,ymax=sorted((side*(PACK_CENTER_Y-PACK_HALF_WIDTH),
                          side*(PACK_CENTER_Y+PACK_HALF_WIDTH)))
        packs[f"case {side}"]=np.array([[REAR,ymin,PACK_BASE],[NOSE,ymax,PACK_TOP]])
        y=side*PACK_CENTER_Y
        packs[f"receiver {side}"]=np.array([[CENTER-32.5,y-23.5,SADDLE],[CENTER+32.5,y+23.5,PACK_BASE]])
        # Forward exit, with maximum anticipated wire cross section in the internal chase.
        packs[f"lead {side}"]=np.array([[CENTER+25,y-8,SADDLE-12],[CENTER+58,y+8,SADDLE+2]])
        packs[f"slide {side}"]=np.array([[REAR-SLIDE,ymin,PACK_BASE],[NOSE,ymax,PACK_TOP]])
        for k,edge in enumerate((ymin,ymax)):
            a,b=sorted((edge,edge+(-22 if k==0 else 22)))
            # Finger envelope tracks the button through the complete pull.
            packs[f"finger {side} {k}"]=np.array([[REAR+8-SLIDE,a,PACK_BASE+4],
                                                    [REAR+28,b,PACK_BASE+14]])
    env={}
    for i,(occ,names) in enumerate(scene["bodies"].items()):
        for j,n in enumerate(names):
            u,v=functions["read_stl"](PARTS_DIR/f"{i}_{j}.stl")
            env[n]=int(occ),u,v
    output={}
    for label in ("Stand","Sit","Tuck","Service"):
        q=poses["Stand" if label=="Service" else label]
        moves={leg:(0,q[leg+"_hip"],q[leg+"_knee"]) for leg in ("RL","RR")}
        delta=kin.deltas(moves)
        row={}
        for name,box in packs.items():
            path=name.startswith(("slide","finger"))
            if path != (label=="Service"): continue
            possible=[]
            for n,(o,v,f) in env.items():
                mat=delta[o]
                points=v @ mat[:3,:3].T+mat[:3,3]
                leg=kin.occ[o][:2]
                y=kin.J[leg+"_roll"]["origin"][1]
                limits=(-math.radians(62),math.radians(62)) if o not in kin.fixed and label!="Service" else (0.,0.)
                distance=bound(points,f,y,limits,box)
                possible.append((distance,n,"moving" if o not in kin.fixed else "fixed"))
            row[name]={k:min((p[:2] for p in possible if p[2]==k),default=None)
                       for k in ("moving","fixed")}
        output[label]=row
    result={"center_x":CENTER,"shift":CENTER-BEFORE,"case_x":[REAR,NOSE],"bounds":output}
    (HERE/"aft_clearance.json").write_text(json.dumps(result,indent=1)+"\n")
    print(json.dumps(result,indent=1))

if __name__=="__main__":
    if len(sys.argv)>1: load_geometry()
    check()
