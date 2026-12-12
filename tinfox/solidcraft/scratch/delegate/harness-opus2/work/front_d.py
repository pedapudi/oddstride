"""(d) side gains: min gap between the FL leg (all 701 configurations) and centre body parts (not the front group:
end frame, head, roll stack), as is and with the front group 20 mm forward; riser corridor length."""
import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
import loop; loop.activate()
from loop import *
from verify import EYE
import trimesh
from scipy.spatial import cKDTree
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
FRONT=('EndFrame','HeadCradle','SensorFascia','SensorBezel','Cam','RollHousing','RollRetainer','Brg','VendorMotorFLRoll','FixedFLRoll','BootFLRoll','MateFLRoll')
def samp(n,c):
    o,V,F=w[n]; S,_=trimesh.sample.sample_surface(trimesh.Trimesh(V,F,process=False),c); return np.vstack([V[::max(1,len(V)//c)],S])
centre=[n for n,(o,V,F) in w.items() if o==0 and not (n.startswith(FRONT) and np.median(V[:,0])>0) and not n.startswith(('Mate','Fixed','Boot'))]
CP=np.vstack([samp(n,20000) for n in centre]); lab=np.concatenate([[n]*len(samp(n,20000)) for n in centre]) if False else None
names=[]; 
for n in centre:
    names+= [n]*0
tree0=cKDTree(CP); tree20=cKDTree(CP-[20.,0,0])
cid=w['Carrier'][0]
legn=[n for n,(o,V,F) in w.items() if o!=0 and np.median(V[:,0])>0 and np.median(V[:,1])>0]
L={n:samp(n,3000) for n in legn}
best={0:(1e9,None),20:(1e9,None)}
for k_,(labp,q) in enumerate(poses(kin,refs,True)):
    if not (isinstance(labp,str) or k_%7==0): continue
    D=kin.deltas(q)
    P=np.vstack([L[n]@D.get(w[n][0],EYE)[:3,:3].T+D.get(w[n][0],EYE)[:3,3] for n in legn])
    for k,t in ((0,tree0),(20,tree20)):
        dd,ii=t.query(P); j=dd.argmin()
        if dd[j]<best[k][0]: best[k]=(float(dd[j]),labp,P[j].round(1).tolist())
print('FL leg to centre body (sampled surfaces, all 701 configs): as is %.2f mm at %s %s; front group +20: %.2f mm at %s'%(best[0][0],best[0][1],best[0][2],best[20][0],best[20][1]))
for s in route.static(kin):
    if s.leg=='FL' and s.start=='Comb2' and s.end=='RollFixed':
        p=station_samples(s.sections); print('FL riser x %.1f -> %.1f'%(p[0,0],p[-1,0]))
