#!/usr/bin/env python3
"""Writes parts/shin_inner.json and parts/shin_outer.json (scratch/shin2 copy; the foot is owned elsewhere).

Helper only: the part JSON files are the source of truth. Numbers that are not
interface dimensions (fan offsets relative to the rocker pin, hex vertex offsets)
are baked in as plain mm offsets added to parameter expressions, so every feature
still follows the shared parameters.
"""
import json, math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from formlib import quad_unit, f4, mm
import spine_lib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def C(cmd, **p):
    return {"command": cmd, "params": p}


def num(v):
    return f"{v:+.4f} mm".replace("+", "+ ").replace("-", "- ")


def sk(xexpr, zexpr):
    """Sketch point on an XZ-plane sketch: sketch x = X, sketch y = -Z."""
    return [xexpr, f"-({zexpr})"]


PX, PZ = "crank_px", "knee_z + crank_pz"          # rocker pin, world X and Z


def pin_pt(dx, dz):
    return sk(f"{PX} {num(dx)}", f"{PZ} {num(dz)}")


def u(deg):
    return math.cos(math.radians(deg)), math.sin(math.radians(deg))


# ---- shared local parameters -------------------------------------------------
LOCAL = [
    ("sh_hub_r", "21.5 mm"),                 # knee hub disc: inside the thigh's R22.5 knee lens
    ("sh_bow", "3.5 mm"),                  # single shallow bow of the blade toward the nose (+x), at mid-span
    ("sh_boss_r", "10.5 mm"),                # rocker horn cheek boss
    ("sh_wb", "12 mm"),                    # beam half-width at its lower end
    ("sh_bz", "foot_z + 30 mm"),           # beam lower end = foot top
    ("sh_stub_r", "8 mm"),                 # foot stub
    ("sh_stub_z0", "foot_z - 4 mm"),
    ("sh_pin_z", "foot_z + 12 mm"),        # foot cross hole
    ("sh_al", "acos((sh_hub_r - sh_boss_r)/crank_r)"),
    ("sh_q", "sqrt(sh_wb^2 + (sh_bz - knee_z)^2)"),
    ("sh_tb", "atan2(sh_bz - knee_z, sh_wb) + acos(sh_hub_r/sh_q)"),
    ("sh_brg_od", "32 mm"), ("sh_brg_w", "10 mm"),                  # 6201-2RS seat (was 6001: D28 x 8)
    ("sh_brg_in1", "shin_y0 + sh_brg_w"),     # 64.6: inner bearing inner face (0.05 off the spine face y 64.65)
    ("sh_brg_out0", "shin_y1 - sh_brg_w"),   # 77.4: outer bearing inner face
    ("sh_shoulder_r", "11 mm"),            # Ø22 passage for the Ø15 spacer
    ("sh_seat_in", "rod_y - fork_seat_span/2"),                 # 63.7
    ("sh_seat_out", "rod_y + fork_seat_span/2"),                # 82.3
    ("sh_gap0", "rod_y - fork_gap/2"),                          # 68.625
    ("sh_gap1", "rod_y + fork_gap/2"),                          # 77.375
    ("sh_cb_d", "8.5 mm"),                 # M4 head counterbore and nut-dome bore
    ("sh_cb_h", "4.15 mm"),                # clamp head counterbore depth (upper nylock seat = spine face y 64.65)
    ("sh_hex_h", "3.4 mm"),                # nylock hex depth
    ("sh_hex_cr", "1 mm"),                 # hex pocket corner radius (D2 end mill; nut e_min 7.66 clears)
    ("sh_cl_z1", "knee_z - 37 mm"),
    ("sh_cl_z2", "knee_z - 105 mm"),
    ("sh_cl_seat_out", "shin_y1 - sh_cb_h"),                    # 83.0
    ("sh_cl_seat_in", "sh_cl_seat_out - fork_seat_span"),       # 64.4: same 18.6 stack as the pivot
    ("sh_zT", "knee_z + sh_hub_r*sin(sh_tb)"),   # where the beam flanks leave the hub circle tangent
    ("sh_wT", "sh_hub_r*cos(sh_tb)"),
    ("sh_yc", "(shin_y0 + shin_y1)/2"),    # blade mid-plane (= the split plane)
    ("sh_cl2_dy", "2.45 mm"),              # lower clamp seats moved inward so the head sits below the thinner blade
    ("sh_edge_r", "6 mm"),                 # leading/trailing edge round on the outer faces
    ("sh_fork_r", "3 mm"),                 # horn cheek round on the fork faces (pin boss R10.5 - rod eye R7.5)
    ("sh_ch_w", "6.2 mm"),                 # lightening channel width (R3.1 ends)
    ("sh_ch_z1", "sh_cl_z1 - 29.1 mm"),    # channel top end-arc centre (-236.1)
    ("sh_ch_z0", "sh_cl_z2 + 10.35 mm"),   # channel bottom end-arc centre: 4.25 counterbore + 3 wall + 3.1
]

# Blade: one loft through rounded sections (superellipse n 3, 24 points). Sections are fitted to the Fusion v46 side
# outline (scratch/leg_form/targets.json, shin): nominal z (knee_z -170 .. sh_bz -288) with the target's front and rear
# edge x there. Each section is centred on the outline's mid-line and spans it; centre offsets are written as
# fractions of sh_bow (3.5 mm, which also places the clamp stations: unchanged) so the bow stays one parameter.
# Half thickness 16.4 -> 13 (blade_b). The last section is the ankle interface (24 x 26, n 3, on the foot axis).
BLADE_FIT = [(-178, 20.78, -20.74), (-186, 20.30, -19.85), (-196, 19.37, -17.70), (-207, 18.30, -15.21),
             (-218, 17.50, -13.53), (-230, 16.93, -11.79), (-242, 16.56, -10.66), (-254, 16.06, -10.04),
             (-266, 15.36, -10.05), (-278, 14.45, -10.30)]
L_NOM = 118.0
N_SH = 3.0
def blade_w(s): return 12.0 + 10.0 * (1 - s) ** 1.8
def blade_b(s): return 16.4 - 3.4 * s ** 3
S_CL1, S_CL2 = 37 / 118, 105 / 118


def rr_quad_unit(a, b, r, k):
    """Rounded-rectangle quadrant from (a, 0) to (0, b), corner radius r, k points evenly by arc length (unit)."""
    segs = [("l", (a, 0), (a, b - r)), ("a", (a - r, b - r), r), ("l", (a - r, b), (0, b))]
    lens = [b - r, math.pi * r / 2, a - r]; tot = sum(lens); out = []
    for i in range(k):
        t = tot * i / k
        if t <= lens[0]:
            x, y = a, t
        elif t <= lens[0] + lens[1]:
            ang = (t - lens[0]) / r
            x, y = a - r + r * math.cos(ang), b - r + r * math.sin(ang)
        else:
            x, y = a - r - (t - lens[0] - lens[1]), b
        out.append((x / a, y / b))
    return out


def sec_pts(xc_expr, a, b_expr, b_num, unit):
    """24-point section about (xc, sh_yc), symmetric in y; unit(a, b) -> quadrant (xi, eta) list."""
    q = unit(a, b_num)
    qs = unit(b_num, a)
    pts = []
    for xi, eta in q:                       # front-up
        pts.append([f"{xc_expr} + {mm(a * xi)}", f"sh_yc + ({b_expr}) * {f4(eta)}"])
    for xi, eta in qs:                      # rear-up (from the top to the rear)
        pts.append([f"{xc_expr} - {mm(a * eta)}", f"sh_yc + ({b_expr}) * {f4(xi)}"])
    for xi, eta in q:                       # rear-down
        pts.append([f"{xc_expr} - {mm(a * xi)}", f"sh_yc - ({b_expr}) * {f4(eta)}"])
    for xi, eta in qs:                      # front-down
        pts.append([f"{xc_expr} + {mm(a * eta)}", f"sh_yc - ({b_expr}) * {f4(xi)}"])
    return pts


def blade_cmds(body):
    cmds = [C("sketch.create", plane="XY", offset="knee_z", name="BladeTop"),
            C("sketch.spline.fit_point", periodic=True,
              points=sec_pts("0 mm", 21.5, "(shin_y1 - shin_y0)/2 - 0.2 mm", 16.2, lambda a, b: rr_quad_unit(a, b, 6.0, 6))),
            C("sketch.finish")]
    secs = [{"sketch": "BladeTop"}]
    for i, (zn, xf, xr) in enumerate(BLADE_FIT):
        s_ = (-170.0 - zn) / L_NOM
        z = f"knee_z + {f4(s_)} * (sh_bz - knee_z)"
        a, c = (xf - xr) / 2, (xf + xr) / 2
        xc = f"sh_bow * {c / 3.5:.5f}"
        bn = 16.2 if zn > -190 else min(16.3, blade_b(s_))   # held inside the face planes (spline overshoot, cheek gap)
        b = f"(shin_y1 - shin_y0)/2 - {mm(16.4 - bn)}"
        # the two sections beside the knee bearing keep the hub's flat faces (R6 corners) so the D32 seat keeps its
        # full wall; the rounded superellipse section starts below the bearing (z -184)
        unit = (lambda aa, bb: rr_quad_unit(aa, bb, 6.0, 6)) if zn > -190 else (lambda aa, bb: quad_unit(aa, bb, N_SH, 6))
        cmds += [C("sketch.create", plane="XY", offset=z, name=f"BladeSection{i}"),
                 C("sketch.spline.fit_point", periodic=True,
                   points=sec_pts(xc, a, b, bn, unit)),
                 C("sketch.finish")]
        secs.append({"sketch": f"BladeSection{i}"})
    cmds += [C("sketch.create", plane="XY", offset="sh_bz", name="AnkleSection"),
             C("sketch.spline.fit_point", periodic=True,
               points=sec_pts("0 mm", blade_w(1.0), f"(shin_y1 - shin_y0)/2 - {mm(16.4 - blade_b(1.0))}", blade_b(1.0),
                              lambda aa, bb: quad_unit(aa, bb, N_SH, 6))),
             C("sketch.finish")]
    secs.append({"sketch": "AnkleSection"})
    cmds.append(C("solid.loft", sections=secs, operation="join", targets=[body], name="Blade"))
    return cmds


# Lightening channel, one on each outer face: 6.2 wide, R3.1 full-round ends, flat floor (straight end mill along Y
# from the outer face; no undercut), centreline an arc through the target outline's mid-line, between the clamp
# stations. Depth below the crown is graded with the side-load bending moment, 0.3 mm at the top end (z -233) to
# 4.0 mm at the bottom end (z -267.75), so no channel section exceeds the 15 MPa print allowable at 2 x 300 N side
# load at the foot (hand check: scratch/shin2/sections.py). A 6 mm channel or a through slot here reaches 18-20 MPa.
CH_W = 6.2
CH_ZC = (-236.1, -264.65)          # end-arc centres, nominal (sh_ch_z1, sh_ch_z0)
CH_D = (0.3, 4.0)                  # depth below the crown at the top and bottom extremes


def crown_b(z):
    return min(16.3, blade_b((-170.0 - z) / L_NOM))


def ch_xc(z):
    return float(np.interp(-z, [205.0, 230.0, 242.0, 254.0, 266.0, 278.0], [1.54, 2.57, 2.95, 3.01, 2.66, 2.08]))


def channel_cmds(inner):
    zt, zb = CH_ZC[0] + CH_W / 2, CH_ZC[1] - CH_W / 2              # extremes
    yt, yb = crown_b(zt) - CH_D[0], crown_b(zb) - CH_D[1]           # floor half-thickness (from sh_yc) at the extremes
    slope = (yt - yb) / (zt - zb)                                   # floor rise in |y - yc| per mm up the shin (> 0)
    nz = 1 / math.sqrt(1 + slope ** 2)
    zm = (CH_ZC[0] + CH_ZC[1]) / 2
    ym = yb + slope * (zm - zb)
    sgn = -1 if inner else 1
    plane = {"origin": ["0 mm", f"sh_yc {'-' if inner else '+'} {mm(ym)}", "(sh_ch_z0 + sh_ch_z1)/2"],
             "x_dir": [1, 0, 0], "y_dir": [0, round(sgn * slope * nz, 5), round(nz, 5)]}
    P = [np.array([ch_xc(z), z]) for z in (CH_ZC[0], zm, CH_ZC[1])]
    (x1, y1), (x2, y2), (x3, y3) = P
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    ux = ((x1**2 + y1**2) * (y2 - y3) + (x2**2 + y2**2) * (y3 - y1) + (x3**2 + y3**2) * (y1 - y2)) / d
    uy = ((x1**2 + y1**2) * (x3 - x2) + (x2**2 + y2**2) * (x1 - x3) + (x3**2 + y3**2) * (x2 - x1)) / d
    n = [(p - np.array([ux, uy])) / np.linalg.norm(p - np.array([ux, uy])) for p in P]
    n = [v if v[0] > 0 else -v for v in n]                          # unit normals toward the front (+x)
    zexp = ["sh_ch_z1", "(sh_ch_z0 + sh_ch_z1)/2", "sh_ch_z0"]
    def pt(i, side):    # sketch (x, y): x = world X, y = distance up the tilted floor from its origin
        x = f"sh_bow * {P[i][0] / 3.5:.5f} + sh_ch_w/2 * {side * n[i][0]:.5f}"
        y = f"({zexp[i]} + sh_ch_w/2 * {side * n[i][1]:.5f} - (sh_ch_z0 + sh_ch_z1)/2) * {1 / nz:.6f}"
        return [x, y]
    return [C("sketch.create", plane=plane, name="ChannelSketch"),
            C("sketch.arc.three_point", start=pt(0, 1), through=pt(1, 1), end=pt(2, 1)),                    # a1 front side
            C("sketch.arc.center_point", center=pt(2, 0), start="a1.end", end=pt(2, -1), clockwise=True),  # a2 bottom end
            C("sketch.arc.three_point", start="a2.end", through=pt(1, -1), end=pt(0, -1)),                 # a3 rear side
            C("sketch.arc.center_point", center=pt(0, 0), start="a3.end", end="a1.start", clockwise=True), # a4 top end
            C("sketch.finish"),
            C("solid.extrude", sketch="ChannelSketch", distance="8 mm", direction="positive" if inner else "negative",
              operation="cut", name="LighteningChannel")]


W_ROD = 4.75 + 1.0        # stem half-width + 1 mm clearance
A1, A2 = -68.0, 44.0      # rod direction in the shin frame over the knee range, 2 deg margin
L_FAN = 60.0
HEX_R = 7.0 / math.sqrt(3)


def outline_sketch(name, y_expr):
    """Hub + horn + tapered beam as one tangent-continuous closed profile."""
    K = sk("0 mm", "knee_z")
    TR = sk("sh_hub_r*cos(sh_tb)", "knee_z + sh_hub_r*sin(sh_tb)")
    TL = sk("-sh_hub_r*cos(sh_tb)", "knee_z + sh_hub_r*sin(sh_tb)")
    A2_ = sk("sh_hub_r*cos(crank_phase - sh_al)", "knee_z + sh_hub_r*sin(crank_phase - sh_al)")
    A1_ = sk("sh_hub_r*cos(crank_phase + sh_al)", "knee_z + sh_hub_r*sin(crank_phase + sh_al)")
    B2 = sk(f"{PX} + sh_boss_r*cos(crank_phase - sh_al)", f"{PZ} + sh_boss_r*sin(crank_phase - sh_al)")
    B1 = sk(f"{PX} + sh_boss_r*cos(crank_phase + sh_al)", f"{PZ} + sh_boss_r*sin(crank_phase + sh_al)")
    P = sk(PX, PZ)
    BR = sk("sh_wb", "sh_bz")
    BL = sk("-sh_wb", "sh_bz")
    return [
        C("sketch.create", plane="XZ", offset=y_expr, name=name),
        C("sketch.line", points=[BL, BR, TR]),                                  # l1, l2
        C("sketch.arc.center_point", center=K, start="l2.end", end=A2_, clockwise=True),   # a1
        C("sketch.line", points=["a1.end", B2]),                                # l3
        C("sketch.arc.center_point", center=P, start="l3.end", end=B1, clockwise=True),    # a2
        C("sketch.line", points=["a2.end", A1_]),                               # l4
        C("sketch.arc.center_point", center=K, start="l4.end", end=TL, clockwise=True),    # a3
        C("sketch.line", points=["a3.end", "l1.start"]),                        # l5
        C("sketch.finish"),
    ]


def poly_sketch(name, y_expr, pts, corner_r=None):
    out = [C("sketch.create", plane="XZ", offset=y_expr, name=name),
           C("sketch.line", points=pts, closed=True)]
    if corner_r:
        out.append(C("sketch.fillet", points=[f"l{i}.end" for i in range(1, len(pts) + 1)],
                     radius=corner_r))
    return out + [C("sketch.finish")]


def horn_gap_pts():
    # rectangle in the pin frame: a along u(phase) (away from the knee), b along u(phase-90)
    pts = []
    for a, b in [(-9.5, -25), (-9.5, 25), (25, 25), (25, -25)]:
        x = f"{PX} + ({a} mm)*cos(crank_phase) + ({b} mm)*sin(crank_phase)"
        z = f"{PZ} + ({a} mm)*sin(crank_phase) - ({b} mm)*cos(crank_phase)"
        pts.append(sk(x, z))
    return pts


def fan_pts():
    """Swept envelope of the rod stem (half-width W_ROD) about the pin, A1..A2."""
    rel = [(0.0, 0.0)]
    n1 = u(A1 - 90)
    rel.append((W_ROD * n1[0], W_ROD * n1[1]))
    steps = 8
    for k in range(steps + 1):
        a = A1 + (A2 - A1) * k / steps
        d = u(a)
        if k == 0:
            rel.append((W_ROD * n1[0] + L_FAN * d[0], W_ROD * n1[1] + L_FAN * d[1]))
        elif k == steps:
            n2 = u(A2 + 90)
            rel.append((W_ROD * n2[0] + L_FAN * d[0], W_ROD * n2[1] + L_FAN * d[1]))
        else:
            r = math.hypot(L_FAN, W_ROD) / math.cos(math.radians((A2 - A1) / steps / 2))
            rel.append((r * d[0], r * d[1]))
    n2 = u(A2 + 90)
    rel.append((W_ROD * n2[0], W_ROD * n2[1]))
    return [pin_pt(dx, dz) for dx, dz in rel]


def hex_pts(cx, cz):
    pts = []
    for k in range(6):
        d = u(30 + 60 * k)      # vertices at +-z: flats face +-x (toward the beam edges)
        pts.append(sk(f"{cx} {num(HEX_R * d[0])}", f"{cz} {num(HEX_R * d[1])}"))
    return pts


def cyl_y(name, d_expr, x, z, y0, h, op="cut", **kw):
    return C("solid.cylinder", diameter=d_expr, height=h, base=[x, y0, z], axis="Y",
             operation=op, name=name, **kw)


def shin_half(inner):
    body = "ShinInner" if inner else "ShinOuter"
    y0, y1 = ("shin_y0", "shin_split_y") if inner else ("shin_split_y", "shin_y1")
    t = f"{y1} - {y0}"
    cmds = [C("parameters.add", name=n, expression=e) for n, e in LOCAL]
    cmds += outline_sketch("OutlineSketch", y0)
    cmds += [C("solid.extrude", distance=t, operation="new", body_name=body, name="Outline"),
             # keep only the hub and horn of the flat profile: cut at the knee axis, where the hub edge runs straight
             # down, so the R6 round below meets the blade's first section (R6 corners) exactly
             C("solid.box", length="200 mm", width="200 mm", height="400 mm", center=["0 mm", "shin_split_y", "knee_z - 200 mm"],
               operation="cut", targets=[body], name="HubCut"),
             # R6 round on the outer face of the hub and horn chain (ends at the cut in the blade's top corner radius)
             C("solid.fillet", edges=[[8.003, 87.4 if not inner else 54.6, -132.34]], radius="sh_edge_r", name="HubEdgeRound")]
    cmds += blade_cmds(body)
    cmds += [C("solid.cylinder", radius="sh_stub_r", height="sh_bz - sh_stub_z0 + 2 mm",
               base=["0 mm", "shin_split_y", "sh_stub_z0"], axis="Z", operation="join", name="FootStub")]
    # keep only this half of the blade and stub
    cy = "shin_split_y + 100 mm" if inner else "shin_split_y - 100 mm"
    cmds += [C("solid.box", length="400 mm", width="200 mm", height="600 mm",
               center=["0 mm", cy, "knee_z"], operation="cut", targets=[body], name="SplitTrim")]
    # fork slot, milled from the mating face
    if inner:
        gy, gd = "sh_gap0", "shin_split_y - sh_gap0 + 1 mm"
    else:
        gy, gd = "shin_split_y - 1 mm", "sh_gap1 - shin_split_y + 1 mm"
    cmds += poly_sketch("HornGapSketch", gy, horn_gap_pts())
    cmds += [C("solid.extrude", distance=gd, operation="cut", name="HornGap")]
    cmds += poly_sketch("RodSweepSketch", gy, fan_pts())
    cmds += [C("solid.extrude", distance=gd, operation="cut", name="RodSweep")]
    # full round on the horn cheek's fork-face perimeter (boss arc + tangent flanks), outside the rod eye's R7.5
    # picked edges only (boss arc and the two flanks): the chain would otherwise run on along the shallow rod-sweep floor
    fy = 68.625 if inner else 77.375
    cmds += [C("solid.fillet", edges=[[8.003, fy, -132.34], [17.29, fy, -147.17], [-6.51, fy, -142.12]], radius="sh_fork_r",
               tangent_chain=False, name="ForkEdgeRound")]
    # knee bearing seat and spacer passage
    if inner:
        cmds += [cyl_y("BearingPocket", "sh_brg_od", "0 mm", "knee_z", "shin_y0 - 1 mm",
                       "sh_brg_in1 - shin_y0 + 1 mm")]
    else:
        cmds += [cyl_y("BearingPocket", "sh_brg_od", "0 mm", "knee_z", "sh_brg_out0",
                       "shin_y1 - sh_brg_out0 + 1 mm")]
    cmds += [cyl_y("SpacerPassage", "2*sh_shoulder_r", "0 mm", "knee_z", "shin_y0 - 1 mm",
                   "shin_y1 - shin_y0 + 2 mm")]
    # rocker pivot
    cmds += [cyl_y("PivotBore", "pivot_sleeve_od + 0.1 mm", PX, PZ, "shin_y0 - 1 mm",
                   "shin_y1 - shin_y0 + 2 mm")]
    if inner:
        cmds += [cyl_y("PivotNutBore", "sh_cb_d", PX, PZ, "shin_y0 - 1 mm",
                       "sh_seat_in - sh_hex_h - shin_y0 + 1 mm")]
        cmds += poly_sketch("PivotHexSketch", "sh_seat_in - sh_hex_h", hex_pts(PX, PZ), "sh_hex_cr")
        cmds += [C("solid.extrude", distance="sh_hex_h", operation="cut", name="PivotHex")]
    else:
        cmds += [cyl_y("PivotHeadBore", "sh_cb_d", PX, PZ, "sh_seat_out",
                       "shin_y1 - sh_seat_out + 1 mm")]
    # clamp screws with compression sleeves
    for i, zc in ((1, "sh_cl_z1"), (2, "sh_cl_z2")):
        cx = f"sh_bow * {f4(math.sin(math.pi * (S_CL1 if i == 1 else S_CL2)))}"
        dy = "" if i == 1 else " - sh_cl2_dy"
        seat_in, seat_out = f"(sh_cl_seat_in{dy})", f"(sh_cl_seat_out{dy})"
        cmds += [cyl_y(f"ClampSleeve{i}", "sleeve_od + 0.1 mm", cx, zc, seat_in,
                       f"{seat_out} - {seat_in}")]
        if inner:
            cmds += [cyl_y(f"ClampNutBore{i}", "sh_cb_d", cx, zc, "shin_y0 - 1 mm",
                           f"{seat_in} - sh_hex_h - shin_y0 + 1 mm")]
            cmds += poly_sketch(f"ClampHexSketch{i}", f"{seat_in} - sh_hex_h",
                                hex_pts(cx, zc), "sh_hex_cr")
            cmds += [C("solid.extrude", distance="sh_hex_h", operation="cut", name=f"ClampHex{i}")]
        else:
            cmds += [cyl_y(f"ClampHeadBore{i}", "sh_cb_d", cx, zc, seat_out,
                           "sh_cb_h + sh_cl2_dy + 1 mm")]
    cmds += channel_cmds(inner)
    # foot cross pin
    cmds += [cyl_y("FootPinHole", "m4_clear", "0 mm", "sh_pin_z", "shin_y0 - 1 mm",
                   "shin_y1 - shin_y0 + 2 mm")]
    # 6061 spine pocket: the spine plate itself (same commands as parts/shin_spine.json) as a tool, grown 0.15 mm
    from spine_lib import plate_cmds
    cmds += plate_cmds("SpineTool", add_params=True, sk="SpinePocketSketch")
    cmds += [C("solid.combine", target=body, tools=["SpineTool"], operation="cut", offset="sp_cut_cl", keep_tools=False,
               name="SpinePocket")]
    cmds += [C("material.assign", bodies=[body], material="PLA"),
             C("appearance.assign", bodies=[body], color="#9a9b98")]
    if inner:
        setups = ("-Y (outer face, y 54.6): 6201 bearing pocket D32 to y 64.6 (spine face is the shoulder), D22 passage, D6.1 pivot bore, "
                  "D8.5 bores + 7 AF hex pockets (pivot, 2 clamps; hex corners r1 with a D2 end mill), "
                  "D8.1 sleeve bores, D4.5 foot pin hole, 3-axis finish of the half-round stub and the lofted outer face "
                  "(ball end mill along Y), R6 hub/horn round (ball or corner-round cutter along Y), lightening channel "
                  "6.2 wide R3.1 ends with a flat floor 6.4 deg to the face plane, 0.3 -> 3.7 mm deep (D6 flat end mill "
                  "along Y, 3-axis ramp). "
                  "+Y (mating face, y 71): face, outline contour (side of tool), 6.4 deep spine pocket (spine outline +0.15, flat floor y 64.5, R3 convex-corner rounds on the spine give R3.15 inside corners), fork slot pocket 2.375 deep, R3 fork-face "
                  "round on the horn (corner-round cutter along Y). "
                  "Print on the mating face (layers parallel to XZ; bending stress runs along Z in-plane), support under "
                  "the open fork slot.")
    else:
        setups = ("+Y (outer face, y 87.4): 6201 bearing pocket D32 from y 77.4 (spine face is the shoulder), D22 passage, D6.1 pivot bore, "
                  "D8.5 head counterbores (pivot 5.1 deep, clamps 4.4 deep), D8.1 sleeve bores, "
                  "D4.5 foot pin hole, 3-axis finish of the half-round stub and the lofted outer face (ball end mill along Y), "
                  "R6 hub/horn round, lightening channel 6.2 wide R3.1 ends, flat floor 6.4 deg to the face plane, "
                  "0.3 -> 3.7 mm deep (D6 flat end mill along Y, 3-axis ramp). "
                  "-Y (mating face, y 71): face, outline contour (side of tool), 6.4 deep spine pocket (floor y 77.5), fork slot pocket 6.375 deep, R3 fork-face "
                  "round on the horn (corner-round cutter along Y). "
                  "Print on the mating face (layers parallel to XZ; bending stress runs along Z in-plane), support under "
                  "the open fork slot.")
    meta = {"bodies": [body], "mirror_y": True,
            "material": "PETG-CF print first (PLA stand-in), 6061 CNC later",
            "process": "FDM print; CNC 2-setup later",
            "setups": setups}
    return {"meta": meta, "commands": cmds}


def foot():
    """Tapered rounded pad: a revolve about the foot's vertical axis of a cone tangent to the R22 contact sphere
    (sole = the sphere below its tangent latitude), flat ankle face with an R3 round. Cross pin M4 x 25 + nyloc in a
    head counterbore and a hex pocket, 18.6 apart like the other M4 joints."""
    R, rt, ht = 22.0, 14.5, 30.0
    rho = math.hypot(rt, ht); phi = math.atan2(ht, rt) - math.acos(R / rho)      # tangent latitude
    tx, tz = R * math.cos(phi), R * math.sin(phi)
    cmds = [C("parameters.add", name=n, expression=e) for n, e in [
        ("ft_top_z", "foot_z + 30 mm"),                  # = sh_bz, the shin's ankle face
        ("ft_top_r", "14.5 mm"),                         # ankle face radius (covers the shin's 24 x 26 ankle section)
        ("ft_sock_d", "16.3 mm"), ("ft_sock_z0", "foot_z - 4 mm"), ("ft_pin_z", "foot_z + 12 mm"),
        ("ft_seat_out", "shin_split_y + fork_seat_span/2"),   # 80.3: M4 head seat
        ("ft_seat_in", "shin_split_y - fork_seat_span/2"),    # 61.7: nyloc seat
        ("ft_hex_h", "6 mm")]]
    # profile on the XZ plane through the foot axis (sketch x = X, sketch y = -Z), offset to y = shin_split_y
    T = [mm(tx), f"-(foot_z + {mm(tz)})"]
    cmds += [
        C("sketch.create", plane="XZ", offset="shin_split_y", name="PadProfile"),
        C("sketch.line", points=[["0 mm", "-(foot_z - foot_r)"], ["0 mm", "-ft_top_z"], ["ft_top_r", "-ft_top_z"], T]),
        C("sketch.arc.three_point", start=T, through=[mm(R * math.cos(math.radians(-45))), f"-(foot_z - {mm(R * math.sin(math.radians(45)))})"],
          end=["0 mm", "-(foot_z - foot_r)"]),
        C("sketch.fillet", points=["l2.end"], radius="3 mm"),
        C("sketch.finish"),
        C("solid.revolve", sketch="PadProfile", axis={"origin": [0, "shin_split_y", 0], "dir": [0, 0, 1]}, angle="360 deg",
          operation="new", body_name="Foot", name="Pad"),
        C("solid.cylinder", diameter="ft_sock_d", height="ft_top_z - ft_sock_z0 + 1 mm",
          base=["0 mm", "shin_split_y", "ft_sock_z0"], axis="Z", operation="cut", name="StubSocket"),
        cyl_y("CrossHole", "m4_clear", "0 mm", "ft_pin_z", "shin_split_y - foot_r - 1 mm", "2*foot_r + 2 mm"),
        cyl_y("HeadCbore", "sh_cb_d", "0 mm", "ft_pin_z", "ft_seat_out", "foot_r"),
    ]
    cmds += poly_sketch("NutHexSketch", "ft_seat_in", hex_pts("0 mm", "ft_pin_z"), "sh_hex_cr")
    cmds += [
        C("solid.extrude", distance="foot_r", direction="negative", operation="cut", name="NutHex"),
        C("material.assign", bodies=["Foot"], material="ABS Plastic"),
        C("appearance.assign", bodies=["Foot"], color="#111111"),
    ]
    meta = {"bodies": ["Foot"], "mirror_y": True,
            "material": "TPU 95A, printed or cast (ABS Plastic stand-in)",
            "process": "FDM print standing on the flat ankle face (sole up), no supports: the socket opens on the bed, "
                       "the cone flank leans 15 deg, the cross holes bridge 4.5 / 8.5 mm",
            "setups": ("Mould split or print only (elastomer). Straight access: socket from +Z, cross hole, head "
                       "counterbore (D8.5, seat at y 80.3) from +Y, nyloc hex pocket (7 AF, seat at y 61.7) from -Y. "
                       "Sole: the R22 contact sphere below the tangent latitude, centred at (0, shin_split_y, foot_z).")}
    return {"meta": meta, "commands": [C("parameters.add", name="sh_cb_d", expression="8.5 mm"),
                                       C("parameters.add", name="sh_hex_cr", expression="1 mm")] + cmds}


if __name__ == "__main__":
    # usage: gen_shin.py [OUTDIR] [suffix]   writes OUTDIR/shin_inner{suffix}.json, shin_outer{suffix}.json
    args = sys.argv[1:]
    out_dir = pathlib.Path(args[0]) if args else ROOT / "parts"
    suffix = args[1] if len(args) > 1 else ""
    for k, inner in (("shin_inner", True), ("shin_outer", False)):
        out_dir.joinpath(f"{k}{suffix}.json").write_text(json.dumps(shin_half(inner), indent=1) + "\n")
        print("wrote", out_dir / f"{k}{suffix}.json")
