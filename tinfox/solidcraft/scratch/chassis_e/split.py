#!/usr/bin/env python3
"""Chassis E printed pieces, split from the one skin (forms/masters.py, exposed-actuator form).

Every piece starts from the same hollow skin recipe (forms/skin.py with SKIN_HOLLOW: body loft shelled closed,
neck cavity lofted from the neck's own construction offset by the wall), then keeps its region with box cuts on
the split planes and adds its own details. The skin curves are numbers from the masters; the splits, reveals and
details are expressions of the E parameter block, so they follow a parameter edit (e_reveal, e_split, ...).

Splits (printability study, forms/printability.py, H2D 325 x 320 x 325):
  - one horizontal plane at the deck top (e_split) between the tub and the lid / dock;
  - one horizontal plane at the floor-sheet top (e_split_lo) between the tub and the belly / nose;
  - the tub runs end frame to end frame (e_tub_x) and carries the four can tunnels (liners concentric with the cans,
    closed under them: the legs slide out straight); above the frame band the lid and dock keep a short eave;
  - x = e_fo between the lid and the brow; x = e_pack_x1 between the lid and the dock; x = e_nose_x0 between the
    belly and the nose.
Each piece prints on one flat face: lid, dock, belly and nose stand on end (their sections are constant along x,
so every outer face is vertical), the tub stands on its foot, the brow on its collar lip.

Written by gen.py (write_parts); build with ./build.py parts/chassis_e_<piece>.json.
"""
import os, sys, math, pathlib
HERE = pathlib.Path(__file__).resolve().parent
os.environ["CHASSIS_E_FORM"] = "exposed"
os.environ["SKIN_HOLLOW"] = "1"
sys.path.insert(0, str(HERE / "forms"))
sys.path.insert(0, str(HERE))
import masters as M
import skin
import gen
from gen import c, box, cyl, rrect, write, finish, num, FANS, HOLE_PITCH, IVORY, DARK, R2

RV = "e_reveal/2"
LID_VENT_MM2, TUB_VENT_MM2 = [0], [0]


def skin_cmds(envelope=False):
    """The hollow skin as body 'Skin' (the render-only L2 envelope dropped). envelope: also the unshelled body loft
    as body 'Env', used to clip internal posts to the outer surface."""
    k = skin.build_cmds()
    i0 = next(i for i, x in enumerate(k) if x["command"] == "sketch.create" and x["params"].get("name") == "L2Section")
    i1 = next(i for i, x in enumerate(k) if x["command"] == "solid.revolve" and x["params"].get("name") == "L2Envelope")
    k = k[:i0] + k[i1 + 2:]
    k = [x for x in k if not (x["command"] == "appearance.assign" and x["params"].get("bodies") == ["Skin"])]
    if envelope:
        loft = next(x for x in k if x["params"].get("name") == "BodyLoft")
        env = {"command": "solid.loft", "params": {**loft["params"], "body_name": "Env", "name": "EnvelopeLoft"}}
        k.insert(k.index(loft) + 1, env)
    return k


def keep(*cuts):
    """Box cuts on the skin: each (name, x0, x1, z0, z1) removes that slab over the full width."""
    return [box(n, x0, x1, "-200 mm", "200 mm", z0, z1, op="cut", targets=["Skin"]) for n, x0, x1, z0, z1 in cuts]


def xz_prism(name, pts, y, width, body):
    """A prism from an XZ polygon (world x, z), centred on y, `width` thick: new body."""
    return [c("sketch.create", plane="XZ", offset=f"{y}", name=name + "Profile"),
            c("sketch.line", closed=True, points=[[x, f"-({z})"] for x, z in pts]),
            c("sketch.finish"),
            c("solid.extrude", sketch=name + "Profile", distance=width, direction="symmetric", operation="new", body_name=name, name=name)]


def screw_post(name, x, y, z_top, z_bot, toward, x_clip=None):
    """Post for an M3 x 30 from below with its counterbore seat at e_seat_z: a 9 mm square column from the bottom
    wall to z_top, with a 45 deg gusset on the side that faces down in the piece's print orientation
    (toward = -1: -x side, +1: +x side), clipped to the outer form and joined to the skin."""
    w = "4.5 mm"
    d = f"(({z_top}) - ({z_bot}))"
    if toward == 0:   # plain column: its print-down face is hidden and takes a support
        pts = [(f"{x} - {w}", z_top), (f"{x} + {w}", z_top), (f"{x} + {w}", z_bot), (f"{x} - {w}", z_bot)]
    elif toward < 0:
        pts = [(f"{x} - {w}", z_top), (f"{x} + {w}", z_top), (f"{x} + {w}", z_bot), (f"{x} - {w} - {d}", z_bot)]
    elif x_clip:   # +x gusset stopped at x_clip (something stands beyond it): a short hidden face there takes a support
        pts = [(f"{x} - {w}", z_top), (f"{x} + {w}", z_top), (x_clip, f"({z_top}) - (({x_clip}) - ({x} + {w}))"), (x_clip, z_bot),
               (f"{x} - {w}", z_bot)]
    else:
        pts = [(f"{x} - {w}", z_top), (f"{x} + {w}", z_top), (f"{x} + {w} + {d}", z_bot), (f"{x} - {w}", z_bot)]
    k = xz_prism(name, pts, y, "9 mm", name)
    k += [c("solid.combine", target=name, tools=["Env"], operation="intersect", keep_tools=True, name=name + "Clip"),
          c("solid.combine", target="Skin", tools=[name], operation="join", name=name + "Join"),
          cyl(name + "Hole", [x, y, "e_bot_z - 2 mm"], "Z", "3.4 mm", f"({z_top}) - e_bot_z + 3 mm"),
          cyl(name + "Cbore", [x, y, "e_bot_z - 2 mm"], "Z", "6.5 mm", "e_seat_z - e_bot_z + 2 mm")]
    return k


def louvre_band(name, s, x0, x1, z0, z1, margin_x=3.0, margin_z=3.0, seg=28.0, gap=1.8, pitch=3.5, land=0.5):
    """A louvre field in a flat flank (s = +1: +y side, -1: -y side), slots x0..x1 by z0..z1 (mm).

    The field sits on a land recessed `land` into the flank (R3 corners, margin_x / margin_z around the slots), so it
    reads as one deliberate feature. Each slot runs along x and climbs 45 deg inward through the remaining wall
    (e_skin - land = 1.9): with the gap (1.8) no taller than that depth, no horizontal or downward line of sight
    passes through, so the boards behind do not show, and rain on the slot floors runs outward. The slat between
    slots is (pitch - gap) cos 45 = 1.2 thick. Ribs 2 wide every `seg` stiffen the slats. Open area normal to the
    flow is gap cos 45 / pitch = 36 % of the slotted area (the plain windows of the air study were 54 %).
    Print: on the tub (foot down) the slot roofs lean 45 deg; on pieces printed on end the slots run along the
    build axis. Numbers, not expressions: a louvre field is a local detail of a flat flank."""
    hw = gen._ENV["e_hw"]
    k = rrect(name + "Land", "XZ", f"{s * (hw - land):.3f} mm", [f"{x0 - margin_x:.3f} mm", f"{-(z0 - margin_z):.3f} mm"],
              [f"{x1 + margin_x:.3f} mm", f"{-(z1 + margin_z):.3f} mm"], "3 mm")
    k.append(c("solid.extrude", sketch=name + "Land", distance="3 mm", direction="positive" if s > 0 else "negative",
               operation="cut", targets=["Skin"], name=name + "LandCut"))
    yo, yl, yi = s * (hw + 0.5), s * (hw - land), s * (hw - gen._ENV["e_skin"] - 0.6)
    dout, din = abs(yo - yl), abs(yl - yi)
    rows = []
    zb = z0
    while zb + gap <= z1 + 1e-6:
        rows.append(zb); zb += pitch
    k.append(c("sketch.create", plane="YZ", offset=f"{x0:.3f} mm", name=name + "Slots"))
    for zb in rows:
        k.append(c("sketch.line", closed=True, points=[[f"{yo:.3f} mm", f"{zb - dout:.3f} mm"], [f"{yo:.3f} mm", f"{zb - dout + gap:.3f} mm"],
                                                       [f"{yi:.3f} mm", f"{zb + din + gap:.3f} mm"], [f"{yi:.3f} mm", f"{zb + din:.3f} mm"]]))
    k.append(c("sketch.finish"))
    n = max(1, round((x1 - x0) / seg))
    sp = (x1 - x0 + 2.0) / n
    k.append(c("solid.extrude", sketch=name + "Slots", distance=f"{sp - 2.0:.3f} mm", direction="positive", operation="cut",
               targets=["Skin"], name=name + "SlotCut"))
    if n > 1:
        k.append(c("solid.pattern.rectangular", features=[name + "SlotCut"], dir1=[1, 0, 0], count1=n, spacing1=f"{sp:.3f} mm",
                   name=name + "Ribs"))
    open_mm2 = (n * (sp - 2.0)) * len(rows) * gap * math.cos(math.radians(45))
    return k, open_mm2


def haunch_cut(name, sx, sy, x_off, length, r, op, body=None):
    """The haunch profile (forms/masters.haunch_profile: a half circle of radius r about the roll axis, inboard,
    and the straight band the leg slides out through) on a YZ sketch at x_off, extruded `length` away from the
    body centre: a cut of the skin, or a new body."""
    H = M.haunch_profile(r)
    Y = lambda p: [round(sy * p[0], 10), round(p[1], 10)]
    k = [c("sketch.create", plane="YZ", offset=x_off, name=name),
         c("sketch.arc.center_point", center=Y((M.ROLL_Y, 0)), start=Y(H["tu"]), end=Y(H["tl"]), clockwise=(sy < 0)),
         c("sketch.line", points=[Y(H["tl"]), Y(H["fl"]), Y(H["fu"]), Y(H["tu"])]),
         c("sketch.finish")]
    p = dict(sketch=name, distance=length, direction=("positive" if sx > 0 else "negative"), operation=op, name=name + "Ext")
    if op == "new":
        p["body_name"] = body
    else:
        p["targets"] = ["Skin"]
    k.append(c("solid.extrude", **p))
    return k


# ---------------------------------------------------------------- lid
def lid():
    k = skin_cmds()
    # z < 0 first: it removes the lower lumps whole, so the piece stays one body named Skin
    k += keep(("Rear", "-400 mm", f"e_pack_x1 + {RV}", "-200 mm", "200 mm"),
              ("Brow", "e_fo - e_reveal", "600 mm", "-200 mm", "200 mm"),
              ("Below", "-400 mm", "600 mm", "-200 mm", "0 mm"),
              ("Tub", "-400 mm", f"e_tub_x + {RV}", "-200 mm", f"e_split + {RV}"))
    # the front frame's post (and the spine on it) pass through the lid's front wall under the neck root
    k.append(box("PostNotch", "e_fo - e_skin - 2 mm", "e_fo", "-(e_post_hy + 3.5 mm)", "e_post_hy + 3.5 mm", "40 mm",
                 "e_spine_z0 + e_spine_t + 0.5 mm", op="cut", targets=["Skin"]))
    # keel under the roof on the centre line: stiffens the roof; it runs to the front face, so in print (on end, front
    # face down) it grows from the bed. It clears the deck tongue that laps over the spine (top e_spine_z0 + e_spine_t + e_sheet)
    k.append(box("Keel", f"e_pack_x1 + {RV}", "e_fo - e_reveal", "-1.5 mm", "1.5 mm", "e_spine_z0 + e_spine_t + e_sheet + 0.5 mm",
                 "e_roof - 1 mm", op="join", targets=["Skin"]))
    for i, x in enumerate(gen.LID_SCREWS):
        # diamond boss (square turned 45 deg): its faces lean 45 deg to the print direction, so it needs no support;
        # it lands on the spine top (the lid's height datum)
        h = "6.4 mm"
        zb = "e_spine_z0 + e_spine_t" + (" + e_sheet" if i == 0 else "")      # the first lands on the tongue's lap
        k += [c("sketch.create", plane="XY", offset=zb, name=f"Boss{i}Plan"),
              c("sketch.line", closed=True, points=[[f"{x} + {h}", "0 mm"], [x, h], [f"{x} - {h}", "0 mm"], [x, f"-{h}"]]),
              c("sketch.finish"),
              c("solid.extrude", sketch=f"Boss{i}Plan", distance=f"e_roof - ({zb}) - 1 mm", operation="join",
                targets=["Skin"], name=f"Boss{i}"),
              cyl(f"BossHole{i}", [x, "0 mm", "e_spine_z0"], "Z", "3.4 mm", "e_roof - e_spine_z0 + 1 mm"),
              cyl(f"BossCbore{i}", [x, "0 mm", "e_roof - 3.4 mm"], "Z", "6.5 mm", "5 mm")]
    # flush T-tracks: a trough under each dado; the trough's front end is cut at 45 deg (it faces down in print)
    for s in (1, -1):
        yc = f"{s}*e_trk_y"
        zt, zb = "e_roof - 1 mm", "e_roof - e_dado_d - e_skin"
        x0, x1 = "e_trk_x0 - 2.2 mm - e_skin", "e_trk_x1 + 2.2 mm + e_skin"
        dz = "(e_dado_d + e_skin - 1 mm)"
        k += xz_prism(f"Trough{'L' if s > 0 else 'R'}", [(x0, zt), (f"{x1} + {dz}", zt), (x1, zb), (x0, zb)], yc,
                      "e_dado_w + 2*e_skin", f"Trough{'L' if s > 0 else 'R'}")
        k.append(c("solid.combine", target="Skin", tools=[f"Trough{'L' if s > 0 else 'R'}"], operation="join", name=f"TroughJoin{s}"))
        k += rrect(f"Dado{s}", "XY", "e_roof - e_dado_d", ["e_trk_x0 - 2.2 mm", f"{yc} - e_dado_w/2"], ["e_trk_x1 + 2.2 mm", f"{yc} + e_dado_w/2"], "3.2 mm")
        k.append(c("solid.extrude", sketch=f"Dado{s}", distance="e_dado_d + 1 mm", operation="cut", targets=["Skin"], name=f"DadoCut{s}"))
        for i, x in enumerate(("e_trk_x0 + 15 mm", "e_trk_x0 + 58 mm", "e_trk_x1 - 58 mm", "e_trk_x1 - 15 mm")):
            k.append(cyl(f"TrackHole{s}{i}", [x, yc, "e_roof - e_dado_d - 5 mm"], "Z", "3.4 mm", "6 mm"))
    # logic-top outlets: a louvre band along each flank just above the split, level with the logic top-face air
    # (logic PCB top 48.4 .. part tops 60.9); two rows between the lid's bottom edge (0.8 lip) and the shoulder round.
    # Replaces the front-face windows (the face beside the neck root is too small) and the leg slots (now tub).
    lo = 0.0
    for s_, n in ((1, "L"), (-1, "R")):
        kk, a_ = louvre_band(f"LogicVent{n}", s_, 50.0, 155.0, 54.6, 60.0, margin_z=1.0)
        k += kk; lo += a_
    LID_VENT_MM2[0] = round(lo)
    # E-stop and power button: round openings in the roof over the deck tongue (fit.py). The lid lifts straight off past
    # the E-stop's 40 head (opening 41.6) and the button's 19 bezel (opening 21, the button face 3 below the roof). The
    # E-stop opening runs down to below the trough floors (z 63.9), so the trough walls (|y| 20.1) get a 0.7 relief
    # where they pass the head as the lid lifts; the walls stay closed
    for n, x, d, z0 in (("EStop", "e_estop_x", "41.6 mm", "62.9 mm"), ("Power", "e_pwr_x", "21 mm", "e_spine_z0 + e_spine_t + e_sheet + 0.2 mm")):
        k.append(cyl(f"{n}Opening", [x, "0 mm", z0], "Z", d, "e_roof"))
    k.append(c("body.rename", body="Skin", name="Lid"))
    k += finish("Lid", IVORY, "PLA")
    k.append(c("body.print_face", body="Lid", point=num("e_fo - e_reveal", "60 mm", "57 mm")))
    write("chassis_e_lid", dict(assembly_from_step=True, bodies=["Lid"], material="ASA or PETG (PLA stand-in for mass)",
          process="FDM, printed on end: front face (the brow parting face) on the bed",
          setups="on end, front face down: every outer face vertical; keel, diamond bosses and 45 deg trough ends need no "
                 "support; the louvre slots run along the build axis; counterbores from +Z into the flat roof; 4 M3 x 10 to "
                 "the spine, 8 M3 x 10 up into the tracks"), k)


# ---------------------------------------------------------------- tunnel ends (front and rear)
def tunnel_end(front):
    """The can tunnels of one end frame and the wall that closes them from the body: cut from the master skin between
    the split planes, from the belly seam (x = e_nose_x0, just inboard of the roll cans) to the frame band. Each tunnel
    is a liner the skin's thickness, concentric with its can at the 1.0 can gap, closed under the can and open only
    outboard, so the leg slides out straight through it. A piece that wraps a can above and below can only leave
    inboard, so these stay fixed: two M3 x 10 down into the floor sheet between the tunnels, fitted before the legs.
    The flanks between the two ends belong to the belly, which drops away from them."""
    sx = 1 if front else -1
    nm = "TunnelFront" if front else "TunnelRear"
    k = skin_cmds(envelope=True)
    xs = "e_shoulder_x"
    yi = "(e_hw - e_skin/2)"
    xw0, xw1 = "e_nose_x0", f"{xs} + {RV}"           # end wall on the floor: front stops under the logic board, rear under the deck
    zt = "e_tub_fz" if front else "e_deck_z0"
    k.append(box("EndWall", f"{sx}*{xw0}" if front else f"-({xw1})", f"{xw1}" if front else f"-{xw0}", f"-{yi}", yi, "e_belly_in", zt,
                 op="join", targets=["Skin"]))
    r_in = M.CAN_R + M.CAN_GAP
    r_out = r_in + M.TUNNEL_T
    nx = "F" if front else "B"
    for sy, ny in ((1, "L"), (-1, "R")):
        t = f"Tunnel{nx}{ny}"
        k += haunch_cut(t + "Outer", sx, sy, f"{sx}*({xs} - e_skin)", "50 mm", r_out, "new", body=t)
        k += [c("solid.combine", target=t, tools=["Env"], operation="intersect", keep_tools=True, name=t + "Clip"),
              c("solid.combine", target="Skin", tools=[t], operation="join", name=t + "Join")]
        k += haunch_cut(t + "Inner", sx, sy, f"{sx}*{xs}", "60 mm", r_in, "cut")
    xe = f"(e_tub_x - {RV})"
    xi = f"(e_nose_x0 + {RV})"
    # z cuts first: they remove the roof and belly lumps whole, so the piece stays one body named Skin
    k += keep(("Top", "-600 mm", "600 mm", f"e_split - {RV}", "200 mm"), ("Bottom", "-600 mm", "600 mm", "-200 mm", f"e_split_lo + {RV}"))
    if front:
        k += keep(("Front", xe, "600 mm", "-200 mm", "200 mm"), ("Inner", "-600 mm", xi, "-200 mm", "200 mm"))
    else:
        k += keep(("Rear", "-600 mm", f"-{xe}", "-200 mm", "200 mm"), ("Inner", f"-{xi}", "600 mm", "-200 mm", "200 mm"))
    for sy, ny in ((1, "L"), (-1, "R")):
        # lead passage at the frame end of each tunnel: the roll leads leave the can there and rise along the end
        # frame's lead relief (|y| 35..47) over the tunnel
        xa, xb = (f"{xe} - 5 mm", f"{xe} + 1 mm") if front else (f"-{xe} - 1 mm", f"-{xe} + 5 mm")
        ya, yb = ("35 mm", "47 mm") if sy > 0 else ("-47 mm", "-35 mm")
        k.append(box(f"LeadPass{nx}{ny}", xa, xb, ya, yb, "25 mm", "e_split", op="cut", targets=["Skin"]))
        if not front:   # the rear roll leads continue over the rear wall under the deck (the lead gate)
            k.append(box(f"RearLeadGate{ny}", f"-{xw1} - 1 mm", f"-{xw0} + 1 mm", "35 mm" if sy > 0 else "-47 mm",
                         "47 mm" if sy > 0 else "-35 mm", "e_deck_z0 - 8 mm", "e_deck_z0 + 1 mm", op="cut", targets=["Skin"]))
        # foot block on the can side of the wall, between the tunnels: M3 x 10 down into the floor tap
        yb0, yb1 = (f"{sy}*6 mm", f"{sy}*16 mm") if sy > 0 else (f"{sy}*16 mm", f"{sy}*6 mm")
        x0, x1 = (f"{xw1} - 0.1 mm", f"{xs} + 9 mm") if front else (f"-({xs} + 9 mm)", f"-({xw1} - 0.1 mm)")
        k.append(box(f"Foot{ny}", x0, x1, yb0, yb1, "e_belly_in", "e_belly_in + 6 mm", op="join", targets=["Skin"]))
        k.append(cyl(f"FootHole{ny}", [f"{sx}*({xs} + 4 mm)", f"{sy}*11 mm", "e_belly_in - 1 mm"], "Z", "3.4 mm", "8 mm"))
    if front:   # brake resistor leads: one grommet hole (10 mm, for 2 x 12 AWG) through the end wall between the cans,
                # over the front breakout and under the logic board (lower/route_check.py); the grommet keeps the wall closed
        k.append(cyl("BrakeGrommet", ["e_nose_x0 - 1 mm", "10 mm", "38 mm"], "X", "10 mm", f"{xw1} - e_nose_x0 + 2 mm"))
        # camera ribbons (two 16 mm FFC, laid flat one over the other) beside it: a 16 x 5 slot
        k.append(box("RibbonSlot", "e_nose_x0 - 1 mm", f"{xw1} + 1 mm", "-16 mm", "0 mm", "36.5 mm", "41.5 mm",
                     op="cut", targets=["Skin"]))
    k.append(c("solid.remove", bodies=["Env"]))
    k.append(c("body.rename", body="Skin", name=nm))
    k += finish(nm, IVORY, "PLA")
    k.append(c("body.print_face", body=nm, point=num(f"{sx}*e_nose_x0" if front else f"-e_nose_x0", "0 mm", "0 mm")))
    write("chassis_e_" + ("tunnel_front" if front else "tunnel_rear"), dict(assembly_from_step=True, bodies=[nm],
          material="ASA or PETG (PLA stand-in for mass)", process="FDM, printed on end: the end wall's inboard face on the bed",
          setups="end wall down, the tunnels and the flank strip over the cans rising along the build axis: no overhang, "
                 "no support; 2 M3 x 10 down through the foot blocks into the floor sheet, fitted after the floor and before "
                 "the legs (a piece that wraps the cans can leave only inboard, so it stays fixed in service)"), k)


# ---------------------------------------------------------------- booster bracket (PDN2 booster fan)
def booster_bracket():
    """Holds the 60 x 25 PDN2 booster fan where the air study put it (fans_e.json), hung from the deck so the belly's
    flank can drop away beside it: a tab screwed up under the deck behind the fan, the rear cheek, a ledge under the
    fan and the front cheek, each cheek bored for the air. The fan slides in from the right side with the belly off and
    is kept there by the belly flank (1.1 mm outboard of it). Printed on its side: every plate stands as a wall."""
    f = next(e for e in FANS["envelopes"] if "pocket" in e.get("grille", ""))
    sx, sy, sz = f["size"]; cx, cy, cz = f["centre"]
    xr0, xr1 = cx - sx / 2 - 0.3 - 2.4, cx - sx / 2 - 0.3          # rear cheek
    xf0, xf1 = cx + sx / 2 + 0.3, cx + sx / 2 + 0.3 + 2.4          # front cheek
    y0, y1 = cy - sy / 2 + 0.5, cy + sy / 2 + 2.0                  # inside the flank, over the fan's width
    zl1 = cz - sz / 2 - 0.3; zl0 = zl1 - 2.4                         # ledge
    zd = gen._ENV["e_deck_z0"]
    B = lambda n, a, b_, c_, d, e, f_, op="join": box(n, f"{a:.2f} mm", f"{b_:.2f} mm", f"{c_:.2f} mm", f"{d:.2f} mm", f"{e:.2f} mm", f"{f_:.2f} mm",
                                                       op=op, body="Booster" if op == "new" else None, targets=["Booster"] if op != "new" else None)
    k = [B("RearCheek", xr0, xr1, y0, y1, zl0, zd, "new"),
         B("Tab", xr0 - 8.0, xr0 + 0.1, cy - 16.0, cy + 16.0, zd - 3.0, zd),
         B("Ledge", xr0, xf1, y0, y1, zl0, zl1),
         B("FrontCheek", xf0, xf1, y0, y1, zl0, cz + sz / 2 - 6.0)]
    k.append(cyl("FanBore", [f"{xr0 - 1:.2f} mm", f"{cy} mm", f"{cz} mm"], "X", f"{sz - 4} mm", f"{xf1 - xr0 + 2:.2f} mm", targets=["Booster"]))
    for i, yy in enumerate((cy - 10.0, cy + 10.0)):
        k.append(cyl(f"TabHole{i}", [f"{xr0 - 4.0:.2f} mm", f"{yy} mm", f"{zd - 4:.2f} mm"], "Z", "3.4 mm", "5 mm", targets=["Booster"]))
    k += finish("Booster", DARK, "PLA")
    write("chassis_e_booster_bracket", dict(bodies=["Booster"], material="PETG or ASA (PLA stand-in)", process="FDM, printed on its side",
          setups="its -y edges on the bed: tab, cheeks and ledge are walls along the build axis, the fan bores are round "
                 "holes in walls (their crowns bridge); 2 M3 x 10 up through the tab into deck taps (fitted to the deck on the bench)"), k)


# ---------------------------------------------------------------- dock
def dock():
    k = skin_cmds()
    xr = f"(e_tub_x + {RV})"
    k += keep(("Front", f"e_pack_x1 - {RV}", "600 mm", "-200 mm", "200 mm"),
              ("Below", "-600 mm", "600 mm", "-200 mm", "0 mm"),
              ("Tub", f"-{xr}", "600 mm", "-200 mm", f"e_split + {RV}"))
    # over the deck only the tray and the side strips stay (the dock is lowered onto the deck)
    # (0.5 past the rear face: a cut face coincident with it does not certify; the tail sill loses 0.5 of its foot)
    k.append(box("DeckClear", "-e_fo - 0.5 mm", "e_pack_x1", "-(e_deck_hw + 0.5 mm)", "e_deck_hw + 0.5 mm", "-10 mm", f"e_split + {RV}",
                 op="cut", targets=["Skin"]))
    yi = "(e_hw - e_skin/2)"
    k.append(box("Tray", "-e_fo + 0.5 mm", f"e_pack_x1 - {RV}", f"-{yi}", yi, f"e_split + {RV}", "e_pack_z0", op="join", targets=["Skin"]))
    # pack seats: pads under the packs' heads (rails, contact blocks, lead pockets and the series-jumper groove, fit.py)
    import fit
    k += fit.dock_seat()
    # grooves under the tray for the belly flanks' tongues (the belly drops out of them)
    t_in, t_w, t_h = TONGUE
    for s_, n in ((1, "L"), (-1, "R")):
        yo = gen._ENV["e_hw"] - gen._ENV["e_skin"] - t_in
        for j, (x0, x1) in enumerate(tongue_spans(s_)):
            x1 = min(x1, gen._ENV["e_pack_x1"])
            if x1 <= x0:
                continue
            ya, yb = sorted((s_ * (yo - t_w - 0.3), s_ * (yo + 0.3)))
            k.append(box(f"TongueGroove{n}{j}", f"{x0 - 0.5:.2f} mm", f"{x1:.2f} mm", f"{ya:.3f} mm", f"{yb:.3f} mm", "e_split",
                         f"e_split - {RV} + {t_h + 0.4} mm", op="cut", targets=["Skin"]))
    # the roof strip between the packs becomes a closed rib: two side walls down to the tray
    for s, n in ((1, "L"), (-1, "R")):
        y0 = M.PACK_Y0 - 1.0
        k.append(box(f"RibWall{n}", "-e_fo + 0.5 mm", f"e_pack_x1 - {RV}", f"{s}*{y0 - 2.4} mm" if s > 0 else f"-{y0} mm",
                     f"{y0} mm" if s > 0 else f"-{y0 - 2.4} mm", "e_pack_z0 - 1 mm", "e_roof - 1 mm", op="join", targets=["Skin"]))
    for i, x in enumerate(gen.DOCK_SCREWS):     # two M3 x 30 down the rib into the deck
        k.append(cyl(f"RibBoss{i}", [x, "0 mm", f"e_split + {RV}"], "Z", "8 mm", f"e_roof - e_split - {RV} - 1 mm", op="join", targets=["Skin"]))
        k.append(cyl(f"RibHole{i}", [x, "0 mm", "e_split - 1 mm"], "Z", "3.4 mm", "e_roof - e_split + 2 mm"))
        k.append(cyl(f"RibCbore{i}", [x, "0 mm", "e_roof - 3.4 mm"], "Z", "6.5 mm", "5 mm"))
    # lead grooves last, so the series jumper notches the rib walls' feet where it crosses between the packs
    import routes
    k += routes.dock_grooves()
    k.append(c("body.rename", body="Skin", name="Dock"))
    k += finish("Dock", IVORY, "PLA")
    # print face (front face down) is stated in setups: the kernel cannot mark it after the tray and rib joins
    write("chassis_e_dock", dict(assembly_from_step=True, bodies=["Dock"], material="PETG or ASA (PLA stand-in)", process="FDM, printed on end: front face on the bed",
          setups="on end, front face (the lid parting face) down: tray, rib and side strips vertical; the rib bosses bridge "
                 "16 mm between the rib roof and the tray; 2 M3 x 30 through the rib into the deck; the pads under the pack heads "
                 "carry the sled rails on M4 heat-set inserts and the contact blocks in through pockets; the pack leads and the "
                 "series jumper run in grooves open on the underside (the deck closes them)"), k)


# ---------------------------------------------------------------- brow (neck and collar)
BROW_BULKHEAD = "6 mm"     # root bulkhead thickness (scratch/chassis_e/neck/root.py: 21.6 MPa in the layer plane at 7.2 g, 2 bolts)


def brow():
    k = skin_cmds()
    # the neck's outer solid as its own body 'NeckEnv' (a copy of the neck loft), to clip the root bulkhead to the form
    loft = next(x for x in k if x["params"].get("name") == "NeckLoft")
    k.insert(k.index(loft) + 1, {"command": "solid.loft", "params": {**loft["params"], "body_name": "NeckEnv", "name": "NeckEnvLoft"}})
    k += keep(("Body", "-600 mm", "e_fo", "-200 mm", "200 mm"))
    # root bulkhead: closes the neck's root face, so the roof and side walls carry the neck's moment into the bolt
    # row instead of the bottom wall bending across the layers (scratch/chassis_e/neck: the open root with a 4 mm
    # flange on the bottom wall reached 35-69 MPa across layers at the design case). It bears on the front-frame post
    # and is bolted along -X into the post's taps at z 57. It lies in the print's layer plane.
    k += [box("Bulkhead", "e_fo", f"e_fo + {BROW_BULKHEAD}", "-100 mm", "100 mm", "30 mm", "90 mm", body="Bulkhead"),
          c("solid.combine", target="Bulkhead", tools=["NeckEnv"], operation="intersect", keep_tools=True, name="BulkheadClip"),
          c("solid.combine", target="Skin", tools=["Bulkhead"], operation="join", name="BulkheadJoin"),
          c("solid.remove", bodies=["NeckEnv"])]
    # two M4 x 12 into the post's middle taps (y +-4; neck/root.py: 399 N each, bulkhead 21.6 MPa in-layer at the
    # design case). The post's outer taps (y +-16) stay unused: a driver slot reaching them would come within 0.2 of
    # the collar's outer skin at the seat disc.
    for i, y in enumerate(("-4 mm", "4 mm")):
        k.append(cyl(f"RootHole{i}", ["e_fo - 1 mm", y, "57 mm"], "X", "4.5 mm", f"{BROW_BULKHEAD} + 2 mm"))
    # the spine's end face is flush with the post face: relieve the bulkhead 0.5 there, so it bears on the post only
    k.append(box("SpineRelief", "e_fo - 1 mm", "e_fo + 0.5 mm", "-(e_spine_hy + 1 mm)", "e_spine_hy + 1 mm", "e_spine_z0 - 0.5 mm",
                 "e_spine_z0 + e_spine_t + 1 mm", op="cut", targets=["Skin"]))
    # L2 cable opening beside the post (the body side behind it is open lid space above the frame's top edge); sized
    # for the cable's RJ45 coupler (assumed about 16 x 14), clear of the bolt band |y| < 25
    k += rrect("CableOpening", "YZ", "e_fo - 1 mm", ["28 mm", "57 mm"], ["50 mm", "71 mm"], "3 mm")
    k.append(c("solid.extrude", sketch="CableOpening", distance=f"{BROW_BULKHEAD} + 2 mm", operation="cut", targets=["Skin"],
               name="CableOpeningCut"))
    # driver slot in the seat disc on the root bolts' axes (z 57, y -4..4): a 3 mm hex driver about 150 long reaches
    # both root bolt heads straight along X with the L2 off, and an M4 head (7) passes on the driver. The L2's base
    # covers it. Cut only across the disc (x 315..324) so the collar ring stays whole.
    k += rrect("DriverSlot", "YZ", "315 mm", ["-8 mm", "53 mm"], ["8 mm", "61 mm"], "3.9 mm")
    k.append(c("solid.extrude", sketch="DriverSlot", distance="9 mm", operation="cut", targets=["Skin"], name="DriverSlotCut"))
    # L2 seat: cable bore and 4 x M3 on PCD 51 (L2 manual) through the back disc
    a = M.L2["a"]
    ax = {"x": round(a[0], 6), "y": 0, "z": round(a[2], 6)}
    k.append(c("solid.cylinder", name="CableBore", base=["e_l2_x - 10*cos(e_l2_pitch)", "0 mm", "e_l2_z + 10*sin(e_l2_pitch)"],
               axis=ax, diameter="12.7 mm", height="11 mm", operation="cut", targets=["Skin"]))
    for i in range(4):
        th = math.radians(22.5 + 90 * i)
        cy, cz = 25.5 * math.sin(th), 25.5 * math.cos(th)
        k.append(c("solid.cylinder", name=f"SeatHole{i}",
                   base=[f"e_l2_x - 10*cos(e_l2_pitch) + ({cz:.4f})*sin(e_l2_pitch)", f"{cy:.4f} mm", f"e_l2_z + 10*sin(e_l2_pitch) + ({cz:.4f})*cos(e_l2_pitch)"],
                   axis=ax, diameter="3.4 mm", height="11 mm", operation="cut", targets=["Skin"]))
    k.append(c("body.rename", body="Skin", name="Brow"))
    k += finish("Brow", IVORY, "PLA")
    lp = [M.L2["lip"][i] + 42.0 * M.L2["n"][i] for i in range(3)]
    k.append(c("body.print_face", body="Brow", point=[round(v, 4) for v in lp]))
    write("chassis_e_brow", dict(bodies=["Brow"], material="ASA or PETG (PLA stand-in)", process="FDM, printed on the collar lip face",
          setups="collar lip annulus down, the neck rising along the L2 axis (the root lands over the lip, so the print "
                 "stands balanced): no visible overhang; support only inside the L2 bore under the seat (about 50 cm2, "
                 "removed through the bore, breakaway interface on the seat datum); the root bulkhead is the last layers, bridging "
                 "the neck cavity (about 20 mm span, hidden inside); root M4 holes, driver slot and seat M3 holes along the build "
                 "axis or square to it. Root bolts: 2 M4 x 12 into the post, driven with a 3 mm hex driver about 150 long through "
                 "the seat-disc slot, L2 off"), k)


# ---------------------------------------------------------------- belly (with the flanks)
TONGUE = (0.4, 2.0, 2.0)   # tongue on each flank's top edge: 0.4 inside the lid / dock wall, 2.0 thick, 2.0 tall


def tongue_spans(side):
    """x spans of the flank-top tongue on one side (+1 left, -1 right): wherever nothing lies under the tongue's
    path as the belly drops (the deck is narrowed to clear it; PDN2 and its booster stand at |y| 66..66.5 on the
    right, so the right tongue skips them)."""
    lo, hi = -(gen._ENV["e_nose_x0"] - 1.0), gen._ENV["e_nose_x0"] - 4.0
    if side > 0:
        return [(lo, hi)]
    f = next(e for e in FANS["envelopes"] if e["name"] == "PDN2 booster")
    xb0 = f["centre"][0] - f["size"][0] / 2 - 0.3 - 2.4 - 2.0        # behind the PDN2 unit's fan, less 2
    xp1 = gen._ENV["e_pdn2_x0"] + gen._ENV["e_pdn2_l"] + 1.0
    return [(lo, xb0), (xp1, hi)]


def belly():
    """The lower body: the belly from the rear face to the front tunnel end, and both flanks between the tunnel ends,
    cut from the master skin as one U. It drops straight down with its fan after its four M3 x 30 come out: its flanks
    stand outside the floor (|y| 64), the deck, PDN2 and the booster (66..66.5), and the tunnel ends are fixed beyond
    its ends. A 2 mm tongue on each flank's top edge stands inside the lid and dock walls, so the flank tops cannot
    spring outward while the belly is on; it slides down out of them. The fan sits on four corner seats with pins in
    its holes and is clamped against the floor sheet by the belly's own screws."""
    k = skin_cmds(envelope=True)
    xn = f"(e_nose_x0 - {RV})"
    k += keep(("Nose", xn, "600 mm", "-200 mm", "200 mm"), ("Top", "-600 mm", "600 mm", f"e_split - {RV}", "200 mm"),
              ("RearEnd", "-600 mm", f"-{xn}", f"e_split_lo - {RV}", "200 mm"),         # behind the rear tunnel end: bottom only
              ("FloorEnd", "-600 mm", "-(e_fo - e_skin - 0.5 mm)", "e_belly", "200 mm"))   # the end wall stops under the floor sheet
    # flank-top tongues: a 0.2 land on the flank's inner face carries a strip rising 2 above the split
    t_in, t_w, t_h = TONGUE
    for s_, n in ((1, "L"), (-1, "R")):
        yo = gen._ENV["e_hw"] - gen._ENV["e_skin"] - t_in       # tongue outer face
        for j, (x0, x1) in enumerate(tongue_spans(s_)):
            ya, yb = sorted((s_ * (yo - t_w), s_ * (yo + t_in + 0.6)))
            k.append(box(f"TongueLand{n}{j}", f"{x0:.2f} mm", f"{x1:.2f} mm", f"{ya:.3f} mm", f"{yb:.3f} mm", f"e_split - {RV} - 4 mm",
                         f"e_split - {RV}", op="join", targets=["Skin"]))
            ya, yb = sorted((s_ * (yo - t_w), s_ * yo))
            k.append(box(f"Tongue{n}{j}", f"{x0:.2f} mm", f"{x1:.2f} mm", f"{ya:.3f} mm", f"{yb:.3f} mm", f"e_split - {RV} - 0.1 mm",
                         f"e_split - {RV} + {t_h} mm", op="join", targets=["Skin"]))
    # outlets: one louvre field per flank (the air study's flank windows, fans_e.json), on the flat flank between the
    # booster and the front tunnel end, 3 under the split
    tv = 0.0
    # right flank: plain over the PDN2 heatsink (x -54.5..46), where it closes the fin channels 1.6 beyond the fin
    # tips; the louvres start ahead of the fin outlet, where the fin air and the bay air leave
    for s_, n, x0 in ((1, "L", -56.0), (-1, "R", 49.0)):
        kk, a_ = louvre_band(f"FlankVent{n}", s_, x0, 110.0, -14.0, 47.0)
        k += kk; tv += a_
    TUB_VENT_MM2[0] = round(tv)
    # fan seats: the fan's four corners, a pin in each corner hole; the belly screws (outside the fan) clamp the fan
    # against the floor sheet
    f = next(e for e in FANS["envelopes"] if e["centre"][2] < gen._ENV["e_belly"])
    hp = HOLE_PITCH[int(f["size"][0])] / 2
    for j, (ux, uy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        x, y = f"{f['centre'][0] + ux*hp} mm", f"{f['centre'][1] + uy*hp} mm"
        k += xz_prism(f"FanSeat{j}", [(f"{x} - 5 mm", "e_belly - e_fan_d"), (f"{x} + 5 mm", "e_belly - e_fan_d"), (f"{x} + 5 mm", "e_bot_z + 1 mm"),
                                      (f"{x} - 5 mm - (e_belly - e_fan_d - e_bot_z - 1 mm)", "e_bot_z + 1 mm")], y, "10 mm", f"FanSeat{j}")
        k += [c("solid.combine", target=f"FanSeat{j}", tools=["Env"], operation="intersect", keep_tools=True, name=f"FanSeat{j}Clip"),
              c("solid.combine", target="Skin", tools=[f"FanSeat{j}"], operation="join", name=f"FanSeat{j}Join"),
              cyl(f"FanPin{j}", [x, y, "e_belly - e_fan_d - 0.1 mm"], "Z", "4 mm", "3 mm", op="join", targets=["Skin"])]
    for j, (x, y) in enumerate(gen.BELLY_SCREWS):
        k += screw_post(f"BellyPost{j}", x, y, "e_belly", "e_bot_z + 1.5 mm", -1)
    # inlet grille under the fan: slots along x (vertical in print), pitched across y
    k += rrect("GrilleSlot", "XY", "e_bot_z - 2 mm", ["-46 mm", "-46 mm"], ["46 mm", "-40.5 mm"], "2.7 mm")
    k.append(c("solid.extrude", sketch="GrilleSlot", distance="2*e_skin + 2 mm", operation="cut", targets=["Skin"], name="GrilleSlotCut"))
    k.append(c("solid.pattern.rectangular", features=["GrilleSlotCut"], dir1=[0, 1, 0], count1=12, spacing1="8 mm", name="Grille"))
    # master and arm switches (core SW_ONBOARD_MASTER_PWR, SW_ONBOARD_ARM, slide actuators toward -y at the core's south
    # edge) stay on the core as service lockouts: two slots in the right flank, along the build axis, let a pen or a
    # small screwdriver reach each actuator (about 10 inside the flank)
    for n, x in (("MasterPoke", 11.0), ("ArmPoke", 32.0)):     # actuators at core x 11 / 32, z about -28.5 (SK12D07VG3)
        k += [c("sketch.create", plane="XZ", offset="-(e_hw + 1 mm)", name=n),
              c("sketch.rectangle.rounded", p0=[f"{x - 7} mm", "26.5 mm"], p1=[f"{x + 7} mm", "30.5 mm"], radius="1.9 mm"),
              c("sketch.finish"),
              c("solid.extrude", sketch=n, distance="e_skin + 4 mm", operation="cut", targets=["Skin"], name=n + "Cut")]
    k.append(c("solid.remove", bodies=["Env"]))
    k.append(c("body.rename", body="Skin", name="Belly"))
    k += finish("Belly", DARK, "PLA")
    k.append(c("body.print_face", body="Belly", point=num("-e_fo", "0 mm", "-65 mm")))
    write("chassis_e_belly", dict(assembly_from_step=True, bodies=["Belly"], material="ASA or PETG (PLA stand-in)", process="FDM, printed on end: rear face on the bed",
          setups="on end, rear end wall down (290.6 tall on the H2D's 325): flanks, rounds and the belly line within 8 deg of "
                 "vertical; louvre and grille slots run along the build axis; posts and fan seats gusseted 45 deg; tongues "
                 "along the build axis; counterbores from -Z on the flat bottom; 4 M3 x 30 from below into the floor sheet"), k)


# ---------------------------------------------------------------- nose (camera)
def nose():
    k = skin_cmds(envelope=True)
    k += keep(("Belly", "-600 mm", f"e_nose_x0 + {RV}", "-200 mm", "200 mm"), ("Tub", "-600 mm", "600 mm", f"e_split_lo - {RV}", "200 mm"),
              ("FloorEnd", "e_fo - e_skin - 0.5 mm", "600 mm", "e_belly", "200 mm"))   # the end wall stops under the floor sheet
    k += rrect("CameraWindow", "YZ", "e_fo - e_skin - 1 mm", ["-(e_cam_hy - 2.5 mm)", "e_cam_z0 + 2 mm"], ["e_cam_hy - 2.5 mm", "e_cam_z1 - 2 mm"], R2)
    k.append(c("solid.extrude", sketch="CameraWindow", distance="e_skin + 3 mm", operation="cut", targets=["Skin"], name="CameraWindowCut"))
    # posts: gussets on the +x side, which faces down in print (on end, front face down); the front pair runs into the
    # front wall beside the camera
    # the camera stands ahead of every post, so no 45 deg gusset can reach the bottom wall: the rear pair's gussets stop
    # 0.5 short of the camera (a 10 tall hidden face each on support) and the front pair, just behind the camera, are
    # plain columns whose +x faces (down in print, hidden inside the nose) take a support
    for j, (x, y) in enumerate(gen.NOSE_SCREWS):
        k += screw_post(f"NosePost{j}", x, y, "e_belly", "e_bot_z + 1.5 mm", 1 if j < 2 else 0, x_clip="e_cam_x0 - 0.5 mm")
    # camera mount: a block at each end of the camera board, grown from the front wall (it prints from the bed, front
    # face down), with a slot the board's ends drop into before the nose goes on; the slot bottom is the board's stop
    # (e_cam_z0) and the floor sheet holds it down. No screws (fit.py CAM for the board)
    import fit
    k += fit.camera_seats()
    k.append(c("solid.remove", bodies=["Env"]))
    k.append(c("body.rename", body="Skin", name="Nose"))
    k += finish("Nose", DARK, "PLA")
    k.append(c("body.print_face", body="Nose", point=num("e_fo", "55 mm", "-60 mm")))
    write("chassis_e_nose", dict(assembly_from_step=True, bodies=["Nose"], material="ASA or PETG (PLA stand-in)", process="FDM, printed on end: front (camera) face on the bed",
          setups="on end, front face down; posts gusseted 45 deg; camera window through the front wall along X; "
                 "4 M3 x 30 from below into the floor"), k)


def write_parts():
    lid(); tunnel_end(True); tunnel_end(False); dock(); brow(); belly(); nose()   # booster_bracket(): superseded by the PDN2 unit


if __name__ == "__main__":
    write_parts()
    print("written")
