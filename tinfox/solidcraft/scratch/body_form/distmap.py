import numpy as np, json, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sweptdist import swept
RY=78.
st=[20,40,60,80,100,120,140,170,200,230,260,280]
Y=np.arange(-2,150,2.); Z=np.arange(-80,140,2.); YY,ZZ=np.meshgrid(Y,Z)
fig,ax=plt.subplots(3,4,figsize=(28,21)); D={}
boxes=[('lower board',2,93,0,34.5,-52.8,-31.2),('core',-75.5,54.5,0,58,1,21.6),('logic',-53,57,0,56,23.5,44.1),
       ('rack',-78,64,0,73,-5.5,104),('power',6.6,33.2,0,71,32.2,108.2),('spine',-132,132,0,25,-29.5,-5.5)]
for a,x in zip(ax.flat,st):
    P=np.c_[np.full(YY.size,x),YY.ravel(),ZZ.ravel()]
    d=swept(P,ry=RY,legs=('FL',)).reshape(YY.shape); D[x]=d.tolist()
    cs=a.contourf(YY,ZZ,np.minimum(d,30),levels=[0,2,5.25,10,20,30],cmap='RdYlGn')
    a.contour(YY,ZZ,d,levels=[2,5.25],colors=['k','b'],linewidths=1)
    a.add_patch(plt.Circle((RY,0),43,fill=False,ec='k',ls='--'))
    for n,x0,x1,y0,y1,z0,z1 in boxes:
        if x0<=x<=x1: a.add_patch(plt.Rectangle((y0,z0),y1-y0,z1-z0,fill=False,ec='m'))
    a.axhline(112,c='g',ls=':'); a.axhline(-69.06,c='tan'); a.axhline(121.29,c='b',ls=':')
    a.set_aspect('equal'); a.grid(alpha=.3); a.set_title(f'X={x}: swept distance to FL (black 2 mm, blue 5.25 mm)')
    a.set_xticks(range(0,151,10)); a.set_yticks(range(-80,141,10))
plt.tight_layout(); plt.savefig('distmap.png',dpi=50)
np.savez_compressed('distmap.npz',**{str(k):np.array(v) for k,v in D.items()},Y=Y,Z=Z)
