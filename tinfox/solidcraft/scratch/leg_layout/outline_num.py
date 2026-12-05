"""numeric thigh outline polygon (leg frame x, z) for checks: hub arc, fold arc, knee arc, rod arc"""
import math, numpy as np
from shapely.geometry import Polygon
import clearance as L
def outline(Rr, Rf, d=0.0, RH=44.0, RK=21.5, KZ=-170.0, n=200):
    cr = L.circle_centre(Rr, True); cf = L.circle_centre(Rf, False)
    ang = lambda c, p: math.atan2(p[1] - c[1], p[0] - c[0])
    def arc(c, r, a0, a1, major_cw=None):
        dlt = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        if major_cw: dlt = (a1 - a0) % (2 * math.pi) - 2 * math.pi     # clockwise, any span
        return [(c[0] + r * math.cos(a0 + dlt * t), c[1] + r * math.sin(a0 + dlt * t)) for t in np.linspace(0, 1, n)]
    H, K = (0.0, 0.0), (0.0, KZ)
    pRH = cr * (1 - (Rr - d) / (Rr - RH)); pRK = (cr[0] * (1 - (Rr - d) / (Rr - RK)), cr[1] + (Rr - d) * (KZ - cr[1]) / (Rr - RK))
    pFH = cf * (RH - d) / (Rf + RH); pFK = (cf[0] * (RK - d) / (Rf + RK), KZ + (RK - d) * (cf[1] - KZ) / (Rf + RK))
    pts = arc(H, RH - d, ang(H, pRH), ang(H, pFH), True) + arc(cf, Rf + d, ang(cf, pFH), ang(cf, pFK)) \
        + arc(K, RK - d, ang(K, pFK), ang(K, pRK), True) + arc(cr, Rr - d, ang(cr, pRK), ang(cr, pRH))
    return Polygon(pts)
