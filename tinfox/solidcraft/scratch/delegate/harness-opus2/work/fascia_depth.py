"""Clear-depth map in front of the fascia: for each (y,z) the largest X reached by any thigh- or pitch-borne
jacket of the front-left leg plus the 2 mm moving rule, over standing, tucks and the 698 poses.
Compared with the first fascia/bezel/camera surface met along +X (stock and trimmed variants)."""
import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
from loop import *
activate()
import trimesh, variants
from verify import EYE, frame_id
kin,refs,raw=installed_segments()
leg='FL'
PL=list(poses(kin,refs,True))
pts=[];rad=[]
static=[s for s in route.static(kin) if s.leg==leg and s.frame in ('thigh','carrier')]
for lab,q in PL:
    D=kin.deltas(q)
    for s in static:
        p=station_samples(s.sections);T=D.get(frame_id(kin,leg,s.frame),EYE);p=p@T[:3,:3].T+T[:3,3]
        m=p[:,0]>262;pts.append(p[m]);rad.append(np.full(m.sum(),s.envelope_diameter/2+2.))
    s=fold(kin,leg,D);p=station_samples(s.sections);m=p[:,0]>262;pts.append(p[m]);rad.append(np.full(m.sum(),s.envelope_diameter/2+2.))
P=np.concatenate(pts);Rj=np.concatenate(rad)
Y=np.arange(40,101,0.5);Z=np.arange(-36,36.1,0.5)
need=np.full((len(Y),len(Z)),-np.inf)
for (x,y,z),r in zip(P,Rj):
    iy=np.flatnonzero(abs(Y-y)<=r);iz=np.flatnonzero(abs(Z-z)<=r)
    if not len(iy) or not len(iz):continue
    dy=Y[iy][:,None]-y;dz=Z[iz][None,:]-z;d2=r*r-dy*dy-dz*dz
    val=np.where(d2>=0,x+np.sqrt(np.clip(d2,0,None)),-np.inf)
    sub=need[np.ix_(iy,iz)];need[np.ix_(iy,iz)]=np.maximum(sub,val)
def first_hit(meshes):
    o=np.array([[200.,y,z] for y in Y for z in Z]);d=np.tile([1.,0,0],(len(o),1))
    best=np.full(len(o),np.inf)
    for m in meshes:
        loc,ir,_=m.ray.intersects_location(o,d,multiple_hits=False)
        if len(ir): loc=np.asarray(loc).reshape(-1,3); best[ir]=np.minimum(best[ir],loc[:,0])
    return best.reshape(len(Y),len(Z))
w=route.world.__wrapped__(kin,raw) if hasattr(route.world,'__wrapped__') else None
stock=loop_world=None
import loop as L
ws=L.old_world(kin,raw)
stockm=[trimesh.Trimesh(ws[n][1],ws[n][2],process=False) for n in ('SensorFascia','SensorBezel','CamL','CamCentre')]
wt=variants.patch_world(ws)
trimm=[trimesh.Trimesh(wt[n][1],wt[n][2],process=False) for n in ('SensorFascia','SensorBezel','CamL','CamCentre')]
hs=first_hit(stockm);ht=first_hit(trimm)
np.savez('scratch/delegate/harness-opus2/work/fascia_depth.npz',Y=Y,Z=Z,need=need,stock=hs,trim=ht)
for nm,h in (('stock',hs),('trim',ht)):
    viol=need-h
    k=np.unravel_index(np.nanargmax(np.where(np.isfinite(viol),viol,-1e9)),viol.shape)
    bad=viol>0
    print(nm,'max intrusion %.2f at y %.1f z %.1f (need x %.1f, surface x %.1f); cells %d; y range %s'%(viol[k],Y[k[0]],Z[k[1]],need[k],h[k],bad.sum(),
          (Y[np.any(bad,1)].min(),Y[np.any(bad,1)].max()) if bad.any() else None))
