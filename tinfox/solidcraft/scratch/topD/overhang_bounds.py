"""Derive the aft stop from projected native leg envelopes."""
import json
import math
from pathlib import Path
import sys
import numpy as np
import aft_clearance as a
from study import HERE, ROOT, PACK_BASE, PACK_TOP, PACK_Y, SADDLE, build, cmd

PITCH_MARGIN=3.0
PAD=PITCH_MARGIN+a.CHORD
BEFORE=-60.9
# Each role includes its own fixed offset from pack centre. Cushion the
# apertures in Y/Z and take only contributing triangle X support.
TRAVEL=135
RAIL_HALF=32.5
Y_HALF=43.2

def front_geometry():
    cl=json.loads((HERE/"AftKinematics_out.json").read_text())[0]
    commands=[]; table=[]
    for part in cl["components"]:
        for o in part["occurrences"]:
            if o["parent"] or not o["name"].startswith(("FL_","FR_")) or o["name"].endswith("rollfixed"):
                continue
            for n in part["bodies"]:
                path=HERE/f"front_native_{len(table)}.stl"
                commands.append(cmd("file.export",path=str(path),bodies=[n],chord=a.CHORD))
                table.append([n,o["id"],str(path)])
    build("OverhangFrontMesh",commands,a.SOURCE,keep=False)
    (HERE/"OverhangFront.json").write_text(json.dumps(table,indent=1)+"\n")

def read_parts():
    f,pp=a.sources()
    s=json.loads((HERE/"AftScene.json").read_text())
    kin=f["Kin"](s)
    env={}
    for i,(occ,names) in enumerate(s["bodies"].items()):
        for j,n in enumerate(names):
            u,v=f["read_stl"](a.PARTS_DIR/f"{i}_{j}.stl")
            env[n]=int(occ),u,v
    extra=json.loads((HERE/"OverhangFront.json").read_text())
    for n,o,path in extra:
        u,v=f["read_stl"](Path(path))
        env[n]=o,u,v
    return kin,pp,env

def roles():
    for s in (-1,1):
        y=s*PACK_Y
        for name,x0,x1,w,z0,z1 in (
                ("Case",-67.3,67.3,43.2,PACK_BASE,PACK_TOP),
                ("Rail",-34,33,24,SADDLE,PACK_BASE),
                # The integral platform has a continuous crossbar. The rail
                # ways sit on top of this 3 mm bridge above the motors.
                ("Deck",-38,31,82,44.5,47.525),
                ("Lead",26,56,8,SADDLE-12,SADDLE+2)):
            if name=="Deck" and s==1:
                continue
            base_y=0 if name=="Deck" else y
            yield f"{name} {s}",np.array([[x0,base_y-w,z0],[x1,base_y+w,z1]])

def section_support(lo,hi,box,ranges):
    """Y/Z projection makes forbidden longitudinal intervals in the centre datum."""
    mask=np.all((hi[:,1:]>=box[0,1:]-PAD)&(lo[:,1:]<=box[1,1:]+PAD),axis=1)
    if mask.any():
        v=np.column_stack((lo[mask,0]-box[1,0]-PAD,hi[mask,0]-box[0,0]+PAD))
        ranges.append((float(v[:,0].min()),float(v[:,1].max())))

def support_by_pose():
    kin,pp,env=read_parts()
    zones=dict(roles())
    cached=[r for r in json.loads((ROOT/"checks/fastcheck-sweep-asm_lite_p1.json").read_text())["rows"]
            if r["motion"] in ("sit","self-right")]
    check=[]
    for label in ("Stand","Tuck","Sit"):
        q=pp[label]
        check.append((label,{l:(0,q[l+"_hip"],q[l+"_knee"]) for l in kin.legs},True))
    for row in cached:
        check.append((f"{row['motion']} {row['n']}:{row['phase']}",
                      {l:kin.clamp(l,kin.sc_values(l,q))[0] for l,q in row["joints_deg"].items()},False))
    ranges=[]
    # The first interval that can block the aft shift is determined directly
    # from triangle support, without fitting or enumerating placements.
    for label,q,full_roll in check:
        D=kin.deltas(q)
        for name,(o,v,f) in env.items():
            if o in kin.fixed: continue
            # Use the full guard region only above the deck, between the
            # in-use position and the most aft possible movable-leg bound.
            mat=D[o]
            p=v@mat[:3,:3].T+mat[:3,3]
            if (p[:,0].min()>BEFORE+68+PAD or p[:,0].max()<-300 or
                    (not full_roll and p[:,2].max()<SADDLE-12-PAD)): continue
            if full_roll:
                a0=kin.J[kin.occ[o][:2]+"_roll"]["origin"][1]
                low,high=a.part_bounds(p,a0,-math.radians(62),math.radians(62))
            else:
                low=high=p
            # Convention: aggregate each part's contribution per role;
            # split a Y/Z projection only where the X intervals are disjoint.
            lob=low[f].min(axis=1); hib=high[f].max(axis=1)
            for zone,box in zones.items():
                block=[]
                section_support(lob,hib,box,block)
                for x0,x1 in block:
                    if x0<=BEFORE+PAD and x1>=-170:
                        ranges.append({"from":x0,"to":x1,"pose":label,"part":name,"role":zone})
    overlap=[r for r in ranges if r["from"]<=BEFORE<=r["to"]]
    bounds=sorted((r for r in ranges if r["to"]<BEFORE),key=lambda r:-r["to"])
    data={"before":BEFORE,"overlap_at_before":overlap,"stop_candidates":bounds[:20],
          "poses_screened":len(cached)}
    (HERE/"overhang_stop.json").write_text(json.dumps(data,indent=1)+"\n")
    print(json.dumps({"before":BEFORE,"overlap_at_before":overlap[:10],"stop_candidates":bounds[:5]},indent=1))

if __name__=="__main__":
    if len(sys.argv)>1:
        front_geometry()
    support_by_pose()
