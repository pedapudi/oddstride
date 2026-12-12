"""Body-frame envelope of the front legs under continuous roll: carrier-frame occupancy
(polar, all postures in the 701 states) swept through the full roll range +-62 deg."""
import numpy as np
from scipy.ndimage import binary_dilation
d=np.load('envelope.npz'); W=d['W']; X0,Y0,Z0=d['origin']; h=float(d['h'])
ROLL=62
S=np.zeros_like(W)
ys=Y0+h*(np.arange(W.shape[1])+.5); zs=Z0+h*(np.arange(W.shape[2])+.5)
YY,ZZ=np.meshgrid(ys,zs,indexing='ij')
nb=int(ROLL/2)
for leg,sy in (('FL',1),('FR',-1)):
    P=d['P'+leg]                                   # (s/2, (alpha+180)/2, r/2)
    # angular sweep: occupied if any bin within +-62 deg is occupied (circular)
    Pw=np.zeros_like(P)
    for k in range(-nb,nb+1): Pw|=np.roll(P,k,axis=1)
    u=sy*YY-68; v=ZZ; r=np.hypot(u,v); a=np.degrees(np.arctan2(v,u))
    ia=np.clip(((a+180)/2).astype(int),0,179); ir=(r/2).astype(int); ok=ir<P.shape[2]; ir=np.clip(ir,0,P.shape[2]-1)
    for i in range(P.shape[0]):
        x=2*i+1; ix=int((x-X0)/h)
        S[ix]|=ok&Pw[i][ia,ir]
np.save('S.npy',S)
ball=np.zeros((5,5,5),bool); c=np.indices((5,5,5))-2; ball[(c**2).sum(0)<=6.9]=True
Sg=binary_dilation(S|W,ball); np.save('Sg.npy',Sg)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
st=[20,30,40,50,60,70,80,100,120,140,160,180,200,220,240,250,260,270,280,300]
fig,ax=plt.subplots(4,5,figsize=(30,22))
ext=(Y0,Y0+h*W.shape[1],Z0,Z0+h*W.shape[2])
for a_,x in zip(ax.flat,st):
    i=int((x-X0)/h)
    a_.imshow(Sg[i].T,origin='lower',extent=ext,cmap='Oranges',vmax=1.6)
    a_.imshow(np.ma.masked_where(~W[i].T,W[i].T),origin='lower',extent=ext,cmap='Reds',vmin=0,vmax=1.2,alpha=.8)
    for s_ in (1,-1): a_.add_patch(plt.Circle((s_*68,0),44,fill=False,ec='k'))
    a_.axhline(112,c='g',ls=':'); a_.axhline(-69.06,c='tan'); a_.axhline(121.29,c='b',ls=':')
    a_.set_xticks(range(-160,161,20)); a_.set_yticks(range(-100,161,20)); a_.grid(alpha=.35)
    a_.set_title(f'X = {x}  (light: roll-swept + 5 mm guard, red: sampled poses)'); a_.set_xlim(-160,160); a_.set_ylim(-100,160)
plt.tight_layout(); plt.savefig('swept_sections.png',dpi=55)
