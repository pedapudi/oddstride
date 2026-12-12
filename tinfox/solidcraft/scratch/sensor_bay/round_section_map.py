"""Roll-clock thigh supports in the bay's transverse section."""
import json
from math import radians

import numpy as np

from map_e import HERE, states, limb_shapes, thigh_meshes

X0, X1 = -6.05, 115.23
GUARD = 5.10
LEVELS = np.arange(45.,114.)


def main():
    k,refs,limbs=limb_shapes()
    thigh=thigh_meshes(k,limbs)
    q={l:k.sc_values(l,(0,refs['Tuck'][l+'_hip'],refs['Tuck'][l+'_knee'])) for l in k.legs}
    d=k.deltas(q)
    raw=[]
    for name,(o,v,f) in thigh.items():
        t=d[o]
        w=v@t[:3,:3].T+t[:3,3]
        leg=k.occ[o][:2]
        sign=k.side[leg]
        a=np.asarray(k.J[f'{leg}_roll']['origin'])
        keep=(w[:,0]>=X0-GUARD)&(w[:,0]<=X1+GUARD)
        w=w[keep]
        r=np.hypot(w[:,1]-a[1],w[:,2])
        phase=np.arctan2(w[:,2],sign*(w[:,1]-a[1]))
        raw.append((w[:,0],r,phase,name))
    limits={}
    for front_round in (0,18):
        widths=np.full(len(LEVELS),np.inf)
        witness=[None]*len(LEVELS)
        for x,r,phase,name in raw:
            for delta in np.linspace(-62,62,125):
                angle=phase+radians(delta)
                y=68+r*np.cos(angle)
                z=r*np.sin(angle)
                for i,h in enumerate(LEVELS):
                    dz=abs(z-h)
                    dx=np.maximum(0,np.maximum(X0-x,x-X1))
                    s=GUARD**2-dz*dz-dx*dx
                    allowed=(s>=0)&(y>0)
                    if not allowed.any():continue
                    w=y[allowed]-np.sqrt(s[allowed])
                    # The constituent forward plan corner is R18 where the
                    # wall curves in toward the fascia. Its shrinkage at the
                    # obstacle X permits a wider straight middle.
                    u=np.minimum(front_round,np.maximum(0,x[allowed]-(X1-front_round)))
                    w+=front_round-np.sqrt(np.maximum(0,front_round**2-u**2))
                    i0=int(w.argmin())
                    if w[i0]<widths[i]:
                        j=np.flatnonzero(allowed)[i0]
                        widths[i]=w[i0]
                        witness[i]=(name,float(delta),float(x[j]),float(y[j]),float(z[j]),float(r[j]))
        limits[str(front_round)]=dict(rows=[[float(z),float(b),r] for z,b,r in zip(LEVELS,widths,witness)
                                           if np.isfinite(b)])
    (HERE/'round_transverse_map.json').write_text(json.dumps(dict(guard_mm=GUARD,limits=limits),indent=2)+'\n')
    for corner,out in limits.items():
        print(corner,[(z,round(w,2),hit) for z,w,hit in out['rows'] if int(z)%5==0],flush=True)


if __name__=='__main__':
    main()
