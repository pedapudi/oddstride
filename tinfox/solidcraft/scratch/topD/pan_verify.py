"""Conservative full-roll proof, nominal support planes and clear CAD volume."""
import heapq
import json
import itertools
import math
import sys
import numpy as np
import fcl
from scipy.spatial import ConvexHull
from pan_pose import geometry
from overhang_bounds import read_parts
import aft_clearance as a
from study import HERE,ROOT,build,cmd

CHORD_PAD=2*a.CHORD

def native_data(name):
    p=HERE/f"{name}Mesh.stl"
    build(name+"Mesh",[cmd("file.export",path=str(p),chord=a.CHORD)],HERE/(name+".sc"),keep=False)
    f,_=a.sources()
    return f["read_stl"](p)

def ground(kin,q,env,pan,sit):
    D=kin.deltas(q)
    front=[];rear=[]
    for n,(o,v,f) in env.items():
        if n.startswith("Foot"):
            t=D[o]
            pts=(v@t[:3,:3].T+t[:3,3])[:,[0,2]]
            (front if kin.occ[o].startswith("F") else rear).append(pts)
    a0,b0=np.concatenate(front),np.concatenate(rear)
    p=np.concatenate((a0,b0),axis=0)
    n=np.array([0.,1.])
    if sit:
        for i,j in ConvexHull(p).simplices:
            if (i<len(a0))==(j<len(a0)): continue
            dx,dz=p[j]-p[i]
            if abs(dx)<1e-6: continue
            u=np.array([-dz,dx])*np.sign(dx)/math.hypot(dx,dz)
            if np.min((p-p[i])@u)>=-1e-6:
                n=u
                break
    plane=float((p@n).min())
    gap=float((pan[:,[0,2]]@n).min())-plane
    return {"gap":gap,"plane":plane,"normal_xz":n.tolist()}

def roll_gap(kin,qs,env,pan,v):
    """Bound local moving surfaces by exact roll extrema and distance Lipschitz.

    Each triangle moves rigidly about the roll axis, so its distance to the
    fixed pan can change by at most max(radius)*delta_angle. Bisect only
    unresolved bounds. No sample is used to generate the pan.
    """
    lo0,hi0=v.min(axis=0),v.max(axis=0)
    D=kin.deltas(qs)
    rot=a.sources()[0]["rotm"]
    serial=itertools.count()
    heap=[]
    best=(float("inf"),"",0)
    def interval(n,t0,t1,dist0,dist1,radius):
        # Max of endpoint Lipschitz cones. Their lower-envelope intersection
        # bounds the minimum on the whole interval.
        low=min(dist0,dist1,max(0,(dist0+dist1-radius*(t1-t0))/2))
        heapq.heappush(heap,(low,next(serial),n,t0,t1,dist0,dist1,radius))
    def dist(n,theta):
        o,vv,f,m,zero,center,radius=parts[n]
        t=rot(center,[1,0,0],math.degrees(theta))@zero
        ob=fcl.CollisionObject(m,fcl.Transform(t[:3,:3],t[:3,3]))
        value=max(0.,fcl.distance(pan,ob,fcl.DistanceRequest(),fcl.DistanceResult()))-CHORD_PAD
        return value
    parts={}
    for n,(o,vv,f,m) in env.items():
        if o in kin.fixed: continue
        zero=D[o]
        moved=vv@zero[:3,:3].T+zero[:3,3]
        leg=kin.occ[o][:2]
        center=kin.J[leg+"_roll"]["origin"]
        low,high=a.part_bounds(moved,center[1],-math.radians(62),math.radians(62))
        sep=np.maximum(0,np.maximum(low.min(axis=0)-hi0,lo0-high.max(axis=0)))
        lower=np.linalg.norm(sep)-CHORD_PAD
        if lower>best[0]: continue
        r=float(np.linalg.norm(moved[:,1:]-[center[1],0],axis=1).max())
        parts[n]=(o,vv,f,m,zero,center,r)
        t0,t1=-math.radians(62),math.radians(62)
        d0,d1=dist(n,t0),dist(n,t1)
        best=min(best,(d0,n,-62),(d1,n,62))
        interval(n,t0,t1,d0,d1,r)
    count=0
    while heap:
        low,_,n,t0,t1,d0,d1,r=heap[0]
        if low>=best[0]-.12 or (low>=2 and best[0]>3 and count>2000):
            return {"minimum_lower_mm":low,"sampled_witness":best,"refinements":count}
        if best[0]<2:
            return {"minimum_lower_mm":low,"sampled_witness":best,"refinements":count}
        heapq.heappop(heap)
        t=(t0+t1)/2
        dd=dist(n,t)
        best=min(best,(dd,n,math.degrees(t)))
        interval(n,t0,t,d0,dd,r)
        interval(n,t,t1,dd,d1,r)
        count+=1
    raise ValueError("No candidate leg envelope")

def cached_gap(kin,env,pan,v):
    lo0,hi0=v.min(axis=0),v.max(axis=0)
    bounds={n:(vv.min(axis=0),vv.max(axis=0)) for n,(o,vv,f,m) in env.items() if o not in kin.fixed}
    output={}
    rows=json.loads((ROOT/"checks/fastcheck-sweep-asm_lite_p1.json").read_text())["rows"]
    for motion in ("sit","self-right"):
        best=(float("inf"),"",0)
        for p in rows:
            if p["motion"]!=motion: continue
            q={l:kin.clamp(l,kin.sc_values(l,w))[0] for l,w in p["joints_deg"].items()}
            D=kin.deltas(q)
            for n,(lo,hi) in bounds.items():
                o,_,_,m=env[n]
                T=D[o]
                c=(hi+lo)/2
                h=abs(T[:3,:3])@((hi-lo)/2)
                c=c@T[:3,:3].T+T[:3,3]
                sep=np.maximum(0,np.maximum(c-h-hi0,lo0-c-h))
                if np.linalg.norm(sep)-CHORD_PAD>best[0]: continue
                ob=fcl.CollisionObject(m,fcl.Transform(T[:3,:3],T[:3,3]))
                value=max(0.,fcl.distance(pan,ob,fcl.DistanceRequest(),fcl.DistanceResult()))-CHORD_PAD
                best=min(best,(value,n,p["n"]))
        output[motion]=best
    return output

def volumes():
    def read(name):
        j=json.loads((HERE/(name+"_out.json")).read_text())[-1]
        return sum(b["volume_mm3"] for b in j["bodies"])/1e6
    old=read("PanOriginalVolume")
    new=read("PanExtensionVolume")
    return {"old_L":old,"new_L":new,"added_L":new-old}

def poses():
    v,f=native_data("PanExtended")
    pan=fcl.CollisionObject(geometry(v,f))
    kin,qs,env=read_parts()
    meshes={n:(o,v,f,geometry(v,f)) for n,(o,v,f) in env.items() if o not in kin.fixed}
    res={"volume":volumes(),"roll":{},"ground":{}}
    for name in ("Stand","Tuck","Sit"):
        q=qs[name]
        zero={l:(0,q[l+"_hip"],q[l+"_knee"]) for l in kin.legs}
        nom={l:(q[l+"_roll"],q[l+"_hip"],q[l+"_knee"]) for l in kin.legs}
        res["roll"][name]=roll_gap(kin,zero,meshes,pan,v)
        res["ground"][name]=ground(kin,nom,env,v,name=="Sit")
    res["cached"]=cached_gap(kin,meshes,pan,v)
    (HERE/"pan_verified.json").write_text(json.dumps(res,indent=1)+"\n")
    print(json.dumps(res,indent=1))

if __name__=="__main__":poses()
