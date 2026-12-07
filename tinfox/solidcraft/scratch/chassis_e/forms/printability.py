#!/usr/bin/env python3
"""Printability of the skin pieces (form stage): for each piece of a split of a skin STL and its print
orientation, the extents against the printer envelope and the outer-surface areas that need support or show
layer steps. Works on the outer surface of the solid form (the shell is 2.4 inside it), so:
  - external overhang: outer faces pointing down more than 45 deg from vertical (n.d < -cos 45), not on the bed;
    supports land on these visible faces;
  - internal ceiling: outer faces pointing up more than 45 deg (n.d > cos 45) whose inner twin points down over
    the cavity; supports (or bridges) are inside, hidden;
  - stair steps: outer faces 3..20 deg off the layer plane, where 0.2 mm layers leave visible terraces
    (tread = 0.2 / tan(slope): 3.8 mm at 3 deg, 0.55 mm at 20 deg);
  - mass and time: outer area x wall (2.4) x density; time at 10 mm^3/s (perimeter-limited, quality outer wall).

  python3 printability.py skin_exposed_hollow.stl skin_exposed.stl
With the hollow skin and the solid form as reference, each face is classed visible (on the outer form) or hidden
(inner wall); mass and time then come from the hollow volume.
"""
import sys, json, math, pathlib, numpy as np, trimesh
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import masters as M

ENV = (325.0, 320.0, 325.0)        # H2D single-nozzle build volume, mm
T, RATE = 2.4, 10.0                # wall, mm^3/s
RHO = {"PLA": 1.24, "PETG": 1.27, "ASA": 1.07}
SPLIT_HI, SPLIT_LO, NOSE_X, SHOULDER_X = M.DECK_Z0 + 3.175, M.FRAME_Z0, 78.0, M.CAN_X0 - 2.0


def pieces(c):
    x, z = c[:, 0], c[:, 2]
    up = (z > SPLIT_HI) | ((np.abs(x) > SHOULDER_X) & (z > 0))
    return {
        "Brow":  (x > M.FO),
        "Lid":   (x <= M.FO) & (x > M.PACK_X1) & up,
        "Dock":  (x <= M.PACK_X1) & up,
        "Tub":   (np.abs(x) <= SHOULDER_X) & (z <= SPLIT_HI) & (z > SPLIT_LO),
        "Belly": (x <= NOSE_X) & (z <= SPLIT_LO),
        "Nose":  (x > NOSE_X) & (x <= M.FO) & (z <= SPLIT_LO),
    }


# print orientation per piece: build direction (world) and why
_a = M.L2["a"]
ORIENT = {
    "Brow":  [((1, 0, 0), "on its root face (parting face to the lid)"),
              ((-_a[0], 0, -_a[2]), "on the collar lip face"),
              ((0, 0, -1), "roof down")],
    "Lid":   [((-1, 0, 0), "on end: front face (parting face to the brow) on the bed"),
              ((0, 0, 1), "roof up, on the tub parting face"), ((0, 0, -1), "roof down")],
    "Dock":  [((-1, 0, 0), "on end: front face (parting face to the lid) on the bed"), ((1, 0, 0), "on the tail end face"),
              ((0, 0, 1), "tray down")],
    "Tub":   [((0, 0, 1), "foot down on the belly parting face"), ((0, 0, -1), "upside down on the lid parting face"),
              ((1, 0, 0), "on end")],
    "Belly": [((1, 0, 0), "on end: rear end wall on the bed"), ((0, 0, 1), "bottom down"),
              ((0, 0, -1), "open face down (on the parting face)")],
    "Nose":  [((-1, 0, 0), "on end: front (camera) face on the bed"), ((0, 0, 1), "bottom down"),
              ((0, 0, -1), "open face down (on the parting face)")],
}


def analyse(stl, ref, orient=ORIENT):
    m = trimesh.load(stl)
    c, n, a = m.triangles_center, m.face_normals, m.area_faces
    _, dist, _ = trimesh.proximity.closest_point(trimesh.load(ref), c)
    vis_all = dist < 0.4
    out = {}
    for name, sel in pieces(c).items():
        for dd, why in orient[name]:
            d = np.array(dd, float); d /= np.linalg.norm(d)
            v = m.vertices[np.unique(m.faces[sel])]
            h = (v @ d).max() - (v @ d).min()
            # footprint: extents along two axes normal to d (the world axes for axis-aligned d)
            e1 = np.cross(d, [0, 1, 0]) if abs(d[1]) < .9 else np.cross(d, [1, 0, 0]); e1 /= np.linalg.norm(e1)
            e2 = np.cross(d, e1)
            fp = sorted([(v @ e).max() - (v @ e).min() for e in (e1, e2)], reverse=True)
            nd = n[sel] @ d
            hgt = c[sel] @ d - (v @ d).min()
            bed = hgt < 0.5
            A, vis = a[sel], vis_all[sel]
            over = (nd < -math.cos(math.radians(45))) & ~bed
            over55 = (nd < -math.cos(math.radians(35))) & ~bed
            ang = np.degrees(np.arccos(np.clip(np.abs(nd), 0, 1)))
            stair = (ang > 3) & (ang < 20) & ~bed & (nd > 0)       # up-facing shallow faces (top surfaces) terrace
            vol = A[vis].sum() * T
            out[f"{name} | {why}"] = dict(
                print_extent_mm=[round(fp[0], 1), round(fp[1], 1), round(h, 1)],
                fits=bool(fp[0] <= ENV[0] and fp[1] <= ENV[1] and h <= ENV[2]),
                outer_area_cm2=round(A[vis].sum() / 100, 1),
                visible_overhang_cm2=round(A[over & vis].sum() / 100, 1),
                visible_over_55deg_cm2=round(A[over55 & vis].sum() / 100, 1),
                visible_overhang_where=_where(c[sel][over & vis]),
                hidden_overhang_cm2=round(A[over & ~vis].sum() / 100, 1),
                hidden_overhang_where=_where(c[sel][over & ~vis]),
                visible_stair_cm2=round(A[stair & vis].sum() / 100, 1), stair_where=_where(c[sel][stair & vis]),
                shell_cm3=round(vol / 1000, 1),
                mass_g={k: round(vol / 1000 * r) for k, r in RHO.items()},
                hours=round(vol / RATE / 3600, 1))
    return out


def _where(cc):
    if not len(cc):
        return ""
    lo, hi = cc.min(0), cc.max(0)
    return f"x {lo[0]:.0f}..{hi[0]:.0f}, |y| <= {np.abs(cc[:, 1]).max():.0f}, z {lo[2]:.0f}..{hi[2]:.0f}"


if __name__ == "__main__":
    r = analyse(sys.argv[1], sys.argv[2])
    (HERE / "printability.json").write_text(json.dumps(r, indent=1))
    for k, v in r.items():
        print(f"{k:62s} fits {v['fits']!s:5s} {v['print_extent_mm']}  vis-over {v['visible_overhang_cm2']:6.1f} (>55: {v['visible_over_55deg_cm2']:6.1f})"
              f"  hid-over {v['hidden_overhang_cm2']:6.1f}  stair {v['visible_stair_cm2']:6.1f}")
