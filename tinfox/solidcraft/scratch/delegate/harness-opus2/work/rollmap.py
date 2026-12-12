"""Developed occupancy about the roll axis: min radius of body-fixed parts and of the roll-moving carrier
(carrier frame) per (alpha, s) bin; alpha from outboard (+u) toward up (+v)."""
import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
from loop import *
activate()
import trimesh
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
leg=sys.argv[1]
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
o,ax,u,v=roll_clock_axis(leg)
sx,sy=LEGS[leg]
def pts(name):
    oid,V,F=w[name]; m=trimesh.Trimesh(V,F,process=False)
    P,_=trimesh.sample.sample_surface_even(m,60000) if m.area>0 else (V,None)
    return np.vstack([V,P])
groups={'fixed':[],'carrier':[]}
car={'FL':'Carrier','FR':'Carrier (2)','RL':'Carrier (3)','RR':'Carrier (4)'}[leg]
cid=w[car][0]
for n,(oid,V,F) in w.items():
    if oid==0: groups['fixed'].append(n)
    elif oid==cid or (n.startswith('Mate'+leg+'Hip')) or n=='VendorMotor'+leg+'Hip': groups['carrier'].append(n)
sb=np.arange(60,240,2.); ab=np.arange(-180,181,4.)
fig,axs=plt.subplots(2,1,figsize=(12,10))
for k,(g,names) in enumerate(groups.items()):
    M=np.full((len(ab)-1,len(sb)-1),np.nan); lab=np.empty(M.shape,object)
    for n in names:
        P=pts(n); d=P-o; S=d@ax; Rr=np.hypot(d@u,d@v); A=np.degrees(np.arctan2(d@v,d@u))
        k2=(S>=sb[0])&(S<sb[-1])&(Rr<100)&(A<ab[-1])
        if not k2.any(): continue
        i=np.digitize(A[k2],ab)-1; j=np.digitize(S[k2],sb)-1
        for ii,jj,rr in zip(i,j,Rr[k2]):
            if np.isnan(M[ii,jj]) or rr<M[ii,jj]: M[ii,jj]=rr; lab[ii,jj]=n
    np.save(f'scratch/delegate/harness-opus2/work/rollmap_{leg}_{g}.npy',M)
    im=axs[k].imshow(M,origin='lower',extent=[sb[0],sb[-1],ab[0],ab[-1]],aspect='auto',vmin=20,vmax=100,cmap='viridis')
    axs[k].set_title(f'{leg} {g}: min r'); axs[k].set_xlabel('s'); axs[k].set_ylabel('alpha'); plt.colorbar(im,ax=axs[k])
    # annotate dominant part names
    seen={}
    for ii in range(M.shape[0]):
        for jj in range(M.shape[1]):
            if lab[ii,jj] and lab[ii,jj] not in seen: seen[lab[ii,jj]]=(sb[jj],ab[ii])
    for n,(s_,a_) in seen.items(): axs[k].annotate(n,(s_,a_),fontsize=6,color='w')
for s in route.static(kin):
    if s.leg==leg and ('Roll' in s.start or 'Roll' in s.end):
        p=station_samples(s.sections); d=p-o
        for a_ in axs: a_.plot(d@ax,np.degrees(np.arctan2(d@v,d@u)),'r-',lw=1)
p=station_samples(route.roll(leg,(0,30,-60)).sections); d=p-o
for a_ in axs: a_.plot(d@ax,np.degrees(np.arctan2(d@v,d@u)),'m-',lw=2)
plt.tight_layout(); plt.savefig(f'scratch/delegate/harness-opus2/work/rollmap_{leg}.png',dpi=90)
