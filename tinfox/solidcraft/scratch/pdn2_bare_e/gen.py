#!/usr/bin/env python3
"""Tinfox (chassis E): PDN2 bare on four M3 hex standoffs and a printed carrier hung from the deck ear.
Writes parts/pdn2_carrier_e.json.  Run: python3 scratch/pdn2_bare_e/gen.py, then ./build.py parts/pdn2_carrier_e.json

Why (electronics/layout/pdn2/heatsink/README.md section 0): without the Jetson the bare board keeps every limit at
Tinfox's worst 12 V load (7.34 A): high-side junction 105.8 C with the belly fan's bay flow and 114.0 C in still air
at the 50.3 C ceiling, against 125 C. No heatsink and no PDN2 booster fan.

Frame: the PDN2 board frame (scratch/pdn2_heatsink/gen.py): X along the board (KiCad x), Y down from its top edge,
Z behind the board's back face. frames/E.json places it with the old heatsink's matrix (x = 46 - X, y = -47 - Z,
z = 48.875 - Y), so the board, the deck ear and its two holes stay where they are.

The carrier stands where the heatsink stood, behind the board (outboard), inside the old heatsink envelope
(Z 0..19, Y -0.325..64), so the verified unit slide-out (-y, belly off) and the deck-ear screw access still hold:
- top rail under the deck ear, bearing on it (top face at Y -0.325 = z 49.2), two M3 heat-set inserts for the two
  existing M3 x 8 deck-ear screws (X 98 and 76 = chassis x -52 and -30, Z 11 = y -58);
- the rail carries H_MOUNT_3; a tab down from it carries H_MOUNT_2; a front stile carries H_MOUNT_1 and _4;
- the rest of the board's back face stays open to the air between the board and the flank (19 mm), which the bare
  board model counts on;
- each H_MOUNT: an M3 female-female hex standoff 6 mm (board back to carrier; clears the 2.5 mm through-hole tails),
  M3 x 6 ISO 4762 through the board into it (bench), M3 x 8 ISO 4762 from outboard through a counterbore into it
  (4 mm of carrier under the head).
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
PARTS = ROOT / "parts"
BF = json.loads((ROOT.parents[1] / "electronics/layout/pdn2/heatsink/board_features.json").read_text())
c = lambda command, **p: {"command": command, "params": p}
DARK, STEEL = "#2a2d2b", "#9aa0a6"

CP = [
    ("pc_so", "6 mm", "M3 F-F hex standoff length: board back to carrier; through-hole tails stop 2.5 behind the board"),
    ("pc_t", "12 mm", "carrier depth: standoff end to 1.0 inside the old fin-tip plane (Z 19) less 1, so the slide-out path stays the verified one"),
    ("pc_top", "0.325 mm", "rail top above the board's top edge: bears on the deck ear underside (z 49.2), as the heatsink did"),
    ("pc_rail", "14 mm", "top rail height: H_MOUNT_3 (Y 9.6) with a 4.4 margin below it"),
    ("pc_stile", "8.5 mm", "front stile width: H_MOUNT_1 and _4 at X 4, 4.5 to the stile's inner edge"),
    ("pc_cb", "6.5 mm", "counterbore for the M3 x 8 heads (ISO 4762 head 5.5)"),
    ("pc_ins", "4.0 mm", "M3 heat-set insert hole (common M3 x 5.7 inserts take 4.0-4.2)"),
]
HANG_X = (98.0, 76.0)          # deck-ear screws: chassis x -52 and -30
HANG_Z = "11 mm"               # chassis y -58


def P(name, expr, comment):
    return c("parameters.add", name=name, expression=expr, comment=comment)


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


def carrier():
    T = ["Pdn2Carrier"]
    H = BF["holes"]
    k = [P(*p) for p in CP]
    z0, z1 = "pc_so", "pc_so + pc_t"
    k.append(box("TopRail", "0 mm", "100 mm", "-pc_top", "pc_rail", z0, z1, op="new", body="Pdn2Carrier"))
    k.append(box("FrontStile", "0 mm", "pc_stile", "pc_rail - 0.01 mm", "64 mm", z0, z1, targets=T))
    m2 = H["H_MOUNT_2"]
    k.append(box("Tab", f"{m2['x'] - 6.25} mm", f"{m2['x'] + 6.25} mm", "pc_rail - 0.01 mm", f"{m2['y'] + 5} mm", z0, z1, targets=T))
    for h in ("H_MOUNT_1", "H_MOUNT_2", "H_MOUNT_3", "H_MOUNT_4"):
        v = H[h]
        k.append(cyl(f"Hole_{h}", [f"{v['x']} mm", f"{v['y']} mm", f"{z0} - 1 mm"], "Z", "3.4 mm", f"pc_t + 2 mm", targets=T))
        k.append(cyl(f"Cbore_{h}", [f"{v['x']} mm", f"{v['y']} mm", f"{z0} + 4 mm"], "Z", "pc_cb", "pc_t", targets=T))
    for i, x in enumerate(HANG_X):
        k.append(cyl(f"Insert{i}", [f"{x} mm", "-pc_top - 1 mm", HANG_Z], "Y", "pc_ins", "7 mm", targets=T))
    k += [c("material.assign", bodies=T, material="PLA"), c("appearance.assign", bodies=T, color=DARK)]
    # the four standoffs, as purchased hardware in place (hex 5.5 across flats, drawn as Ø5.5 cylinders)
    S = ["Pdn2Standoffs"]
    first = True
    for h in ("H_MOUNT_1", "H_MOUNT_2", "H_MOUNT_3", "H_MOUNT_4"):
        v = H[h]
        p = cyl(f"Standoff_{h}", [f"{v['x']} mm", f"{v['y']} mm", "0 mm"], "Z", "5.5 mm", "pc_so", op="new" if first else "join",
                targets=None if first else S)
        if first:
            p["params"]["body_name"] = "Pdn2Standoffs"
        k.append(p); first = False
    k += [c("material.assign", bodies=S, material="Steel"), c("appearance.assign", bodies=S, color=STEEL),
          c("body.print_face", body="Pdn2Carrier", point=[50, 5, 6])]
    meta = dict(bodies=T + S, mirror_y=False, material="PETG or ASA (PLA stand-in for mass); standoffs M3 F-F hex 6 mm, brass or steel",
                process="FDM, printed on its board-side face (Z = pc_so on the bed); no overhangs",
                setups=("board-side face on the bed; counterbores and insert holes open upward or sideways from the top "
                        "face (no roofed pockets). Bench: 4 standoffs on the board with 4 M3 x 6; press 2 M3 inserts into "
                        "the rail's top face; carrier onto the standoffs with 4 M3 x 8 from outboard."),
                notes=["Replaces parts/superseded/pdn2_heatsink.json and pdn2_fan_adapter.json in chassis E.",
                       "Generated by scratch/pdn2_bare_e/gen.py."])
    (PARTS / "pdn2_carrier_e.json").write_text(json.dumps({"meta": meta, "commands": k}, indent=1))


if __name__ == "__main__":
    carrier()
    print("written")
