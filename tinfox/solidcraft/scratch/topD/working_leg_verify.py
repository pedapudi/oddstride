"""Verify the active limb occurrences with their native private assembly meshes."""
import itertools
import json
import math
import sys

import fcl
import numpy as np

import aft_clearance as a
from overhang_bounds import read_parts
from working_sweep import K, ASSEMBLY, depth, shape, POSES
from study import HERE, build, cmd


def export(kin):
    comps=json.loads((HERE/"WorkingActualTree_out.json").read_text())[-1]["components"]
    graph={name.split(":")[0]:o for o,name in kin.occ.items()}
    bodies={}
    for part in comps:
        o=[v for v in part["occurrences"] if v["parent"]==0]
        for v in o:
            name=v["name"].split(":")[0]
            if name in graph and name.startswith(("FL_","FR_","RL_","RR_")):
                assert len(o)==1
                bodies.update({n:graph[name] for n in part["bodies"]})
    fixed=next(o for o,n in kin.occ.items() if n.startswith("Body"))
    world_names=json.loads((HERE/"WorkingFitNames_out.json").read_text())[-1]["bodies"]
    for entry in world_names:
        n=entry["name"]
        if n.startswith(("EndFrame","HeadCradle","SensorFascia")):
            bodies[n]=fixed
    folder=HERE/"working_limb_mesh"
    folder.mkdir(exist_ok=True)
    commands=[]
    for i,n in enumerate(bodies):
        output=folder/f"{i}.stl"
        if not output.exists():
            commands.append(cmd("file.export", path=str(output), bodies=[n], chord=.045))
    if commands:
        build("WorkingActualLimbs",commands,ASSEMBLY,keep=False)
    load=a.sources()[0]["read_stl"]
    return {n:(o,*load(folder/f"{i}.stl")) for i,(n,o) in enumerate(bodies.items())}


def verify():
    kin,_,current=read_parts()
    new=export(kin)
    copy=[]
    for n,(o,v,f) in new.items():
        if n in current:
            _,vv,ff=current[n]
            if v.shape==vv.shape and f.shape==ff.shape:
                copy.append(float(np.max(np.abs(v-vv))))
            else:
                copy.append(float("inf"))
    poses=json.loads(POSES.read_text())["poses"]
    entries=list(new.items())
    names=list(new)
    pairs=[]
    for i,j in itertools.combinations(range(len(entries)),2):
        o0,o1=entries[i][1][0],entries[j][1][0]
        if o0==o1 or (o0 in kin.fixed and o1 in kin.fixed):
            continue
        pairs.append((i,j,frozenset((o0,o1)) in kin.adjacent))
    pairs=np.asarray(pairs,int)
    i,j,adj=pairs.T
    objects=[shape(v,f) for _,(_,v,f) in entries]
    pos=[]
    for _,(o,v,f) in entries:
        lo,hi=v.min(axis=0),v.max(axis=0)
        pos.append(np.array(list(itertools.product(*zip(lo,hi)))))
    best=(5.,-1,"","")
    contacts=[]
    intentional=0
    # Each pair that reaches a closest receiver is tested independently of
    # any previous build's overlap results.
    for k,row in enumerate(poses):
        q={l:kin.clamp(l,kin.sc_values(l,w))[0] for l,w in row["joints_deg"].items()}
        D=kin.deltas(q)
        bounds=[]
        for (n,(o,_,_)),obj,corn in zip(entries,objects,pos):
            t=D[o]
            obj.setTransform(fcl.Transform(t[:3,:3],t[:3,3]))
            w=corn@t[:3,:3].T+t[:3,3]
            bounds.append((w.min(axis=0),w.max(axis=0)))
        bounds=np.asarray(bounds)
        lower=np.linalg.norm(np.maximum(0,np.maximum(bounds[i,0]-bounds[j,1],bounds[j,0]-bounds[i,1])),axis=1)
        select=np.flatnonzero((lower<best[0])&((adj==0)|(lower<.05)))
        for m in select:
            a0,b0,near=pairs[m]
            oa,ob=objects[a0],objects[b0]
            if near:
                d0=0. if K.collides(oa,ob) else math.inf
            else:
                d0=fcl.distance(oa,ob,fcl.DistanceRequest(),fcl.DistanceResult())
            if d0>0:
                if not near: best=min(best,(float(d0),k,names[a0],names[b0]))
                continue
            va,vb,fa,fb=[],[],None,None
            for index in (a0,b0):
                o,v,f=entries[index][1]
                t=D[o]
                w=v@t[:3,:3].T+t[:3,3]
                if index==a0: va,fa=w,f
                else: vb,fb=w,f
            dd=depth(va,fa,vb,fb)
            if near and dd<=.2:
                intentional+=1
            elif dd>0:
                contacts.append((k,names[a0],names[b0],dd,bool(near)))
    data={"poses":len(poses),"native_solids":len(new),"different_tessellation_count":sum(not math.isfinite(x) for x in copy),
          "best":best,"contacts":contacts,"adjacent_contacts_within_resolution":intentional}
    p=HERE/"WorkingActiveLimbSweep.json"
    p.write_text(json.dumps(data,indent=1)+"\n")
    print(json.dumps({**data,"contacts":len(contacts)}))


if __name__=="__main__":
    verify()
