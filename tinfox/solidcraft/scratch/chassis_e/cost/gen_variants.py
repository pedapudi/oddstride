#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Chassis E cost variants (scratch/chassis_e/COST-VARIANTS.md): writes the metal parts that E-flat and E-cnc2 share.

The two variants are one geometry made by two routes: end walls of 1/2 in 6061 plate whose faces are the plate's
faces, with E's profile, hip interface and joints, and a printed roll-stop block on two face screws in place of E's
integral bar. E-flat: the walls are cut by laser or waterjet with every face hole in the cut and tapped by the vendor;
the hip sleeve seats are counterbored, and the edge holes of the three laps (floor, spine, deck) drilled, tapped and
reamed through the sheets at first assembly. E-cnc2: the same walls milled from plate in three setups, +X (profile,
sleeve seats, face holes), +Z and -Z (the lap holes). What made E's frame expensive was the integral stop bar, which
stands 31 mm proud of the 13 mm frame (a 45 mm block, about 78 % machined away), and the -X setup for blind features.

The laps stay E's. The chord-end moment about z at each wall joint (41-61 N m at the 33.8 N m torsion case,
cost/torsion.py) lies in the floor's, deck's and spine's own plane, so a lap on the wall's edge carries it in shear on
four screws and two dowels; a sheet flange bent onto the wall's face would carry it as plate bending of the 1/8 in leg
and reach yield (cost/checks.py; the flange version is kept in superseded/gen_variants_flanges.py).

Parts (frames/E_FLAT.json): chassis_ev_wall_front, chassis_ev_wall_rear (placed turned 180 deg about Z), chassis_ev_floor,
chassis_ev_deck and chassis_ev_spine (E's, with the lap holes on the 1/2 in walls: 0.15-0.3 mm moves, captured from
gen.py and edited), and chassis_ev_stop (printed, one design at both ends). Every other E part is reused.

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
    """E's end-frame profile (windows R45.5 at the hips, gate ledges, front post or rear deck land) on 1/2 in plate.
    Changes from E: the upper roll lead reliefs are through notches (E's were 2.5 deep pockets, a -X setup); every face
    hole is through, square to the plate; no integral stop bar (two M4 taps for the printed block instead)."""
    k = [c("parameters.add", name="ev_t", expression=f"{T} mm", comment="wall thickness: 1/2 in 6061 plate as bought"),
         c("parameters.add", name="ev_fi", expression="e_fo - ev_t", comment="wall inner face")]
    top = "e_spine_z0" if front else "frame_z1"
    gy, gz, rc, R, r3 = "30 mm", "-34 mm", "e_R2", "e_R2", "e_R3"
    W, ph, bot = "frame_window_r", "e_post_hy", "e_belly_in"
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
          A([t4y, f"e_ef_top - {R}"], t3(""), [t4y, "e_ef_top"], False),
          L([t4y, "e_ef_top"], [f"{ph} + {rc}", "e_ef_top"]),
          A([f"{ph} + {rc}", f"e_ef_top + {rc}"], [f"{ph} + {rc}", "e_ef_top"], [ph, f"e_ef_top + {rc}"], True),
          L([ph, f"e_ef_top + {rc}"], [ph, f"{top} - {R}"]),
          A([f"{ph} - {R}", f"{top} - {R}"], [ph, f"{top} - {R}"], [f"{ph} - {R}", top], False),
          L([f"{ph} - {R}", top], [f"-{ph} + {R}", top]),
          A([f"-{ph} + {R}", f"{top} - {R}"], [f"-{ph} + {R}", top], [f"-{ph}", f"{top} - {R}"], False),
          L([f"-{ph}", f"{top} - {R}"], [f"-{ph}", f"e_ef_top + {rc}"]),
          A([f"-{ph} - {rc}", f"e_ef_top + {rc}"], [f"-{ph}", f"e_ef_top + {rc}"], [f"-{ph} - {rc}", "e_ef_top"], True),
          L([f"-{ph} - {rc}", "e_ef_top"], [f"-{t4y}", "e_ef_top"]),
          A([f"-{t4y}", f"e_ef_top - {R}"], [f"-{t4y}", "e_ef_top"], t3("-"), False),
          A(["-roll_y", "0 mm"], t3("-"), t2("-"), True),
          A([f"-{t1y}", f"{gz} + {r3}"], t2("-"), [f"-{t1y}", gz], False),
          L([f"-{t1y}", gz], [f"-{gy} - {rc}", gz]),
          A([f"-{gy} - {rc}", f"{gz} - {rc}"], [f"-{gy} - {rc}", gz], [f"-{gy}", f"{gz} - {rc}"], True),
          L([f"-{gy}", f"{gz} - {rc}"], [f"-{gy}", f"{bot} + {R}"]),
          A([f"-{gy} + {R}", f"{bot} + {R}"], [f"-{gy}", f"{bot} + {R}"], [f"-{gy} + {R}", bot], False)]
    k.append(c("sketch.finish"))
    k.append(c("solid.extrude", sketch="WallProfile", distance="ev_t", operation="new", body_name="Wall", name="Plate"))
    for s, n in ((1, "L"), (-1, "R")):       # upper roll lead reliefs, through
        k += rrect(f"LeadRelief{n}", "YZ", "ev_fi - 1 mm", [f"{s}*35 mm", "32 mm"], [f"{s}*47 mm", "e_ef_top + 10 mm"], "3 mm")
        k.append(c("solid.extrude", sketch=f"LeadRelief{n}", distance="ev_t + 2 mm", operation="cut", name=f"LeadReliefCut{n}"))
    x0, h = "ev_fi - 1 mm", "ev_t + 2 mm"
    # hip joint (unchanged interface): two M4 per hip, tapped through; Ø8.06 x 1.15 sleeve seats in the +X face
    for i, (y, z) in enumerate(((y, z) for y in (-15, 15) for z in (-25, 25))):
        k.append(cyl(f"HipTap{i}", [x0, f"{y} mm", f"{z} mm"], "X", "3.3 mm", h))
        k.append(cyl(f"HipSleeveSeat{i}", ["e_fo - 1.15 mm", f"{y} mm", f"{z} mm"], "X", "8.06 mm", "2.15 mm"))
    for i, z in enumerate(STOP_Z):                      # stop block: two M4 x 30 from the block's front face
        k.append(cyl(f"StopTap{i}", [x0, "0 mm", f"{z} mm"], "X", "3.3 mm", h))
    if front:
        for i, y in enumerate((-16, -4, 4, 16)):           # brow root (E's row): M4 x 12 from the brow flange
            k.append(cyl(f"BrowTap{i}", [x0, f"{y} mm", "57 mm"], "X", "3.3 mm", h))
        for i, (y, z) in enumerate(((-10, -30), (10, -30), (-10, -12), (10, -12))):   # brake-resistor land (E's), M3
            k.append(cyl(f"ResistorTap{i}", [x0, f"{y} mm", f"{z} mm"], "X", "2.5 mm", h))
    # E's laps, on the wall's edges (the only holes not square to the plate): floor from -Z, spine or deck from +Z;
    # four M4 x 12 and two Ø4 dowels each, the dowels reamed through sheet and wall at first assembly
    xm = "e_fo - ev_t/2"
    for i, y in enumerate((-24, -10, 10, 24)):
        k.append(cyl(f"FloorTap{i}", [xm, f"{y} mm", "e_belly_in - 1 mm"], "Z", "3.3 mm", "11 mm"))
    k += dowels("FloorDowel", (("ev_fi + 3.5 mm", "17 mm"), ("e_fo - 3.5 mm", "-17 mm")), "e_belly_in - 1 mm", "10 mm")
    for i, y in enumerate((-13, -4, 4, 13) if front else (-16, -4, 4, 16)):
        k.append(cyl(f"TopTap{i}", [xm, f"{y} mm", f"{top} - 9 mm"], "Z", "3.3 mm", "10 mm"))
    dy = "8.5 mm" if front else "10 mm"
    k += dowels("TopDowel", (("ev_fi + 3.5 mm", dy), ("e_fo - 3.5 mm", f"-{dy}")), f"{top} - 9 mm", "10 mm")
    k += finish("Wall", AL)
    route = ("E-flat: laser or waterjet from 1/2 in plate, every face hole in the cut, vendor taps; at first assembly the "
             "sleeve seats are counterbored (piloted Ø8 counterbore in the Ø3.3 hole, before tapping) and the lap holes in "
             "the top and bottom edges drilled and tapped through the sheets, dowels reamed through both. E-cnc2: 3-axis CNC "
             "from 1/2 in plate: +X profile, sleeve seats and face holes; +Z top lap; -Z floor lap")
    write("chassis_ev_wall_" + ("front" if front else "rear"),
          dict(bodies=["Wall"], material="6061-T6 plate 12.7 (1/2 in)", process=route,
               tolerances="hip sleeve seats Ø8.06 +0.02/0 and their positions +-0.02 (CNC route); dowels H7 (reamed at assembly); the rest +-0.1",
               note="front: post for the spine and brow; rear: deck land, placed turned 180 deg about Z"), k)


# ------------------------------------------------------------------ floor, deck, spine: E's, lap holes on the 1/2 in walls
LAP_MOVES = (("e_fi + frame_t/2", "e_fo - 6.35 mm"), ("e_fi + 3.5 mm", "e_fo - 9.2 mm"))


def moved(builder, name, prefixes):
    """E's part with the holes of its wall laps moved onto the 1/2 in wall (mid-plane 0.15 outboard, inner dowel 0.3)."""
    meta, k = capture(builder)
    for cmd in k:
        if str(cmd["params"].get("name", "")).startswith(prefixes):
            b = cmd["params"]["base"]
            for a, z in LAP_MOVES:
                b[0] = b[0].replace(a, z)
    write(name, meta, k)


def floor():
    moved(gen.floor, "chassis_ev_floor", ("FrameHole", "FrameDowel"))


def deck():
    moved(gen.deck, "chassis_ev_deck", ("FrameHole", "FrameDowel"))


def spine():
    moved(gen.spine, "chassis_ev_spine", ("PostHole", "PostDowel"))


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
