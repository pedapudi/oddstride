"""Forward support for the rounded section's lower end cap."""
import json
import numpy as np

from check import CHORD
from map_e import limb_shapes, thigh_meshes
from round_bay import BASE, DEST, E_WALL, FACE_R, MAX_WIDTH, SIDE, SIDE_R


def candidates(p, level, guard):
    zdist=abs(p[:,2]-level)
    rho=np.sqrt(np.maximum(0,guard**2-zdist**2))
    width=SIDE[0]+np.sqrt(SIDE_R**2-(level-SIDE[1])**2)
    y=np.abs(p[:,1]); x=p[:,0]
    cy=MAX_WIDTH-FACE_R; cx=E_WALL-FACE_R
    valid=(zdist<guard)&(y<width+rho)
    x,y,rho=x[valid],y[valid],rho[valid]
    p=p[valid]
    if len(p)==0:return None
    ya=np.minimum(y,width)
    xa=x-np.sqrt(np.maximum(0,rho**2-(y-ya)**2))
    rim=cx+np.sqrt(FACE_R**2-np.maximum(0,ya-cy)**2)
    result=np.where(xa<=rim,xa,np.inf)
    # When a leftmost point is outside the rounded front, the first possible
    # contact lies on the circle/corner intersection or on the strip edge.
    dx=x-cx; dy=y-cy; dist=np.hypot(dx,dy)
    good=(dist>np.abs(rho-FACE_R))&(dist<rho+FACE_R)&(dist>1.e-9)
    dr=np.maximum(dist,1.e-9)
    mid=(FACE_R**2-rho**2+dr**2)/(2*dr)
    h=np.sqrt(np.maximum(0,FACE_R**2-mid**2))
    for sign in (-1,1):
        ix=cx+(mid*dx-sign*h*dy)/dr
        iy=cy+(mid*dy+sign*h*dx)/dr
        possible=good&(ix>=cx)&(iy>=cy)&(iy<=width)
        result=np.minimum(result,np.where(possible,ix,np.inf))
    i=result.argmin()
    return (float(result[i]),p[i].tolist()) if np.isfinite(result[i]) else None


def run():
    k,refs,limbs=limb_shapes()
    pts=[]
    for angle in (59.,60.,61.,62.):
        q={l:k.sc_values(l,(angle,refs['Tuck'][l+'_hip'],refs['Tuck'][l+'_knee'])) for l in k.legs}
        D=k.deltas(q)
        for o,v,f in thigh_meshes(k,limbs).values():
            t=D[o]; w=v@t[:3,:3].T+t[:3,3]
            a=w[f]
            m=(a[:,:,0].min(1)<121)&(a[:,:,0].max(1)>70)&(a[:,:,2].max(1)>42)&(a[:,:,2].min(1)<80)
            a=a[m]
            if len(a):
                pts.extend([a.reshape(-1,3),a.mean(1),((a+np.roll(a,1,axis=1))/2).reshape(-1,3)])
    points=np.vstack(pts)
    result={}
    for z in np.arange(BASE,77.,1.):
        value=candidates(points,z,5.15)
        if value:result[round(z,2)]=value
    print(json.dumps(result,indent=2),flush=True)
    (DEST/'toe_limits.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':run()
