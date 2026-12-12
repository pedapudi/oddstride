import sys, numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
leg=sys.argv[1]; d=np.load(f'scratch/delegate/harness-opus2/work/rollspace_{leg}.npz')
sb,ab=d['sb'],d['ab']
fig,axs=plt.subplots(5,1,figsize=(12,20))
for a_,k,vm in zip(axs,('core','obst','legW','core_c','legC'),((20,80),(20,110),(20,110),(20,80),(20,110))):
    im=a_.imshow(d[k],origin='lower',extent=[sb[0],sb[-1],ab[0],ab[-1]],aspect='auto',vmin=vm[0],vmax=vm[1],cmap='turbo')
    a_.set_title(f'{leg} {k}'); plt.colorbar(im,ax=a_); a_.grid(True,alpha=.4); a_.set_xticks(np.arange(60,251,10))
plt.tight_layout(); plt.savefig(f'scratch/delegate/harness-opus2/work/rollspace_{leg}.png',dpi=70)
