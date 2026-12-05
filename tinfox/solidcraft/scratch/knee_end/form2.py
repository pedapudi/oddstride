"""Master-outline thigh form (knee_end, method 2): one closed side outline (hub arc R44 about the hip axis, front and
rear splines through the stations, knee arc R21.5 about the knee axis, tangent at the four joins), extruded across the
thigh, inboard part limited to R52 about the hip axis, one perimeter fillet per face, shallow caps blended by fillets."""
import math
from formlib import C, P, f4, mm

L0 = 170.0
HUB_R, KNEE_R, B_DEG = 44.0, 21.5, -15.0
# (s below the hip axis at thigh_len 170, x) front and rear outline points between the hub arc and the knee arc
FRONT = [(20, 41.5), (30, 38.5), (40, 35.8), (50, 31.5), (60, 25.2), (70, 16.7), (80, 8.4), (90, 3.0), (100, 1.4),
         (110, 0.8), (120, 1.0), (130, 3.2), (140, 7.3), (150, 13.2), (158, 17.9)]
REAR = [(20, -44.4), (30, -44.8), (40, -45.3), (50, -45.6), (60, -45.3), (70, -44.5), (80, -43.6), (90, -42.2),
        (100, -40.6), (110, -39.0), (120, -37.2), (130, -34.0), (140, -30.2), (150, -26.4), (158, -23.6)]
PARAMS = [P("th_in_r", "47 mm", comment="inboard part (y < th_y_in) limited to this radius about the hip axis"),
          P("th_seam_y", "12 mm", comment="R44 barrel from the cup seam (th_web_y0) to here"),
          P("th_edge_r", "6 mm", comment="perimeter edge round (= shin top edge R6)"),
          P("th_face_out", "cheek_out_y1 + 1 mm", comment="outer face of the thigh (Fusion limb face y 97)"),
          P("th_dome_r", "34 mm", comment="hub dome radius on the outer face"), P("th_dome_h", "3 mm", comment="hub dome rise"),
          P("th_ring_h", "3 mm", comment="knee ring rise above the face (outer crown y 100 = Fusion knee face)"),
          P("th_ring_ro", "14 mm", comment="knee ring foot radius"),
          P("th_cap_rro", "8.5 mm", comment="outer knee recess radius (Ø17: M8 head Ø13 + hex key)")]


def zpt(x, s):           # sketch point (x, -z) on the XZ plane, z scaled with knee_z
    return [mm(x), f"-(knee_z * {f4(s / L0)})"]


HUB_RO = 44.6    # outline hub arc radius (the R44 barrel below th_seam_y sits 0.6 inside it: a reveal, no coincident faces)


NH, NK, STEP = 32, 14, 1


def outline_points():
    """closed list of sketch points (x, -z): hub arc R44.6 about the hip axis from the rear (180 deg) over the top to
    B_DEG, front stations, knee arc R21.5 about the knee axis round the bottom, rear stations; spacing about 6 to 10 mm"""
    pts = []
    for i in range(0, NH + 1):                                  # 180 .. -15 deg, 195 deg in 32 steps (4.7 mm)
        a = math.radians(180 - (180 - B_DEG) * i / NH)
        pts.append([mm(HUB_RO * math.cos(a)), mm(-HUB_RO * math.sin(a))])
    pts += [zpt(x, s) for s, x in FRONT[::STEP]]
    for i in range(0, NK + 1):                                  # knee 0 .. -180 deg (below), 14 steps (4.8 mm)
        a = math.radians(-180 * i / NK)
        pts.append([mm(KNEE_R * math.cos(a)), f"-knee_z - {mm(KNEE_R * math.sin(a))}" if KNEE_R * math.sin(a) >= 0 else f"-knee_z + {mm(-KNEE_R * math.sin(a))}"])
    pts += [zpt(x, s) for s, x in list(reversed(REAR))[::STEP]]
    return pts


def outline_sketch(name, y_expr):
    return [C("sketch.create", plane="XZ", offset=y_expr, name=name),
            C("sketch.spline.fit_point", points=outline_points(), periodic=True)]


def big_ring_cut(name, r_expr, y0, y1):
    """cut everything outside radius r_expr about the hip axis between y0 and y1"""
    return [C("sketch.create", plane="XZ", offset=y0, name=f"{name}Sketch"),
            C("sketch.rectangle.two_point", p0=["-300 mm", "-120 mm"], p1=["300 mm", "400 mm"]),
            C("sketch.circle.center", center=["0 mm", "0 mm"], radius=r_expr),
            C("sketch.finish"),
            C("solid.extrude", profiles=[{"point": [250, 300]}], distance=f"({y1}) - ({y0})", operation="cut", name=name)]


def dome(name, body):
    """shallow hub dome on the outer face: y = face + h (1 - (r/R)^2), blended into the face by a fillet"""
    pts = [[f"th_dome_r * {f4(t)}" if t > 0 else "0 mm", f"th_face_out + th_dome_h * {f4(1 - t * t)}"] for t in (1, .85, .7, .55, .4, .25, .1, 0)]
    return [C("sketch.create", plane="XY", name=f"{name}Sketch"),
            C("sketch.line", points=[pts[-1], ["0 mm", "th_face_out - 1 mm"], ["th_dome_r", "th_face_out - 1 mm"], pts[0]]),
            C("sketch.spline.fit_point", points=pts),
            C("sketch.finish"),
            C("solid.revolve", sketch=f"{name}Sketch", axis="Y", angle="360 deg", operation="join", targets=[body], name=name),
            C("solid.fillet", edges=[[0, 97, 34]], radius="8 mm", name=f"{name}Blend")]


def knee_ring(name, body, side):
    """raised ring round the knee recess on one face (side +1 outer face th_face_out, -1 inner face th_y_in): crown
    th_ring_h above the face at mid-ring, rounded lip into the recess, foot at th_ring_ro blended by a small fillet"""
    face, rr = ("th_face_out", "th_cap_rro") if side > 0 else ("th_y_in", "th_cap_rr")
    sg = "+" if side > 0 else "-"
    ys = lambda k: f"{face} {sg} th_ring_h * {f4(k)}"
    prof = [[f"{rr}", ys(0.75)], [f"{rr} + (th_ring_ro - {rr}) * 0.15", ys(0.95)], [f"{rr} + (th_ring_ro - {rr}) * 0.4", ys(1.0)],
            [f"{rr} + (th_ring_ro - {rr}) * 0.7", ys(0.8)], [f"{rr} + (th_ring_ro - {rr}) * 0.9", ys(0.35)], ["th_ring_ro", ys(0)]]
    base = f"{face} {'-' if side > 0 else '+'} 1 mm"
    y0 = 97 if side > 0 else 46
    return [C("sketch.create", plane="XY", offset="knee_z", name=f"{name}Sketch"),
            C("sketch.spline.fit_point", points=prof),
            C("sketch.line", points=[prof[-1], ["th_ring_ro", base], [rr, base], prof[0]]),
            C("sketch.finish"),
            C("solid.revolve", sketch=f"{name}Sketch", axis={"origin": [0, 0, "knee_z"], "dir": [0, 1, 0]}, angle="360 deg",
              operation="join", targets=[body], name=name),
            C("solid.fillet", edges=[[14, y0, -170]], radius="1.5 mm", name=f"{name}Blend")]


def form(body, steps=99):
    cmds = outline_sketch("Outline", "th_web_y0") + [C("sketch.finish"),
        C("solid.extrude", sketch="Outline", distance="th_face_out - th_web_y0", operation="new", body_name=body, name="Form"),
        C("solid.fillet", edges=[[-45.6, 97, -50]], radius="th_edge_r", name="EdgeOut")]
    cmds += big_ring_cut("InboardCut", "th_in_r", "th_web_y0 - 1 mm", "th_y_in")
    cmds += big_ring_cut("SeamCut", "th_head_r", "th_web_y0 - 1 mm", "th_seam_y")
    cmds += [C("solid.cylinder", radius="hub_r", base=[0, 0, 0], axis="Y", height="th_web_y0 + 0.5 mm",
               operation="join", targets=[body], name="HubDisc"),
             C("solid.fillet", edges=[[0, 46, -47]], radius="th_edge_r", name="EdgeInboard"),
             C("solid.fillet", edges=[[-43.6, 46, -80]], radius="th_edge_r", name="EdgeIn")]
    if steps >= 2: cmds += dome("HubDome", body)
    if steps >= 3: cmds += knee_ring("KneeRingOut", body, 1) + knee_ring("KneeRingIn", body, -1)
    return cmds
