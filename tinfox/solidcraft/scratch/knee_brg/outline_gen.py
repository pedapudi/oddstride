"""Shin spine: one flat 6061-T6 plate, 12.7 mm (0.500 in), centred on the shin split plane (y 64.65 .. 77.35).
Outline (computed once from the shin's printed band y 64.65..77.35 with a 2.5 mm skin, hub ring R19.5, stub tang
9.6 wide, convex corners R3, concave R2) is stored in spine_outline.json and written as a closed polyline whose z
coordinates follow the parameters: hub points rigid to knee_z, blade points stretched between knee_z - 19.5 and
foot_z + 35, tang points rigid to foot_z. The rod fan and horn gap of the shin (+0.15) are cut from it with the shin's
own pin-relative sketches, so it follows crank_r."""
import json, math, pathlib, sys
H = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import numpy as np
RHUB = float(sys.argv[1]) if len(sys.argv) > 1 else 19.5
T_PL = 12.7; Y0 = 71.0 - T_PL / 2
def C(cmd, **p): return {"command": cmd, "params": p}
def mm(v): return f"{v:.4f} mm"
def zexpr(z):
    if z >= -189.5: return f"knee_z {'+' if z + 170 >= 0 else '-'} {abs(z + 170):.4f} mm"
    if z <= -283.0: return f"foot_z {'+' if z + 318 >= 0 else '-'} {abs(z + 318):.4f} mm"
    s = (-189.5 - z) / 93.5
    return f"(knee_z - 19.5 mm) + {s:.5f} * ((foot_z + 35 mm) - (knee_z - 19.5 mm))"
PARAMS = [("sp_t", "12.7 mm"), ("sp_y0", "shin_split_y - sp_t/2"), ("sp_bore_d", "17 mm"), ("sp_cl_d", "8.2 mm"),
          ("sp_pin_d", "m4_clear"), ("sp_bow", "3.5 mm"), ("sp_cl_z1", "knee_z - 37 mm"), ("sp_cl_z2", "knee_z - 105 mm"),
          ("sp_pin_z", "foot_z + 12 mm"), ("sp_cut_cl", "0.15 mm")]
def outline_pts():
    return json.load(open(H / "spine_outline.json"))["outline"]
def plate_cmds(body, y0="sp_y0", t="sp_t", add_params=True, cuts=True, sk="SpineSketch"):
    """Commands that make the plate body (used by the spine part and, as a pocket tool, by the shin halves)."""
    from gen_shin import fan_pts, horn_gap_pts, poly_sketch, sk as skp
    import gen_shin
    cmds = [C("parameters.add", name=n, expression=e) for n, e in PARAMS] if add_params else []
    pts = [[mm(x), f"-({zexpr(z)})"] for x, z in outline_pts()]
    cmds += [C("sketch.create", plane="XZ", offset=y0, name=sk), C("sketch.line", points=pts, closed=True), C("sketch.finish"),
             C("solid.extrude", sketch=sk, distance=t, operation="new", body_name=body, name=f"{body}Plate")]
    if not cuts: return cmds
    cyl = lambda nm, d, x, z: C("solid.cylinder", diameter=d, height=f"{t} + 2 mm", base=[x, f"{y0} - 1 mm", z], axis="Y",
                                operation="cut", targets=[body], name=nm)
    cmds += [cyl(f"{body}Bore", "sp_bore_d", "0 mm", "knee_z"),
             cyl(f"{body}Clamp1", "sp_cl_d", f"sp_bow * {math.sin(math.pi * 37 / 118):.4f}", "sp_cl_z1"),
             cyl(f"{body}Clamp2", "sp_cl_d", f"sp_bow * {math.sin(math.pi * 105 / 118):.4f}", "sp_cl_z2"),
             cyl(f"{body}Pin", "sp_pin_d", "0 mm", "sp_pin_z")]
    # rod fan and horn gap keep-outs, 0.15 mm wider than the shin's own cuts
    w0 = gen_shin.W_ROD; gen_shin.W_ROD = w0 + 0.15
    fan = fan_pts(); gen_shin.W_ROD = w0
    def horn(a0=-9.65, bb=25.15):
        out = []
        for a, b in [(a0, -bb), (a0, bb), (25, bb), (25, -bb)]:
            x = f"crank_px + ({a} mm)*cos(crank_phase) + ({b} mm)*sin(crank_phase)"
            z = f"knee_z + crank_pz + ({a} mm)*sin(crank_phase) - ({b} mm)*cos(crank_phase)"
            out.append(skp(x, z))
        return out
    for nm, p in ((f"{body}Fan", fan), (f"{body}Horn", horn())):
        cmds += poly_sketch(nm + "Sketch", f"{y0} - 1 mm", p)
        cmds += [C("solid.extrude", sketch=nm + "Sketch", distance=f"{t} + 2 mm", operation="cut", targets=[body], name=nm)]
    return cmds
if __name__ == "__main__":
    # build spine_outline.json from the original shin STLs
    import trimesh
    from shapely.geometry import Polygon, Point, box
    from shapely.ops import unary_union
    from geom import band_extent, KZ
    ms = [trimesh.load(str(H / f"stl0/{f}.stl")) for f in ("in0", "out0")]
    L, R = [], []
    for z in np.arange(-176.0, -283.0, -2.0):
        e = band_extent(ms, z, Y0, Y0 + T_PL); L.append((e[0] + 2.5, z)); R.append((e[1] - 2.5, z))
    hw = 4.8
    blade = Polygon(R + [(hw + 3.0, -285.0), (-hw - 3.0, -285.0)] + L[::-1])
    neck = box(-hw - 3.0, -286.0, hw + 3.0, -283.0).union(box(-hw, -321.8, hw, -284.0))
    P = unary_union([blade, neck, Point(0, KZ).buffer(RHUB, 180)]).buffer(-3.0, 32).buffer(3.0, 32).buffer(2.0, 32).buffer(-2.0, 32)
    P = P.simplify(0.02)
    pts = [(round(x, 4), round(z, 4)) for x, z in list(P.exterior.coords)[:-1]]
    json.dump({"note": "spine outline, leg frame x/z at nominal parameters (shin_len 148, knee_z -170)", "outline": pts},
              open(H / "spine_outline.json", "w"))
    print(len(pts), "points; area", round(P.area, 1))
