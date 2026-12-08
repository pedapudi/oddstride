#!/usr/bin/env python3
"""PDN2 heatsink (machined 6061) and its printed fan adapter: writes parts/pdn2_heatsink.json and
parts/pdn2_fan_adapter.json.  Run: python3 scratch/pdn2_heatsink/gen.py  (then ./build.py parts/pdn2_heatsink.json ...)
SUPERSEDED 2026-12-07: both parts moved to parts/superseded/ (Tinfox runs PDN2 bare; heavy robots use the stock SK 630,
scratch/pdn2_sk630/gen.py). Rerunning this writes them back into parts/: do not, except as a reference build.

Frame (both parts): the PDN2 board frame, mm. X along the board from its front end (board x), Y down from the board's
top edge (board y, as KiCad), Z behind the board's back face (Z = 0 on the back copper, positive toward the fin tips).
Chassis E places it with x = 46 - X, y = -47 - Z, z = 48.875 - Y (frames/E.json matrix).

Where the numbers come from (electronics/layout/pdn2/heatsink/README.md):
- Fins, base, depth: sink.py (Bejan spacing at the fan's pressure, then a Ø3 mm cutter at L/D 4.5; fin H/t 9; base 4
  from the base-thickness scan); depth 19 from chassis E (fin tips 1.6 inside the belly flank).
- Raised contact faces: the four contact rectangles of layout/pdn2/replace_150w.CONTACTS, 0.914 below the board back
  (TGP 10000ULM at 10 %); general face 1.5 below the board back.
- Stops: the board's four M3 mounting holes (H_MOUNT, copper keep-out 9.2 square on every layer) take Ø7 lands at the
  board back plane; the four clamp holes (H_THERM, M2 as the board has them) take Ø4 lands. The lands set the pad's
  compression, so no screw can crush the pad; the copper keep-outs insulate them.
- Through-hole tails: pockets 3.5 below the board back around every plated through-hole pad, pad + 1.5 mm margin
  (J-STD-001 allows 2.5 mm of protrusion; 1 mm left above that).
- Deck ear screws: two M3 down through the chassis E deck ear into the top rail (lid off, from above).
- Adapter screws: two M3 along X from inside the plenum into the rails' rear end faces.
Board positions are read from layout/pdn2/heatsink/board_features.json (the current board).
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
PARTS = ROOT / "parts"
BF = json.loads((ROOT.parents[1] / "electronics/layout/pdn2/heatsink/board_features.json").read_text())
c = lambda command, **p: {"command": command, "params": p}
AL, DARK = "#a7a9a6", "#2a2d2b"

# ---- the design parameters (value, what sets it)
HS = [
    ("hs_l", "100.5 mm", "board length 100 + 0.5 past the rear edge, so the fan adapter seats on metal, not on the board edge"),
    ("hs_top", "0.325 mm", "the top face stands above the board's top edge to bear on the deck ear (deck underside z 49.2, board top 48.875)"),
    ("hs_h", "64 mm + hs_top", "board height 64 plus the rise to the deck"),
    ("hs_d", "19 mm", "board back to fin tips: chassis E, fin tips 1.6 inside the belly flank (e_pdn2_y0)"),
    ("hs_pad", "0.914 mm", "raised contact faces below the board back: TGP 10000ULM 1.016 at 10 % compression"),
    ("hs_rec", "1.5 mm", "general face below the board back: clears mask, fiducials and solder on vias by 1.5"),
    ("hs_base", "4 mm", "base thickness: sink.py scan (flat from 3 to 6; 4 keeps the Ø3 cutter at L/D 4.5)"),
    ("hs_fin_t", "1.5 mm", "fin thickness: height / thickness 9, inside 10:1 for chatter-free 6061 walls"),
    ("hs_fins", "10", "interior fins: the most that keep every slot at least 3.3 wide (Ø3 cutter plus a finishing pass)"),
    ("hs_rail_t", "6 mm", "top rail: carries the two deck-ear M3 taps (5.5 deep) and an adapter tap"),
    ("hs_rail_b", "5 mm", "bottom rail: carries an adapter tap; the fan's lower edge (chassis z -11) is above it"),
    ("hs_tht", "3.5 mm", "through-hole tail pockets below the board back: 2.5 tail (J-STD-001 maximum) + 1"),
    ("hs_stop_d", "7 mm", "mounting-hole lands: inside the 9.2 mm copper keep-out of H_MOUNT_1..4"),
    ("hs_clamp_d", "4 mm", "clamp-hole lands: inside the B.Cu keep-out Ø4.6 at H_THERM_1..4; H_THERM_3 sits 2.3 from window 4's copper"),
    ("hs_tap", "2.5 mm", "M3 tap drill"),
    ("hs_tap2", "1.6 mm", "M2 tap drill (clamp holes: an M3 head and washer would reach part bodies 2.7-3.3 from them)"),
    ("hs_gap", "(hs_h - hs_rail_t - hs_rail_b - hs_fins*hs_fin_t)/(hs_fins + 1)", "fin slot width (derived)"),
    ("hs_pitch", "hs_gap + hs_fin_t", "fin pitch (derived)"),
    ("hs_y0", "-hs_top + hs_rail_t", "first slot's upper wall (derived)"),
    ("hs_zr", "hs_rec + hs_base", "fin root (derived)"),
]
DECK_SCREWS_X = (76.0, 98.0)        # chassis x -30 and -52, on the deck ear (x -58..-24): 22 apart, so the pair resists
                                    # the unit's overhang moment (its centre of mass sits about 45 ahead of the front screw)
DECK_Z = "11 mm"                    # deck taps across the top rail (chassis y -58)
RAIL_Z = "4.5 mm"                   # adapter taps along the rails: in front of the base, so the screw heads clear the
                                    # fan's outboard corner bosses (Z 10.75..18.25) and the deck taps (6.5 apart in Z)
MARGIN = 1.5


def P(name, expr, comment):
    return c("parameters.add", name=name, expression=expr, comment=comment, **({"unit": ""} if name == "hs_fins" else {}))


def box(name, x0, x1, y0, y1, z0, z1, op="join", body=None, targets=None):
    p = dict(length=f"({x1}) - ({x0})", width=f"({y1}) - ({y0})", height=f"({z1}) - ({z0})", corner=[x0, y0, z0],
             operation=op, name=name)
    if body:
        p["body_name"] = body
    if targets:
        p["targets"] = targets
    return c("solid.box", **p)


def cyl(name, base, axis, d, h, op="cut", targets=None):
    p = dict(name=name, base=base, axis=axis, diameter=d, height=h, operation=op)
    if targets:
        p["targets"] = targets
    return c("solid.cylinder", **p)


def tht_groups():
    """One pocket per through-hole part: the bounding box of its pads plus the margin."""
    g = {}
    for t in BF["tht_pads"]:
        r = t["size"] / 2 + MARGIN
        x0, y0, x1, y1 = g.get(t["ref"], (1e9, 1e9, -1e9, -1e9))
        g[t["ref"]] = (min(x0, t["x"] - r), min(y0, t["y"] - r), max(x1, t["x"] + r), max(y1, t["y"] + r))
    return g


def heatsink():
    T = ["Heatsink"]
    k = [P(*p) for p in HS]
    # stock from the general face to the fin tips; the board-side features are added on it
    k.append(box("Stock", "0 mm", "hs_l", "-hs_top", "64 mm", "hs_rec", "hs_d", op="new", body="Heatsink"))
    # raised contact faces: the four contact rectangles
    for i, (x0, y0, x1, y1) in enumerate(BF["contact_rectangles"]):
        k.append(box(f"ContactFace{i + 1}", f"{x0} mm", f"{x1} mm", f"{y0} mm", f"{y1} mm", "hs_pad", "hs_rec", targets=T))
    # stops: lands at the board back plane on the mounting (M3) and clamp (M2) holes, taps 5 deep (0.5 above the fin root)
    for h, v in sorted(BF["holes"].items()):
        d = "hs_stop_d" if h.startswith("H_MOUNT") else "hs_clamp_d"
        k.append(cyl(f"Stop_{h}", [f"{v['x']} mm", f"{v['y']} mm", "0 mm"], "Z", d, "hs_rec", op="join", targets=T))
    for h, v in sorted(BF["holes"].items()):
        k.append(cyl(f"Tap_{h}", [f"{v['x']} mm", f"{v['y']} mm", "-1 mm"], "Z", "hs_tap" if h.startswith("H_MOUNT") else "hs_tap2",
                     "hs_zr - 0.5 mm + 1 mm", targets=T))
    # through-hole tail pockets
    for ref, (x0, y0, x1, y1) in tht_groups().items():
        k.append(box(f"Tails_{ref}", f"{x0:.2f} mm", f"{x1:.2f} mm", f"{y0:.2f} mm", f"{y1:.2f} mm", "-1 mm", "hs_tht", op="cut", targets=T))
    # fin slots: one through slot along X, patterned down the fin field
    k.append(box("Slot", "-1 mm", "hs_l + 1 mm", "hs_y0", "hs_y0 + hs_gap", "hs_zr", "hs_d + 1 mm", op="cut", targets=T))
    k.append(c("solid.pattern.rectangular", features=["Slot"], dir1=[0, 1, 0], count1="hs_fins + 1", spacing1="hs_pitch", name="Slots"))
    # deck-ear taps (top face, along +Y) and adapter taps (rear end face, along -X)
    for i, x in enumerate(DECK_SCREWS_X):
        k.append(cyl(f"DeckTap{i}", [f"{x} mm", "-hs_top - 1 mm", DECK_Z], "Y", "hs_tap", "6.5 mm", targets=T))
    for n, y in (("AdapterTapTop", "-hs_top + hs_rail_t/2"), ("AdapterTapBottom", "64 mm - hs_rail_b/2")):
        k.append(cyl(n, ["hs_l - 8 mm", y, RAIL_Z], "X", "hs_tap", "9 mm", targets=T))
    k += [c("material.assign", bodies=T, material="Aluminum"), c("appearance.assign", bodies=T, color=AL)]
    meta = dict(bodies=T, mirror_y=False, material="6061-T6",
                process="3-axis CNC from 105 x 68 x 22 plate, 4 setups (JLCCNC)",
                setups=("A, -Z (board side): face to the contact-face plane Z 0.914; mill the general face to Z 1.5 around the "
                        "four raised contact faces and the eight stop lands (Ø7, Ø5.5, left at Z 0); THT tail pockets to Z 3.5 "
                        "(Ø4 end mill, R2 corners); drill and tap 4 x M3 and 4 x M2, 5 deep. "
                        "B, +Z (fin side): 11 through slots 3.48 wide x 13.5 deep along X with a Ø3 mm flat end mill, 15 mm "
                        "reach (L/D 4.5), roughing then one side pass per wall; fin tips faced to Z 19. "
                        "C, -Y (top face): 2 x M3 tapped 5.5 deep (deck ear). D, +X (rear end): 2 x M3 tapped 8 deep (adapter). "
                        "No undercuts: every face is reached along one of the four setup axes. Break sharp edges 0.2-0.5."),
                notes=["Electrically floating from the board: the gap pad covers the copper windows; every land touches only "
                       "bare laminate inside a copper keep-out (board-changes.md).",
                       "Generated by scratch/pdn2_heatsink/gen.py from electronics/layout/pdn2/heatsink/board_features.json."])
    (PARTS / "pdn2_heatsink.json").write_text(json.dumps({"meta": meta, "commands": k}, indent=1))


# ---- fan adapter (printed): the plenum between the fan face and the fin inlet, and the fan's seat
FAN_C = (29.875, -10.5)        # fan centre (Y, Z): chassis (y -36.5, z 19), the air study's booster position
AD = [
    ("ad_x1", "108 mm", "fan front face: chassis x -62 (the rear breakout stands 3 behind the fan)"),
    ("ad_w", "1.6 mm", "printed wall (4 perimeters of 0.4)"),
    ("ad_wo", "1.0 mm", "outboard wall: 0.6 inside the belly flank (Z 20.6)"),
    ("ad_top", "-0.025 mm", "top: 0.3 under the deck (z 49.2)"),
    ("ad_zi", "-40.5 mm", "inboard edge: the fan's inboard frame edge"),
    ("ad_zo", "20 mm", "outboard edge: fin tips 19 + 1.0 wall"),
    ("ad_boss", "7.5 mm", "fan-screw bosses: Ø3.6 pilot for standard self-tapping fan screws"),
]


def adapter():
    T = ["FanAdapter"]
    k = [P(*p) for p in HS] + [P(*p) for p in AD]
    yc, zc = FAN_C
    k.append(box("Shell", "hs_l", "ad_x1", "ad_top", "64 mm", "ad_zi", "ad_zo", op="new", body="FanAdapter"))
    k.append(box("Plenum", "hs_l + ad_w", "ad_x1 + 1 mm", "ad_top + ad_w", "64 mm - ad_w", "ad_zi + ad_w", "ad_zo - ad_wo", op="cut", targets=T))
    # the fin inlet: the slots between the rails, from the fin root to the tips
    k.append(box("FinInlet", "hs_l - 1 mm", "hs_l + ad_w + 1 mm", "hs_y0", "64 mm - hs_rail_b", "hs_zr", "hs_d", op="cut", targets=T))
    # fan seat: four bosses on the fan's 50 mm hole square, tied to the walls
    for i, (dy, dz) in enumerate(((-25, -25), (-25, 25), (25, -25), (25, 25))):
        k.append(cyl(f"Boss{i}", ["hs_l + ad_w", f"{yc + dy} mm", f"{zc + dz} mm"], "X", "ad_boss", "ad_x1 - hs_l - ad_w", op="join", targets=T))
    # the two outboard bosses stand in the fin inlet, away from the front plate: a 2 mm tie along the flow to the
    # outboard wall holds each
    for i, dy in enumerate((-25, 25)):
        k.append(box(f"BossTie{i}", "hs_l + ad_w", "ad_x1", f"{yc + dy - 1} mm", f"{yc + dy + 1} mm", f"{zc + 25} mm", "ad_zo", targets=T))
    for i, (dy, dz) in enumerate(((-25, -25), (-25, 25), (25, -25), (25, 25))):
        k.append(cyl(f"FanScrew{i}", ["hs_l + ad_w + 0.5 mm", f"{yc + dy} mm", f"{zc + dz} mm"], "X", "3.6 mm", "ad_x1 - hs_l", targets=T))
    # adapter screws: M3 clearance through the front plate into the rails; the heads sit in the plenum, and the top and
    # bottom walls are slotted there so the heads seat on the front plate
    for n, y in (("Top", "-hs_top + hs_rail_t/2"), ("Bottom", "64 mm - hs_rail_b/2")):
        k.append(cyl(f"AdapterScrew{n}", ["hs_l - 1 mm", y, RAIL_Z], "X", "3.4 mm", "ad_w + 2 mm", targets=T))
        k.append(box(f"HeadSlot{n}", "hs_l + ad_w", "ad_x1 + 1 mm", f"({y}) - 3.2 mm", f"({y}) + 3.2 mm", f"{RAIL_Z} - 3.2 mm",
                     f"{RAIL_Z} + 3.2 mm", op="cut", targets=T))
    k += [c("material.assign", bodies=T, material="PLA"), c("appearance.assign", bodies=T, color=DARK),
          c("body.print_face", body="FanAdapter", point=[100.5, 30, -20])]
    meta = dict(bodies=T, mirror_y=False, material="PETG or ASA (PLA stand-in for mass)",
                process="FDM, printed on its front face (X = hs_l on the bed)",
                setups=("front plate on the bed; walls and bosses rise along the build axis; the fan side is open, so there is "
                        "no overhang. 2 M3 x 10 ISO 4762 from inside the plenum into the heatsink rails (before the fan); "
                        "the fan on 4 standard self-tapping fan screws into the bosses."),
                notes=["Why printed: the fan's inboard screw holes sit 30 mm inboard of the heatsink, over the board's parts "
                       "side, so a machined seat would need arms off the heatsink; the plenum walls also need a shape a cutter "
                       "cannot make in one piece with the fins.",
                       "Generated by scratch/pdn2_heatsink/gen.py."])
    (PARTS / "pdn2_fan_adapter.json").write_text(json.dumps({"meta": meta, "commands": k}, indent=1))


if __name__ == "__main__":
    heatsink(); adapter()
    print("written")
