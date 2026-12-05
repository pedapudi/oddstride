"""Overlay this build's side silhouette (straight leg, leg frame) on the Fusion v46 outline."""
import json, sys, numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union
from PIL import Image, ImageDraw
ref = json.load(open('scratch/leg_form/fusion_leg_ref.json'))
def sil(paths):
    polys = []
    for p in paths:
        m = trimesh.load(p)
        for t in m.vertices[m.faces][:, :, [0, 2]]:
            pg = Polygon(t)
            if pg.area > 1e-6: polys.append(pg)
    return unary_union(polys).buffer(0.05).buffer(-0.05)
th = sil(['scratch/leg_form/stl/thigh_inner.stl', 'scratch/leg_form/stl/thigh_outer.stl'])
sh = sil(['scratch/leg_form/stl/shin_inner.stl', 'scratch/leg_form/stl/shin_outer.stl'])
ft = sil(['scratch/leg_form/stl/foot.stl'])
S = 3; W, H = 520, 1150; ox, oz = 260, 160
img = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(img)
P = lambda x, z: (ox + S * x, oz - S * z)
def draw(g, col, w=2):
    gs = getattr(g, 'geoms', [g])
    for gg in gs:
        pts = [P(*p) for p in gg.exterior.coords]; d.line(pts, fill=col, width=w)
for g, c in [(th, (196, 98, 45)), (sh, (90, 90, 90)), (ft, (0, 0, 0))]: draw(g, c, 3)
for key in ['thigh_side_outline_xz', 'shin_side_outline_xz', 'foot_side_outline_xz']:
    pts = [P(*p) for p in ref[key]]; d.line(pts + [pts[0]], fill=(40, 120, 220), width=1)
d.line([P(0, 0), P(0, -318)], fill='red')
d.text((10, 10), 'orange/grey/black: this build (straight leg, side from +y, +x right)', fill='black')
d.text((10, 25), 'blue: Fusion Leg v46 mesh silhouette (fusion_leg_ref.json)', fill=(40, 120, 220))
img.save(sys.argv[1] if len(sys.argv) > 1 else 'scratch/leg_form/overlay.png')
# station widths of this build for the record
out = {}
for z in range(0, -330, -10):
    for nm, g in (('thigh', th), ('shin', sh), ('foot', ft)):
        ln = g.intersection(Polygon([(-200, z - 0.1), (200, z - 0.1), (200, z + 0.1), (-200, z + 0.1)]))
        if not ln.is_empty: out.setdefault(z, {})[nm] = [round(ln.bounds[0], 1), round(ln.bounds[2], 1)]
json.dump(out, open('scratch/leg_form/build_side_widths.json', 'w'), indent=0)
