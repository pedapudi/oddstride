"""Concept spines as meshes for the section screen (shapely outline in XZ extruded along y)."""
import sys, json, math, numpy as np, trimesh
from shapely.geometry import Polygon, Point, box
from shapely.ops import unary_union
sys.path.insert(0, 'scratch/shin_spine'); from geom import *
CL1 = (3.5 * math.sin(math.pi * 37 / 118), KZ - 37); CL2 = (3.5 * math.sin(math.pi * 105 / 118), KZ - 105); PIN = (0.0, FOOTZ + 12)
def ext(poly, y0, y1):
    m = trimesh.creation.extrude_polygon(poly, y1 - y0)   # along +z of the 2D frame: map (x, z2d, h) -> (x, y, z)
    v = m.vertices.copy(); m.vertices = np.c_[v[:, 0], y0 + v[:, 2], v[:, 1]]; m.fix_normals(); return m
def holes(P, d_cl=8.2, pin=True):
    for c in (CL1, CL2): P = P.difference(Point(c).buffer(d_cl / 2, 64))
    if pin: P = P.difference(Point(PIN).buffer(2.25, 64))
    return P
def profiled(t=12.7, y0=64.4, skin=2.5, r_out=19.0, r_bore=9.0, tang_hw=4.85, z_bot=-321.8, fan_cl=0.15):
    ms = [trimesh.load(f) for f in ('scratch/shin_spine/stl/in0.stl', 'scratch/shin_spine/stl/out0.stl')]
    L, R = [], []
    for z in np.arange(-176.0, -283.0, -2.0):
        e = band_extent(ms, z, y0, y0 + t); L.append((e[0] + skin, z)); R.append((e[1] - skin, z))
    blade = Polygon([(x, z) for x, z in R] + [(tang_hw + 3.0, -285.0), (x2 := -tang_hw - 3.0, -285.0)] + [(x, z) for x, z in L[::-1]])
    neck = box(-tang_hw - 3.0, -288.0, tang_hw + 3.0, -283.0).union(box(-tang_hw, z_bot, tang_hw, -284.0))
    hub = Point(0, KZ).buffer(r_out, 128)
    P = unary_union([blade, neck, hub]).buffer(-3.0).buffer(3.0)      # R3 concave rounds
    P = P.difference(Point(0, KZ).buffer(r_bore, 128))
    P = P.difference(Polygon(fan_poly()).buffer(fan_cl)).difference(Polygon(horn_gap_poly()).buffer(fan_cl))
    P = P.buffer(1.0).buffer(-1.0) if False else P
    return holes(P), y0, y0 + t
def bar(w=19.05, t=12.7, y0=64.4, xc=2.0, z0=-182.0, z1=-287.0, d_cl=8.2, pin=False):
    return holes(box(xc - w / 2, z1, xc + w / 2, z0), d_cl, pin), y0, y0 + t
def web(t=6.35, y0=58.0, y1=84.0, xc=-0.0, z0=-185.5, z1=-287.0):
    # a YZ plate: outline in (y, z), thickness in x -> build as a box
    return None
if __name__ == '__main__':
    name = sys.argv[1]; kw = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    if name == 'web':
        t, y0, y1, xc, z0, z1 = (kw.get(k, d) for k, d in (('t', 6.35), ('y0', 58.0), ('y1', 84.0), ('xc', -5.0), ('z0', -185.5), ('z1', -287.0)))
        spec = [{'type': 'box', 'x0': xc - t / 2, 'x1': xc + t / 2, 'y0': y0, 'y1': y1, 'z0': z0, 'z1': z1}]
        print('volume', t * (y1 - y0) * (z0 - z1))
    else:
        P, y0, y1 = (profiled if name == 'profiled' else bar)(**kw)
        spec = [{'type': 'xz', 'outline': list(map(list, P.exterior.coords)), 'holes': [list(map(list, r.coords)) for r in P.interiors], 'y0': y0, 'y1': y1}]
        print('area', round(P.area), 'volume', round(P.area * (y1 - y0)), 'mass g', round(P.area * (y1 - y0) * 2.7e-3, 1))
    json.dump(spec, open(f"scratch/shin_spine/c_{sys.argv[3]}.json", 'w'))
