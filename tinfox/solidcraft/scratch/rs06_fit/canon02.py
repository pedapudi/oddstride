import numpy as np, trimesh, sys
m = trimesh.load(sys.argv[1])
# RS02 raw STEP frame: axis is Z? centre from bbox
print(m.bounds)
