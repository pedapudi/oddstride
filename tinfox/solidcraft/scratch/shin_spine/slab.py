import sys, trimesh, numpy as np
sys.path.insert(0, 'scratch/shin_spine'); from geom import *
ms = [trimesh.load(f) for f in ('scratch/shin_spine/stl/in0.stl', 'scratch/shin_spine/stl/out0.stl')]
for z in list(range(-150, -192, -3)) + list(range(-192, -325, -6)):
    e = band_extent(ms, z, 64.4, 77.1); print(z, None if e is None else (round(e[0], 2), round(e[1], 2)))
print('fan', [(round(a,1),round(b,1)) for a,b in fan_poly()])
print('horn', [(round(a,1),round(b,1)) for a,b in horn_gap_poly()])
