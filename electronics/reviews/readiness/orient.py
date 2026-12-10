"""Turns under which a footprint's pads map onto themselves (shared by check_orientation.py and jlc_rotation.py).

Pads are dicts with u, v (mm, Y up), w, h, rot (the pad's own angle, deg) and shape. A turn of 90, 180 or 270 deg
about the centre of the pads' extent that carries every pad onto a pad of the same shape and size is a placement
the pads alone cannot tell from the intended one.
"""
import math

TOL = 0.05   # mm: pad position and size agreement for "the turned pads coincide"


def turn(u, v, cu, cv, deg):
    a = math.radians(deg); du, dv = u - cu, v - cv
    return cu + du * math.cos(a) - dv * math.sin(a), cv + du * math.sin(a) + dv * math.cos(a)


def extent(p, deg=0):
    w, h = p['w'], p['h']
    if round(((p['rot'] + deg) % 180) / 90) % 2: w, h = h, w
    return w, h


def symmetries(pads):
    """{turn: {pad index: index of the pad it lands on}} for every turn under which the pad set maps onto itself."""
    if not pads: return {}, (0.0, 0.0)
    cu = (min(p['u'] for p in pads) + max(p['u'] for p in pads)) / 2
    cv = (min(p['v'] for p in pads) + max(p['v'] for p in pads)) / 2
    found = {}
    for deg in (90, 180, 270):
        m = {}
        for i, p in enumerate(pads):
            u, v = turn(p['u'], p['v'], cu, cv, deg); w, h = extent(p, deg)
            j = next((j for j, q in enumerate(pads) if abs(q['u'] - u) < TOL and abs(q['v'] - v) < TOL
                      and q['shape'] == p['shape'] and abs(extent(q)[0] - w) < TOL and abs(extent(q)[1] - h) < TOL), None)
            if j is None: break
            m[i] = j
        else: found[deg] = m
    return found, (cu, cv)
