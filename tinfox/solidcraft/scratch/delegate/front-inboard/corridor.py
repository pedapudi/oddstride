"""Body-fixed corridor between the front roll stacks (HeadCradle excluded), per x slab and z band:
width = gap between the inner faces of the FL and FR roll stacks (motor, housing barrel, retainer; ears and end-frame
web listed separately as they are the structural tie), and what else sits in it."""
import numpy as np
d=np.load('scratch/delegate/front-inboard/section.npz')
STACK=('RollHousing','RollRetainer','FLrollfixed','FRrollfixed','VendorMotorF')
P={n:d['b_'+n] for n in d['names'] if n!='HeadCradle'}
for x0,x1,lab in ((98,132,'behind end frame (roll motors)'),(132,146,'end-frame plate'),(146,166,'housing barrels'),(166,177,'retainers/stop bars'),(177,222,'carrier zone')):
    print(f'x {x0}-{x1} {lab}')
    for z0,z1 in ((-40,-20),(-20,20),(20,44),(44,60),(60,80),(80,100)):
        inner={1:999.,-1:999.}; other=[]
        for n,Q in P.items():
            k=(Q[:,0]>=x0)&(Q[:,0]<x1)&(Q[:,2]>=z0)&(Q[:,2]<z1)
            if k.sum()<3: continue
            if n.startswith(STACK):
                y=Q[k,1]; 
                # barrel: points outside the ear zone (|y|>24.4)
                yb=np.abs(y[np.abs(y)>24.4]) if n.startswith('RollHousing') else np.abs(y)
                if len(yb): s=int(np.sign(np.median(Q[k,1]))); inner[s]=min(inner[s],yb.min())
                if n.startswith('RollHousing') and (np.abs(y)<=24.4).sum()>3: other.append(f'{n} ears |y|>={np.abs(y[np.abs(y)<=24.4]).min():.0f}')
            elif (np.abs(Q[k,1])<60).sum()>3:
                y=Q[k,1][np.abs(Q[k,1])<60]; other.append(f'{n} y {y.min():.0f}..{y.max():.0f}')
        w=inner[1]+inner[-1] if max(inner.values())<999 else None
        print(f'   z {z0:4d}..{z1:4d}: stack gap {w if w is None else round(w,1)} | {"; ".join(other)}')
