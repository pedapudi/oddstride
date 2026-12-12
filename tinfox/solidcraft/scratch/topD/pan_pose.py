"""Mesh check for the belly pan using the saved native leg geometry."""
import json
import math
import sys
import numpy as np
import fcl
import aft_clearance as a
from overhang_bounds import read_parts
from overhang_check import build,cmd,HERE,ROOT

def geometry(v,f):
    m=fcl.BVHModel()
    m.beginModel(len(f),len(v))
    m.addSubModel(np.ascontiguousarray(v),np.ascontiguousarray(f,dtype=np.int32))
    m.endModel()
    return m

def go(name):
    fun,_=a.sources()
    path=HERE/f"{name}Mesh.stl"
    build(name+"Mesh",[cmd("file.export",path=str(path),chord=a.CHORD)],
          HERE/(name+".sc"),keep=False)
    v,f=fun["read_stl"](path)
    span=(v.min(axis=0),v.max(axis=0))
    body=fcl.CollisionObject(geometry(v,f))
    kin,poses,env=read_parts()
    meshes={n:(o,v,v.min(axis=0),v.max(axis=0),geometry(v,f))
            for n,(o,v,f) in env.items() if o not in kin.fixed}
    def check(drives,best):
        d=kin.deltas(drives)
        score=best
        for n,(o,v,lo,hi,m) in meshes.items():
            t=d[o]
            center=(lo+hi)/2
            half=(hi-lo)/2
            new_center=center@t[:3,:3].T+t[:3,3]; h=abs(t[:3,:3])@half
            gap=np.maximum(0,np.maximum(new_center-h-span[1],span[0]-new_center-h))
            if np.linalg.norm(gap)>max(0,score[0]): continue
            other=fcl.CollisionObject(m,fcl.Transform(t[:3,:3],t[:3,3]))
            if fcl.collide(body,other,fcl.CollisionRequest(),fcl.CollisionResult()):
                score=min(score,(0,n))
            else:
                score=min(score,(max(0,fcl.distance(body,other,fcl.DistanceRequest(),fcl.DistanceResult())),n))
        return score
    result={}
    for pose in ("Stand","Tuck","Sit"):
        q=poses[pose]
        label=pose
        result[pose]={}
        for roll in (-62,0,62):
            d={l:(kin.side[l]*roll,q[l+"_hip"],q[l+"_knee"]) for l in kin.legs}
            result[pose][roll]=check(d,(1e5,""))
    rows=json.loads((ROOT/"checks/fastcheck-sweep-asm_lite_p1.json").read_text())["rows"]
    for m in ("sit","self-right"):
        score=(1e5,"","")
        hits=0
        for p in rows:
            if p["motion"]!=m: continue
            d={l:kin.clamp(l,kin.sc_values(l,v))[0] for l,v in p["joints_deg"].items()}
            r=check(d,(1e5,""))
            score=min(score,(*r,p["n"]))
            hits+=r[0]==0
        result[m]={"min":score,"poses_with_interference":hits}
    (HERE/(name+"Pose.json")).write_text(json.dumps(result,indent=1)+"\n")
    print(json.dumps(result,indent=1))

if __name__=="__main__":go(sys.argv[1])
