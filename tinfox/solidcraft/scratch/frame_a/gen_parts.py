#!/usr/bin/env python3
"""Generate the frame A part scripts (parts/a_*.json) and frames/A.json.

Frame A v4: bent 5052 floor and deck, flat 6061 front and rear end walls (the rear turned 180 deg
about Z), two roll-stop blocks (one design) and one rear deck block.
The JSON part scripts are the source of truth; this generator only writes them. Rerun it to re-sync
the deck hole list and the shared body list from frame B (parts/deck.json, frames/B.json).

  python3 scratch/frame_a/gen_parts.py
"""
import json, math, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[2]


# ---------------- numeric evaluation of expressions (only to choose arc directions) ----------------
def load_params():
    raw = json.loads((ROOT / "params.json").read_text())
    env = {}
    for k, v in raw.items():
        if not k.startswith("_"):
            env[k] = v
    return env


class Ev:
    def __init__(self):
        self.src = load_params()
        self.val = {}

    def add(self, name, expr):
        self.src[name] = expr

    def __call__(self, e):
        if isinstance(e, (int, float)):
            return float(e)
        s = re.sub(r"(\d+(?:\.\d+)?)\s*deg\b", lambda m: repr(math.radians(float(m.group(1)))), str(e))
        s = re.sub(r"(\d+(?:\.\d+)?)\s*mm\b", r"\1", s)
        s = s.replace("^", "**")
        names = set(re.findall(r"[A-Za-z_][A-Za-z_0-9]*", s)) - {"sqrt", "cos", "sin", "tan"}
        env = {"sqrt": math.sqrt, "cos": math.cos, "sin": math.sin, "tan": math.tan}
        for n in names:
            env[n] = self(self.src[n])
        return float(eval(s, {"__builtins__": {}}, env))


def add_par(C, ev, name, expr):
    ev.add(name, expr)
    C.append({"command": "parameters.add", "params": {"name": name, "expression": expr}})


def cmd(C, c, **p):
    C.append({"command": c, "params": p})


def off(e, r, d):
    """expression e moved by r*d, d in {-1, 0, 1}"""
    if d == 0 or r in (0, "0", None):
        return e
    return f"({e}) + ({r})" if d > 0 else f"({e}) - ({r})"


def ortho_loop(C, ev, verts):
    """Closed orthogonal outline in the active sketch. verts: [(x, y, r)] expressions (r = 0: sharp).
    Corners with r > 0 get a tangent arc. Arc direction is taken from the turn at each corner."""
    n = len(verts)
    P = [(ev(x), ev(y)) for x, y, _ in verts]
    R = [ev(r) if r else 0.0 for _, _, r in verts]

    def unit(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        assert L > 1e-9, (a, b)
        ux, uy = round(dx / L), round(dy / L)
        assert abs(ux) + abs(uy) == 1, ("not orthogonal", a, b)
        return ux, uy

    corners = []
    for i in range(n):
        din = unit(P[i - 1], P[i])
        dout = unit(P[i], P[(i + 1) % n])
        x, y, r = verts[i]
        if R[i] > 0:
            pin = (off(x, r, -din[0]), off(y, r, -din[1]))
            pout = (off(x, r, dout[0]), off(y, r, dout[1]))
            cen = (off(off(x, r, -din[0]), r, dout[0]), off(off(y, r, -din[1]), r, dout[1]))
            turn = din[0] * dout[1] - din[1] * dout[0]      # > 0: left turn (counter-clockwise)
            corners.append((pin, pout, cen, turn < 0))
        else:
            corners.append(((x, y), None, None, None))
    # walk: start at corner 0's exit point
    nl, na = 0, 0
    start = corners[0][1] if corners[0][1] else corners[0][0]
    cur = list(start)
    first_line = None
    for k in range(1, n + 1):
        i = k % n
        pin, pout, cen, cw = corners[i]
        last = (k == n)
        if last and corners[0][1] is None:
            cmd(C, "sketch.line", points=[cur, "l1.start"])
            nl += 1
            break
        cmd(C, "sketch.line", points=[cur, list(pin)])
        nl += 1
        if pout is not None:
            end = "l1.start" if last else list(pout)
            cmd(C, "sketch.arc.center_point", center=list(cen), start=f"l{nl}.end", end=end, clockwise=cw)
            na += 1
            cur = f"a{na}.end"
        else:
            cur = f"l{nl}.end"
    return nl, na


def annulus(C, ev, plane, offset, centre, d0, d1, ri, ro, name, ext, flip=False):
    """Quarter annulus (a modelled bend) in a sketch plane, from world direction d0 to d1 (unit,
    in the plane's (h, v) world axes). plane XZ: h = X, v = Z (sketch y = -Z). plane YZ: h = Y, v = Z.
    plane XY: h = X, v = Y."""
    cx, cv = centre
    if plane == "XZ":
        to_s = lambda h, v: [h, f"-({v})"]
        sgn = -1
    else:
        to_s = lambda h, v: [h, v]
        sgn = 1
    pt = lambda r, d: to_s(off(cx, r, d[0]), off(cv, r, d[1]))
    # world turn from d0 to d1 (+90 = counter-clockwise in the (h, v) axes)
    turn = d0[0] * d1[1] - d0[1] * d1[0]
    cw_world = turn < 0
    cw = cw_world if sgn > 0 else not cw_world
    cmd(C, "sketch.create", plane=plane, offset=offset, name=name + "Sk")
    cmd(C, "sketch.line", points=[pt(ro, d0), pt(ri, d0)])
    cmd(C, "sketch.arc.center_point", center=to_s(cx, cv), start="l1.end", end=pt(ri, d1), clockwise=cw)
    cmd(C, "sketch.line", points=["a1.end", pt(ro, d1)])
    cmd(C, "sketch.arc.center_point", center=to_s(cx, cv), start="l2.end", end="l1.start", clockwise=not cw)
    cmd(C, "sketch.finish")
    cmd(C, "solid.extrude", distance=ext, operation="join", name=name,
        **({"direction": "negative"} if flip else {}))




class Sk:
    """Explicit sketch path builder (lines and centre-point arcs) that keeps the l#/a# names."""
    def __init__(self, C):
        self.C, self.nl, self.na, self.cur, self.first = C, 0, 0, None, None

    def lines(self, *pts):
        pts = [list(p) if not isinstance(p, str) else p for p in pts]
        if self.cur is None:
            self.first = pts[0]
            cmd(self.C, "sketch.line", points=pts)
        else:
            cmd(self.C, "sketch.line", points=[self.cur] + pts)
            pts = [self.cur] + pts
        self.nl += len(pts) - 1
        self.cur = f"l{self.nl}.end"

    def arc(self, centre, end, cw):
        cmd(self.C, "sketch.arc.center_point", center=list(centre), start=self.cur, end=end if isinstance(end, str) else list(end), clockwise=cw)
        self.na += 1
        self.cur = f"a{self.na}.end"

    def close(self):
        cmd(self.C, "sketch.line", points=[self.cur, "l1.start"])
        self.nl += 1


S45 = math.sqrt(0.5)


# ======================================================================================
# a_floor: bent 5052-H32 0.125 in sheet: pack tray, hip flanges, head-cradle returns
# ======================================================================================
def floor():
    C, ev = [], Ev()
    P = lambda n, e: add_par(C, ev, n, e)
    P("fa_ri", "sheet_t")                                  # inside bend radius 1t
    P("fa_fxi", "frame_face_x - sheet_t")                  # flange inner face = end wall outer face
    P("fa_cx", "fa_fxi - fa_ri")                           # bottom bend centre X
    P("fa_cz", "floor_z + fa_ri")                          # bottom bend centre Z
    P("fa_bw", "42 mm")                                    # tongue and bottom bend half-width
    P("fa_hw", "25 mm")                                    # flange upper half-width and top bend half-width
    P("fa_fr", "44 mm")                                    # flange edge radius about each roll axis (wall window 42.8, pilot 41)
    P("fa_za", "-sqrt(fa_fr^2 - (roll_y - fa_bw)^2)")
    P("fa_zb", "-sqrt(fa_fr^2 - (roll_y - fa_hw)^2)")
    P("fa_tr", "5 mm")                                     # tongue root radius
    P("fa_ret_z0", "pad_z1 - sheet_t")                     # return underside (cradle seat on top at pad_z1)
    P("fa_tcx", "frame_face_x + fa_ri")                    # top bend centre
    P("fa_tcz", "fa_ret_z0 - fa_ri")
    P("fa_ret_x1", "pad_x1")                               # return front edge (no stop tabs: the roll stops are the stop blocks)
    P("fa_wing_x0", "152 mm")
    P("fa_wing_hy", "37 mm")                               # wing corner r 50.3 from the roll axis (lug sweep stays inside r 49)
    P("fa_root_x", "160 mm")                               # head cradle root screws (head_cradle hd_root_x/y)
    P("fa_root_y", "28 mm")
    P("fa_sleeve_d", "8.06 mm")                            # hip sleeve socket: the shared 17.15 sleeve enters 1.15, as in frame B's counterbore
    P("fa_hy", "ear_y + roll_y")                           # hip holes Y +-15
    P("fa_clear", "4.5 mm")
    P("fa_fy", "36 mm")                                    # flange-to-wall screws, M4 x 12 into the wall
    P("fa_fz", "-38.5 mm")
    P("fa_sbz", "22 mm")                                   # stop-block screws pass the flange at Y 0, Z +-22
    zb = "floor_z - sheet_t"
    cmd(C, "sheet.manage_rules", name="AL5052_125", thickness="sheet_t", k_factor=0.42, bend_radius="sheet_t",
        relief_width="2 mm", relief_depth="1.6 mm", active=True)

    def end(s):
        pts = [("floor_half_x", "-fa_bw", "fa_tr"), ("fa_cx", "-fa_bw", 0), ("fa_cx", "fa_bw", 0), ("floor_half_x", "fa_bw", "fa_tr")]
        if s < 0:
            pts = [(f"-({x})", f"-({y})", r) for x, y, r in pts]
        return pts
    base = ([("-floor_half_x", "-plate_half_y", 0), ("floor_half_x", "-plate_half_y", 0)] + end(1)
            + [("floor_half_x", "plate_half_y", 0), ("-floor_half_x", "plate_half_y", 0)] + end(-1))
    cmd(C, "sketch.create", plane="XY", offset=zb, name="BaseSk")
    ortho_loop(C, ev, base)
    cmd(C, "sketch.finish")
    cmd(C, "solid.extrude", distance="sheet_t", operation="new", body_name="Floor", name="Base")

    feats = []
    annulus(C, ev, "XZ", "-fa_bw", ("fa_cx", "fa_cz"), (0, -1), (1, 0), "fa_ri", "fa_ri + sheet_t", "BendBot", "2*fa_bw")
    feats.append("BendBot")
    # ---- hip flange X fa_fxi..frame_face_x: |Y| <= fa_bw at the bottom, edge r fa_fr about each roll axis, |Y| <= fa_hw above ----
    cmd(C, "sketch.create", plane="YZ", offset="fa_fxi", name="FlangeSk")
    s = Sk(C)
    s.lines(["-fa_bw", "fa_cz"], ["fa_bw", "fa_cz"], ["fa_bw", "fa_za"])
    s.arc(["roll_y", "0 mm"], ["fa_hw", "fa_zb"], True)
    s.lines(["fa_hw", "fa_tcz"], ["-fa_hw", "fa_tcz"], ["-fa_hw", "fa_zb"])
    s.arc(["-roll_y", "0 mm"], ["-fa_bw", "fa_za"], True)
    s.close()
    for sy in ("fa_hy", "-fa_hy"):
        for sz in ("ear_z", "-ear_z"):
            cmd(C, "sketch.circle.center", center=[sy, sz], diameter="fa_sleeve_d")
    for c in (["fa_fy", "fa_fz"], ["-fa_fy", "fa_fz"], ["0 mm", "fa_sbz"], ["0 mm", "-fa_sbz"]):
        cmd(C, "sketch.circle.center", center=c, diameter="fa_clear")
    cmd(C, "sketch.finish")
    cmd(C, "solid.extrude", distance="sheet_t", operation="join", name="HipFlange")
    feats.append("HipFlange")
    annulus(C, ev, "XZ", "-fa_hw", ("fa_tcx", "fa_tcz"), (-1, 0), (0, 1), "fa_ri", "fa_ri + sheet_t", "BendTop", "2*fa_hw")
    feats.append("BendTop")
    half = [("fa_wing_x0", "fa_hw", "2 mm"), ("fa_wing_x0", "fa_wing_hy", "2 mm"), ("fa_ret_x1", "fa_wing_hy", "3 mm")]
    ret = ([("fa_tcx", "-fa_hw", 0)] + [(x, f"-({y})", r) for x, y, r in half]
           + [(x, y, r) for x, y, r in reversed(half)] + [("fa_tcx", "fa_hw", 0)])
    cmd(C, "sketch.create", plane="XY", offset="fa_ret_z0", name="ReturnSk")
    ortho_loop(C, ev, ret)
    cmd(C, "sketch.finish")
    cmd(C, "solid.extrude", distance="sheet_t", operation="join", name="Return")
    feats.append("Return")
    cmd(C, "solid.mirror", features=feats, plane="YZ", combine=True, name="RearEnd")

    g = ev
    cx, cz, tcx, tcz = g("fa_cx"), g("fa_cz"), g("fa_tcx"), g("fa_tcz")
    ri, t, fxi = g("fa_ri"), g("sheet_t"), g("fa_fxi")
    faces = []
    for sx in (1, -1):
        faces += [[sx * (cx + ri * S45), 0, cz - ri * S45], [sx * fxi, 0, 0],
                  [sx * (tcx - (ri + t) * S45), 0, tcz + (ri + t) * S45], [sx * 165.0, 0, g("pad_z1")]]
    faces = [[round(v, 4) for v in f] for f in faces]
    cmd(C, "sheet.convert", body="Floor", face=[0, 0, g("floor_z")], faces=faces, rule="AL5052_125", name="FloorSheet")
    for sx in (1, -1):
        for sy in (1, -1):
            cmd(C, "sheet.hardware", kind="nut", thread="M4",
                position=[sx * g("fa_root_x"), sy * g("fa_root_y"), g("pad_z1")], direction=[0, 0, -1],
                name=f"PemRoot{'F' if sx > 0 else 'R'}{'L' if sy > 0 else 'R'}")
    cmd(C, "material.assign", bodies=["Floor"], material="Aluminum")
    cmd(C, "appearance.assign", bodies=["Floor"], color="#9a9b98")
    meta = {"bodies": ["Floor"], "mirror_y": False,
            "material": "5052-H32 aluminium sheet 0.125 in (3.175 mm), inside bend radius 1t, K 0.42 assumed",
            "process": "laser cut flat blank (DXF build/dxf/a_floor.dxf), 4 press-brake bends along Y (2 hip flanges up, 2 cradle returns out), 4 PEM S-M4-2 pressed from the top of the returns",
            "setups": "Laser: one 2D profile (outline with 84 mm tongues, 8 sleeve sockets 8.06 (ream if the cut hole exceeds 8.12), 8 clearance holes 4.5, 4 PEM holes 5.4). Brake, in order: (1) the two top bends (return out), (2) the two bottom bends (hip flange up), each a full-width bend with nothing beyond the bend line. No machining.",
            "notes": ["Frame A v4 floor. Stack at each hip from the leg inward: housing ear | flange (8.06 sockets: the shared 8 x 17.15 sleeve from the ear enters 1.15, as in frame B's 1.15 counterbore, so a 1.5 mm outward pull frees the leg) | end wall (M4 taps).",
                      "Flange-to-wall joint: two M4 x 12 at Y +-36, Z -38.5 into wall taps (heads on the flange, below the housing ears), plus the two stop-block M4 x 16 at Y 0, Z +-22 that clamp the flange on their way into the wall.",
                      "No roll-stop tabs: the returns end at pad_x1 and the wing corners stay 50.3 mm from the roll axes (lug sweep r <= 47.5, frame-free radius 49)."]}
    return {"meta": meta, "commands": C}


# ======================================================================================
# a_end_wall: flat 6061-T6 0.375 in plate, front; the rear is the same part turned 180 deg about Z
# ======================================================================================
def end_wall(front):
    C, ev = [], Ev()
    P = lambda n, e: add_par(C, ev, n, e)
    P("aw_t", "9.525 mm")
    P("aw_x0", "frame_face_x - sheet_t - aw_t")            # inner face X 132.75; outer face carries the floor flange
    P("aw_z0", "floor_z + sheet_t + 0.225 mm")             # bottom above the floor's bottom bend tangent
    P("aw_z1", "deck_z - 0.1 mm")                          # top under the rear deck (0.1 gap)
    P("aw_half_y", "97 mm")
    P("aw_foot_y", "46 mm")                                # bottom foot |Y| (bottom lead gates outboard of it)
    P("aw_foot_z", "-sqrt(frame_window_r^2 - (roll_y - aw_foot_y)^2)")
    P("aw_g0", "34 mm")                                    # upper roll-lead gates |Y| aw_g0..aw_g1 down to pad_z1
    P("aw_g1", "44.5 mm")
    P("aw_rc", "3 mm")
    if front:
        P("aw_ty", "64.5 mm")                              # deck teeth centre |Y| (front deck up-tabs)
        P("aw_thw", "6 mm")
        P("aw_tz1", "66.5 mm")                             # tooth top
        P("aw_sz", "62.3 mm")                              # tooth tap
    else:
        P("aw_cy", "20 mm")                                # rear block screws: taps in the centre column under the deck
        P("aw_cz", "42.9 mm")
    P("aw_tap", "3.4 mm")                                  # M4 x 0.7 tap drill
    P("aw_hy", "ear_y + roll_y")
    P("aw_fy", "36 mm")
    P("aw_fz", "-38.5 mm")
    P("aw_sbz", "22 mm")
    cmd(C, "sketch.create", plane="YZ", offset="aw_x0", name="WallProfile")
    s = Sk(C)
    s.lines(["-aw_foot_y", "aw_z0"], ["aw_foot_y", "aw_z0"], ["aw_foot_y", "aw_foot_z"])
    s.arc(["roll_y", "0 mm"], ["roll_y", "frame_window_r"], True)
    tooth = (lambda sy: [[f"{sy}(aw_ty + aw_thw)", "aw_z1"], [f"{sy}(aw_ty + aw_thw)", "aw_tz1"], [f"{sy}(aw_ty - aw_thw)", "aw_tz1"],
                         [f"{sy}(aw_ty - aw_thw)", "aw_z1"]]) if front else (lambda sy: [])
    s.lines(["aw_half_y", "frame_window_r"], ["aw_half_y", "aw_z1"], *tooth(""), ["aw_g1", "aw_z1"], ["aw_g1", "pad_z1 + aw_rc"])
    s.arc(["aw_g1 - aw_rc", "pad_z1 + aw_rc"], ["aw_g1 - aw_rc", "pad_z1"], True)
    s.lines(["aw_g0 + aw_rc", "pad_z1"])
    s.arc(["aw_g0 + aw_rc", "pad_z1 + aw_rc"], ["aw_g0", "pad_z1 + aw_rc"], True)
    s.lines(["aw_g0", "aw_z1"], ["-aw_g0", "aw_z1"], ["-aw_g0", "pad_z1 + aw_rc"])
    s.arc(["-aw_g0 - aw_rc", "pad_z1 + aw_rc"], ["-aw_g0 - aw_rc", "pad_z1"], True)
    s.lines(["aw_rc - aw_g1", "pad_z1"])
    s.arc(["aw_rc - aw_g1", "pad_z1 + aw_rc"], ["-aw_g1", "pad_z1 + aw_rc"], True)
    s.lines(["-aw_g1", "aw_z1"], *[p for p in reversed(tooth("-"))], ["-aw_half_y", "aw_z1"], ["-aw_half_y", "frame_window_r"], ["-roll_y", "frame_window_r"])
    s.arc(["-roll_y", "0 mm"], ["-aw_foot_y", "aw_foot_z"], True)
    s.close()
    cmd(C, "sketch.finish")
    cmd(C, "solid.extrude", distance="aw_t", operation="new", body_name="EndWall", name="Plate")
    holes = []
    for sy in ("aw_hy", "-aw_hy"):
        for sz in ("ear_z", "-ear_z"):
            holes.append((sy, sz, "HipTap"))
    holes += [("aw_fy", "aw_fz", "FloorTap"), ("-aw_fy", "aw_fz", "FloorTap"), ("0 mm", "aw_sbz", "StopTap"),
              ("0 mm", "-aw_sbz", "StopTap")]
    holes += ([("aw_ty", "aw_sz", "DeckTap"), ("-aw_ty", "aw_sz", "DeckTap")] if front else
              [("aw_cy", "aw_cz", "BlockTap"), ("-aw_cy", "aw_cz", "BlockTap")])
    for i, (y, z, nm) in enumerate(holes):
        cmd(C, "solid.cylinder", diameter="aw_tap", height="aw_t + 2 mm", base=["aw_x0 - 1 mm", y, z], axis="X",
            operation="cut", name=f"{nm}{i}")
    cmd(C, "sheet.manage_rules", name="AL6061_375", thickness="aw_t", k_factor=0.42, bend_radius="aw_t", active=True)
    cmd(C, "sheet.convert", body="EndWall", face=[ev("aw_x0"), 0, 0], rule="AL6061_375", name="WallSheet")
    cmd(C, "material.assign", bodies=["EndWall"], material="Aluminum")
    cmd(C, "appearance.assign", bodies=["EndWall"], color="#9a9b98")
    meta = {"bodies": ["EndWall"], "mirror_y": False,
            "material": "6061-T6 plate 0.375 in (9.525 mm)",
            "process": "laser or waterjet cut flat (DXF build/dxf/a_end_wall.dxf); 10 through holes 3.4 tapped M4 x 0.7 by the vendor, all normal to the plate face; no machining",
            "setups": "Cut: one 2D profile normal to X. Tap: 4 hip, 2 floor, 2 stop block, 2 deck holes, all through the plate face." + (" Front wall." if front else " Rear wall, modelled at the front position and turned 180 deg about Z in the assembly."),
            "notes": ["Hip mounting: the end wall is the hip mounting face's backing. Stack: housing ear | floor flange (8.06 socket) | wall. The shared 8 x 17.15 sleeve (same part as frame B) enters the flange socket 1.15 and stops 2.0 short of the wall; the wall has no counterbore. Hip M4 x 30 ISO 4762 (ear 16 + flange 3.175 + wall 9.525 = 28.7): full-wall engagement, 13.6 threads, tip 1.3 past the inner face.",
                      "Motor windows R42.8 about each roll axis, open outboard as leg-path slots (as frame B). Bottom lead gates outboard of the |Y| 46 foot; upper roll-lead gates |Y| 34..44.5 down to pad_z1.",
                      ("Deck teeth |Y| 58.5..70.5 up to Z 66.5: the front deck's up-tabs are screwed to their inner faces (M4 x 12 into the tooth taps at Z 62.3)." if front else
                       "No teeth at the rear: the cover's rear wall occupies X < -133.5 above the deck outside |Y| 30. The rear deck sits 0.1 above the wall top and the rear block under it is screwed to the centre column (M4 x 16 into the taps at Y +-20, Z 42.9)."),
                      "Front and rear walls differ only in the deck joint (teeth and their taps at the front, block taps at the rear): the cover blocks rear teeth and the front deck is notched for the head cradle over the centre column.",
                      "Floor joint: M4 x 12 at (+-36, -38.5) through the floor flange; stop-block M4 x 16 at (0, +-22)."]}
    return {"meta": meta, "commands": C}


# ======================================================================================
# a_stop_block: roll-stop bar (frame B's bar geometry) on a web and foot, bolted through the floor flange to the wall
# ======================================================================================
def stop_block():
    C, ev = [], Ev()
    P = lambda n, e: add_par(C, ev, n, e)
    P("sb_b", "10 deg")                                    # stop faces: planes through each roll axis 10 deg above/below the inboard horizontal
    P("sb_r", "45 mm")                                     # bar end arcs about each roll axis
    P("sb_x0", "165.5 mm")
    P("sb_x1", "176.9 mm")
    P("sb_web_hy", "6 mm")
    P("sb_rc", "3 mm")
    P("sb_ye", "roll_y - sb_r*cos(sb_b)")
    P("sb_ze", "sb_r*sin(sb_b)")
    P("sb_zc", "roll_y*tan(sb_b)")
    P("sb_ft", "6 mm")                                     # foot thickness (X) on the floor flange
    P("sb_fz", "28 mm")                                    # foot half-height
    P("sb_sz", "22 mm")                                    # two M4 x 16 at Y 0, Z +-22 into the wall
    P("sb_clear", "4.5 mm")
    cmd(C, "sketch.create", plane="YZ", offset="frame_face_x", name="StopBarProfile")
    cmd(C, "sketch.arc.center_point", center=["roll_y", "0 mm"], start=["sb_ye", "sb_ze"], end=["sb_ye", "-sb_ze"], clockwise=False)
    cmd(C, "sketch.line", points=[["sb_ye", "-sb_ze"], ["0 mm", "-sb_zc"], ["-sb_ye", "-sb_ze"]])
    cmd(C, "sketch.arc.center_point", center=["-roll_y", "0 mm"], start=["-sb_ye", "-sb_ze"], end=["-sb_ye", "sb_ze"], clockwise=False)
    cmd(C, "sketch.line", points=[["-sb_ye", "sb_ze"], ["0 mm", "sb_zc"], ["sb_ye", "sb_ze"]])
    cmd(C, "sketch.finish")
    cmd(C, "solid.extrude", sketch="StopBarProfile", distance="sb_x1 - frame_face_x", operation="new", body_name="StopBlock", name="BarBlank")
    cmd(C, "sketch.create", plane="XY", offset="-sb_zc - 2 mm", name="StopBarPlan")
    cmd(C, "sketch.line", points=[["frame_face_x - 2 mm", "-sb_web_hy"], ["sb_x0 - sb_rc", "-sb_web_hy"]])
    cmd(C, "sketch.arc.center_point", center=["sb_x0 - sb_rc", "-sb_web_hy - sb_rc"], start=["sb_x0 - sb_rc", "-sb_web_hy"], end=["sb_x0", "-sb_web_hy - sb_rc"], clockwise=True)
    cmd(C, "sketch.line", points=[["sb_x0", "-sb_web_hy - sb_rc"], ["sb_x0", "-roll_y"], ["sb_x1 + 2 mm", "-roll_y"], ["sb_x1 + 2 mm", "roll_y"], ["sb_x0", "roll_y"], ["sb_x0", "sb_web_hy + sb_rc"]])
    cmd(C, "sketch.arc.center_point", center=["sb_x0 - sb_rc", "sb_web_hy + sb_rc"], start=["sb_x0", "sb_web_hy + sb_rc"], end=["sb_x0 - sb_rc", "sb_web_hy"], clockwise=True)
    cmd(C, "sketch.line", points=[["sb_x0 - sb_rc", "sb_web_hy"], ["frame_face_x - 2 mm", "sb_web_hy"], ["frame_face_x - 2 mm", "-sb_web_hy"]])
    cmd(C, "sketch.finish")
    cmd(C, "solid.extrude", sketch="StopBarPlan", distance="2*sb_zc + 4 mm", operation="intersect", targets=["StopBlock"], name="PlanTrim")
    cmd(C, "solid.box", length="sb_ft", width="2*sb_web_hy", height="2*sb_fz", center=["frame_face_x + sb_ft/2", 0, 0], operation="join", name="Foot")
    for i, z in enumerate(("sb_sz", "-sb_sz")):
        cmd(C, "solid.cylinder", diameter="sb_clear", height="sb_ft + 2 mm", base=["frame_face_x - 1 mm", 0, z], axis="X", operation="cut", name=f"ScrewHole{i}")
    cmd(C, "material.assign", bodies=["StopBlock"], material="Aluminum")
    cmd(C, "appearance.assign", bodies=["StopBlock"], color="#8d8e8b")
    meta = {"bodies": ["StopBlock"], "mirror_y": False,
            "material": "6061-T6 (PETG-CF print acceptable for the first prototype, with M4 washers under the heads)",
            "process": "3-axis CNC from 31.5 x 50 x 57 bar stock, 3 setups; or FDM printed on the foot's -X face",
            "setups": "+X: bar front face and the bow-tie outline (two R45 arcs about the roll axes, four flat stop faces at +-10 deg) down to X sb_x0, foot front face. +Z and -Z: web sides |Y| <= 6 and the R3 web-to-bar corners (end mill <= 6 mm), foot top/bottom. -X: foot back face flat. Two 4.5 clearance holes through the foot along X.",
            "notes": ["Frame B's roll-stop bar (parts/end_frame.json ef_stop_*): X 165.5..176.9, ends R45 about each roll axis, faces through the roll axis at 10 deg above and below the inboard horizontal; the upper lug lands at +62 (outward), the lower at -62 (inward). Keep the faces flat and free of features.",
                      "Foot |Y| <= 6 sits on the floor flange between the two housing ears; two M4 x 16 at Z +-22 clamp foot and flange to the wall taps.",
                      "Front part; the rear is the same part turned 180 deg about Z."]}
    return {"meta": meta, "commands": C}


# ======================================================================================
# a_rear_block: 6061 bar under the rear deck on the rear wall's centre column (one piece)
# ======================================================================================
def rear_block():
    C, ev = [], Ev()
    P = lambda n, e: add_par(C, ev, n, e)
    P("rb_wx", "frame_face_x - sheet_t - 9.525 mm")       # rear wall inner face |X| (132.75)
    P("rb_dx", "15.875 mm")                               # 5/8 in along X (ends 0.6 short of the logic standoff at X -116.3)
    P("rb_h", "12.7 mm")                                  # 1/2 in tall, top on the deck underside
    P("rb_hy", "33 mm")                                   # Y +-33: clear of the roll-lead gates at |Y| 34
    P("rb_tx0", "128.75 mm")                              # deck taps, two rows
    P("rb_tx1", "120.875 mm")
    P("rb_ty", "28 mm")
    P("rb_wy", "20 mm")                                   # wall screws (M4 x 16, counterbored 8 x 7 from the inboard face)
    P("rb_wz", "42.9 mm")
    P("rb_cb", "7 mm")
    P("rb_clear", "4.5 mm")
    cmd(C, "solid.box", length="rb_dx", width="2*rb_hy", height="rb_h",
        center=["-(rb_wx - rb_dx/2)", 0, "deck_z - rb_h/2"], operation="new", body_name="RearBlock", name="Bar")
    for i, (x, y) in enumerate((("rb_tx0", "rb_ty"), ("rb_tx0", "-rb_ty"), ("rb_tx1", "rb_ty"), ("rb_tx1", "-rb_ty"))):
        cmd(C, "solid.cylinder", diameter="3.3 mm", height="rb_h + 2 mm", base=[f"-{x}", y, "deck_z - rb_h - 1 mm"], axis="Z", operation="cut", name=f"DeckTap{i}")
    for i, y in enumerate(("rb_wy", "-rb_wy")):
        cmd(C, "solid.cylinder", diameter="rb_clear", height="rb_dx + 2 mm", base=["-(rb_wx + 1 mm)", y, "rb_wz"], axis="X", operation="cut", name=f"WallHole{i}")
        cmd(C, "solid.cylinder", diameter="8 mm", height="rb_cb + 1 mm", base=["-(rb_wx - rb_dx + rb_cb)", y, "rb_wz"], axis="X", operation="cut", name=f"WallCbore{i}")
    cmd(C, "material.assign", bodies=["RearBlock"], material="Aluminum")
    cmd(C, "appearance.assign", bodies=["RearBlock"], color="#8d8e8b")
    meta = {"bodies": ["RearBlock"], "mirror_y": False,
            "material": "6061-T6 rectangular bar 1/2 x 5/8 in (or 1/2 x 3/4 in faced to 15.9), cut to 66",
            "process": "saw to length, drill and tap on a manual mill or drill press; 2 setups",
            "setups": "Top face (+Z): 4 M4 taps through (tap drill 3.3). Inboard face (+X): 2 x 4.5 through along X with 8 x 7 counterbores. Ends as sawn and deburred.",
            "notes": ["Rear deck joint. The bar sits on the rear wall's inner face (X -132.75..-116.875, |Y| <= 33, Z 36.55..49.25) under the deck.",
                      "Two M4 x 16 from the inboard face through the bar into the wall taps (Y +-20, Z 42.9); four M4 x 12 down through the deck into the bar taps (X -128.75 and -120.875, Y +-28).",
                      "Assembly: screw the bar to the rear wall before the deck goes on (the key is straight along X inside the open body), then lay the deck on and screw down from above. Deck removal later needs the logic board off (its underside is 20 above the screw heads).",
                      "Why a bar and not the deck edge: the cover's rear wall fills X < -133.5 above the deck outside |Y| 30, so the rear wall cannot carry teeth, and the logic board's standoff at deck (-128.8, -51.8) needs flat deck within 4 mm of the wall, so the rear deck edge cannot be bent. The four deck screws in two rows hold the deck's end moment by friction (64 N m capacity against about 41 N m)."]}
    return {"meta": meta, "commands": C}


# ======================================================================================
# a_deck: frame B's deck outline and holes (re-synced from parts/deck.json); front up-tabs, rear tooth slots
# ======================================================================================
def deck():
    C, ev = [], Ev()
    B = json.loads((ROOT / "parts" / "deck.json").read_text())
    for c in B["commands"]:
        if c["command"] == "parameters.add":
            add_par(C, ev, c["params"]["name"], c["params"]["expression"])
    P = lambda n, e: add_par(C, ev, n, e)
    P("ad_ri", "sheet_t")
    P("ad_wx", "frame_face_x - sheet_t - 9.525 mm")        # end wall inner face |X| (132.75)
    P("ad_fx", "ad_wx - ad_ri - sheet_t")                  # front edge = up-bend tangent (126.4)
    P("ad_bcz", "deck_z + sheet_t + ad_ri")                # up-bend centre Z
    P("ad_ty", "64.5 mm")                                  # tab / tooth centre |Y|
    P("ad_thw", "6 mm")
    P("ad_tz1", "66.1 mm")                                 # tab top
    P("ad_sz", "62.3 mm")                                  # tab screw (M4 x 12 into the tooth tap)
    P("ad_rel_w", "2 mm")
    P("ad_rel_d", "1.6 mm")
    P("ad_cx0", "128.75 mm")                               # rear deck screws (M4 x 12 down into the rear block taps)
    P("ad_cx1", "120.875 mm")
    P("ad_cy", "28 mm")
    P("ad_clear", "4.5 mm")
    holes = [c for c in B["commands"] if c["command"] == "sketch.circle.center"
             and "dk_tap_x" not in json.dumps(c["params"]["center"])]  # drop frame B's 12 end-frame screws

    def tab_edge(sy):
        # front edge between |Y| 44 and 100 at X ad_fx with the tab (and its two reliefs) at |Y| ad_ty +- ad_thw
        ys = ["ad_ty - ad_thw - ad_rel_w", "ad_ty - ad_thw", "ad_ty + ad_thw", "ad_ty + ad_thw + ad_rel_w"]
        pts = [("ad_fx", ys[0], 0), ("ad_fx - ad_rel_d", ys[0], 0), ("ad_fx - ad_rel_d", ys[1], 0), ("ad_fx", ys[1], 0),
               ("ad_fx", ys[2], 0), ("ad_fx - ad_rel_d", ys[2], 0), ("ad_fx - ad_rel_d", ys[3], 0), ("ad_fx", ys[3], 0)]
        if sy < 0:
            pts = [(x, f"-({y})", r) for x, y, r in reversed(pts)]
        return pts
    v = ([("-deck_half_x", "dk_y0", 0), ("ad_fx", "dk_y0", 0)] + tab_edge(-1)
         + [("ad_fx", "-dk_notch_half_y", 0), ("dk_notch_x", "-dk_notch_half_y", "dk_r"),
            ("dk_notch_x", "dk_notch_half_y", "dk_r"), ("ad_fx", "dk_notch_half_y", 0)]
         + tab_edge(1) + [("ad_fx", "dk_y1", 0), ("-deck_half_x", "dk_y1", 0)])
    cmd(C, "sketch.create", plane="XY", offset="deck_z", name="DeckProfile")
    ortho_loop(C, ev, v)
    for h in holes:
        C.append(h)
    for sy in ("", "-"):
        for cx in ("ad_cx0", "ad_cx1"):
            cmd(C, "sketch.circle.center", center=[f"-{cx}", f"{sy}ad_cy"], diameter="ad_clear")
    cmd(C, "sketch.finish")
    cmd(C, "solid.extrude", distance="sheet_t", operation="new", body_name="Deck", name="DeckSheet")
    for sy in (1, -1):
        y0 = "ad_ty - ad_thw" if sy > 0 else "-(ad_ty + ad_thw)"
        nm = "L" if sy > 0 else "R"
        annulus(C, ev, "XZ", y0, ("ad_fx", "ad_bcz"), (0, -1), (1, 0), "ad_ri", "ad_ri + sheet_t", f"UpBend{nm}", "2*ad_thw")
        cmd(C, "sketch.create", plane="XZ", offset=y0, name=f"Tab{nm}Sk")
        ortho_loop(C, ev, [("ad_fx + ad_ri", "-(ad_bcz)", 0), ("ad_wx", "-(ad_bcz)", 0),
                           ("ad_wx", "-(ad_tz1)", 0), ("ad_fx + ad_ri", "-(ad_tz1)", 0)])
        cmd(C, "sketch.finish")
        cmd(C, "solid.extrude", distance="2*ad_thw", operation="join", name=f"Tab{nm}")
        cmd(C, "solid.cylinder", diameter="ad_clear", height="sheet_t + 2 mm", base=["ad_fx + ad_ri - 1 mm", f"{'' if sy > 0 else '-'}ad_ty", "ad_sz"],
            axis="X", operation="cut", name=f"TabHole{nm}")
    g = ev
    faces = []
    for sy in (1, -1):
        faces += [[round(g("ad_fx") + g("ad_ri") * S45, 4), sy * g("ad_ty"), round(g("ad_bcz") - g("ad_ri") * S45, 4)],
                  [round(g("ad_fx") + g("ad_ri"), 4), sy * (g("ad_ty") - 3), round(g("ad_bcz") + 1.5, 4)]]
    cmd(C, "sheet.manage_rules", name="AL5052_125", thickness="sheet_t", k_factor=0.42, bend_radius="sheet_t", active=True)
    cmd(C, "sheet.convert", body="Deck", face=[0, 0, round(g("deck_z + sheet_t"), 4)], faces=faces, rule="AL5052_125", name="DeckSheetMetal")
    cmd(C, "material.assign", bodies=["Deck"], material="Aluminum")
    cmd(C, "appearance.assign", bodies=["Deck"], color="#9a9b98")
    meta = {"bodies": ["Deck"], "mirror_y": False,
            "material": "5052-H32 aluminium sheet 0.125 in (3.175 mm), inside bend radius 1t (frame B's deck is 6061-T6 flat; A bends, so 5052)",
            "process": "laser cut flat (DXF build/dxf/a_deck.dxf); 2 press-brake up-bends on the front edge; taps M3 (2.5 holes) and M4 (3.3 holes) by the vendor",
            "setups": "Laser: one 2D profile (frame B outline and holes without B's 12 end-frame screw holes; front edge cut back to the bend tangent X 126.4 with two tabs and their reliefs; four 4.5 holes for the rear block screws). Brake: the two front tabs up 90 deg (the front edge is the bend line, nothing beyond it).",
                     "notes": ["Generated by scratch/frame_a/gen_parts.py from parts/deck.json: rerun it after the frame B deck changes.",
                      "Front: two up-tabs at |Y| 58.5..70.5 lie on the inner faces of the front wall's teeth, each held by one M4 x 12 into the tooth tap (Z 62.3).",
                      "Rear: the deck runs over the rear wall (0.1 above its top) and four M4 x 12 down into the rear block (X -128.75 and -120.875, Y +-28) tie it to the wall's centre column."]}
    return {"meta": meta, "commands": C}


def frame_A():
    B = json.loads((ROOT / "frames" / "B.json").read_text())
    shared = [e for e in B["parts"] if e["part"] not in ("end_frame", "deck", "floor")]
    own = [{"part": "a_floor"}, {"part": "a_deck"},
           {"part": "a_end_wall_front", "name": "EndWallFront"},
           {"part": "a_end_wall_rear", "name": "EndWallRear", "rot_z_deg": 180},
           {"part": "a_stop_block", "name": "StopBlockFront"},
           {"part": "a_stop_block", "name": "StopBlockRear", "rot_z_deg": 180, "reuse": True},
           {"part": "a_rear_block", "name": "RearBlock"}]
    return {"_comment": "Frame A v4: bent 5052 floor and deck, flat 6061 front and rear end walls, two roll-stop blocks, one rear deck block; shared parts copied from frames/B.json by scratch/frame_a/gen_parts.py. Body frame coordinates.",
            "parts": own + shared}


if __name__ == "__main__":
    for name, fn in (("a_floor", floor), ("a_end_wall_front", lambda: end_wall(True)), ("a_end_wall_rear", lambda: end_wall(False)), ("a_stop_block", stop_block), ("a_rear_block", rear_block), ("a_deck", deck)):
        (ROOT / "parts" / f"{name}.json").write_text(json.dumps(fn(), indent=1))
        print("wrote", f"parts/{name}.json")
    (ROOT / "frames" / "A.json").write_text(json.dumps(frame_A(), indent=1))
    print("wrote frames/A.json")
