#!/usr/bin/env python3
"""Chassis E fit-out: the bought and small parts placed in the finished body, with their cables.

Writes parts/chassis_e_pack.json (M18 FORGE 8.0, seated upside down on its sled), parts/chassis_e_sled.json (the
two rails and the contact block of one pack's four-blade adapter), parts/chassis_e_controls.json (E-stop and power
button on the deck tongue), parts/chassis_e_camera.json (the stereo camera board in its nose mount) and
parts/chassis_e_cables.json (every cable as a pipe along its checked centre line, lower/routes.py).
The dock (split.dock), lid (split.lid), belly (split.belly), nose (split.nose), deck, spine and floor (gen.py) carry
the matching seats, openings and holes. Run gen.py (it calls this file) and build the changed parts.

Body frame, mm (gen.py). Sizes and their sources are in the tables below; "assumed" marks a size not measured.
"""
import json, math, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "lower"))
import gen
from gen import c, box, cyl, write, finish

E = gen._ENV
# ---------------------------------------------------------------- packs (frames/E.json places the pack part)
PX, PY, PDZ = -123.65, 54.2, 5.21       # pack centre x, |y|, and the lift of the pack part's frame (pack underside z 57.1)
# Pack, in the pack part's own frame (x forward, contact end +x; the pack sits upside down, rail down). Sizes
# from electronics/M18-DIMENSIONS.md (FORGE 8.0: 134.6 x 86.4 x 88.9 with rail and hump; head front 16.2 behind the
# pack front; head 64.5 long; hump 10.5 beyond the head top; slot 47, lip gap 38.5, roof to lip 7.2, roof to lip
# bottom 12.7). Low confidence on the hump and head lengths (photo-scaled): the seat is drawn from them and
# checked at the fit test.
P_X1 = 67.3                    # pack front face
P_HUMP_Z = 51.89               # hump bottom (the pack's lowest point) = the old envelope's underside
R0 = P_HUMP_Z + 10.5           # head top, which rests on the sled roof (the pad top in the dock)
HEAD_X1 = P_X1 - 16.2          # head front = head stop
HEAD_X0 = HEAD_X1 - 64.5       # head end, where the hump begins
HEAD_HW, NECK_HW = 23.25, 19.0 # head 46.5 (slot 47), neck 38.0 (lip gap 38.5)
HEAD_T = 6.9                   # head thickness: roof to lip 7.2 less 0.3 play
SHOULDER = R0 + 13.0           # pack shoulder beside the rail: roof to lip bottom 12.7 + 0.3
# Sled, same frame (M18-SLED.md, M18-DIMENSIONS.md): rails are two L pieces (leg + lip), so no piece has an undercut;
# the latch pockets (the pack's two teeth, catch gap 47 .. pocket span 57) are cut in the legs' inner faces, 57.3
# behind the head stop, so the latch is adjusted by sliding the rail in its screw slots (+-1, the doc's 56.5..58.5).
LEG = (23.5, 34.0)             # leg |y| (slot 47 .. base 68)
LIP = (19.25, 23.5)            # lip |y| (lip gap 38.5)
RAIL_X = (HEAD_X0 + 0.5, HEAD_X1 - 2.1)     # rails stop 0.5 short of the hump and 2.1 behind the head stop
LIP_X0 = HEAD_X1 - 42.8                     # lips on the front 42.8 (B's rail 45.75 less the pocket overlap)
LATCH_X = HEAD_X1 - 57.3                    # latch catch face
POCKET = (LATCH_X, LATCH_X + 13.0)          # tooth pocket length 13
RAIL_SCREWS_X = (LATCH_X + 22.0, LATCH_X + 44.0)   # two M4 per rail, slotted +-1 along x
# Contact block (purchased generic M18 4-pin terminal block, about 32 x 27 x 26, M18-SLED.md; shape assumed): main body
# under the pack's front (head stop to pack front), nose into the head's notch, blades at the pack's terminal height.
# Its blade tabs leave the body's underside 3 ahead of its rear face; each lead is soldered on and leaves straight.
BLOCK = dict(x=(HEAD_X1, P_X1), hw=13.5, z=(53.8, 79.8), nose_x=(HEAD_X1 - 12.0, HEAD_X1), nose_hw=11.0)
TAB_X = P_X1 - 4.0             # blade tabs 4 behind the block front (local): the lead dropping from the left inner tab
                               # clears the lid's rear wall (x -55.95) by 1.1
B_Y, J_Y = 11.25, 5.63         # blade offsets from the pack centre line (B+ to B- 22.5; J1, J2), B+ on each pack's +y side
                               # (M18-DIMENSIONS: B-, J2, C, J1, B+ from above with the contact end away; inverted here)
LAYER = (56.0, 62.6)          # lead layers under the pack heads: lower (in grooves open below, the deck closes them) and
                               # upper (where one 8 AWG crosses over another; 2.2 of pad left under the head)


def world(xl, yl, zl, side):
    """pack frame -> body frame for the left (side +1) or right (-1) pack (translation only: both packs face the same way)."""
    return (xl + PX, yl + side * PY, zl + PDZ)


def inserts():
    """M4 heat-set inserts in the dock pads for the sled rails (2 per rail): world (x, y)."""
    return [(PX + x, s * (PY + o * sum(LEG) / 2)) for s in (1, -1) for o in (1, -1) for x in RAIL_SCREWS_X]


def tails(side):
    """blade tab ends under the block, body frame: inner / outer B and J (side +1 left pack, -1 right)."""
    xw = TAB_X + PX
    return {"inner": (xw, side * (PY - B_Y)), "outer": (xw, side * (PY + B_Y)),
            "j_inner": (xw, side * (PY - J_Y)), "j_outer": (xw, side * (PY + J_Y))}


def dock_seat():
    """Dock features for both packs: pad under each pack head (and its outboard ledge), rail inserts, the contact block's
    through pocket, and the lead grooves (routes.py paths inside the dock, open below)."""
    import routes
    k = []
    zt, zp = E["e_pack_z0"], R0 + PDZ                       # tray top, pad top (head seat)
    for s, n in ((1, "L"), (-1, "R")):
        y0, y1 = sorted((s * (PY - LEG[1]), s * (PY + LEG[1])))
        k.append(B(f"Pad{n}", PX + HEAD_X0 - 0.5, E["e_pack_x1"] - 0.4, y0, y1, zt - 0.1, zp, target="Skin"))
        y0, y1 = sorted((s * (PY - BLOCK["hw"] - 0.3), s * (PY + BLOCK["hw"] + 0.3)))
        k.append(B(f"BlockPocket{n}", PX + BLOCK["x"][0] - 0.3, E["e_pack_x1"] + 1.0, y0, y1, E["e_split"] - 1.0, zp + 1.0, op="cut", target="Skin"))
    for i, (x, y) in enumerate(inserts()):
        k.append(cyl(f"Insert{i}", [f"{x:.2f} mm", f"{y:.2f} mm", f"{zp - 9.0:.2f} mm"], "Z", "5.6 mm", "10 mm", targets=["Skin"]))
    return k


def camera_seats():
    """Nose: one block at each end of the camera board, from the front wall back past the board, with the board slot."""
    k = []
    xb = CAM["x_back"]; z0, z1 = CAM["z"]
    for s, n in ((1, "L"), (-1, "R")):
        # inside the nose's flat front wall and above its lower round (checked against the skin by the static check)
        ya, yb = sorted((s * (CAM["hw"] - 3.0), s * (CAM["hw"] + 5.5)))
        k.append(B(f"CamSeat{n}", xb - 3.3, E["e_fo"] - 1.2, ya, yb, -78.0, z1 - 1.3, target="Skin"))
        ya, yb = sorted((s * (CAM["hw"] - 3.0 - 0.1), s * (CAM["hw"] + 0.4)))
        k.append(B(f"CamSlot{n}", xb - 0.2, xb + CAM["pcb"] + 0.2, ya, yb, z0, z1 + 1.0, op="cut", target="Skin"))
        # lens side: the seat stops 3 inside the board end, so the lenses and the window stay clear
    return k


def rr(name, plane, off, p0, p1, r):
    return [c("sketch.create", plane=plane, offset=off, name=name), c("sketch.rectangle.rounded", p0=p0, p1=p1, radius=r), c("sketch.finish")]


def ext(sk, d, body=None, op="new", targets=None, direction=None):
    p = dict(sketch=sk, distance=d, operation=op, name=sk + "X")
    if body:
        p["body_name"] = body
    if targets:
        p["targets"] = targets
    if direction:
        p["direction"] = direction
    return c("solid.extrude", **p)


def B(name, x0, x1, y0, y1, z0, z1, op="join", target=None, body=None):
    f = lambda v: f"{v:.3f} mm"
    return box(name, f(x0), f(x1), f(y0), f(y1), f(z0), f(z1), op=op, body=body, targets=[target] if target else None)


# ---------------------------------------------------------------- pack
def pack():
    k = []
    k += rr("PackBody", "XY", f"{SHOULDER}", [-P_X1, -43.2], [P_X1, 43.2], "4.5 mm")
    k.append(ext("PackBody", f"{140.79 - SHOULDER:.3f} mm", body="Pack"))
    k.append(c("solid.fillet", body="Pack", faces=[[0, 0, 140.79]], radius="4.5 mm", name="TopRound"))
    k += rr("Hump", "XY", f"{P_HUMP_Z}", [-P_X1, -35.0], [HEAD_X0, 35.0], "4.5 mm")
    k.append(ext("Hump", f"{SHOULDER - P_HUMP_Z + 0.3:.3f} mm", op="join", targets=["Pack"]))
    k.append(B("Neck", HEAD_X0 - 0.5, HEAD_X1, -NECK_HW, NECK_HW, R0 + HEAD_T - 0.1, SHOULDER + 0.3, target="Pack"))
    k.append(B("Head", HEAD_X0 - 0.5, HEAD_X1, -HEAD_HW, HEAD_HW, R0, R0 + HEAD_T, target="Pack"))
    k.append(B("Notch", BLOCK["nose_x"][0] - 0.5, HEAD_X1 + 0.1, -(BLOCK["nose_hw"] + 0.25), BLOCK["nose_hw"] + 0.25, R0 - 0.1, R0 + 9.5, op="cut", target="Pack"))
    # terminal recess in the pack's front underside, where the block stands (shape assumed)
    k.append(B("BlockRecess", HEAD_X1 - 0.1, P_X1 + 0.1, -(BLOCK["hw"] + 0.5), BLOCK["hw"] + 0.5, SHOULDER - 0.1, BLOCK["z"][1] + 0.4, op="cut", target="Pack"))
    k += rr("BasePadProfile", "XY", "139.99", [-58.3, -35.2], [58.3, 35.2], "4.5 mm")
    k.append(ext("BasePadProfile", "0.8 mm", op="cut", targets=["Pack"]))
    k += rr("RubberBaseProfile", "XY", "139.99", [-57.5, -34.4], [57.5, 34.4], "4.5 mm")
    k.append(ext("RubberBaseProfile", "0.6 mm", body="RubberBase"))
    for nm, y in (("Release-1", -43.2), ("Release1", 43.2)):      # the two release buttons on the sides at the hump end
        s = 1 if y > 0 else -1
        k += rr(nm + "Pocket", "XZ", f"{y - s * 0.0}", [-59.3, -(SHOULDER + 12)], [-39.3, -(SHOULDER + 2)], "0.8 mm")
        k.append(ext(nm + "Pocket", "1.55 mm", op="cut", targets=["Pack"], direction="negative" if s > 0 else "positive"))
        k += rr(nm + "Btn", "XZ", f"{y - s * 1.4}", [-58.7, -(SHOULDER + 11.5)], [-39.9, -(SHOULDER + 2.5)], "0.8 mm")
        k.append(ext(nm + "Btn", "1.1 mm", body=nm, direction="positive" if s > 0 else "negative"))
    k += finish("Pack", "#744039", "PLA") + finish("RubberBase", "#302d2b", "PLA") + finish("Release-1", "#d5824a", "PLA") + finish("Release1", "#d5824a", "PLA")
    gen.write("chassis_e_pack", dict(bodies=["Pack", "RubberBase", "Release-1", "Release1"], material="Purchased pack envelope",
              process="Reference: Milwaukee M18 FORGE 8.0 (48-11-1881), seated upside down on its sled",
              setups="envelope from electronics/M18-DIMENSIONS.md: body 134.6 x 86.4, 88.9 tall with rail and hump; head, "
                     "neck and hump drawn from its rail table (head and hump lengths low confidence)"), k)
    gen.write  # (meta base_recipe is the E parameter block; unused here)


# ---------------------------------------------------------------- sled (one pack's adapter, its own frame)
def rail(s, name):
    """L rail on the +y (s = 1) or -y side: a leg from the roof to the lip top and a lip over the head's shoulder."""
    y = lambda a: s * a
    lo, hi = sorted((y(LEG[0]), y(LEG[1])))
    k = [B(name + "Leg", RAIL_X[0], RAIL_X[1], lo, hi, R0, R0 + 12.7, op="new", body=name)]
    lo, hi = sorted((y(LIP[0]), y(LEG[0]) + s * 0.5))
    k.append(B(name + "Lip", LIP_X0, RAIL_X[1], lo, hi, R0 + 7.2, R0 + 12.7, target=name))
    # tooth pocket in the leg's inner face (open to the slot and toward the pack: a straight cutter from +z reaches it)
    lo, hi = sorted((y(LEG[0] - 0.1), y(28.5)))
    k.append(B(name + "Pocket", POCKET[0], POCKET[1], lo, hi, R0 - 0.1, R0 + 7.2, op="cut", target=name))
    # lead-in: the pack enters from the rear (it slides forward onto the block), so the lips' rear ends are chamfered
    k.append(c("solid.chamfer", body=name, edges=[[LIP_X0, y((LIP[0] + LEG[0]) / 2), R0 + 7.2]], distance="1.5 mm", name=name + "LeadIn"))
    ym = y(sum(LEG) / 2)
    for i, x in enumerate(RAIL_SCREWS_X):
        k += rr(f"{name}Slot{i}", "XY", f"{R0 - 1}", [x - 3.25, ym - 2.25], [x + 3.25, ym + 2.25], "2.2 mm")
        k.append(ext(f"{name}Slot{i}", "15 mm", op="cut", targets=[name]))
        k += rr(f"{name}Cb{i}", "XY", f"{R0 + 12.7 - 4.4}", [x - 4.75, ym - 3.75], [x + 4.75, ym + 3.75], "3.7 mm")
        k.append(ext(f"{name}Cb{i}", "5 mm", op="cut", targets=[name]))
    return k + finish(name, "#3a3d40", "PLA")


def sled():
    k = rail(1, "RailA") + rail(-1, "RailB")
    bx, bz = BLOCK["x"], BLOCK["z"]
    k.append(B("Block", bx[0], bx[1], -BLOCK["hw"], BLOCK["hw"], bz[0], bz[1], op="new", body="ContactBlock"))
    k.append(B("BlockNose", BLOCK["nose_x"][0], bx[0] + 0.5, -BLOCK["nose_hw"], BLOCK["nose_hw"], R0 + 0.5, R0 + 8.5, target="ContactBlock"))
    for i, yb in enumerate((-B_Y, -J_Y, J_Y, B_Y)):          # blade tabs under the block (solder tabs)
        k.append(B(f"Tab{i}", TAB_X - 3.2, TAB_X + 3.2, yb - 0.4, yb + 0.4, bz[0] - 3.0, bz[0] + 0.1, target="ContactBlock"))
    k += finish("ContactBlock", "#1d1f21", "PLA")
    gen.write("chassis_e_sled", dict(bodies=["RailA", "RailB", "ContactBlock"], material="Rails: PETG-CF or ASA (printed on end); block purchased",
              process="FDM rails; purchased generic 4-pin M18 terminal block (32 x 27 x 26, e.g. Amazon B0FM61LMCD)",
              setups="rails: L section printed on end (layers across the lip, so the lip does not split along a layer), "
                     "two M4 x 16 (ISO 4762) each through slotted counterbores (+-1 for the latch position) into M4 heat-set "
                     "inserts (8 long, in 5.6 x 10 holes) in the dock pads: the outer rails stand past the deck edge, with no metal "
                     "under them, so every rail uses the same insert fixing; "
                     "the tooth pockets open toward the pack (cutter from +z)"), k)


# ---------------------------------------------------------------- controls on the deck tongue
TONGUE_TOP = E["e_spine_z0"] + E["e_spine_t"] + E["e_sheet"]     # the tongue's top face, the panel
TONGUE_BOT = TONGUE_TOP - E["e_sheet"]
ESTOP = dict(part="Schneider Electric XB5AS8442 (Harmony XB5, 22 mm, red mushroom 40, turn to release, 1 NC)",
             panel="1-6 mm (datasheet); the tongue is 3.175", cutout=22.3, head_d=40.0,
             above="bezel 30 x 11, head 40 x 18 (assumed shape; about 30 above the panel)",
             behind="42 (x) x 32 (y) x 46 envelope (assumed from the 82 overall depth), long side fore-aft",
             sources="Zoro, Mouser, DigiKey (US stock); Amazon generic LAY37/LA38-11ZS 22 mm 1NC as a lower-cost alternative, unverified dimensions")
POWER = dict(part="16 mm momentary vandal-resistant push button, flat stainless head, 1 NO, solder lugs (generic)",
             panel="thread about 14 long: 1-10 mm", cutout=16.2, bezel_d=19.0, behind="20 (nut) x 26 envelope",
             sources="Amazon (several makers, e.g. 'DaierTek 16mm momentary' or 'Gebildet 16mm'); McMaster-Carr vandal-resistant pushbuttons; dimensions unverified until one is in hand")


def controls():
    ex, px = E["e_estop_x"], E["e_pwr_x"]
    t = TONGUE_TOP
    k = [cyl("EStopBezel", [f"{ex} mm", "0 mm", f"{t} mm"], "Z", "30 mm", "11 mm", op="new"),
         ]
    k[-1]["params"]["body_name"] = "EStopBody"
    k.append(cyl("EStopStem", [f"{ex} mm", "0 mm", f"{t + 10.9} mm"], "Z", "24 mm", "2 mm", op="join", targets=["EStopBody"]))
    # the long side of the base (contact-block row) along x: across y it would meet the T-track trough walls (|y| 20.1)
    k.append(B("EStopBack", ex - 21, ex + 21, -16, 16, TONGUE_BOT - 46, TONGUE_BOT, target="EStopBody"))
    k.append(cyl("EStopBush", [f"{ex} mm", "0 mm", f"{TONGUE_BOT - 0.2} mm"], "Z", "22 mm", f"{t - TONGUE_BOT + 0.4} mm",
                 op="join", targets=["EStopBody"]))     # the 22 mm threaded bush through the tongue: one piece
    k.append(cyl("EStopCollar", [f"{ex} mm", "0 mm", f"{TONGUE_BOT - 4} mm"], "Z", "30 mm", "4.0 mm", op="join", targets=["EStopBody"]))
    k.append(cyl("EStopHead", [f"{ex} mm", "0 mm", f"{t + 12.8} mm"], "Z", "40 mm", "16 mm", op="new"))
    k[-1]["params"]["body_name"] = "EStopHead"
    k.append(c("solid.fillet", body="EStopHead", faces=[[ex, 0, t + 28.8]], radius="6 mm", name="HeadDome"))
    k.append(cyl("PwrBezel", [f"{px} mm", "0 mm", f"{t} mm"], "Z", "19 mm", "2 mm", op="new"))
    k[-1]["params"]["body_name"] = "PowerButton"
    k.append(cyl("PwrBody", [f"{px} mm", "0 mm", f"{TONGUE_BOT - 26} mm"], "Z", "16 mm", "26 mm", op="join", targets=["PowerButton"]))
    k.append(cyl("PwrBush", [f"{px} mm", "0 mm", f"{TONGUE_BOT - 0.2} mm"], "Z", "16 mm", f"{t - TONGUE_BOT + 0.4} mm",
                 op="join", targets=["PowerButton"]))
    k.append(cyl("PwrNut", [f"{px} mm", "0 mm", f"{TONGUE_BOT - 3} mm"], "Z", "20 mm", "3 mm", op="join", targets=["PowerButton"]))
    k += finish("EStopHead", "#b3261e", "PLA") + finish("EStopBody", "#2b2d2f", "PLA") + finish("PowerButton", "#b8bcc0", "Aluminum")
    gen.write("chassis_e_controls", dict(bodies=["EStopHead", "EStopBody", "PowerButton"], material="Purchased",
              process="E-stop: " + ESTOP["part"] + "; power: " + POWER["part"],
              setups="both through the deck tongue (3.175 6061, holes in the laser program), heads up through round openings "
                     "in the lid roof so the lid lifts past them; leads to the core's J_ESTOP (GH3) and J_MASTER_PWR (GH2)"), k)


# ---------------------------------------------------------------- stereo camera (Waveshare IMX219-83: 85 x 24, two sensors 60 apart)
CAM = dict(x_back=E["e_cam_x0"], pcb=1.6, hw=E["e_cam_hy"], z=(E["e_cam_z0"], E["e_cam_z1"]), lens_y=30.0, lens=10.0)


def camera():
    xb = CAM["x_back"]; z0, z1 = CAM["z"]; zm = (z0 + z1) / 2
    k = [B("Board", xb, xb + CAM["pcb"], -CAM["hw"], CAM["hw"], z0, z1, op="new", body="StereoCamera")]
    for i, y in enumerate((-CAM["lens_y"], CAM["lens_y"])):
        k.append(B(f"Lens{i}", xb + CAM["pcb"], E["e_fo"] - E["e_skin"] - 2.0, y - CAM["lens"] / 2, y + CAM["lens"] / 2, zm - CAM["lens"] / 2, zm + CAM["lens"] / 2, target="StereoCamera"))
        k.append(B(f"Ffc{i}", xb - 3.0, xb, y - 9.0, y + 9.0, z1 - 8.0, z1 - 2.0, target="StereoCamera"))     # FFC sockets on the back (assumed)
    k += finish("StereoCamera", "#16181a", "PLA")
    gen.write("chassis_e_camera", dict(bodies=["StereoCamera"], material="Purchased", process="Waveshare IMX219-83 stereo camera (85 x 24, 60 baseline)",
              setups="slides down into the nose's two end slots before the nose goes on; the floor sheet holds it down; "
                     "its two FFC leave its back and rise through the floor slot"), k)


# ---------------------------------------------------------------- cables
def cables():
    import routes
    k, bodies, rows = [], [], []
    for r in routes.ROUTES:
        nm = "Cable_" + routes.tag(r["name"])
        kk, length, radii = routes.pipe_cmds(nm, r)
        k += kk; bodies.append(nm)
        k += finish(nm, routes.COLOURS.get(r["kind"], "#2b2b2b"), "PLA")
    for p in routes.PLUGS:          # cable-side plugs and lug barrels, as plain blocks
        k.append(B(p["name"], *p["box"], op="new", body=p["name"]))
        k += finish(p["name"], p.get("colour", "#d9b44a"), "PLA"); bodies.append(p["name"])
    gen.write("chassis_e_cables", dict(bodies=bodies, material="Cable envelopes (density not cable mass)", process="Purchased wire, lugs and plugs",
              setups="centre lines and bend radii from lower/routes.py (checked by lower/route_check.py)"), k)


def write_all():
    pack(); sled(); controls(); camera(); cables()


if __name__ == "__main__":
    write_all()
    print("written")
