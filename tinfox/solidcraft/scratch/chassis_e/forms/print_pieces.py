#!/usr/bin/env python3
"""Printability of the built skin pieces (build/chassis_e_<piece>.sc) in their stated print orientations.

Exports each piece, then reports its extent against the H2D single-nozzle volume (325 x 320 x 325), volume, mass
(PLA 1.24, PETG 1.27, ASA 1.07 g/cm3, solid walls), print time at 10 mm^3/s (perimeter-limited quality walls; an
estimate, slicer time will differ), and the faces that need support: facing down more than 45 deg off vertical
(faces exactly at the 45 deg gussets fall within tessellation noise and are left out with a 46 deg threshold),
split into visible (on the outer form, forms/skin_exposed.stl) and hidden, with flat down-facing faces (bridges)
counted apart.
  python3 scratch/chassis_e/forms/print_pieces.py
"""
import json, math, subprocess, pathlib, sys, numpy as np, trimesh
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE / "pieces"
p15 = math.radians(15)
ORIENT = {"lid": ((-1, 0, 0), "on end, front face down"),
          "tunnel_front": ((1, 0, 0), "on end, the end wall's inboard face down"),
          "tunnel_rear": ((-1, 0, 0), "on end, the end wall's inboard face down"),
          "dock": ((-1, 0, 0), "on end, front face down"), "brow": ((-math.cos(p15), 0, math.sin(p15)), "collar lip face down"),
          "belly": ((1, 0, 0), "on end, rear face down"), "nose": ((-1, 0, 0), "on end, front face down"),
          "booster_bracket": ((0, 1, 0), "on its side: the -y edges down, every plate a vertical wall")}
BODY = {"tunnel_front": "TunnelFront", "tunnel_rear": "TunnelRear", "booster_bracket": "Booster"}


def export(p):
    OUT.mkdir(exist_ok=True)
    cmd = {"commands": [{"command": "file.export", "params": {"path": str(OUT / f"{p}.stl"), "format": "stl", "bodies": [BODY.get(p, p.capitalize())], "chord": 0.2}}]}
    subprocess.run([str(ROOT / "bin/sc"), "run", "-", "--in", str(ROOT / f"build/chassis_e_{p}.sc"), "--quiet"], input=json.dumps(cmd),
                   text=True, capture_output=True, cwd=ROOT, check=True)


def main():
    ref = trimesh.load(HERE / "skin_exposed.stl")
    rows = {}
    for p, (d, why) in ORIENT.items():
        export(p)
        m = trimesh.load(OUT / f"{p}.stl"); d = np.array(d, float)
        v = m.vertices; h = (v @ d).max() - (v @ d).min()
        e1 = np.cross(d, [0, 1, 0]) if abs(d[1]) < .9 else np.cross(d, [1, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
        fp = sorted([(v @ e).max() - (v @ e).min() for e in (e1, e2)], reverse=True)
        c, n, A = m.triangles_center, m.face_normals, m.area_faces
        _, dist, _ = trimesh.proximity.closest_point(ref, c)
        vis = dist < 0.4
        hgt = c @ d - (v @ d).min(); nd = n @ d; up = hgt > 0.3
        over = (nd < -math.cos(math.radians(46))) & up & (nd > -0.99)
        flat = (nd <= -0.99) & up
        vol = m.volume / 1000
        rows[p] = dict(orientation=why, extent_mm=[round(fp[0]), round(fp[1]), round(h)],
                       fits=bool(fp[0] <= 325 and fp[1] <= 320 and h <= 325), volume_cm3=round(vol, 1),
                       mass_g=dict(PLA=round(vol * 1.24), PETG=round(vol * 1.27), ASA=round(vol * 1.07)),
                       hours=round(vol * 1000 / 10 / 3600, 1),
                       visible_overhang_cm2=round(A[over & vis].sum() / 100, 1), hidden_overhang_cm2=round(A[over & ~vis].sum() / 100, 1),
                       visible_down_flat_cm2=round(A[flat & vis].sum() / 100, 1), hidden_down_flat_cm2=round(A[flat & ~vis].sum() / 100, 1),
                       bed_contact_cm2=round(A[~up & (nd < -0.99)].sum() / 100, 1))
        print(p, rows[p])
    (HERE / "printability_pieces.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
