import math, importlib, os, sys
sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/leg_layout')
import clearance as CL
def edge(R, RH, z, inset=0):
    CL.RH = RH; c = CL.circle_centre(R, True); return c[0] - math.sqrt((R - inset) ** 2 - (z - c[1]) ** 2)
for lab, RH, R in (("RS02 R418.6", 44.0, 418.6), ("RS06 R418.6", 48.75, 418.6), ("RS06 R510.3", 48.75, 510.3)):
    print(lab, [(z, round(edge(R, RH, z), 2), round(edge(R, RH, z, 3), 2)) for z in (-75.0, -48.0)])
