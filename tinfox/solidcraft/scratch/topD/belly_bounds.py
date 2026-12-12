"""Continuous roll keep-outs clipped to a selected under-motor height band."""
import json
import math
import sys
import numpy as np
import aft_clearance as a
from overhang_bounds import read_parts
from study import HERE, ROOT, BELLY

GAP=2.0
PAD=GAP+2*a.CHORD
RIM=-46.8
PROBES=(94,98,112,132.45,145.45,165.5,176.9,221.9)
LANES=(24,32,38,44,49.25,56,68,82,98,112)

def poses_and_parts():
    kin,poses,env=read_parts()
    for name in ("Stand","Sit","Tuck"):
        q=poses[name]
        yield name,kin,env,{l:(0,q[l+"_hip"],q[l+"_knee"]) for l in kin.legs},math.radians(62)
    rows=json.loads((ROOT/"checks/fastcheck-sweep-asm_lite_p1.json").read_text())["rows"]
    for p in rows:
        if p["motion"] in ("sit","self-right"):
            q={l:kin.clamp(l,kin.sc_values(l,v))[0] for l,v in p["joints_deg"].items()}
            yield f'{p["motion"]} {p["n"]}',kin,env,q,0

def projections(tri,y_axis,roll,bottom,top):
    """Project a support enclosure of each swung triangle onto the XY plane.

    Its transverse triangle lies in an annular sector. Grow the angular
    interval by the exact roll range, then intersect the annulus with the
    specified Z band using r*abs(sin(a)). No angle or placement sampling.
    """
    x=tri[:,:,0]
    yz=tri[:,:,1:].copy()
    yz[:,:,0]-=y_axis
    lo=yz.min(axis=1)
    hi=yz.max(axis=1)
    r0=np.linalg.norm(np.maximum(0,np.maximum(lo,-hi)),axis=1)
    r1=np.linalg.norm(yz,axis=2).max(axis=1)
    th=np.arctan2(yz[:,:,1],yz[:,:,0])
    th0=th[:,0:1]
    th=(th-th0+math.pi)%(2*math.pi)-math.pi+th0
    a0=th.min(axis=1)
    a1=th.max(axis=1)
    full=(a1-a0>=math.pi)|(r0<1e-8)
    low=np.where(full,-3*math.pi,a0-roll)
    high=np.where(full,3*math.pi,a1+roll)
    xlo=x.min(axis=1)
    xhi=x.max(axis=1)
    zlo,zhi=-top,-bottom
    out=[]
    if abs(roll)<1e-12:
        # Clip static triangles against each side of the Z band via
        # transformed native edges. Their original AABBs are already
        # conservative, and no pose interpolation is required here.
        mask=(tri[:,:,2].min(axis=1)<=top)&(tri[:,:,2].max(axis=1)>=bottom)
        return [np.column_stack((xlo[mask],xhi[mask],
                                 lo[mask,0]+y_axis,hi[mask,0]+y_axis))]
    for sign,lim in ((-1,(-math.pi,-math.pi/2)),(1,(-math.pi/2,0))):
        for t in (-2*math.pi,0,2*math.pi):
            p=np.maximum(lim[0],low-t)
            q=np.minimum(lim[1],high-t)
            sel=p<=q
            if not sel.any(): continue
            s0=np.minimum(-np.sin(p[sel]),-np.sin(q[sel]))
            s1=np.maximum(-np.sin(p[sel]),-np.sin(q[sel]))
            rl=np.maximum(r0[sel],zlo/np.maximum(s1,1e-12))
            rh=np.minimum(r1[sel],zhi/np.maximum(s0,1e-12))
            valid=rl<=rh
            if not valid.any(): continue
            rl,rh=rl[valid],rh[valid]
            ym=np.sqrt(np.maximum(0,rl*rl-np.minimum(s1[valid]*rl,zhi)**2))
            yM=np.sqrt(np.maximum(0,rh*rh-np.maximum(s0[valid]*rh,zlo)**2))
            yl,yh=(ym,yM) if sign==1 else (-yM,-ym)
            out.append(np.column_stack((xlo[sel][valid],xhi[sel][valid],
                                        yl+y_axis,yh+y_axis)))
    return out

def in_band(bottom,top,xlo,xhi):
    for label,kin,env,q,roll in poses_and_parts():
        D=kin.deltas(q)
        for name,(o,v,f) in env.items():
            if o in kin.fixed: continue
            mat=D[o]
            p=v@mat[:3,:3].T+mat[:3,3]
            a0=kin.J[kin.occ[o][:2]+"_roll"]["origin"][1]
            sel=(p[:,0][f].max(axis=1)>=xlo-PAD)&(p[:,0][f].min(axis=1)<=xhi+PAD)
            if roll==0:
                sel&=(p[:,2][f].min(axis=1)<=top+PAD)&(p[:,2][f].max(axis=1)>=bottom-PAD)
            if not sel.any(): continue
            blocks=projections(p[f[sel]],a0,roll,bottom-PAD,top+PAD)
            for b in blocks:
                if len(b):
                    yield label,name,b

def report():
    homes={s: {"width":{},"reach":{}} for s in (-1,1)}
    for pose,name,b in in_band(BELLY,RIM,-225,225):
        for s,row in homes.items():
            xl,xh=(b[:,0],b[:,1]) if s>0 else (-b[:,1],-b[:,0])
            near_y=np.maximum(0,np.maximum(b[:,2],-b[:,3]))
            for x0,x1 in zip(PROBES,PROBES[1:]):
                sel=(xl<=x1+PAD)&(xh>=x0-PAD)
                if sel.any():
                    key=f"{x0}..{x1}"
                    r=(float(near_y[sel].min())-PAD,pose,name)
                    row["width"][key]=min(row["width"].get(key,(1e5,)),r)
            for y in LANES:
                sel=(near_y<=y+PAD)&(xh>=94-PAD)
                if sel.any():
                    r=(float(xl[sel].min())-PAD,pose,name)
                    row["reach"][y]=min(row["reach"].get(y,(1e5,)),r)
    p=HERE/"pan_support.json"
    p.write_text(json.dumps(homes,indent=1)+"\n")
    print(p.read_text())

if __name__=="__main__": report()
