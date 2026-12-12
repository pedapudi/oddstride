import sys
sys.path.insert(0,'build/chassis_d_upper_release')
import candidate, route
from datum import *
from segment_check import installed_segments
import trimesh
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
for n in ('SensorFascia','SensorBezel','CamL'):
    m=trimesh.Trimesh(w[n][1],w[n][2],process=False)
    p,_=trimesh.sample.sample_surface_even(m,200000,radius=.3)
    for xmax in (275.,277.,280.,283.):
        s=p[(p[:,0]<xmax)&(p[:,1]>0)]
        if len(s):
            # occupancy of y bins
            import collections
            ys=np.round(s[:,1]/5)*5
            print(n,'x<',xmax,'y range',s[:,1].min().round(1),s[:,1].max().round(1),'z',s[:,2].min().round(1),s[:,2].max().round(1),
                  'z extent per y:',{int(y):(round(float(s[ys==y,2].min()),1),round(float(s[ys==y,2].max()),1)) for y in sorted(set(ys)) if y%10==0})
