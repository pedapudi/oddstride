#!/usr/bin/env python3
"""PDN2 on a stock Fischer SK 630 100 AL extrusion, with the NF-A6x25 on a printed shroud: writes
parts/pdn2_heatsink_sk630.json, parts/pdn2_sk630_shroud.json and parts/pdn2_unit_board.json (the board placement).
Run: python3 scratch/pdn2_sk630/gen.py, then ./build.py each part.

Frame (all three parts): the PDN2 board frame, mm, as scratch/pdn2_heatsink/gen.py. X along the board from its
x = 0 end (KiCad x), Y down from the board's top edge (KiCad y), Z behind the board's back face (Z = 0 on the back
copper, + toward the fin tips). The board occupies Z -1.6..0 and its parts Z -22.1..-1.6.

Where the numbers come from (electronics/layout/pdn2/heatsink/README.md section 6, sk630.py, template.py):
- Extrusion: 100 long, 59.69 wide, 15 tall, base 3.9 (TME listing). Fins ASSUMED 8 x 1.8 mm (not published; the
  maker's 5.6 K/W in still air checks against 7-9 fins, not 13): measure on arrival, change sk_fins and sk_fin_t.
- Placement: the base sits 0.8 behind the board back (ISO 7093 M3 stop washers and 0.8 mm nylon M2 washers set the
  gap; the gap pad is 1.016 mm, so 21 % strain). The sink overhangs the board's lower edge by 0.5 (Y 4.81..64.5).
- Holes: board_features.json and electronics/layout/pdn2/heatsink/sk630-holes.json (the template's own list).
- Shroud: closes the fin tips and the sides, a plenum at the x = 0 end turns the fan's 60 x 60 face into the fin
  inlet (sk630.py models it as K = 1.5 on the inlet velocity), the fan seats on four bosses, and two M2 x 6 hold the
  shroud's front plate to the base end face.
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
PARTS = ROOT / "parts"
EL = ROOT.parents[1] / "electronics/layout/pdn2/heatsink"
BF = json.loads((EL / "board_features.json").read_text())
HOLES = json.loads((EL / "sk630-holes.json").read_text())
c = lambda command, **p: {"command": command, "params": p}
AL, DARK, PCB, PARTSC = "#b9bbb8", "#2a2d2b", "#2d5a3a", "#3a3f44"

SK = [
    ("sk_l", "100 mm", "SK 630 100: cut length 100, the board's length"),
    ("sk_w", "59.69 mm", "SK 630 profile width (TME listing)"),
    ("sk_h", "15 mm", "SK 630 profile height (TME listing)"),
    ("sk_base", "3.9 mm", "SK 630 base thickness (TME listing; measure)"),
    ("sk_fins", "8", "fin count: ASSUMED, not published; the maker's 5.6 K/W natural figure checks against 7-9 fins"),
    ("sk_fin_t", "1.8 mm", "fin thickness: ASSUMED with sk_fins"),
    ("sk_gap0", "0.8 mm", "board back to base: stop washer thickness (ISO 7093 M3, nylon M2 0.8); gap pad 1.016 at 21 %"),
    ("sk_y0", "64.5 mm - sk_w", "sink top edge in board y: the lower edge 0.5 past the board's (window 4 keeps 1.5 of base)"),
    ("sk_pitch", "(sk_w - sk_fin_t)/(sk_fins - 1)", "fin pitch (derived: edge fins at both sides)"),
    ("sk_root", "sk_gap0 + sk_base", "fin root plane (derived)"),
    ("sk_tip", "sk_gap0 + sk_h", "fin tip plane (derived)"),
]
END_TAPS_Y = (15.0, 44.69)         # shroud M2 taps in the base end face, from the sink's top edge


def P(name, expr, comment):
    return c("parameters.add", name=name, expression=expr, comment=comment, **({"unit": ""} if name == "sk_fins" else {}))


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


def sink():
    T = ["Sk630"]
    k = [P(*p) for p in SK]
    k.append(box("Base", "0 mm", "sk_l", "sk_y0", "sk_y0 + sk_w", "sk_gap0", "sk_root", op="new", body="Sk630"))
    k.append(box("Fin", "0 mm", "sk_l", "sk_y0", "sk_y0 + sk_fin_t", "sk_root - 0.01 mm", "sk_tip", targets=T))
    k.append(c("solid.pattern.rectangular", features=["Fin"], dir1=[0, 1, 0], count1="sk_fins", spacing1="sk_pitch", name="Fins"))
    # tap holes: drilled 3.9 deep from the flat face (through the base; blind under a fin)
    for h in HOLES["holes"]:
        if "thread" in h:
            k.append(cyl(f"Tap_{h['hole']}", [f"{h['x']} mm", f"{h['y']} mm", "sk_gap0 - 0.5 mm"], "Z", f"{h['d']} mm", "sk_base + 0.5 mm", targets=T))
    # through-hole lead clearances: step-drilled through the base; the drill's full diameter exits into the fins 0.5
    for h in HOLES["holes"]:
        if "thread" not in h:
            n = "".join(ch for ch in h["hole"] if ch.isalnum())
            k.append(cyl(f"Lead_{n}", [f"{h['x']} mm", f"{h['y']} mm", "sk_gap0 - 0.5 mm"], "Z", f"{h['d']} mm", "sk_base + 1 mm", targets=T))
    # shroud taps: two M2 along +X into the base end face at x = 0, centred in the base thickness, 6 deep
    for i, y in enumerate(END_TAPS_Y):
        k.append(cyl(f"EndTap{i + 1}", ["-0.5 mm", f"sk_y0 + {y} mm", "sk_gap0 + sk_base/2"], "X", "1.6 mm", "6.5 mm", targets=T))
    k += [c("material.assign", bodies=T, material="Aluminum"), c("appearance.assign", bodies=T, color=AL)]
    meta = dict(bodies=T, mirror_y=False, material="Fischer Elektronik SK 630 100 AL (extruded aluminium, bare)",
                process="purchased extrusion, drilled and tapped by hand from the 1:1 template",
                setups=("one setup, from the flat base face (+Z here is away from the board; drill toward +Z): "
                        "4 x Ø2.5 and 4 x Ø1.6 to 3.9 deep, tap M3 and M2; Ø6 (4) and Ø8 (1) through, then Ø12 (7) through "
                        "with a step drill; end face at x = 0: 2 x Ø1.6 6 deep along +X, tap M2. No undercuts."),
                notes=["Fin count and thickness are assumed (8 x 1.8); measure and set sk_fins, sk_fin_t.",
                       "Template: electronics/layout/pdn2/heatsink/sk630-template.pdf (generated with these holes).",
                       "Generated by scratch/pdn2_sk630/gen.py."])
    (PARTS / "pdn2_heatsink_sk630.json").write_text(json.dumps({"meta": meta, "commands": k}, indent=1))


SH = [
    ("sh_w", "1.6 mm", "printed wall: 4 perimeters of 0.4"),
    ("sh_clr", "0.3 mm", "print clearance to the extrusion (lid to fin tips, sides to the outer fins)"),
    ("sh_y0", "4.81 mm", "sink top edge (sk_y0)"),
    ("sh_y1", "64.5 mm", "sink lower edge"),
    ("sh_root", "4.7 mm", "fin root plane (sk_root)"),
    ("sh_tip", "15.8 mm", "fin tip plane (sk_tip)"),
    ("sh_fy", "34.655 mm", "fan centre Y: the sink's centre line"),
    ("sh_fz", "10.25 mm", "fan centre Z: the fin inlet's centre (root 4.7 to tip 15.8)"),
    ("sh_px", "8 mm", "plenum: fan face to the sink's end face (screw heads and the turn into the fins)"),
    ("sh_boss", "7.5 mm", "fan-screw bosses: Ø3.6 pilot for standard self-tapping fan screws"),
]


def shroud():
    T = ["Sk630Shroud"]
    k = [P(*p) for p in SH]
    yl, yh = "sh_y0 - sh_clr - sh_w", "sh_y1 + sh_clr + sh_w"
    # lid over the fin tips, the full length, with side walls down to the fin root plane
    k.append(box("Lid", "-0.1 mm", "100 mm", yl, yh, "sh_tip + sh_clr", "sh_tip + sh_clr + sh_w", op="new", body="Sk630Shroud"))
    for n, a, b in (("SideTop", yl, "sh_y0 - sh_clr"), ("SideBottom", "sh_y1 + sh_clr", yh)):
        k.append(box(n, "-0.1 mm", "100 mm", a, b, "sh_root", "sh_tip + sh_clr + sh_w", targets=T))
    # plenum at the x = 0 end: a box the fan's size, open toward the fan, its front plate against the base end face
    fy0, fy1, fz0, fz1 = "sh_fy - 30 mm", "sh_fy + 30 mm", "sh_fz - 30 mm", "sh_fz + 30 mm"
    k.append(box("Plenum", "-sh_px", "-0.1 mm", f"{fy0} - sh_w", f"{fy1} + sh_w", f"{fz0} - sh_w", f"{fz1} + sh_w", targets=T))
    k.append(box("PlenumHollow", "-sh_px - 1 mm", "-0.1 mm - sh_w", fy0, fy1, fz0, fz1, op="cut", targets=T))
    # the front plate's opening: the fin inlet between the side walls, root to tip
    k.append(box("FinInlet", "-0.1 mm - sh_w - 0.5 mm", "0.5 mm", "sh_y0 - sh_clr", "sh_y1 + sh_clr", "sh_root", "sh_tip + sh_clr", op="cut", targets=T))
    # fan seat: four bosses on the 50 mm hole square, from the front plate back to the fan face
    for i, (dy, dz) in enumerate(((-25, -25), (-25, 25), (25, -25), (25, 25))):
        k.append(cyl(f"Boss{i}", ["-sh_px", f"sh_fy + {dy} mm", f"sh_fz + {dz} mm"], "X", "sh_boss", "sh_px - 0.1 mm - sh_w", op="join", targets=T))
        k.append(cyl(f"FanScrew{i}", ["-sh_px - 0.5 mm", f"sh_fy + {dy} mm", f"sh_fz + {dz} mm"], "X", "3.6 mm", "sh_px - 1.6 mm", targets=T))
    # two M2 clearance holes through the front plate into the base end taps (heads inside the plenum)
    for i, y in enumerate(END_TAPS_Y):
        k.append(cyl(f"EndScrew{i + 1}", ["-3 mm", f"sh_y0 + {y} mm", "2.75 mm"], "X", "2.4 mm", "4 mm", targets=T))
    k += [c("material.assign", bodies=T, material="PLA"), c("appearance.assign", bodies=T, color=DARK)]
    meta = dict(bodies=T, mirror_y=False, material="PETG or ASA (PLA stand-in for mass)",
                process="FDM, printed on its lid (Z = lid top on the bed); the plenum's fan side is open",
                setups=("lid on the bed; side walls, plenum walls and bosses rise from it; the plenum's front plate is a "
                        "60 mm bridge over the fin inlet (bridge settings, no support). "
                        "Fitted last: the lid and side walls slide over the fins from the x = 0 end (the board does not "
                        "block them), 2 x M2 x 6 ISO 4762 through the front plate into the base end face, then the fan "
                        "on 4 standard self-tapping fan screws."),
                notes=["Generated by scratch/pdn2_sk630/gen.py; replaces parts/superseded/pdn2_fan_adapter.json for the "
                       "SK 630 unit."])
    (PARTS / "pdn2_sk630_shroud.json").write_text(json.dumps({"meta": meta, "commands": k}, indent=1))


def board():
    """The board's placement in the unit frame: the PCB and an envelope of its parts, and the fan's envelope."""
    k = [box("PcbX", "-0.025 mm", "100.025 mm", "-0.025 mm", "64.025 mm", "-1.6 mm", "0 mm", op="new", body="Pdn2Pcb"),
         c("appearance.assign", bodies=["Pdn2Pcb"], color=PCB),
         box("PartsX", "0.2 mm", "99.8 mm", "0 mm", "64 mm", "-22.1 mm", "-1.6 mm", op="new", body="Pdn2Parts"),
         c("appearance.assign", bodies=["Pdn2Parts"], color=PARTSC),
         box("FanX", "-33 mm", "-8 mm", "4.655 mm", "64.655 mm", "-19.75 mm", "40.25 mm", op="new", body="Fan60"),
         c("appearance.assign", bodies=["Fan60"], color="#1b1c1e")]
    meta = dict(bodies=["Pdn2Pcb", "Pdn2Parts", "Fan60"], mirror_y=False, material="Envelope", process="Reference",
                setups="PDN2 board (100 x 64 x 1.6), its parts envelope (20.5 tall, C_RAW_1 the tallest) and the NF-A6x25 "
                       "envelope, in the unit frame of pdn2_heatsink_sk630",
                notes=["Generated by scratch/pdn2_sk630/gen.py."])
    (PARTS / "pdn2_unit_board.json").write_text(json.dumps({"meta": meta, "commands": k}, indent=1))


if __name__ == "__main__":
    sink(); shroud(); board()
    print("written")
