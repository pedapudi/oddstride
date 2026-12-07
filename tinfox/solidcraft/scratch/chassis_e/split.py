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


def screw_post(name, x, y, z_top, z_bot, toward):
    """Post for an M3 x 30 from below with its counterbore seat at e_seat_z: a 9 mm square column from the bottom
    wall to z_top, with a 45 deg gusset on the side that faces down in the piece's print orientation
    (toward = -1: -x side, +1: +x side), clipped to the outer form and joined to the skin."""
    w = "4.5 mm"
    d = f"(({z_top}) - ({z_bot}))"
    if toward < 0:
        pts = [(f"{x} - {w}", z_top), (f"{x} + {w}", z_top), (f"{x} + {w}", z_bot), (f"{x} - {w} - {d}", z_bot)]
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
    for i, x in enumerate(("-10 mm", "40 mm", "95 mm", "140 mm")):
        # diamond boss (square turned 45 deg): its faces lean 45 deg to the print direction, so it needs no support;
        # it lands on the spine top (the lid's height datum)
        h = "6.4 mm"
        k += [c("sketch.create", plane="XY", offset="e_spine_z0 + e_spine_t", name=f"Boss{i}Plan"),
              c("sketch.line", closed=True, points=[[f"{x} + {h}", "0 mm"], [x, h], [f"{x} - {h}", "0 mm"], [x, f"-{h}"]]),
              c("sketch.finish"),
              c("solid.extrude", sketch=f"Boss{i}Plan", distance="e_roof - e_spine_z0 - e_spine_t - 1 mm", operation="join",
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
    k.append(c("body.rename", body="Skin", name="Lid"))
    k += finish("Lid", IVORY, "PLA")
    k.append(c("body.print_face", body="Lid", point=num("e_fo - e_reveal", "60 mm", "57 mm")))
    write("chassis_e_lid", dict(assembly_from_step=True, bodies=["Lid"], material="ASA or PETG (PLA stand-in for mass)",
          process="FDM, printed on end: front face (the brow parting face) on the bed",
          setups="on end, front face down: every outer face vertical; keel, diamond bosses and 45 deg trough ends need no "
                 "support; the louvre slots run along the build axis; counterbores from +Z into the flat roof; 4 M3 x 10 to "
                 "the spine, 8 M3 x 10 up into the tracks"), k)


# ---------------------------------------------------------------- tub
def tub():
    """The body band between the two split planes, cut from the master skin, end frame to end frame. Around each
    roll can it carries the can tunnel: a liner the skin's thickness, concentric with the can at e.g. the 1.0 can
    gap, closed under the can (the leg slides out straight, so no removal band is needed) and capped at its inboard
    end by the body's end wall."""
    k = skin_cmds(envelope=True)
    xs = "e_shoulder_x"
    yi = "(e_hw - e_skin/2)"
    # inner end walls on the floor sheet: the front one stops under the logic board, the rear one under the deck;
    # they cap the tunnels' inboard ends and tie the two flanks into one piece
    k.append(box("FrontWall", f"{xs} - e_skin", xs, f"-{yi}", yi, "e_belly_in", "e_tub_fz", op="join", targets=["Skin"]))
    k.append(box("RearWall", f"-{xs}", f"-{xs} + e_skin", f"-{yi}", yi, "e_belly_in", "e_deck_z0", op="join", targets=["Skin"]))
    # can tunnels: fill the haunch profile at the liner's outer radius (clipped to the outer form), then cut the
    # opening again at the can gap
    r_in = M.CAN_R + M.CAN_GAP
    r_out = r_in + M.TUNNEL_T
    for sx, nx in ((1, "F"), (-1, "B")):
        for sy, ny in ((1, "L"), (-1, "R")):
            t = f"Tunnel{nx}{ny}"
            k += haunch_cut(t + "Outer", sx, sy, f"{sx}*({xs} - e_skin)", "50 mm", r_out, "new", body=t)
            k += [c("solid.combine", target=t, tools=["Env"], operation="intersect", keep_tools=True, name=t + "Clip"),
                  c("solid.combine", target="Skin", tools=[t], operation="join", name=t + "Join")]
            k += haunch_cut(t + "Inner", sx, sy, f"{sx}*{xs}", "60 mm", r_in, "cut")
    xe = f"(e_tub_x - {RV})"
    k += keep(("Front", xe, "600 mm", "-200 mm", "200 mm"), ("Rear", "-600 mm", f"-{xe}", "-200 mm", "200 mm"),
              ("Top", "-600 mm", "600 mm", f"e_split - {RV}", "200 mm"), ("Bottom", "-600 mm", "600 mm", "-200 mm", f"e_split_lo + {RV}"))
    for sx, nx in ((1, "F"), (-1, "B")):
        for sy, ny in ((1, "L"), (-1, "R")):
            # lead passage at the frame end of each tunnel: the roll leads leave the can there and rise along the end
            # frame's lead relief (|y| 35..47) over the tunnel
            xa, xb = (f"{xe} - 5 mm", f"{xe} + 1 mm") if sx > 0 else (f"-{xe} - 1 mm", f"-{xe} + 5 mm")
            ya, yb = ("35 mm", "47 mm") if sy > 0 else ("-47 mm", "-35 mm")
            k.append(box(f"LeadPass{nx}{ny}", xa, xb, ya, yb, "25 mm", "e_split", op="cut", targets=["Skin"]))
    for s_, n in ((1, "L"), (-1, "R")):   # the rear roll leads continue over the rear wall under the deck (the lead gate)
        k.append(box(f"RearLeadGate{n}", f"-{xs} - 1 mm", f"-{xs} + e_skin + 1 mm", f"{s_}*35 mm" if s_ > 0 else "-47 mm",
                     "47 mm" if s_ > 0 else "-35 mm", "e_deck_z0 - 8 mm", "e_deck_z0 + 1 mm", op="cut", targets=["Skin"]))
    # screw blocks on the floor (M3 x 10 down into the floor taps), printed on the bed
    for sx in (1, -1):
        for sy in (1, -1):
            for xx in ("70 mm", "106 mm"):
                tag = f"{'F' if sx > 0 else 'R'}{'L' if sy > 0 else 'R'}{xx[:-3]}"
                k.append(box(f"Block{tag}", f"{sx}*{xx} - 5 mm", f"{sx}*{xx} + 5 mm", f"min({sy}*(e_floor_hw - 7.5 mm), {sy}*{yi})",
                             f"max({sy}*(e_floor_hw - 7.5 mm), {sy}*{yi})", "e_belly_in", "e_belly_in + 4 mm", op="join", targets=["Skin"]))
                k.append(cyl(f"BlockHole{tag}", [f"{sx}*{xx}", f"{sy}*(e_floor_hw - 3.5 mm)", "e_belly_in - 1 mm"], "Z", "3.4 mm", "6 mm"))
    # outlets: one louvre field per flank covering the air study's flank windows (fans_e.json: left mid and left front
    # on +y, right PDN2 and right front on -y, x -44..118, z -10..54), clipped to the flat flank between the booster
    # pocket and the front tunnel and 3 under the split
    tv = 0.0
    for s_, n in ((1, "L"), (-1, "R")):
        kk, a_ = louvre_band(f"FlankVent{n}", s_, -56.0, 110.0, -14.0, 47.0)
        k += kk; tv += a_
    TUB_VENT_MM2[0] = round(tv)
    # the PDN2 booster's pocket: two ribs from the floor with the fan bore, a ledge bridging between them
    for f in FANS["envelopes"]:
        if "pocket" not in f.get("grille", ""):
            continue
        sx, sy, sz = f["size"]; cx, cy, cz = f["centre"]
        tag = "".join(ch for ch in f["name"].title() if ch.isalnum())
        yi_ = "-e_hw + e_skin/2" if cy < 0 else "e_hw - e_skin/2"
        ye = f"{cy - sy/2 - 2:.2f} mm" if cy > 0 else f"{cy + sy/2 + 2:.2f} mm"
        ya, yb = (yi_, ye) if cy < 0 else (ye, yi_)
        for side, xa in (("R", cx - sx/2 - 0.3 - 2.0), ("F", cx + sx/2 + 0.3)):
            k.append(box(f"{tag}Rib{side}", f"{xa:.2f} mm", f"{xa + 2.0:.2f} mm", ya, yb, "e_belly_in", f"{cz + sz/2 - 4:.2f} mm", op="join", targets=["Skin"]))
        k.append(box(f"{tag}Ledge", f"{cx - sx/2 - 0.3:.2f} mm", f"{cx + sx/2 + 0.3:.2f} mm", ya, yb, f"{cz - sz/2 - 2.4:.2f} mm",
                     f"{cz - sz/2 - 0.3:.2f} mm", op="join", targets=["Skin"]))
        k.append(cyl(f"{tag}Bore", [f"{cx - sx/2 - 4:.2f} mm", f"{cy} mm", f"{cz} mm"], "X", f"{sz - 4} mm", f"{sx + 8} mm"))
    k.append(c("solid.remove", bodies=["Env"]))
    k.append(c("body.rename", body="Skin", name="Tub"))
    k += finish("Tub", IVORY, "PLA")
    k.append(c("body.print_face", body="Tub", point=num("0 mm", "e_hw - e_skin/2", f"e_split_lo + {RV}")))
    write("chassis_e_tub", dict(assembly_from_step=True, bodies=["Tub"], material="ASA or PETG (PLA stand-in for mass)",
          process="FDM, printed foot down",
          setups="foot (floor-top plane) on the bed, 319 long on the H2D's 325 axis: flanks vertical; louvre slot roofs and the "
                 "booster ledge bridge or lean 45 deg; the upper half of each can tunnel faces down onto its can and takes "
                 "support (hidden behind the can, removed from the open outboard side); 8 M3 x 10 down into the floor sheet. "
                 "Goes on before the legs (the tunnels wrap the cans) and before the PDN2 booster and the deck"), k)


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
    # the roof strip between the packs becomes a closed rib: two side walls down to the tray
    for s, n in ((1, "L"), (-1, "R")):
        y0 = M.PACK_Y0 - 1.0
        k.append(box(f"RibWall{n}", "-e_fo + 0.5 mm", f"e_pack_x1 - {RV}", f"{s}*{y0 - 2.4} mm" if s > 0 else f"-{y0} mm",
                     f"{y0} mm" if s > 0 else f"-{y0 - 2.4} mm", "e_pack_z0 - 1 mm", "e_roof - 1 mm", op="join", targets=["Skin"]))
    for i, x in enumerate(("-150 mm", "-75 mm")):     # two M3 x 30 down the rib into the deck
        k.append(cyl(f"RibBoss{i}", [x, "0 mm", f"e_split + {RV}"], "Z", "8 mm", f"e_roof - e_split - {RV} - 1 mm", op="join", targets=["Skin"]))
        k.append(cyl(f"RibHole{i}", [x, "0 mm", "e_split - 1 mm"], "Z", "3.4 mm", "e_roof - e_split + 2 mm"))
        k.append(cyl(f"RibCbore{i}", [x, "0 mm", "e_roof - 3.4 mm"], "Z", "6.5 mm", "5 mm"))
    k.append(c("body.rename", body="Skin", name="Dock"))
    k += finish("Dock", IVORY, "PLA")
    # print face (front face down) is stated in setups: the kernel cannot mark it after the tray and rib joins
    write("chassis_e_dock", dict(assembly_from_step=True, bodies=["Dock"], material="PETG or ASA (PLA stand-in)", process="FDM, printed on end: front face on the bed",
          setups="on end, front face (the lid parting face) down: tray, rib and side strips vertical; the rib bosses bridge "
                 "16 mm between the rib roof and the tray; 2 M3 x 30 through the rib into the deck; pack rails as chassis D (not detailed)"), k)


# ---------------------------------------------------------------- brow (neck and collar)
def brow():
    k = skin_cmds()
    k += keep(("Body", "-600 mm", "e_fo", "-200 mm", "200 mm"))
    # root flange: bears on the front-frame post, 4 M4 x 12 along -X (heads driven through the L2 bore, L2 off)
    k.append(box("RootFlange", "e_fo", "e_fo + 4 mm", "-24 mm", "24 mm", "53 mm", "61 mm", op="join", targets=["Skin"]))
    for i, y in enumerate(("-16 mm", "-4 mm", "4 mm", "16 mm")):      # clear of the post's dowels at y +-8.5
        k.append(cyl(f"RootHole{i}", ["e_fo - 1 mm", y, "57 mm"], "X", "4.5 mm", "6 mm"))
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
                 "removed through the bore, breakaway interface on the seat datum); root flange M4 holes and seat M3 holes "
                 "along the build axis or square to it"), k)


# ---------------------------------------------------------------- belly
def belly():
    k = skin_cmds(envelope=True)
    k += keep(("Nose", f"e_nose_x0 - {RV}", "600 mm", "-200 mm", "200 mm"), ("Tub", "-600 mm", "600 mm", f"e_split_lo - {RV}", "200 mm"),
              ("FloorEnd", "-600 mm", "-(e_fo - e_skin - 0.5 mm)", "e_belly", "200 mm"))   # the end wall stops under the floor sheet
    # posts: the fan's four corners (the fan is clamped between them and the floor; the M3 x 30 pass through its
    # corner holes into the floor) and two at the rear; gussets on the -x side, which faces down in print (on end)
    f = next(e for e in FANS["envelopes"] if e["centre"][2] < gen._ENV["e_belly"])
    hp = HOLE_PITCH[int(f["size"][0])] / 2
    for j, (ux, uy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        k += screw_post(f"FanPost{j}", f"{f['centre'][0] + ux*hp} mm", f"{f['centre'][1] + uy*hp} mm", "e_belly - e_fan_d", "e_bot_z + 1 mm", -1)
    for j, y in enumerate(("30 mm", "-30 mm")):
        k += screw_post(f"RearPost{j}", "-100 mm", y, "e_belly", "e_bot_z + 1.5 mm", -1)
    # inlet grille under the fan: slots along x (vertical in print), pitched across y
    k += rrect("GrilleSlot", "XY", "e_bot_z - 2 mm", ["-46 mm", "-46 mm"], ["46 mm", "-40.5 mm"], "2.7 mm")
    k.append(c("solid.extrude", sketch="GrilleSlot", distance="2*e_skin + 2 mm", operation="cut", targets=["Skin"], name="GrilleSlotCut"))
    k.append(c("solid.pattern.rectangular", features=["GrilleSlotCut"], dir1=[0, 1, 0], count1=12, spacing1="8 mm", name="Grille"))
    k.append(c("solid.remove", bodies=["Env"]))
    k.append(c("body.rename", body="Skin", name="Belly"))
    k += finish("Belly", DARK, "PLA")
    k.append(c("body.print_face", body="Belly", point=num("-e_fo", "0 mm", "-65 mm")))
    write("chassis_e_belly", dict(assembly_from_step=True, bodies=["Belly"], material="ASA or PETG (PLA stand-in)", process="FDM, printed on end: rear face on the bed",
          setups="on end, rear end wall down: sides, rounds and the belly line within 8 deg of vertical; grille slots run "
                 "vertical; posts gusseted 45 deg; counterbores from -Z on the flat bottom; 6 M3 x 30 (4 through the fan corners)"), k)


# ---------------------------------------------------------------- nose (camera)
def nose():
    k = skin_cmds(envelope=True)
    k += keep(("Belly", "-600 mm", f"e_nose_x0 + {RV}", "-200 mm", "200 mm"), ("Tub", "-600 mm", "600 mm", f"e_split_lo - {RV}", "200 mm"),
              ("FloorEnd", "e_fo - e_skin - 0.5 mm", "600 mm", "e_belly", "200 mm"))   # the end wall stops under the floor sheet
    k += rrect("CameraWindow", "YZ", "e_fo - e_skin - 1 mm", ["-(e_cam_hy - 2.5 mm)", "e_cam_z0 + 2 mm"], ["e_cam_hy - 2.5 mm", "e_cam_z1 - 2 mm"], R2)
    k.append(c("solid.extrude", sketch="CameraWindow", distance="e_skin + 3 mm", operation="cut", targets=["Skin"], name="CameraWindowCut"))
    # posts: gussets on the +x side, which faces down in print (on end, front face down); the front pair runs into the
    # front wall beside the camera
    for j, (x, y) in enumerate((("e_nose_x0 + 24 mm", "30 mm"), ("e_nose_x0 + 24 mm", "-30 mm"), ("e_cam_x0 - 8 mm", "50 mm"), ("e_cam_x0 - 8 mm", "-50 mm"))):
        k += screw_post(f"NosePost{j}", x, y, "e_belly", "e_bot_z + 1.5 mm", 1)
    k.append(c("solid.remove", bodies=["Env"]))
    k.append(c("body.rename", body="Skin", name="Nose"))
    k += finish("Nose", DARK, "PLA")
    k.append(c("body.print_face", body="Nose", point=num("e_fo", "55 mm", "-60 mm")))
    write("chassis_e_nose", dict(assembly_from_step=True, bodies=["Nose"], material="ASA or PETG (PLA stand-in)", process="FDM, printed on end: front (camera) face on the bed",
          setups="on end, front face down; posts gusseted 45 deg; camera window through the front wall along X; "
                 "4 M3 x 30 from below into the floor"), k)


def write_parts():
    lid(); tub(); dock(); brow(); belly(); nose()


if __name__ == "__main__":
    write_parts()
    print("written")
