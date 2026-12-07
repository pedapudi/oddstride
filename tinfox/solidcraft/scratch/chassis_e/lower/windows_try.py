import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import floor_layout as FL, floor_fe as F
from shapely.ops import unary_union
W = [("Link", -89, -65, -60, -18, 3.5), ("PostsOut", -64, -43, -14, 54, 3.5), ("FuseAux", -50, -23, -45, -21, 3.5),
     ("FuseBrake", 6.9, 25.1, 31.7, 59, 3.5), ("BatMinusBrake", 43, 80, 1, 50.5, 3.5), ("BatPlus", 43, 69, -42, -20, 3.5),
     ("EdgeA", -7, 17.5, -70, -47.7, 3.5), ("EdgeB", 25.5, 57.5, -70, -47.7, 3.5), ("Air", -30, 38, -14, 24, 8)]
plate = FL.rbox(-FL.FO, FL.FO, -64, 64, 3.5)
g = plate.difference(unary_union([FL.rbox(*w[1:5], w[5]) for w in W]))
k, a = F.stiffness(g); print("new", round(k), round(a))
for drop in range(len(W)):
    g2 = plate.difference(unary_union([FL.rbox(*w[1:5], w[5]) for i, w in enumerate(W) if i != drop]))
    print(" without", W[drop][0], round(F.stiffness(g2)[0]))
