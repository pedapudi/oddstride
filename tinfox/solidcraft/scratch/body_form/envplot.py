import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.ndimage import binary_dilation
d=np.load('envelope.npz'); W=d['W']; X0,Y0,Z0=d['origin']; h=float(d['h'])
ball=np.zeros((5,5,5),bool); c=np.indices((5,5,5))-2; ball[(c**2).sum(0)<=6.9]=True  # ~5 mm guard
Wg=binary_dilation(W,ball)
np.save('Wg.npy',Wg)
ys=Y0+h*(np.arange(W.shape[1])+.5); zs=Z0+h*(np.arange(W.shape[2])+.5); xs=X0+h*(np.arange(W.shape[0])+.5)
st=[-140,-100,0,20,40,50,60,70,80,100,120,140,160,180,200,220,240,260,280,300]
fig,ax=plt.subplots(4,5,figsize=(30,22))
for a,x in zip(ax.flat,st):
    i=int((x-X0)/h); a.imshow(Wg[i].T,origin='lower',extent=(Y0,Y0+h*W.shape[1],Z0,Z0+h*W.shape[2]),cmap='Oranges',vmax=1.6)
    a.imshow(W[i].T,origin='lower',extent=(Y0,Y0+h*W.shape[1],Z0,Z0+h*W.shape[2]),cmap='Reds',alpha=.4)
    for sy in (1,-1): a.add_patch(plt.Circle((sy*68,0),43,fill=False,ec='k'))
    a.add_patch(plt.Rectangle((-97,-46),194,158,fill=False,ec='b',ls='--'))
    a.axhline(112,c='g',ls=':'); a.axhline(-69.06,c='tan')
    a.set_xticks(range(-200,201,20)); a.set_yticks(range(-100,161,20)); a.grid(alpha=.3)
    a.set_title(f'X = {x}'); a.set_xlim(-160,160); a.set_ylim(-100,160)
plt.tight_layout(); plt.savefig('env_sections.png',dpi=55)
# side view: occupancy within |Y|<=yb, and plan view
fig,ax=plt.subplots(3,1,figsize=(22,22))
for a,yb in zip(ax[:2],(60,100)):
    j=np.abs(ys)<=yb; a.imshow(Wg[:,j,:].any(1).T,origin='lower',extent=(X0,X0+h*W.shape[0],Z0,Z0+h*W.shape[2]),cmap='Oranges',vmax=1.6)
    a.set_title(f'side: any leg within |Y|<={yb}'); a.grid(alpha=.3); a.set_xticks(range(-340,341,20))
k=(zs>40)&(zs<112); ax[2].imshow(Wg[:,:,k].any(2).T,origin='lower',extent=(X0,X0+h*W.shape[0],Y0,Y0+h*W.shape[1]),cmap='Oranges',vmax=1.6)
ax[2].set_title('plan: any leg at Z 40..112'); ax[2].grid(alpha=.3); ax[2].set_xticks(range(-340,341,20))
plt.tight_layout(); plt.savefig('env_side_plan.png',dpi=50)
