"""Roll-swept support offsets. For a facet with outward normal n(phi) in the station plane
(phi from outboard toward +Z, about the roll axis), the facet line n.p = c clears every leg
point at every roll in [-62, 62] by G when c = min over swept points of n.p - G."""
import numpy as np, json, sys
ROLL=62.; G=5.25; RY=68.
c=np.load('cloud.npz')
P=c['FL'].astype(float); s=P[:,0]; u=P[:,1]-RY; v=P[:,2]
psi=np.radians(np.arange(-180,180,1.))
PH=[-90,-75,-60,-50,-45,-40,-35,-30,-20,-10,0,10,20,30,45,60,75,90]
out={}
print('station  '+' '.join(f'{p:6d}' for p in PH))
for s0 in range(10,310,10):
    k=(s>=s0-5)&(s<s0+5)
    if not k.any(): continue
    m=np.min(np.cos(psi)[:,None]*u[k]+np.sin(psi)[:,None]*v[k],axis=1)   # support-min per direction
    row=[]
    for ph in PH:
        idx=(np.arange(ph-ROLL,ph+ROLL+1)+180).astype(int)%360
        row.append(float(m[idx].min()-G))
    out[s0]=dict(zip(PH,row))
    print(f'{s0:6d}   '+' '.join(f'{x:6.1f}' for x in row))
json.dump(out,open('support.json','w'),indent=1)
