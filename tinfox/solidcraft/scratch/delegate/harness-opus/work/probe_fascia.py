"""Clearance of the knee-plug bend centreline to the fascia/bezel along the bend, worst over poses."""
import sys,math,itertools
sys.path.insert(0,'build/chassis_d_upper_release'); sys.path.insert(0,'scratch/delegate/harness-opus/work')
import candidate, route
from datum import *
from segment_check import installed_segments, poses
from port_routes import frontrear
from verify import frame_id, EYE
import trimesh
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
PL=list(poses(kin,refs,True))
def rot(axis,ang):
    a=unit(axis);K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]);return np.eye(3)+math.sin(ang)*K+(1-math.cos(ang))*K@K
leg='FL';thigh=frame_id(kin,leg,'thigh')
meshes={n:trimesh.Trimesh(w[n][1],w[n][2],process=False) for n in ('SensorFascia','SensorBezel','CamL')}
for spec in sys.argv[1:]:
    which,clock,d=spec.split(':')
    p,m=frontrear(leg+'Knee',which);c,ax,u,v,_=pitch(leg)[0];R=rot(ax,math.radians(float(clock)))
    mouth=c+R@(p.mouth-c);out=R@p.outward;tan=R@p.tangent;axl=R@p.axial
    dirv={'+t':tan,'-t':-tan,'+a':axl,'-a':-axl}[d]
    a1=mouth+13.7*out;cen=a1+11.7*dirv
    pts=np.array([mouth+12.7*out]+[cen-11.7*dirv*math.cos(t)+11.7*out*math.sin(t) for t in np.linspace(0,math.pi/2,16)]+[cen+11.7*out+s*dirv for s in (3,6,9)])
    best=np.full(len(pts),np.inf);where=[None]*len(pts)
    for lab,q in PL:
        T=kin.deltas(q)[thigh];P=pts@T[:3,:3].T+T[:3,3]
        for n,mesh in meshes.items():
            if np.all(P[:,0]<mesh.bounds[0][0]-15):continue
            _,dist,_=trimesh.proximity.closest_point(mesh,P)
            for i,dd in enumerate(dist-2.835):
                if dd<best[i]:best[i]=dd;where[i]=(n,lab,np.round(P[i],1).tolist())
    for i in range(len(pts)):
        print(spec,'y=%.1f r=%.1f'%(pts[i][1],np.linalg.norm((pts[i]-c)-ax*((pts[i]-c)@ax))),'jacket gap %.2f'%best[i],where[i])
