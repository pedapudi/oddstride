"""Master-profile thigh form (knee_end, method 3): ONE closed side profile of lines and tangent arcs (hub arc R44.6
about the hip axis, convex shoulder arc, line, concave waist arc, line, knee arc R21.5 about the knee axis, line, rear
convex arc, line), extruded across the thigh. Outboard face: one slanted plane (y 97 at the hip axis, 99.5 at the knee
axis); inboard limb face: one slanted plane (y 46 at the hip axis, 43 at the knee axis), the part inboard of it kept
within R47 about the hip axis. One R1 perimeter round per face, R2 on the concave inboard junction. Shallow knee caps
(1.5 proud) blended with R2. Tangent points are parameter expressions, so the profile stays tangent when thigh_len moves
the knee (the waist and rear-arc centres scale with knee_z; the hub-side shoulder arc does not)."""
import math
import numpy as np
from formlib import C, P, f4, mm

L0 = 170.0
# fitted to the validated v1 stations (t/fit2.py): centres (x, z at thigh_len 170), signed radius (+ convex, - concave)
RH, RK = 44.6, 21.5
TH = 10.499                              # hub/shoulder tangent angle on the hub arc (deg above +x)
RC = 77.855                              # convex shoulder arc, internally tangent to the hub arc at TH
CW, RW = (59.172, -111.614), 58.737      # concave front waist arc
CB, RB = (154.696, -61.150), 200.400     # convex rear arc

PARAMS = [P("th_in_r", "47 mm", comment="inboard part (y < inner face) kept within this radius about the hip axis"),
          P("th_seam_y", "12 mm", comment="R44 barrel from the cup seam (th_web_y0) to here"),
          P("th_r1", "5 mm", comment="R1 perimeter round (radius family R1 / R2 / R3)"),
          P("th_r2", "3.2 mm", comment="R2 feature blends and internal milled corners"),
          P("th_r3", "0.8 mm", comment="R3 edge breaks on openings and recess rims"),
          P("th_face_out", "cheek_out_y1 + 1 mm", comment="outboard face plane at the hip axis (Fusion limb face y 97)"),
          P("th_face_knee", "cheek_out_y1 + 3.5 mm", comment="outboard face plane at the knee axis (Fusion knee face y 100)"),
          P("th_in_knee", "cheek_in_y0 - 3 mm", comment="inboard face plane at the knee axis (th_y_in at the hip axis)"),
          P("th_cap_h", "1.5 mm", comment="knee cap rise above the face (head top / nyloc top at the crown)"),
          P("th_cap_ro", "14 mm", comment="knee cap foot radius"),
          P("th_head_rr", "7.25 mm", comment="knee bolt head recess radius (M8 ISO 4762 head Ø13 + 1.5)"),
          P("th_nut_af", "13.3 mm", comment="knee nyloc hex pocket across flats (M8 nut 13 AF)")]


def face_y(base, knee, z):
    """expression of a slanted face plane's y at height z (z an expression), through base at z 0 and knee at knee_z"""
    return f"{base} + ({knee} - {base}) * ({z}) / knee_z"


# ---- tangent geometry as parameters --------------------------------------------------------------------------------
def _num_tangents(c1, p1, c2, p2):
    c1, c2 = np.array(c1, float), np.array(c2, float)
    D = c2 - c1; L = np.linalg.norm(D); u = D / L; v = np.array([-u[1], u[0]]); k = (p1 - p2) / L
    return [(sd, c1 + p1 * (k * u + sd * math.sqrt(1 - k * k) * v), c2 + p2 * (k * u + sd * math.sqrt(1 - k * k) * v))
            for sd in (1, -1)]


def tangent_params(tag, c1, p1, c2, p2, c1n, c2n, want):
    """parameters for the common tangent of circles c1 (expressions, numeric c1n) and c2; `want(q1, q2)` picks the side
    on the numeric geometry. Defines {tag}_ax, {tag}_az (point on circle 1), {tag}_bx, {tag}_bz (point on circle 2)."""
    sd = [t for t in _num_tangents(c1n, p1, c2n, p2) if want(t[1], t[2])]
    assert sd, tag
    sd = sd[0][0]
    t = f"th_{tag}"
    return [P(f"{t}_dx", f"({c2[0]}) - ({c1[0]})"), P(f"{t}_dz", f"({c2[1]}) - ({c1[1]})"),
            P(f"{t}_l", f"sqrt({t}_dx * {t}_dx + {t}_dz * {t}_dz)"),
            P(f"{t}_k", f"({mm(p1)} - {mm(p2)}) / {t}_l"), P(f"{t}_s", f"sqrt(1 - {t}_k * {t}_k)"),
            P(f"{t}_nx", f"{t}_k * {t}_dx / {t}_l + {sd} * {t}_s * (-{t}_dz) / {t}_l"),
            P(f"{t}_nz", f"{t}_k * {t}_dz / {t}_l + {sd} * {t}_s * {t}_dx / {t}_l"),
            P(f"{t}_ax", f"({c1[0]}) + {mm(p1)} * {t}_nx"), P(f"{t}_az", f"({c1[1]}) + {mm(p1)} * {t}_nz"),
            P(f"{t}_bx", f"({c2[0]}) + {mm(p2)} * {t}_nx"), P(f"{t}_bz", f"({c2[1]}) + {mm(p2)} * {t}_nz")]


def mid_params(tag, c, r, a, b, major=False):
    """midpoint of the arc of circle c (expressions), radius r (mm number), from point a to point b (expression pairs);
    major: the arc is longer than 180 deg (midpoint opposite the chord midpoint)"""
    t = f"th_{tag}"; sg = "-" if major else ""
    return [P(f"{t}_wx", f"(({a[0]}) + ({b[0]})) / 2 - ({c[0]})"), P(f"{t}_wz", f"(({a[1]}) + ({b[1]})) / 2 - ({c[1]})"),
            P(f"{t}_wl", f"sqrt({t}_wx * {t}_wx + {t}_wz * {t}_wz)"),
            P(f"{t}_mx", f"({c[0]}) {sg or '+'} {mm(r)} * {t}_wx / {t}_wl"), P(f"{t}_mz", f"({c[1]}) {sg or '+'} {mm(r)} * {t}_wz / {t}_wl")]


def profile_params():
    e = (math.cos(math.radians(TH)), math.sin(math.radians(TH)))
    cH, cK = ("0 mm", "0 mm"), ("0 mm", "knee_z")
    cC = (mm((RH - RC) * e[0]), mm((RH - RC) * e[1]))
    cW = (mm(CW[0]), f"knee_z * {f4(-CW[1] / L0)}")
    cB = (mm(CB[0]), f"knee_z * {f4(-CB[1] / L0)}")
    nC = ((RH - RC) * e[0], (RH - RC) * e[1]); nK = (0, -L0)
    ps = [P("th_hc_x", mm(RH * e[0])), P("th_hc_z", mm(RH * e[1]))]
    # front: C -> W (line T1), W -> K (line T2); rear: K -> B (line T3), B -> H (line T4)
    ps += tangent_params("t1", cC, RC, cW, -RW, nC, CW, lambda a, b: a[1] > b[1] and a[0] > 0)
    ps += tangent_params("t2", cW, -RW, cK, RK, CW, nK, lambda a, b: a[1] > b[1] and b[0] > 0 and b[1] > -L0)
    ps += tangent_params("t3", cK, RK, cB, RB, nK, CB, lambda a, b: a[0] < 0 and a[1] < b[1] and a[1] > -L0 - RK)
    ps += tangent_params("t4", cB, RB, cH, RH, CB, (0, 0), lambda a, b: b[0] < 0 and a[1] < b[1] and abs(b[1]) < 10)
    T = lambda t, e: (f"th_{t}_{e}x", f"th_{t}_{e}z")
    hc = ("th_hc_x", "th_hc_z")
    ps += mid_params("mh", cH, RH, T("t4", "b"), hc)                      # hub arc over the top
    ps += mid_params("mc", cC, RC, hc, T("t1", "a"))                      # shoulder arc
    ps += mid_params("mw", cW, RW, T("t1", "b"), T("t2", "a"))            # waist arc
    ps += mid_params("mk", cK, RK, T("t2", "b"), T("t3", "a"), major=True)  # knee arc round the bottom
    ps += mid_params("mb", cB, RB, T("t3", "b"), T("t4", "a"))            # rear arc
    return ps


def sk(p):               # (x, z) expressions -> XZ sketch point (x, -z)
    return [p[0], f"-({p[1]})"]


def outline_sketch(name, y_expr):
    T = lambda t, e: (f"th_{t}_{e}x", f"th_{t}_{e}z")
    M = lambda t: (f"th_{t}_mx", f"th_{t}_mz")
    hc = ("th_hc_x", "th_hc_z")
    arc = lambda a, m, b: C("sketch.arc.three_point", start=sk(a), through=sk(m), end=sk(b))
    line = lambda a, b: C("sketch.line", points=[sk(a), sk(b)])
    return [C("sketch.create", plane="XZ", offset=y_expr, name=name),
            arc(T("t4", "b"), M("mh"), hc), arc(hc, M("mc"), T("t1", "a")), line(T("t1", "a"), T("t1", "b")),
            arc(T("t1", "b"), M("mw"), T("t2", "a")), line(T("t2", "a"), T("t2", "b")),
            arc(T("t2", "b"), M("mk"), T("t3", "a")), line(T("t3", "a"), T("t3", "b")),
            arc(T("t3", "b"), M("mb"), T("t4", "a")), line(T("t4", "a"), T("t4", "b"))]


def big_ring_cut(name, r_expr, y0, y1):
    """cut everything outside radius r_expr about the hip axis between y0 and y1"""
    return [C("sketch.create", plane="XZ", offset=y0, name=f"{name}Sketch"),
            C("sketch.rectangle.two_point", p0=["-300 mm", "-120 mm"], p1=["300 mm", "400 mm"]),
            C("sketch.circle.center", center=["0 mm", "0 mm"], radius=r_expr),
            C("sketch.finish"),
            C("solid.extrude", profiles=[{"point": [250, 300]}], distance=f"({y1}) - ({y0})", operation="cut", name=name)]


def wedge(name, pts):
    """closed YZ-plane polygon (sketch x = Y, sketch y = Z) extruded through the part along X"""
    return [C("sketch.create", plane="YZ", name=f"{name}Sketch"), C("sketch.line", points=pts, closed=True), C("sketch.finish")]


def knee_cap(name, body, side):
    """shallow dome on one face round the knee axis: crown th_cap_h above the face plane at the knee axis, foot at
    th_cap_ro, revolved about the knee axis and blended into the face with R2"""
    face = "th_face_knee" if side > 0 else "th_in_knee"
    sg = "+" if side > 0 else "-"
    # crown to foot in one fair spline that meets the slanted face at about 3 deg and runs just below it: the cap
    # blends into the face without a separate fillet (the face slope is 0.84 deg)
    rise = ((0, 1), (0.3, 0.93), (0.55, 0.72), (0.75, 0.42), (0.9, 0.17), (1.0, 0.05), (1.1, 0.0), (1.2, -0.07))
    prof = [[f"th_cap_ro * {f4(t)}" if t else "0 mm", f"{face} {sg} th_cap_h * {f4(k)}"] for t, k in rise]
    base = f"{face} {'-' if side > 0 else '+'} 2 mm"
    return [C("sketch.create", plane="XY", offset="knee_z", name=f"{name}Sketch"),
            C("sketch.spline.fit_point", points=prof),
            C("sketch.line", points=[prof[-1], ["th_cap_ro * 1.2", base], ["0 mm", base], prof[0]]),
            C("sketch.finish"),
            C("solid.revolve", sketch=f"{name}Sketch", axis={"origin": [0, 0, "knee_z"], "dir": [0, 1, 0]}, angle="360 deg",
              operation="join", targets=[body], name=name)]


def form(body, steps=99, kz=-170.0):
    fo = lambda z: face_y("th_face_out", "th_face_knee", z)
    fi = lambda z: face_y("th_y_in", "th_in_knee", z)
    num_out = lambda z: 97 + 2.5 * z / kz
    num_in = lambda z: 46 - 3.0 * z / kz
    cmds = profile_params() + outline_sketch("Profile", "th_web_y0") + [C("sketch.finish"),
        C("solid.extrude", sketch="Profile", distance="th_face_knee + 4 mm - th_web_y0", operation="new", body_name=body, name="Form")]
    # outboard face: one slanted plane
    cmds += wedge("OutFace", [[fo("60 mm"), "60 mm"], [fo("knee_z - 60 mm"), "knee_z - 60 mm"],
                              ["th_face_knee + 20 mm", "knee_z - 60 mm"], ["th_face_knee + 20 mm", "60 mm"]])
    cmds += [C("solid.extrude", sketch="OutFaceSketch", distance="300 mm", direction="symmetric", operation="cut",
               targets=[body], name="OutFace"),
             C("solid.fillet", edges=[[-45.6, round(num_out(-50), 2), -50]], radius="th_r1", name="EdgeOut")]
    if steps < 2: return cmds
    # inboard: the part below the inner face kept within th_in_r; the limb's inner face one slanted plane
    cmds += big_ring_cut("InboardCut", "th_in_r", "th_web_y0 - 1 mm", "th_in_knee")
    cmds += wedge("InFace", [["th_in_knee", "knee_z"], [fi("60 mm"), "60 mm"], ["th_in_knee", "60 mm"]])
    cmds += [C("solid.extrude", sketch="InFaceSketch", distance="300 mm", direction="symmetric", operation="new",
               body_name="InFaceTool", name="InFaceTool"),
             C("solid.cylinder", radius="th_in_r", base=[0, 0, 0], axis="Y", height="th_face_out", operation="cut",
               targets=["InFaceTool"], name="InFaceKeepHub"),
             C("solid.combine", target=body, tools=["InFaceTool"], operation="cut", name="InFace")]
    cmds += big_ring_cut("SeamCut", "th_head_r", "th_web_y0 - 1 mm", "th_seam_y")
    cmds += [C("solid.cylinder", radius="hub_r", base=[0, 0, 0], axis="Y", height="th_web_y0 + 0.5 mm",
               operation="join", targets=[body], name="HubDisc"),
             C("solid.fillet", edges=[[0, round(num_in(-47), 2), -47]], radius="th_r2", name="EdgeInboard"),
             C("solid.fillet", edges=[[-44.6, round(num_in(-80), 2), -80]], radius="th_r1", name="EdgeIn")]
    if steps < 3: return cmds
    cmds += knee_cap("KneeCapOut", body, 1)
    cmds += knee_cap("KneeCapIn", body, -1)
    return cmds


def outline_xz(n=400):
    """numeric closed outline at thigh_len 170 (for station resampling)"""
    e = np.array([math.cos(math.radians(TH)), math.sin(math.radians(TH))]); cC = (RH - RC) * e; hc = RH * e
    def pick(c1, p1, c2, p2, want):
        return [t for t in _num_tangents(c1, p1, c2, p2) if want(t[1], t[2])][0][1:]
    t1 = pick(cC, RC, CW, -RW, lambda a, b: a[1] > b[1] and a[0] > 0)
    t2 = pick(CW, -RW, (0, -L0), RK, lambda a, b: a[1] > b[1] and b[0] > 0 and b[1] > -L0)
    t3 = pick((0, -L0), RK, CB, RB, lambda a, b: a[0] < 0 and a[1] < b[1] and a[1] > -L0 - RK)
    t4 = pick(CB, RB, (0, 0), RH, lambda a, b: b[0] < 0 and a[1] < b[1] and abs(b[1]) < 10)
    def arc(c, r, a, b, major=False):
        c = np.array(c, float); a0 = math.atan2(a[1] - c[1], a[0] - c[0]); a1 = math.atan2(b[1] - c[1], b[0] - c[0])
        d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        if major: d = d - 2 * math.pi * np.sign(d)
        return [c + r * np.array([math.cos(a0 + d * s), math.sin(a0 + d * s)]) for s in np.linspace(0, 1, n)]
    pts = arc((0, 0), RH, t4[1], hc) + arc(cC, RC, hc, t1[0]) + list(np.linspace(t1[0], t1[1], n)) + arc(CW, RW, t1[1], t2[0]) \
        + list(np.linspace(t2[0], t2[1], n)) + arc((0, -L0), RK, t2[1], t3[0], True) + list(np.linspace(t3[0], t3[1], n)) \
        + arc(CB, RB, t3[1], t4[0]) + list(np.linspace(t4[0], t4[1], n))
    return np.array(pts)
