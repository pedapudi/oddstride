import sys, trimesh, numpy as np
m = trimesh.load(sys.argv[1]); c = (m.bounds[0]+m.bounds[1])/2; m.apply_translation([-c[0], -c[1], 0]); m.export(sys.argv[2]); print('centre shift', c)
