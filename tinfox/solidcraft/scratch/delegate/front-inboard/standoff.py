"""Support standoff along each lane at standing: surface gap from the lane to the nearest part of the frame that must
carry it (fixed lane: body incl. N2b nose; moving lane: FL carrier-fixed parts), at d = 10, fold R70 e13.35 sF185 B0 142 g-1."""
import sys, json; sys.path.insert(0,'scratch/delegate/harness-opus2/work'); sys.path.insert(0,'scratch/delegate/front-inboard')
from loop import *
activate()
import trimesh
from scipy.spatial import cKDTree
from foldgeo import fold
P=dict(R=70,e=13.35,sF=185,g=-1,B0=142); dw=10; h=3.61
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
F=fold(P,0.,dw,1,n=40)
cid=w['Carrier'][0]
def S(V,F_,c=40000): return trimesh.sample.sample_surface(trimesh.Trimesh(V,F_,process=False),c)[0]
car=np.vstack([S(V,Fc) for n,(o,V,Fc) in w.items() if o==cid])+[0,dw,0]
bodyP=[]
for n,(o,V,Fc) in w.items():
    if o==0 and V[:,0].max()>150 and not n.startswith(('HeadCradle','LidarPuck','PrintBay')):
        Q=S(V,Fc); y=Q[:,1]
        if n=='EndFrame': y=y+dw*np.clip(y/25.,-1,1)
        elif n.startswith(('RollHousing','RollRetainer','FLrollfixed','FRrollfixed','VendorMotorF')): y=y+np.sign(np.median(y))*dw
        Q[:,1]=y; bodyP.append((n,Q))
bodyP.append(('Nose',trimesh.sample.sample_surface(trimesh.load('scratch/delegate/front-inboard/nose.stl'),300000)[0]))
for lane,X in (('moving',F['moving']),):
    d,_=cKDTree(car).query(X); print(lane,'to carrier: min %.1f max %.1f mm'%(d.min()-h,d.max()-h)); print('   per point',np.round(d-h,1).tolist())
X=F['fixed']; best=np.full(len(X),1e9); who=['']*len(X)
for n,Q in bodyP:
    d,_=cKDTree(Q).query(X)
    for i in range(len(X)):
        if d[i]<best[i]: best[i]=d[i]; who[i]=n
print('fixed to body: min %.1f max %.1f'%(best.min()-h,best.max()-h)); print('   per point',[(round(float(b-h),1),n_) for b,n_ in zip(best,who)][::4])
print('fixed lane alpha span pts y,z:',np.round(X[[0,-1]],1).tolist(),' moving:',np.round(F['moving'][[0,-1]],1).tolist())
