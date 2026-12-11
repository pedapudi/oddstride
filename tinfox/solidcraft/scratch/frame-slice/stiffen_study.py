#!/usr/bin/env python3
"""Where the frame's body-twist compliance sits, and what simple additions buy.

Owner, 2026-12-11: "is there a simple part that can be added to increase
torsional rigidity without compromising interior space? gussets? tubing
(square?) from hardware stores? U-channels?"

The frame is an open box: floor and top plates joined by two narrow end walls.
Body twist turns the two walls about X in opposite senses; the plates resist
by bending in their own planes and the wall columns between the motor windows
twist about Z (sculpt_loads / chassis_e torsion model). A closed section that
spans wall to wall adds G J / L in parallel; an open channel adds almost nothing
(J ~ b t^3 / 3) unless it is fastened to a plate to close a cell.

The frame is the adopted one: one-piece top, flat keys with rounded pockets.
"""
from copy import deepcopy
import json
import math

import cradle_m6  # noqa: F401  (import order: model before sculpt_profiles)
import flat_keys as fk
import one_piece
import sculpt_loads as structure
import sculpt_profiles as p

torsion = structure.torsion


def frame(thickness=None):
    """Chords and walls of the adopted frame; thickness maps a wall to a thicker column (inward)."""
    chords, walls, _ = one_piece.current_frame()
    chords = one_piece.one_piece(chords)
    walls = one_piece.lap_walls(walls)
    cuts = fk.flat_cuts(p.FLAT_EAR_DEPTH, p.FLAT_STOP_DEPTH, p.STOP_KEY_END)
    for side, part, top in fk.WALLS:
        outline = structure.section('M6', f'{part}_rt', 0, 172.5)
        rib = p.FRONT_WAIST if part == 'wall_front' else None
        base = fk.compliance(outline, top, p.WALL_THICKNESS[part], fk.current_cuts, rib)
        t = (thickness or {}).get(part, p.WALL_THICKNESS[part])
        new = fk.compliance(outline, top, t, cuts, rib)
        lower, column, upper = walls[side]
        walls[side] = (lower, column*base/new, upper)
    return chords, walls


def stiffness(chords, walls):
    return torsion.solve(chords, walls, n_sub=3)[0]


def deg(k):
    return math.degrees(torsion.T_CASE/k)


def shares(chords, walls):
    """Twist with each element made 100x stiffer: what that element costs."""
    base = deg(stiffness(chords, walls))
    out = {}
    for side, name in (('F', 'front'), ('R', 'rear')):
        for i, part in enumerate(('floor joint', 'wall column', 'top joint')):
            w = dict(walls)
            w[side] = tuple(v*100 if j == i else v for j, v in enumerate(w[side]))
            out[f"{name} {part}"] = base-deg(stiffness(chords, w))
    for i, name in enumerate(('floor plate', 'top sheet')):
        c = deepcopy(chords)
        c[i].segs = [(a, b, ei*100) for a, b, ei in c[i].segs]
        c[i].springs = {x: k*100 for x, k in c[i].springs.items()}
        out[name] = base-deg(stiffness(c, walls))
    return base, out


def closed_tube(b, h, t, length, G=26000.0):
    """Bredt torsion constant and G J / L of a thin rectangular tube (mid-line dimensions)."""
    area, perimeter = (b-t)*(h-t), 2*((b-t)+(h-t))
    j = 4*area**2*t/perimeter
    return j, G*j/length


def interior_shadow(stations, skip_walls=True):
    """Union of the installed package's sections at the given X stations (mm), walls left out.

    Each connected mesh shell is sectioned on its own with even-odd filling, so
    hollow covers stay hollow."""
    import numpy as np
    import trimesh
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    from check import inspect
    from model import CAD
    stl = CAD/'M6_Package_shadow.stl'
    inspect(CAD/'M6_Package.sc', 'file.export', {'path': str(stl), 'chord': .2})
    parts = trimesh.load_mesh(stl).split(only_watertight=False)

    def is_wall(b):
        lo, hi = b.bounds
        return min(abs(lo[0]), abs(hi[0])) > 149 and max(abs(lo[0]), abs(hi[0])) < 174.5 and abs(hi[1]-37) < 1
    polys = []
    for x in stations:
        for b in parts:
            lo, hi = b.bounds
            if (skip_walls and is_wall(b)) or not lo[0] <= x <= hi[0]:
                continue
            cut = b.section(plane_normal=[1, 0, 0], plane_origin=[x, 0, 0])
            if cut is None:
                continue
            area = Polygon()
            for loop in cut.discrete:
                if len(loop) >= 3:
                    area = area.symmetric_difference(Polygon(np.delete(loop, 0, axis=1)).buffer(0))
            polys.append(area)
    return unary_union(polys)


def corridors():
    """Where a straight tube can run wall to wall: section centres with 0.5 mm all round."""
    import numpy as np
    from shapely.geometry import box
    shadow = interior_shadow(np.arange(-150, 151, 3.0))
    out = {}
    for label, (w, h) in {"1 x 1 in": (25.4, 25.4), "3/4 x 3/4 in": (19.05, 19.05),
                          "1 x 1/2 in, flat": (25.4, 12.7), "1/2 x 1 in, upright": (12.7, 25.4),
                          "1/2 x 1/2 in": (12.7, 12.7)}.items():
        free = [(float(y), float(z)) for y in np.arange(-60, 61, 1.0) for z in np.arange(-45, 60, 1.0)
                if not box(y-w/2-.5, z-h/2-.5, y+w/2+.5, z+h/2+.5).intersects(shadow)]
        out[label] = {"free_centres": len(free), "y_range": [min(p[0] for p in free), max(p[0] for p in free)] if free else None,
                      "z_range": [min(p[1] for p in free), max(p[1] for p in free)] if free else None}
    return out


def space_behind_columns(depth=6.5):
    """Interior parts within `depth` behind each wall's inner face, over the column |y| < 19.5, |z| < 44."""
    import numpy as np
    from shapely.geometry import box
    out = {}
    for label, inner, sign in (('front', 157.8, 1), ('rear', 158.3, -1)):
        shadow = interior_shadow(sign*np.arange(inner-depth, inner-.05, .5))
        hit = box(-19.5, -44, 19.5, 44).intersection(shadow)
        out[label] = {"depth_mm": depth, "occupied_mm2": hit.area}
    return out


def report():
    chords, walls = frame()
    k = stiffness(chords, walls)
    base, cost = shares(chords, walls)
    span = 2*157.8          # between the walls' inner faces
    tubes = {}
    for label, (b, h, t, G) in {
            "1 x 1 x 1/16 in 6061 square tube": (25.4, 25.4, 1.59, 26000),
            "3/4 x 3/4 x 1/16 in 6061 square tube": (19.05, 19.05, 1.59, 26000),
            "1 x 1/2 in channel closed by the 1/8 in floor": (25.4, 12.7+3.175, 1.59, 26000)}.items():
        j, kt = closed_tube(b, h, t, span, G)
        tubes[label] = {"J_mm4": j, "k_Nmm_per_rad": kt, "twist_deg_if_built_in": deg(k+kt)}
    thick = {f"{t} mm columns": deg(stiffness(*frame({'wall_front': t, 'wall_rear': t})))
             for t in (19.05, 22.5)}
    return {"twist_deg": base, "k_Nmm_per_rad": k,
            "twist_saved_if_100x_stiffer_deg": cost,
            "closed_tubes_wall_to_wall": tubes,
            "open_channel_note": "An open 1 x 1/2 x 1/16 in channel has J ~ 2 b t^3/3 + h t^3/3 ~ 100 mm^4, "
                                 "about 0.4% of the same channel closed by a plate.",
            "thicker_wall_columns_inward": thick}


if __name__ == '__main__':
    import sys
    path = structure.ROOT/'scratch/frame-slice/stiffen-results.json'
    if sys.argv[1:] == ['space']:
        result = json.loads(path.read_text())
        result["tube_corridors_wall_to_wall"] = corridors()
        result["space_behind_wall_columns"] = space_behind_columns()
        path.write_text(json.dumps(result, indent=1)+"\n")
        print(json.dumps({k: result[k] for k in ("tube_corridors_wall_to_wall", "space_behind_wall_columns")}, indent=1))
        sys.exit()
    result = report()
    path.write_text(json.dumps(result, indent=1)+"\n")
    print(json.dumps(result, indent=1))
