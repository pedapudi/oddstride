#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Brow root: stresses in the bolts and the printed root for the current brow and the proposed root bulkhead.

Hand models on geometry measured from the built brow (STL exported from build/chassis_e_brow.sc), loads from
loads.json (loads.py). The models, with what each assumes:

Current root (split.py before this change: a 4 mm flange, y +-24, z 53..61, joined only to the neck's bottom wall).
  - Joint: the bolts (z 57) pull, the bottom wall's root edge bears on the post; couple arm = z_bolt - z_c, where
    z_c is the middle of the bottom wall at the root face.
  - Printed path: the neck's roof and side walls end free at the root face (0.8 reveal to the lid), so near the
    root the moment can reach the flange only through the bottom wall, as plate bending of a 2.4 mm wall whose
    stress runs along x, which is the print's build axis (across layers). Effective width: the flange width (48)
    up to twice that; the true value needs a shell model, and both ends of the band are reported.
Proposed root (a bulkhead closing the root face, t_b thick, bolted by M4 at z 57: the middle two, whose heads a
  driver reaches straight along X through a slot in the collar's seat disc, or all four for comparison).
  - The neck carries the moment as roof tension and bottom-wall compression, T = M / (z_roof - z_c).
  - The bottom wall's compression goes straight into the post through the bulkhead (same height). The roof's
    tension loads the bulkhead's top edge; the bulkhead spans from the roof to the bolt row as a plate in bending
    (stress in its own plane, which is the layer plane). Moment at the bolt line T (z_roof - z_bolt). Effective
    width: the bolt spread plus a 45 deg spread each side, less the bolt holes; a local factor 1.5 for the
    point supports (judgement).
Usage: root.py [BROW_STL]
"""
import json, math, pathlib, sys
import numpy as np, trimesh

HERE = pathlib.Path(__file__).resolve().parent
STL = sys.argv[1] if len(sys.argv) > 1 else str(HERE / "brow_current.stl")
L = json.loads((HERE / "loads.json").read_text())
M_D = L["design_inertial"]["root_moment_design_Nm"] * 1000      # N mm, design (worst normal duty x 1.15)
M_1 = L["design_inertial"]["sustained_1g_root_moment_Nm"] * 1000  # N mm, sustained 1 g
X0, Z_BOLT, D_HOLE = 173.8, 57.0, 4.5
BOLT_SETS = {"4 bolts (y -16 -4 4 16, before)": (-16, -4, 4, 16), "2 bolts (y -4 4, proposed)": (-4, 4)}

# ASA datasheet values (Bambu ASA Technical Data Sheet V2.0, ISO 527, annealed 100 % infill coupons)
ASA = {"XY": 52.0, "Z": 35.0, "E_XY": 2450.0}
KNOCK = 0.7          # as-printed part against an annealed coupon (judgement; plausible range 0.5-0.85)
CREEP = 0.2          # sustained stress as a fraction of short-term strength, for years at room temperature (judgement)

m = trimesh.load(STL)


def wall_at(x, y):
    """z intervals of material on the vertical line (x, y)."""
    s = m.section(plane_origin=[x, y, 0], plane_normal=[0, 1, 0])
    P = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, -y], [0, 0, 0, 1.]]))[0]
    from shapely.geometry import LineString
    out = []
    for poly in P.polygons_full:
        g = poly.intersection(LineString([(x, -100), (x, 200)]))
        for seg in getattr(g, "geoms", [g]):
            if not seg.is_empty:
                zs = [c[1] for c in seg.coords]; out.append((round(min(zs), 2), round(max(zs), 2)))
    return sorted(out)


root = wall_at(X0 + 0.05, 0.0)
inner = wall_at(X0 + 12.0, 0.0)              # past the root details: the plain neck walls
z_bot0, z_bot1 = inner[0]
z_roof0, z_roof1 = inner[-1]
t_wall = z_bot1 - z_bot0
z_c = (z_bot0 + z_bot1) / 2
z_roof = (z_roof0 + z_roof1) / 2
res = {"stl": STL, "root_face_material_z_at_y0": root, "neck_walls_at_x+12": inner,
       "wall_t": round(t_wall, 2), "z_compression": round(z_c, 2), "z_roof_mid": round(z_roof, 2),
       "M_design_Nmm": M_D, "M_1g_Nmm": M_1}

arm = Z_BOLT - z_c
for tag, M in (("design", M_D), ("1g", M_1)):
    r = {"bolt_arm_mm": round(arm, 2), "bolt_load_total_N": round(M / arm)}
    # current: bottom wall plate bending, across layers
    for b in (48.0, 96.0):
        r[f"current_bottom_wall_Z_MPa_b{b:.0f}"] = round(M / (b * t_wall ** 2 / 6), 1)
    # proposed: bulkhead plate bending at the bolt line, in the layer plane
    T = M / (z_roof - z_c)
    lever = z_roof - Z_BOLT
    r["roof_tension_N"] = round(T)
    for name, ys in BOLT_SETS.items():
        n = len(ys); B = M / arm
        b_eff = (max(ys) - min(ys)) + 2 * lever - n * D_HOLE
        q = {"bolt_load_each_N": round(B / n), "head_bearing_MPa": round(B / n / (math.pi / 4 * (7.0 ** 2 - D_HOLE ** 2)), 1),
             "bulkhead_b_eff_mm": round(b_eff, 1)}
        for t_b in (4.0, 6.0):
            q[f"bulkhead_t{t_b:.0f}_XY_MPa"] = round(1.5 * T * lever / (b_eff * t_b ** 2 / 6), 1)
        r[name] = q
    res[tag] = r

allow = {"short_XY": round(KNOCK * ASA["XY"], 1), "short_Z": round(KNOCK * ASA["Z"], 1),
         "sustained_XY": round(CREEP * ASA["XY"], 1), "sustained_Z": round(CREEP * ASA["Z"], 1)}
res["allowables_ASA_MPa"] = allow
# fuse: the moment at which the proposed bulkhead (t 6) reaches the as-printed in-layer strength, and the force
# that moment means at the L2: vertical on the lower rim (x 347.9, the first ground contact in a nose-down fall)
# and horizontal on the dome front (z about 8, a head-on bump, about the compression edge z_c)
s6 = res["design"]["2 bolts (y -4 4, proposed)"]["bulkhead_t6_XY_MPa"]
M_fuse = M_D * allow["short_XY"] / s6
res["fuse"] = {"M_fuse_Nm": round(M_fuse / 1000, 1), "x_design": round(M_fuse / M_D, 2),
               "F_vertical_at_L2_rim_N": round(M_fuse / (347.9 - X0)),
               "F_horizontal_at_dome_N": round(M_fuse / (z_c - 8.0))}
print(json.dumps(res, indent=1))
(HERE / "root.json").write_text(json.dumps(res, indent=1))
