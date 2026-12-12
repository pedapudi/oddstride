import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.ndimage import binary_dilation
W='/home/sunil/git/oddstride/tinfox/solidcraft/scratch/delegate/harness-opus2/work/'
Y=np.arange(-160,161,2.); Z=np.arange(-80,161,2.); YY,ZZ=np.meshgrid(Y,Z)
D={}
for leg in ['FL','RL']:
    d=np.load(W+f'rollspace_{leg}.npz'); occ=d['occ_legW']|d['occ_fixed']*0
    # dilate: 3 r-bins (6 mm) and 1 s-bin each way, 1 alpha bin (4 deg)
    occ=binary_dilation(occ,structure=np.ones((3,5,7),bool))
    D[leg]=(d['ab'],d['sb'],d['rb'],occ)
def blocked(leg,s):
    ab,sb,rb,occ=D[leg]; j=np.clip(np.digitize(s,sb)-1,0,occ.shape[1]-1); b=np.zeros(YY.shape,bool)
    for sy in (1,-1):
        u=YY*sy-68; v=ZZ; r=np.hypot(u,v); a=np.degrees(np.arctan2(v,u))
        i=np.clip(np.digitize(a,ab)-1,0,occ.shape[0]-1); k=np.digitize(r,rb)-1
        inr=(k>=0)&(k<occ.shape[2]); kk=np.clip(k,0,occ.shape[2]-1)
        b|= inr & occ[i,j,kk]
    return b
fig,ax=plt.subplots(2,6,figsize=(27,10))
for row,leg in enumerate(['FL','RL']):
    for c,s in enumerate([80,110,140,170,200,240]):
        a=ax[row,c]; b=blocked(leg,s)
        a.contourf(YY,ZZ,b.astype(float),levels=[0.5,1.5],colors=['#d9622b'])
        for sy in (1,-1): a.add_patch(plt.Circle((sy*68,0),43,fill=False,ec='k',lw=1)); a.plot([sy*68],[0],'k+')
        a.axhline(-69.06,c='tan',lw=2); a.axhline(112,c='gray',ls=':',lw=1)
        a.add_patch(plt.Rectangle((-97,-46),194,158,fill=False,ec='b',lw=1,ls='--'))
        a.set_title(f"{'FRONT' if leg=='FL' else 'REAR'}  |X| = {s} mm"); a.set_aspect('equal'); a.set_xlim(-160,160); a.set_ylim(-80,160)
fig.suptitle("Orange: everywhere either leg of the pair ever reaches at that station (701 poses incl. both tucks, ~6 mm guard). White = room for the body. Circles: roll housings R43 on the roll axes (Y ±68, Z 0). Blue dashed: today's body box ±97, Z -46..112. Tan: floor Z -69. End frames at |X| 132-145; hip pitch axes at |X| 222.",fontsize=11)
plt.tight_layout(); plt.savefig('/home/sunil/git/oddstride/tinfox/solidcraft/renders/body_envelope_sections.png',dpi=80)
