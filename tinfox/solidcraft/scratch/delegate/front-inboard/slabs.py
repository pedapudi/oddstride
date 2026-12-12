import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
d=np.load('scratch/delegate/front-inboard/section.npz'); yb,zb,xb=d['yb'],d['zb'],d['xb']
slabs=[(112,132),(132,146),(146,166),(166,178),(178,200),(200,222),(222,250),(250,285)]
fig,axs=plt.subplots(2,4,figsize=(24,12))
cols={}
cm=plt.get_cmap('tab20')
for a,(x0,x1) in zip(axs.flat,slabs):
    l=(xb[:-1]>=x0-4)&(xb[1:]<=x1+4)
    O=d['OCC'][:,:,l].any(2); T=d['TUCK'][:,:,l].any(2)
    a.imshow(O.T,origin='lower',extent=[yb[0],yb[-1],zb[0],zb[-1]],cmap='Greys',alpha=.35,vmin=0,vmax=1.5)
    a.contour((yb[:-1]+yb[1:])/2,(zb[:-1]+zb[1:])/2,T.T.astype(float),[.5],colors='orange')
    for n in d['names']:
        P=d['b_'+n]; k=(P[:,0]>=x0)&(P[:,0]<x1)
        if k.sum()<5: continue
        c=cols.setdefault(n,cm(len(cols)%20)); a.plot(P[k,1],P[k,2],',',color=c)
        a.annotate(n,(np.median(P[k,1]),np.median(P[k,2])),fontsize=6,color=c)
    for s in (1,-1): a.add_patch(plt.Circle((68*s,0),43.5,fill=False,ls='--'))
    a.set_title(f'x {x0}-{x1}'); a.set_aspect('equal'); a.set_xlim(-140,140); a.set_ylim(-90,160); a.grid(alpha=.3)
plt.tight_layout(); plt.savefig('scratch/delegate/front-inboard/slabs.png',dpi=70)
