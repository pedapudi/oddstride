import sys, trimesh
trimesh.util.concatenate([trimesh.load(f) for f in sys.argv[2:]]).export(sys.argv[1])
