#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""SUPERSEDED 2026-12-08 (kept as the record of a rejected option): the floor and deck bent onto the walls' faces.
The chord-end moment about z at each wall joint (41-61 N m at the 33.8 N m torsion case, cost/torsion.py) lies in the
floor's and deck's own plane; a bent flange carries it as plate bending of a 1/8 in leg about 10 long, about 200-300 MPa
against 276 MPa yield (cost/checks.py). The current generator keeps E's edge laps. Writes parts it no longer owns: do not run.

Chassis E cost variants (scratch/chassis_e/COST-VARIANTS.md): writes the metal parts that E-flat and E-cnc2 share.

The two variants are one geometry made by two routes. E-flat: the walls are cut from 1/2 in 6061 plate by laser or
waterjet with every hole in the cut, the vendor taps them, and the hip sleeve seats, the four spine taps and two
dowel holes in the front post's top edge are made at first assembly. E-cnc2: the same walls milled from 1/2 in plate,
one setup from +X (profile, sleeve seats, every face hole) and, on the front wall only, a second from +Z for the post
top. The plate's faces are the part's faces, so nothing is faced. What made E's frame expensive was the integral
roll-stop bar, which stands 31 mm proud of the 13 mm frame (a 45 mm block, about 78 % machined away), and the
floor and deck joints screwed into the frame's edges (four setups). Both are gone here: the stop is a printed block
on two face screws, and the floor and deck bend onto the walls' faces.

Parts (frames/E_FLAT.json): chassis_ev_wall_front, chassis_ev_wall_rear (placed turned 180 deg about Z), chassis_ev_floor,
chassis_ev_deck, chassis_ev_spine and chassis_ev_stop (printed, one design at both ends). Every other E part is reused.
The floor, deck and spine are E's with their wall joints changed; they are captured from gen.py and edited, so
every other hole stays E's.

Run: scratch/chassis_e/cost/gen_variants.py  (then ./build.py parts/chassis_ev_<name>.json)
"""
import math, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import gen                                       # noqa: E402  (chassis E generator: parameters and helpers)
from gen import c, cyl, rrect, dowels, finish, AL  # noqa: E402

E = lambda expr: gen.tinfox_params.evaluate(expr, gen._ENV)

# ------------------------------------------------------------------ shared values (mm)
T = 12.7                 # wall: 1/2 in plate; the outer face stays the hip face e_fo, the inner face moves 0.3 outboard of E's
FO = E("e_fo")
FI = FO - T              # 161.1
SH = E("e_sheet")        # 3.175 floor and deck sheet
RB = 4.5                 # inside bend radius of the new flanges (1.4 t, kinder to 6061-T6 than E's 1 t; it also clears the dock)
# floor flange: bent up from the floor onto each wall's inner face (|y| <= 30, the wall's foot width)
FL_HW, FL_TOP, FL_Z, FL_Y = 30.0, -32.0, -37.0, (-24.0, -10.0, 10.0, 24.0)
# deck flange: bent down from the deck onto the rear wall's outer face (|y| <= 33, inside the lead reliefs at 35)
DK_HW, DK_BOT, DK_Z, DK_Y = 33.0, 35.0, 39.0, (-26.0, -10.0, 10.0, 26.0)
RELIEF = 1.6             # bend relief slot width (half t would do; 1.6 is the vendor's smallest kerf-safe slot)
STOP_Z = (-22.0, 22.0)   # stop block: two M4 at y 0, above and below the head, through the block into the wall
STOP_HW, STOP_HZ = 6.0, 30.0   # stop block fin: E's web half width (the roll housings reach y +-7 up to x 190.9, so the
                         # fin stays a 12 wide slot between them, as E's web did) made 60 tall, which the slot allows
                         # (nothing within |y| < 7, |z| < 45 ahead of the wall face); the height carries the printed load


def write(name, meta, cmds):
    gen.write(name, {"generator": "scratch/chassis_e/cost/gen_variants.py", **meta}, cmds)


def capture(fn):
    """Run a gen.py part builder and return its (meta, commands) instead of writing them."""
    out = {}
    real = gen.write
    gen.write = lambda name, meta, cmds: out.update(meta=meta, cmds=cmds)
    try:
        fn()
    finally:
        gen.write = real
    return out["meta"], out["cmds"]


def drop(cmds, *prefixes):
    return [k for k in cmds if not str(k["params"].get("name", "")).startswith(prefixes)]


# ------------------------------------------------------------------ walls
def wall(front):
    """E's end-frame profile (windows R45.5 at the hips, gate ledges, post or none) on 1/2 in plate, every hole square to
    the face. Changes from E: the foot reaches the floor's underside (the floor no longer runs under it); the rear has
    no deck land (its top is the gate top, so the deck can bend down its outer face); the upper roll lead reliefs are
    through notches in the profile; no integral stop bar."""
    k = [c("parameters.add", name="ev_t", expression=f"{T} mm", comment="wall thickness: 1/2 in 6061 plate as bought"),
         c("parameters.add", name="ev_fi", expression="e_fo - ev_t", comment="wall inner face")]
    top = "e_spine_z0" if front else "e_ef_top"
    gy, gz, rc, R, r3 = "30 mm", "-34 mm", "e_R2", "e_R2", "e_R3"
    W, ph, bot = "frame_window_r", "e_post_hy", "e_belly"
    t1y = f"(roll_y - sqrt(({W} + {r3})^2 - ({gz} + {r3})^2))"
    t2 = lambda s_: [f"{s_}(roll_y + ({W})/({W} + {r3})*({t1y} - roll_y))", f"({W})/({W} + {r3})*({gz} + {r3})"]
    t4y = f"(roll_y - sqrt(({W} + {R})^2 - (e_ef_top - {R})^2))"
    t3 = lambda s_: [f"{s_}(roll_y + ({W})/({W} + {R})*({t4y} - roll_y))", f"({W})/({W} + {R})*(e_ef_top - {R})"]
    L = lambda p0, p1: c("sketch.line", points=[p0, p1])
    A = lambda cen, p0, p1, cw: c("sketch.arc.center_point", center=cen, start=p0, end=p1, clockwise=cw)
    k.append(c("sketch.create", plane="YZ", offset="ev_fi", name="WallProfile"))
    k += [L([f"-{gy} + {R}", bot], [f"{gy} - {R}", bot]),
          A([f"{gy} - {R}", f"{bot} + {R}"], [f"{gy} - {R}", bot], [gy, f"{bot} + {R}"], False),
          L([gy, f"{bot} + {R}"], [gy, f"{gz} - {rc}"]),
          A([f"{gy} + {rc}", f"{gz} - {rc}"], [gy, f"{gz} - {rc}"], [f"{gy} + {rc}", gz], True),
          L([f"{gy} + {rc}", gz], [t1y, gz]),
          A([t1y, f"{gz} + {r3}"], [t1y, gz], t2(""), False),
          A(["roll_y", "0 mm"], t2(""), t3(""), True),
          A([t4y, f"e_ef_top - {R}"], t3(""), [t4y, "e_ef_top"], False)]
    if front:
        k += [L([t4y, "e_ef_top"], [f"{ph} + {rc}", "e_ef_top"]),
              A([f"{ph} + {rc}", f"e_ef_top + {rc}"], [f"{ph} + {rc}", "e_ef_top"], [ph, f"e_ef_top + {rc}"], True),
              L([ph, f"e_ef_top + {rc}"], [ph, f"{top} - {R}"]),
              A([f"{ph} - {R}", f"{top} - {R}"], [ph, f"{top} - {R}"], [f"{ph} - {R}", top], False),
              L([f"{ph} - {R}", top], [f"-{ph} + {R}", top]),
              A([f"-{ph} + {R}", f"{top} - {R}"], [f"-{ph} + {R}", top], [f"-{ph}", f"{top} - {R}"], False),
              L([f"-{ph}", f"{top} - {R}"], [f"-{ph}", f"e_ef_top + {rc}"]),
              A([f"-{ph} - {rc}", f"e_ef_top + {rc}"], [f"-{ph}", f"e_ef_top + {rc}"], [f"-{ph} - {rc}", "e_ef_top"], True),
              L([f"-{ph} - {rc}", "e_ef_top"], [f"-{t4y}", "e_ef_top"])]
    else:
        k.append(L([t4y, "e_ef_top"], [f"-{t4y}", "e_ef_top"]))
    k += [A([f"-{t4y}", f"e_ef_top - {R}"], [f"-{t4y}", "e_ef_top"], t3("-"), False),
          A(["-roll_y", "0 mm"], t3("-"), t2("-"), True),
          A([f"-{t1y}", f"{gz} + {r3}"], t2("-"), [f"-{t1y}", gz], False),
          L([f"-{t1y}", gz], [f"-{gy} - {rc}", gz]),
          A([f"-{gy} - {rc}", f"{gz} - {rc}"], [f"-{gy} - {rc}", gz], [f"-{gy}", f"{gz} - {rc}"], True),
          L([f"-{gy}", f"{gz} - {rc}"], [f"-{gy}", f"{bot} + {R}"]),
          A([f"-{gy} + {R}", f"{bot} + {R}"], [f"-{gy}", f"{bot} + {R}"], [f"-{gy} + {R}", bot], False)]
    k.append(c("sketch.finish"))
    k.append(c("solid.extrude", sketch="WallProfile", distance="ev_t", operation="new", body_name="Wall", name="Plate"))
    # upper roll lead reliefs: E's 2.5 deep pockets become through notches (2D, and more room for the leads)
    for s, n in ((1, "L"), (-1, "R")):
        k += rrect(f"LeadRelief{n}", "YZ", "ev_fi - 1 mm", [f"{s}*35 mm", "32 mm"], [f"{s}*47 mm", "e_ef_top + 10 mm"], "3 mm")
        k.append(c("solid.extrude", sketch=f"LeadRelief{n}", distance="ev_t + 2 mm", operation="cut", name=f"LeadReliefCut{n}"))
    x0, h = "ev_fi - 1 mm", "ev_t + 2 mm"         # every face hole is through, square to the plate, from the +X setup
    # hip joint (unchanged interface): two M4 per hip, tapped through; Ø8.06 x 1.15 sleeve seats in the +X face
    for i, (y, z) in enumerate(((y, z) for y in (-15, 15) for z in (-25, 25))):
        k.append(cyl(f"HipTap{i}", [x0, f"{y} mm", f"{z} mm"], "X", "3.3 mm", h))
        k.append(cyl(f"HipSleeveSeat{i}", ["e_fo - 1.15 mm", f"{y} mm", f"{z} mm"], "X", "8.06 mm", "2.15 mm"))
    # floor flange: four M4 x 12 from inside through the flange
    for i, y in enumerate(FL_Y):
        k.append(cyl(f"FloorTap{i}", [x0, f"{y} mm", f"{FL_Z} mm"], "X", "3.3 mm", h))
    # stop block: two M4 x 30 from the block's head face
    for i, z in enumerate(STOP_Z):
        k.append(cyl(f"StopTap{i}", [x0, "0 mm", f"{z} mm"], "X", "3.3 mm", h))
    if front:
        for i, y in enumerate((-16, -4, 4, 16)):           # brow root (E's row): M4 x 12 from the brow flange
            k.append(cyl(f"BrowTap{i}", [x0, f"{y} mm", "57 mm"], "X", "3.3 mm", h))
        for i, (y, z) in enumerate(((-10, -30), (10, -30), (-10, -12), (10, -12))):   # brake-resistor land (E's), M3
            k.append(cyl(f"ResistorTap{i}", [x0, f"{y} mm", f"{z} mm"], "X", "2.5 mm", h))
        # spine on the post top (E's joint; the only edge holes): 4 M4 taps and 2 dowel holes from +Z. E-cnc2: second
        # setup. E-flat: drilled and tapped at first assembly through the spine, dowels reamed through both.
        for i, y in enumerate((-13, -4, 4, 13)):
            k.append(cyl(f"TopTap{i}", ["e_fo - ev_t/2", f"{y} mm", "e_spine_z0 - 9 mm"], "Z", "3.3 mm", "10 mm"))
        k += dowels("TopDowel", (("ev_fi + 3.5 mm", "8.5 mm"), ("e_fo - 3.5 mm", "-8.5 mm")), "e_spine_z0 - 9 mm", "10 mm")
    else:
        for i, y in enumerate(DK_Y):                        # deck flange: four M4 x 12 from behind through the flange
            k.append(cyl(f"DeckTap{i}", [x0, f"{y} mm", f"{DK_Z} mm"], "X", "3.3 mm", h))
    k += finish("Wall", AL)
    route = ("E-flat: laser or waterjet, all holes in the cut, vendor taps; sleeve seats counterbored at assembly (piloted "
             "Ø8 counterbore in the Ø3.3 hole, before tapping)" + ("; post-top taps and dowels drilled through the spine at "
                                                                     "first assembly" if front else "")
             + ". E-cnc2: 3-axis CNC from 1/2 in plate, +X: profile, sleeve seats, all face holes"
             + ("; +Z: post-top taps and dowel holes" if front else " (one setup)"))
    write("chassis_ev_wall_" + ("front" if front else "rear"),
          dict(bodies=["Wall"], material="6061-T6 plate 12.7 (1/2 in)", process=route,
               tolerances="hip sleeve seats Ø8.06 +0.02/0 and their positions +-0.02 (CNC route); dowels H7; the rest +-0.1",
               note="front: post for the spine and brow; rear: placed turned 180 deg about Z"), k)


# ------------------------------------------------------------------ floor: E's sheet with up-bent flanges at the walls
def floor():
    meta, k = capture(gen.floor)
    k = drop(k, "FrameHole", "FrameDowel")
    # bend geometry in the XZ plane (sketch y = -Z): flange outer face on the wall's inner face x = FI
    xb = FI - SH - RB                     # bend start (inside tangent on the floor top)
    zc = E("e_belly_in") + RB             # bend centre height
    for sx, n in ((1, "Front"), (-1, "Rear")):
        # notch the flat sheet at the wall (with bend reliefs either side), then add the bend and the flange
        x_lo, x_hi = (xb - 2.0, FO + 1.0) if sx > 0 else (-FO - 1.0, -(xb - 2.0))
        k += rrect(f"FlangeNotch{n}", "XY", "e_belly - 1 mm", [f"{x_lo} mm", f"-{FL_HW + RELIEF} mm"],
                   [f"{x_hi} mm", f"{FL_HW + RELIEF} mm"], "0.8 mm")
        k.append(c("solid.extrude", sketch=f"FlangeNotch{n}", distance="e_sheet + 2 mm", operation="cut", name=f"FlangeNotchCut{n}"))
        X = lambda x: f"{sx * x} mm"
        Z = lambda z: f"{-z} mm"
        zb, zt = E("e_belly"), E("e_belly_in")
        k.append(c("sketch.create", plane="XZ", offset=f"-{FL_HW} mm", name=f"FlangeSide{n}"))
        k.append(c("sketch.line", points=[[X(xb - 2.0), Z(zt)], [X(xb), Z(zt)]]))
        k.append(c("sketch.arc.center_point", center=[X(xb), Z(zc)], start=[X(xb), Z(zt)], end=[X(xb + RB), Z(zc)], clockwise=sx > 0))
        k.append(c("sketch.line", points=[[X(xb + RB), Z(zc)], [X(xb + RB), Z(FL_TOP)], [X(FI), Z(FL_TOP)], [X(FI), Z(zc)]]))
        k.append(c("sketch.arc.center_point", center=[X(xb), Z(zc)], start=[X(FI), Z(zc)], end=[X(xb), Z(zb)], clockwise=sx < 0))
        k.append(c("sketch.line", points=[[X(xb), Z(zb)], [X(xb - 2.0), Z(zb)], [X(xb - 2.0), Z(zt)]]))
        k.append(c("sketch.finish"))
        k.append(c("solid.extrude", sketch=f"FlangeSide{n}", distance=f"{2 * FL_HW} mm", operation="join", targets=["Floor"], name=f"Flange{n}"))
        k.append(c("solid.fillet", edges=[[X(FI - SH / 2), f"{s * FL_HW} mm", f"{FL_TOP} mm"] for s in (1, -1)],
                   radius="e_R2", tangent_chain=False, name=f"FlangeCorners{n}"))
        for i, y in enumerate(FL_Y):
            k.append(cyl(f"FlangeHole{n}{i}", [X(xb + RB - 1.0) if sx > 0 else X(FI + 1.0), f"{y} mm", f"{FL_Z} mm"], "X", "4.5 mm", f"{SH + 2} mm"))
    meta.update(material="6061-T6 sheet 3.175 (1/8 in)", process="Laser cut, two brake bends (inside R 4.5), tap the M3 holes",
                setups="2D cut; bends; M3 taps from -Z; the wall joints are the bent flanges (4 M4 x 12 each, no dowels)")
    write("chassis_ev_floor", meta, k)


# ------------------------------------------------------------------ deck: E's sheet with a down-bent flange on the rear wall
def deck():
    meta, k = capture(gen.deck)
    k = drop(k, "FrameHole", "FrameDowel")
    z0, z1 = E("e_deck_z0"), E("e_deck_z1")
    xc, zc = -FO + RB, z0 - RB           # bend centre: the flange's inner face lies on the wall's outer face x = -FO
    k += rrect("FlangeNotch", "XY", "e_deck_z0 - 1 mm", [f"{-FO - 1} mm", f"-{DK_HW + RELIEF} mm"],
               [f"{xc + 2} mm", f"{DK_HW + RELIEF} mm"], "0.8 mm")
    k.append(c("solid.extrude", sketch="FlangeNotch", distance="e_sheet + 2 mm", operation="cut", name="FlangeNotchCut"))
    X = lambda x: f"{x} mm"
    Z = lambda z: f"{-z} mm"
    k.append(c("sketch.create", plane="XZ", offset=f"-{DK_HW} mm", name="FlangeSide"))
    k.append(c("sketch.line", points=[[X(xc + 2), Z(z0)], [X(xc), Z(z0)]]))
    k.append(c("sketch.arc.center_point", center=[X(xc), Z(zc)], start=[X(xc), Z(z0)], end=[X(-FO), Z(zc)], clockwise=True))
    k.append(c("sketch.line", points=[[X(-FO), Z(zc)], [X(-FO), Z(DK_BOT)], [X(-FO - SH), Z(DK_BOT)], [X(-FO - SH), Z(zc)]]))
    k.append(c("sketch.arc.center_point", center=[X(xc), Z(zc)], start=[X(-FO - SH), Z(zc)], end=[X(xc), Z(z1)], clockwise=False))
    k.append(c("sketch.line", points=[[X(xc), Z(z1)], [X(xc + 2), Z(z1)], [X(xc + 2), Z(z0)]]))
    k.append(c("sketch.finish"))
    k.append(c("solid.extrude", sketch="FlangeSide", distance=f"{2 * DK_HW} mm", operation="join", targets=["Deck"], name="Flange"))
    k.append(c("solid.fillet", edges=[[X(-FO - SH / 2), f"{s * DK_HW} mm", f"{DK_BOT} mm"] for s in (1, -1)],
               radius="e_R2", tangent_chain=False, name="FlangeCorners"))
    for i, y in enumerate(DK_Y):
        k.append(cyl(f"FlangeHole{i}", [X(-FO - SH - 1), f"{y} mm", f"{DK_Z} mm"], "X", "4.5 mm", f"{SH + 2} mm"))
    meta.update(material="6061-T6 sheet 3.175 (1/8 in)", process="Laser cut, three brake bends (tongue R 3.2, rear flange R 4.5), tap",
                setups="2D cut; bends; dock-tray M3 taps from +Z; the rear wall joint is the bent flange (4 M4 x 12 from behind, no dowels)")
    write("chassis_ev_deck", meta, k)


# ------------------------------------------------------------------ spine: E's, with the post holes on the 1/2 in wall's centre
def spine():
    meta, k = capture(gen.spine)
    for cmd in k:
        p = cmd["params"]
        n = str(p.get("name", ""))
        if n.startswith("PostHole"):
            p["base"][0] = "e_fo - 6.35 mm"
        elif n == "PostDowel0":
            p["base"][0] = f"e_fo - {T - 3.5} mm"
    write("chassis_ev_spine", meta, k)


# ------------------------------------------------------------------ roll stop block (printed, one design for both ends)
def stop():
    """E's stop bar, cut free of the frame and printed. The head (x e_fo + 20.05 .. + 31.45) keeps E's lens: arcs of
    R47.2 about the roll axes joined by faces on radial planes at +-10 deg through each roll axis, which the carrier
    meets at the roll limit, so the stop angles do not change. E carried the head on a 12 wide web; here the web is a
    fin of the same width (the roll housings leave a 14 wide slot) and 60 tall, over the block's full length. Two
    M4 x 30 from the front face, above and below the lens, into the wall; counterbores 9.5 deep leave 8 of thread."""
    k = [c("parameters.add", name="st_b", expression="10 deg"),
         c("parameters.add", name="st_r", expression="barrel_r + 2 mm"),
         c("parameters.add", name="st_x0", expression="e_fo + 20.05 mm", comment="E's ef_stop_x0 (leg-swap pull)"),
         c("parameters.add", name="st_x1", expression="e_fo + 31.45 mm", comment="E's ef_stop_x1"),
         c("parameters.add", name="st_hy", expression=f"{STOP_HW} mm", comment="fin half width"),
         c("parameters.add", name="st_hz", expression=f"{STOP_HZ} mm", comment="fin half height"),
         c("parameters.add", name="st_ye", expression="roll_y - st_r*cos(st_b)"),
         c("parameters.add", name="st_ze", expression="st_r*sin(st_b)"),
         c("parameters.add", name="st_zc", expression="roll_y*tan(st_b)")]
    # head: the lens over the head's length only
    k.append(c("sketch.create", plane="YZ", offset="st_x0", name="StopLens"))
    k.append(c("sketch.arc.center_point", center=["roll_y", "0 mm"], start=["st_ye", "st_ze"], end=["st_ye", "-st_ze"], clockwise=False))
    k.append(c("sketch.line", points=[["st_ye", "-st_ze"], ["0 mm", "-st_zc"], ["-st_ye", "-st_ze"]]))
    k.append(c("sketch.arc.center_point", center=["-roll_y", "0 mm"], start=["-st_ye", "-st_ze"], end=["-st_ye", "st_ze"], clockwise=False))
    k.append(c("sketch.line", points=[["-st_ye", "st_ze"], ["0 mm", "st_zc"], ["st_ye", "st_ze"]]))
    k.append(c("sketch.finish"))
    k.append(c("solid.extrude", sketch="StopLens", distance="st_x1 - st_x0", operation="new", body_name="Stop", name="Head"))
    # fin: wall face to the front face
    k += rrect("StopFin", "YZ", "e_fo", ["-st_hy", "-st_hz"], ["st_hy", "st_hz"], "e_R2")
    k.append(c("solid.extrude", sketch="StopFin", distance="st_x1 - e_fo", operation="join", targets=["Stop"], name="Fin"))
    for i, z in enumerate(STOP_Z):
        k.append(cyl(f"ScrewHole{i}", ["e_fo - 1 mm", "0 mm", f"{z} mm"], "X", "4.5 mm", "st_x1 - e_fo + 2 mm"))
        k.append(cyl(f"ScrewCbore{i}", ["st_x1 - 9.5 mm", "0 mm", f"{z} mm"], "X", "7.5 mm", "10.5 mm"))
    k += [c("material.assign", bodies=["Stop"], material="PLA"), c("appearance.assign", bodies=["Stop"], color=gen.DARK)]
    write("chassis_ev_stop", dict(bodies=["Stop"], material="PETG-CF, printed (PLA stand-in in the model)",
          process="FDM standing on the fin's bottom face (z -30): layers in XY planes carry the fin's bending (along x) and "
                  "the head's (along y); support under the head's overhangs",
          note="one design at both ends (the rear copy turned 180 deg about Z); two M4 x 30 into the wall"), k)


if __name__ == "__main__":
    wall(True); wall(False); floor(); deck(); spine(); stop()
    print("written")
