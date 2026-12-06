"""Lowest lidar base height over the FR roll actuator that clears the union RS02+RS06 roll sweep (-45/+60, guard 5.25).
Puck stand-in (parts/lidar_puck.json): base R45 x 8 under a head R38 x 40. Right = -Y (INTERFACES.md)."""
import numpy as np, json
from uswept import swept
def puck(xc, yc, zb):
    P = []
    for r, z0, z1 in ((45, 0, 8), (38, 8, 48)):
        for a in np.radians(np.arange(0, 360, 6)):
            for z in np.linspace(z0, z1, 4): P.append((xc + r * np.cos(a), yc + r * np.sin(a), zb + z))
    for rr in (15, 30): 
        for a in np.radians(np.arange(0, 360, 15)): P.append((xc + rr * np.cos(a), yc + rr * np.sin(a), zb))
    return np.array(P)
if __name__ == '__main__':
    res = {}
    for xc in (115., 130., 145.):
        for yc in (-45., -60., -75.):
            ok_z = None
            for zb in np.arange(50, 151, 5):
                d = swept(puck(xc, yc, zb), legs=('FR', 'FL'), step=2.0).min()
                if d >= 5.25: ok_z = float(zb); break
            res[f'{xc:.0f},{yc:.0f}'] = ok_z; print(xc, yc, ok_z, flush=True)
    json.dump(res, open('lidar_seat.json', 'w'), indent=1)
