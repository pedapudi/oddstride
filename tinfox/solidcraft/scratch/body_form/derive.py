"""Exact swept-envelope numbers from the carrier-frame clouds (relative to each roll axis)."""
import numpy as np, json
ROLL=62.; G=5.25; RY=68.
c=np.load('cloud.npz')
P=c['FL'].astype(float)          # carrier frame, installed coords; roll axis (X, RY, 0)
s=P[:,0]; u=P[:,1]-RY; v=P[:,2]; r=np.hypot(u,v); a=np.degrees(np.arctan2(v,u))
res={}
print('s-bin  r_min  up-ray(theta_w=max a+asin(G/r))+62   low-ray(min a-asin)-62   swept zmax by Y-offset')
for s0 in range(0,300,10):
    k=(s>=s0-5)&(s<s0+5)&(r>20)
    if not k.any(): continue
    rr,aa=r[k],a[k]
    gu=np.degrees(np.arcsin(np.clip(G/rr,0,1)))
    up=np.max(aa+gu)+ROLL; lo=np.min(aa-gu)-ROLL
    # upper reach: under roll, a point (r,a) can reach height r*sin(a') for a' in [a-62,a+62]
    print(f'{s0:4d}  rmin {rr.min():6.1f}  up {up:6.1f}  low {lo:7.1f}')
    res[s0]=dict(rmin=float(rr.min()),up=float(up),lo=float(lo))
json.dump(res,open('derive.json','w'),indent=1)
