"""Pose-by-pose private clearance with native STL meshes and deforming roll bows."""
import itertools
import json
import math
import sys
from pathlib import Path

import fcl
import numpy as np
from scipy.ndimage import distance_transform_edt

import aft_clearance as a
from overhang_bounds import read_parts
from study import HERE,ROOT,build,cmd
from working_harness import CROSS,LEGS,roll_curve

sys.path.insert(0,str(ROOT/"checks"))
import fastcheck_kernels as K

POSES=ROOT/"scratch/sweepD/joint_range.json"
REPORT=ROOT/"scratch/sweepD/sweep.txt"
ASSEMBLY=HERE/"WorkingFinal.sc"
MODEL_EDGES=("ExtendedPan","CrownWithTail","OpticalCollar","Pack","RubberBase",
             "Release","OverhangReceiver","RectangularBay","LidarPuck")
STOCK=("EndFrame","RollHousing","RollRetainer")
WIRES=tuple(LEGS)+("Battery","SeriesJumper","Front_link","Rear_link","Power_link")


def mesh_tubes(leg,roll):
    p,r,axis,across,_=roll_curve(leg,roll)
    p=p[::2]   # Same exact arc centreline as the native roll-loop render.
    tan=np.gradient(p,axis=0)
    tan/=np.linalg.norm(tan,axis=1)[:,None]
    bn=np.cross(axis,across)
    n=np.cross(tan,bn)
    circle=np.arange(16)*math.tau/16
    points=p[:,None,:]+CROSS/2*(
        np.cos(circle)[None,:,None]*n[:,None,:]+np.sin(circle)[None,:,None]*bn)
    vertices=np.vstack((points.reshape(-1,3),p[0],p[-1]))
    nring=len(p); side=16
    faces=[]
    for i,j in itertools.product(range(nring-1),range(side)):
        a0=i*side+j; a1=i*side+(j+1)%side; b0=a0+side; b1=a1+side
        faces += [(a0,b0,b1),(a0,b1,a1)]
    for j in range(side):
        j1=(j+1)%side
        faces += [(nring*side,j,j1),(nring*side+1,(nring-1)*side+j1,(nring-1)*side+j)]
    return vertices,np.array(faces,dtype=np.int32)


def model():
    build("WorkingSweepNames",[cmd("inspect.measure",names_only=True)],
           ASSEMBLY,keep=False,results=True)
    names=json.loads((HERE/"WorkingSweepNames_out.json").read_text())[-1]["bodies"]
    matches=[b["name"] for b in names if b["name"].startswith(MODEL_EDGES+WIRES)
             and not b["name"].startswith("RollLoop")
             and not b["name"].endswith(("_tail","_HipCAN"))]
    motor_names=("RS02","RS02 (4)","RS02 (7)","RS02 (10)")
    matches += [b["name"] for b in names if b["name"].startswith(STOCK) or b["name"] in
                ("Core","Logic","FrontBreakout","RearBreakout","ComputerPower",*motor_names)]
    matches=list(dict.fromkeys(matches))
    exports=[]
    folder=HERE/"working_sweep_mesh"
    folder.mkdir(exist_ok=True)
    for i,n in enumerate(matches):
        path=folder/f"{i}.stl"
        exports.append(cmd("file.export",path=str(path),bodies=[n],chord=.045))
    build("WorkingSweepNative",exports,ASSEMBLY,keep=False)
    read=a.sources()[0]["read_stl"]
    return {n:read(folder/f"{i}.stl") for i,n in enumerate(matches)}


def shape(v,f):
    return fcl.CollisionObject(K.bvh(v,f))


def depth(v,f,u,g):
    """Largest sampled inscribed half-thickness of closed mesh intersection."""
    lo=np.maximum(v.min(axis=0),u.min(axis=0))
    hi=np.minimum(v.max(axis=0),u.max(axis=0))
    if (hi<=lo).any(): return 0.
    h=max(.12,(np.prod(hi-lo)/8000.)**(1/3))
    xyz=[np.arange(p+.381966*h,q,h) for p,q in zip(lo,hi)]
    if min(map(len,xyz))==0: return 0.
    both=K.inside(v,f,*xyz) & K.inside(u,g,*xyz)
    return float(distance_transform_edt(np.pad(both,1)).max())*h


def run():
    poses=json.loads(POSES.read_text())["poses"]
    baseline=json.loads((ROOT/"checks/fastcheck-sweep-asm_lite_p1.json").read_text())["rows"]
    assert len(poses)==len(baseline)==698
    assert all(p["joints_deg"]==q["joints_deg"] for p,q in zip(poses,baseline))
    base=min((r["min_mm"],r["n"],r["min_pair"]) for r in baseline
             if isinstance(r["min_mm"],(float,int)))
    best=(base[0],base[1],*base[2],"reference limb minimum")
    fixed=model()
    kin,_,_=read_parts()
    from working_leg_verify import export
    env=export(kin)
    moving={n:(o,v,f,shape(v,f)) for n,(o,v,f) in env.items() if o not in kin.fixed}
    # The parent S-set uses the original kit links. New rigid parts are grouped
    # by geometry, independent of the number of reuse instances.
    fixtures={n:(v,f,shape(v,f)) for n,(v,f) in fixed.items()}
    fx,names=[],[]
    fixture_bounds={n:(v.min(axis=0),v.max(axis=0)) for n,(v,_,_) in fixtures.items()}
    static_cables=[n for n in fixtures if n.startswith(WIRES)]
    loop_obstacles=[n for n in fixtures if n.startswith(MODEL_EDGES+STOCK+("RS02",))]
    for n,(v,f,o) in fixtures.items():
        if n.startswith(STOCK+("RS02",)):
            continue
        names.append(n)
        fx.append(fixture_bounds[n])
    fx=np.array(fx)
    contacts=[]; touched=set()
    # Check the static conduit and body once as well as the leg sweep.
    static_rows=[]
    for n in static_cables:
        v,f,o=fixtures[n]
        lo,hi=fixture_bounds[n]
        for m in loop_obstacles+["Core","Logic","FrontBreakout","RearBreakout","ComputerPower"]:
            u,g,ob=fixtures[m]
            a0,a1=fixture_bounds[m]
            if (lo>a1).any() or (hi<a0).any(): continue
            if not fcl.collide(o,ob,fcl.CollisionRequest(),fcl.CollisionResult()): continue
            dd=depth(v,f,u,g)
            if dd>0: static_rows.append((n,m,dd))
    minimum_rigid=(math.inf,-1,"","", "rigid chassis")
    minimum_loop=(math.inf,-1,"","", "roll-loop candidate")
    for idx,row in enumerate(poses):
        q={l:kin.clamp(l,kin.sc_values(l,w))[0] for l,w in row["joints_deg"].items()}
        D=kin.deltas(q)
        live={}
        for n,(o,v,f,obj) in moving.items():
            mat=D[o]
            w=v@mat[:3,:3].T+mat[:3,3]
            obj.setTransform(fcl.Transform(mat[:3,:3],mat[:3,3]))
            live[n]=(o,w,f,obj,w.min(axis=0),w.max(axis=0))
        for n,(o,v,f,obj,lo,hi) in live.items():
            gap=np.linalg.norm(np.maximum(0,np.maximum(lo-fx[:,1],fx[:,0]-hi)),axis=1)
            for i0 in np.flatnonzero(gap<min(4.,minimum_rigid[0])):
                m=names[i0]
                u,g,ob=fixtures[m]
                delta=fcl.distance(obj,ob,fcl.DistanceRequest(),fcl.DistanceResult())
                if delta>0:
                    minimum_rigid=min(minimum_rigid,(float(delta),idx,n,m,"rigid chassis"))
                    best=min(best,minimum_rigid)
                else:
                    dd=depth(v,f,u,g)
                    if dd>0:
                        contacts.append((idx,n,m,dd,"rigid or static harness"))
                    else:
                        touched.add((idx,n,m,"mesh contact, depth below resolution"))
        for leg in LEGS:
            # Convert signed SC drive values to the kit's outward convention.
            theta=math.radians(q[leg][0])*kin.side[leg]
            v,f=mesh_tubes(leg,theta)
            ob=shape(v,f)
            lo,hi=v.min(axis=0),v.max(axis=0)
            loop=f"Roll loop {leg}"
            candidates=[(n,u,g,obj,u0,u1) for n,(_,u,g,obj,u0,u1) in live.items()]
            candidates += [(n,*fixtures[n],*fixture_bounds[n]) for n in loop_obstacles]
            for n,u,g,obj,u0,u1 in candidates:
                lower=np.linalg.norm(np.maximum(0,np.maximum(lo-u1,u0-hi)))
                if lower>=min(5.,minimum_loop[0]): continue
                delta=fcl.distance(ob,obj,fcl.DistanceRequest(),fcl.DistanceResult())
                if delta>0:
                    minimum_loop=min(minimum_loop,(float(delta),idx,loop,n,"roll-loop candidate"))
                    best=min(best,minimum_loop)
                else:
                    dd=depth(v,f,u,g)
                    if dd>0:
                        contacts.append((idx,loop,n,dd,"deforming roll-loop candidate"))
                    else:
                        touched.add((idx,loop,n,"mesh contact, depth below resolution"))
        if idx%100==99:
            print(idx+1,len(contacts),flush=True)
    with REPORT.open("w") as out:
        print("Chassis D working-pose clearance",file=out)
        print(f"Poses {len(poses)}. Baseline pose rows match exactly. Leg clamps follow fastcheck.",file=out)
        print("Moving limbs use meshes exported from the private assembly. The active-limb pass is recorded below when available.",file=out)
        print("New static solid/cable envelopes checked against legs, with deforming roll bows checked against legs and chassis.",file=out)
        print("The knee pitch crossing lacks a solved flex loop. Its route is a neutral illustration outside this check.",file=out)
        print("Surface gaps are tessellated. Cable overlap depths use sampled inscribed half-thickness, not exact B-rep penetration.",file=out)
        print(f"Minimum positive non-adjacent gap {best[0]:.4f} mm in pose {best[1]}, {best[2]} / {best[3]} ({best[4]}).",file=out)
        print(f"Minimum positive changed rigid/static-route gap {minimum_rigid[0]:.4f} mm in pose {minimum_rigid[1]}, {minimum_rigid[2]} / {minimum_rigid[3]}.",file=out)
        print(f"Minimum positive roll-loop gap {minimum_loop[0]:.4f} mm in pose {minimum_loop[1]}, {minimum_loop[2]} / {minimum_loop[3]}.",file=out)
        print(f"Poses with sampled overlaps {len(set(c[0] for c in contacts))}. Contact rows {len(contacts)}, depth unresolved rows {len(touched)}.",file=out)
        if contacts:
            deepest=max(contacts,key=lambda r:r[3])
            print(f"Deepest sampled overlap {deepest[3]:.3f} mm in pose {deepest[0]}, {deepest[1]} / {deepest[2]}.",file=out)
        print(f"Pose-invariant route overlaps {len(static_rows)}. Included in every pose; listed once below.",file=out)
        if static_rows:
            aa,bb,dd=max(static_rows,key=lambda row:row[2])
            print(f"Deepest sampled fixed-route overlap {dd:.3f} mm, {aa} / {bb}.",file=out)
        for a0,b0,dd in sorted(static_rows):
            print(f"all\tstatic\t{dd:.3f}\t{a0}\t{b0}\tfixed route",file=out)
        print("pose\tmotion/phase\tdepth mm\tbody A\tbody B\tclass",file=out)
        for i,a0,b0,dep,kind in sorted(contacts):
            p=poses[i]
            print(f"{i}\t{p['motion']}/{p['phase']}\t{dep:.3f}\t{a0}\t{b0}\t{kind}",file=out)
        for i,a0,b0,kind in sorted(touched):
            p=poses[i]
            print(f"{i}\t{p['motion']}/{p['phase']}\t<resolution\t{a0}\t{b0}\t{kind}",file=out)


if __name__=="__main__":
    run()
