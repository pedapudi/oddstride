import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
from loop import *
activate()
from verify import EYE, frame_id
from scipy.spatial import cKDTree
kin,refs,raw=installed_segments(); PL=list(poses(kin,refs,True))
for leg in ('RL','RR'):
    lab,q=PL[476]; D=kin.deltas(q)
    f=station_samples(fold(kin,leg,D).sections)
    rm=next(s for s in route.static(kin) if s.leg==leg and s.start=='RollMoving')
    T=D.get(frame_id(kin,leg,'carrier'),EYE); p=station_samples(rm.sections)@T[:3,:3].T+T[:3,3]
    dd,ii=cKDTree(p).query(f); j=np.argmin(dd)
    Tc=T; fl=(f[j]-Tc[:3,3])@Tc[:3,:3]; pl=(p[ii[j]]-Tc[:3,3])@Tc[:3,:3]
    print(leg,'centre dist %.2f need %.2f'%(dd[j],(5.67+7.22)/2+2+0.09),'fold idx %d/%d'%(j,len(f)),'fold(a,s,r)',[round(math.degrees(polar(leg,fl)[0]),1),*np.round(polar(leg,fl)[1:],1)],'rm',[round(math.degrees(polar(leg,pl)[0]),1),*np.round(polar(leg,pl)[1:],1)])
