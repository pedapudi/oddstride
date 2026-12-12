"""Plot a clearance field: one panel per axial station, angle (x) vs radius (y); colour = min clearance."""
import sys,numpy as np,matplotlib
matplotlib.use('Agg');import matplotlib.pyplot as plt
f=np.load(sys.argv[1]);B=f['best'];rr,aa,ss=f['rr'],f['aa'],f['ss']
step=int(sys.argv[2]) if len(sys.argv)>2 else 2
thr=float(sys.argv[3]) if len(sys.argv)>3 else 4.84
idx=list(range(0,len(ss),step));n=len(idx);c=4;r=(n+c-1)//c
fig,axs=plt.subplots(r,c,figsize=(4.5*c,3*r),squeeze=False)
for ax,k in zip(axs.ravel(),idx):
    Z=np.clip(B[:,:,k],-5,15)
    ax.pcolormesh(aa,rr,Z,cmap='RdYlGn',vmin=-5,vmax=15,shading='nearest')
    ax.contour(aa,rr,B[:,:,k],levels=[thr],colors='k',linewidths=.8)
    ax.set_title(f's={ss[k]:.0f}',fontsize=9);ax.tick_params(labelsize=7)
fig.suptitle(sys.argv[1]+f'  contour = {thr} mm (angle from outboard horizontal toward +Z, radius)')
fig.tight_layout();fig.savefig(sys.argv[1].replace('.npz','.png'),dpi=60)
