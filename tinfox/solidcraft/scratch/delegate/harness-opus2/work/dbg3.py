import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
from loop import *
import trimesh
from scipy.spatial import cKDTree
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
for n in w:
    if n.startswith(('Carrier','SensorFascia','SensorBezel','CamL','CamR','CamCentre')):
        o,v,f=w[n]; print(n,o,len(v),v.min(0).round(2),v.max(0).round(2))
sh=trimesh.load('scratch/delegate/harness-opus/work/carrier/carrier_shared.stl')
print('shared',sh.bounds.round(2),sh.volume)
