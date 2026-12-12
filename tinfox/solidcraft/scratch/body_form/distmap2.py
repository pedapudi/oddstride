import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from sweptdist import swept
RY=78.
st=[-140,-120,0,15,30,45,60,75,90,110,130,145,160,180,200,220,240,260,270,280,290,300]
Y=np.arange(0,151,1.5); Z=np.arange(-80,141,1.5); YY,ZZ=np.meshgrid(Y,Z)
fig,ax=plt.subplots(4,6,figsize=(36,30)); D={}
cm=ListedColormap(['#b2182b','#f4a582','#fddbc7','white'])
for a,x in zip(ax.flat,st):
    P=np.c_[np.full(YY.size,x),YY.ravel(),ZZ.ravel()]
    legs=('RL',) if x<0 else ('FL',)
    d=swept(P,ry=RY,legs=legs).reshape(YY.shape); D[str(x)]=d
    a.contourf(YY,ZZ,d,levels=[-1,2,5.25,10,1e9],colors=['#b2182b','#f4a582','#fddbc7','white'])
    a.add_patch(plt.Circle((RY,0),43,fill=False,ec='k',ls='--'))
    a.axhline(112,c='g',ls=':'); a.axhline(-69.06,c='tan'); a.axhline(121.29,c='b',ls=':')
    a.set_aspect('equal'); a.grid(alpha=.4); a.set_title(f'X={x}  red<2  orange<5.25  pink<10 mm')
    a.set_xticks(range(0,151,10)); a.set_yticks(range(-80,141,10))
plt.tight_layout(); plt.savefig('distmap2.png',dpi=45)
np.savez_compressed('distmap2.npz',Y=Y,Z=Z,**D)
