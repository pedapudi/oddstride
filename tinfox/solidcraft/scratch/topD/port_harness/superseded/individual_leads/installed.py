"""Collision geometry for all body occurrences in the installed private scene."""
import json
import fcl
import numpy as np
from functools import lru_cache
from port_layout import *
import aft_clearance as aft
from working_leg_verify import export
from working_sweep import shape
from terminal_verify import frame_id

BOX_F=np.array(((0,1,3),(0,3,2),(4,7,5),(4,6,7),(0,4,5),(0,5,1),
                (2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)),dtype=np.int32)

@lru_cache(None)
def installation():
    source,pp=aft.sources()
    kin=source["Kin"](json.loads((HERE/"AftScene.json").read_text()))
    load=source["read_stl"]
    limbs=export(kin)
    obs={}
    covered=set()
    for c in read(HERE/"TerminalAsRoutedCheckObstacles.json"):
        names=c["params"]["bodies"]
        covered.update(names)
        # Keep boards as individual solids, so the mating header is the
        # only exception at the end of a logic-board cable.
        if names[0].startswith("DF") and len(names)>1:continue
        obs[names[0]]=(0,*load(c["params"]["path"]))
    for n,(o,v,f) in limbs.items():
        covered.add(n)
        if n.startswith("RS02") or n in obs:continue
        leg=kin.occ[o][:2]; role="Hip" if n.startswith("Carrier") else "Knee" if n.startswith("ThighInner") else None
        if role:
            frame=placed_frame(leg,role)
            v,f=load(DIR/(leg+role+"Support.stl"))
            v=v@frame[:3,:3].T+frame[:3,3]
        obs[n]=(0 if o in kin.fixed else o,v,f)
    all_names=[b["name"] for b in json.loads((HERE/"TerminalAsRoutedCheckNames_out.json").read_text())[-1]["bodies"]]
    extras=[n for n in all_names if n not in covered or n.startswith("DF")]
    recipes=[]
    for i,n in enumerate(extras):
        dest=DIR/f"InstalledItem{i}.stl"
        if not dest.exists():recipes.append(cmd("file.export",path=str(dest),bodies=[n],chord=.045))
    if recipes:make("InstalledOtherBodies",recipes,HERE/"TerminalInstalled.sc",keep=False)
    for i,n in enumerate(extras):obs[n]=(0,*load(DIR/f"InstalledItem{i}.stl"))
    v,f=load(HERE/"TerminalVendor.stl")
    for label,(group,r,shift,ports) in layout().items():
        o=frame_id(kin,label[:2],group)
        obs["VendorMotor"+label]=(o,v@r.T+shift,f)
        for i,p in enumerate(ports):
            obs["Mate"+label+str(i+1)]=(o,bounds(p,0.,MATE_DEPTH,MATE_WIDTH,MATE_THICKNESS),BOX_F)
    from hardware import mounted_hardware
    obs.update(mounted_hardware(kin,load))
    frame=placed_frame("FR","Roll")
    for n,(o,v,f) in limbs.items():
        if not kin.occ[o].startswith("FR_rollfixed"):continue
        if n.startswith("RollHousing"):
            vv,ff=load(DIR/"FRRollHousing.stl")
            obs[n]=(0,vv@frame[:3,:3].T+frame[:3,3],ff)
        if n.startswith("RollRetainer"):
            rot=turn_x(face_clock(layout(False)["FRRoll"][3]))
            obs[n]=(0,(v-frame[:3,3])@rot.T+frame[:3,3],f)
    named={"ExtendedPan":"PortPan","CrownWithTail":"PortCrown","ServiceRack":"PortRack"}
    if (DIR/"PortBayClear.stl").exists():named["PrintBay"]="PortBay"
    seal_names=["ExtendedPan (2)","ExtendedPan (2) (2)"]+[f"ExtendedPan ({i})" for i in range(3,9)]
    named.update(dict(zip(seal_names,[leg+half+"Gland" for leg in LEGS for half in ("Top","Bottom")])))
    named.update({n:n for n in obs if n.startswith("Fixed")})
    for n,stem in named.items():
        if (DIR/(stem+"Clear.stl")).exists():stem+="Clear"
        obs[n]=(0,*load(DIR/(stem+".stl")))
    if (DIR/"PortLink.stl").exists():obs["PdnLinkFixed"]=(0,*load(DIR/"PortLink.stl"))
    return kin,pp,obs

def service():
    kin,_,obs=installation()
    walls={n:(v.min(0),v.max(0),shape(v,f)) for n,(o,v,f) in obs.items()}
    result={}
    for label,(_,_,_,ports) in layout().items():
        for i,p in enumerate(ports):
            key=label+str(i+1)
            found=[]
            for desc,t0,t1,w,h in toolboxes(p):
                v=bounds(p,t0,t1,w,h);lo,hi=v.min(0),v.max(0)
                probe=fcl.CollisionObject(fcl.Box(t1-t0,w,h),fcl.Transform(
                    np.column_stack((p.outward,p.tangent,p.axial)), v.mean(0)))
                for n,(a,b,obj) in walls.items():
                    if n=="Mate"+key or (n=="VendorMotor"+label and desc=="plug stroke"):continue
                    if np.linalg.norm(np.maximum(0,np.maximum(lo-b,a-hi)))>10.: continue
                    d=fcl.distance(probe,obj,fcl.DistanceRequest(),fcl.DistanceResult())
                    found.append((round(max(0.,d-.045),4),n,desc))
            result[key]=sorted(found)[:5]
    (DIR/"service.json").write_text(json.dumps(result,indent=1))
    for key,rr in result.items(): print(key,rr[:2])

if __name__=="__main__":service()
