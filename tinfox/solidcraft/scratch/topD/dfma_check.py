"""Scope-limited DFMA fit and stock module withdrawal checks."""
import json
import sys

from study import HERE,ROOT,build,cmd
from dfma_views import PART_ORDER

SCENE=HERE/"DfmaSceneStudio.sc"
FAB=("EndFrame","BrakeHat","BrakeClosure","BrakePackBridge","TwinPackReceiver",
     "ServiceRack","CrownWithTail","PrintBay","HeadCradle","ExtendedPan")


def native():
    build("DfmaBodyNames",[cmd("inspect.measure",names_only=True)],SCENE,keep=False,results=True)
    names=[v["name"] for v in json.loads((HERE/"DfmaBodyNames_out.json").read_text())[-1]["bodies"]]
    body=[n for n in names if n.startswith(FAB)]
    circuits=[n for n in names if n.startswith(("DFCore","DFLogic","DFFrontBreakout","DFRearBreakout","DFComputerPower"))]
    mounts=[n for n in names if n.startswith(("RollHousing","RollRetainer","Thigh","Carrier","RS02","InputCrank","Pushrod","Shin"))]
    test=[cmd("inspect.measure",bodies=body),
          cmd("inspect.interference",bodies=body,against=circuits,budget_s=15),
          cmd("inspect.interference",bodies=body,against=mounts,budget_s=15),
          cmd("inspect.interference",bodies=body,budget_s=25)]
    build("DfmaFit",test,SCENE,keep=False,results=True)
    x=json.loads((HERE/"DfmaFit_out.json").read_text())
    for p in x[0]["bodies"]:
        print(p["name"],round(p["mass_g"],1),p["bbox"])
    print("Total",round(sum(b["mass_g"] for b in x[0]["bodies"]),1))
    for label,row in zip(("PCB","Leg","Body"),x[1:]):
        print(label,[(r["a"],r["b"],round(r["volume_mm3"],2)) for r in row["interferences"]], row["unchecked"])

def withdrawal():
    import math
    import numpy as np
    import fcl
    from pan_pose import geometry
    from overhang_bounds import read_parts
    import aft_clearance as a
    fname=HERE/"DfmaWithdrawalBody.stl"
    sources=[v["name"] for v in json.loads((HERE/"DfmaFit_out.json").read_text())[0]["bodies"]
             if not v["name"].startswith("EndFrame")]
    # Check the added body envelope. The unchanged fitted end-frame sleeves
    # keep the stock 1.5 mm axial release action.
    build("DfmaWithdrawalBodyMesh",[cmd("file.export",path=str(fname),bodies=sources,chord=.065)],
          SCENE,keep=False)
    load=a.sources()[0]["read_stl"]
    v,f=load(fname)
    fixed=fcl.CollisionObject(geometry(v,f))
    kin,_,_=read_parts()
    from working_leg_verify import export
    env=export(kin)
    D=kin.deltas({leg:(0,0,0) for leg in kin.legs})
    rows={}
    for leg in kin.legs:
        s=1 if leg.startswith("F") else -1
        y=kin.side[leg]
        vs,fs=[],[]
        offset=0
        for n,(o,v,f) in env.items():
            if not kin.occ[o].startswith(leg+"_"):continue
            # Modules contain the fixed roll parts as well as the moving leg.
            T=D[o]
            w=v@T[:3,:3].T+T[:3,3]
            vs.append(w); fs.append(f+offset); offset+=len(w)
        u=np.concatenate(vs); g=np.concatenate(fs)
        mov=fcl.CollisionObject(geometry(u,g))
        def gap(p):
            mov.setTranslation(p)
            return max(0.,fcl.distance(fixed,mov,fcl.DistanceRequest(),fcl.DistanceResult()))-.13
        results=[]
        for label,start,stop in (("sleeve release",[0,0,0],[1.5*s,0,0]),
                                 ("module withdrawal",[1.5*s,0,0],[1.5*s,225*y,-78.75])):
            a0,p0=np.array(start,float),np.array(stop,float)
            dist=np.linalg.norm(p0-a0)
            ends=[(0.,gap(a0)),(1.,gap(p0))]
            leaf=[(ends[0],ends[1])]
            bound=math.inf
            witness=min(ends,key=lambda u:u[1])
            while leaf:
                left,right=leaf.pop()
                t0,g0=left;t1,g1=right
                gmin=min(g0,g1,(g0+g1-(t1-t0)*dist)/2)
                if witness[1]<0. or gmin>=1. or (t1-t0)*dist<.20:
                    bound=min(bound,gmin)
                    continue
                t=(t0+t1)/2
                p=a0+t*(p0-a0)
                m=(t,gap(p))
                witness=min(witness,m,key=lambda a:a[1])
                leaf.extend(((left,m),(m,right)))
            results.append({"segment":label,"conservative_lower_mm":bound,
                            "smallest_tested_mm":witness[1],"segment_parameter":witness[0]})
        rows[leg]=results
    (HERE/"DfmaWithdrawal.json").write_text(json.dumps(rows,indent=1)+"\n")
    print(rows)

if __name__=="__main__":
    native() if sys.argv[1]=="native" else withdrawal()
