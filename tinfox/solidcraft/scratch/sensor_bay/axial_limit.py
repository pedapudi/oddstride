"""Axial support of the swept thigh mesh against the guarded bay sections."""
import json
import numpy as np
from map_e import HERE, limb_shapes, states, thigh_meshes

GUARD = 5.25


def axial_support(points, floor, roof, half_width, radius, y0=0.):
    # Grow the rounded plan by the horizontal section of the clearance ball.
    # Intersect its front cap with a line at the thigh point's Y and Z.
    x,y,z = points.T
    dz = np.maximum(0, np.maximum(floor-z,z-roof))
    dy = np.maximum(0, np.abs(y-y0)-half_width+radius)
    rho = np.sqrt(np.maximum(0, GUARD**2-dz**2))
    valid = (dz <= GUARD)&(dy <= radius+rho)
    if not valid.any():
        return None
    limits = x[valid]+radius-np.sqrt((radius+rho[valid])**2-dy[valid]**2)
    i = limits.argmin()
    return float(limits[i]), points[valid][i].tolist()


def compute():
    kin,refs,limbs = limb_shapes()
    cases = {'stock full-width ledge': (98,112,97.4,18),
             'stock lid': (103.8,112,97.4,18),
             'deep wall at 73.5': (73.5,106,73,6),
             'camera at Z90': (72.5,107.5,65,0),
             'camera at Z91.5': (74,109,65,0),
             'USB turn high': (96,108,12.5,0,77.5),
             'USB turn mid': (88,99,12.5,0,77.5)}
    out = {n: {} for n in cases}
    for label, q in states(kin,refs):
        D = kin.deltas(q)
        stream = 'sweep' if isinstance(label,int) else label
        for n,(o,v,f) in thigh_meshes(kin,limbs).items():
            t = D[o]
            p = v@t[:3,:3].T+t[:3,3]
            for name,args in cases.items():
                hit = axial_support(p,*args)
                if hit and (stream not in out[name] or hit[0]<out[name][stream][0]):
                    out[name][stream] = [hit[0], label,n,hit[1]]
    (HERE/'e_axial_limits.json').write_text(json.dumps(out,indent=2)+'\n')
    for name,result in out.items():
        print(name,result,flush=True)


if __name__ == '__main__':
    compute()
