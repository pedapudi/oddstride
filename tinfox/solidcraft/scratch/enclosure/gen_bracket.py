#!/usr/bin/env python3
"""Generate parts/bay_board_bracket.json: one printed web in the -Y bay carrying the computer power
board on its -Y face (parts toward the -Y door). Body frame, in place."""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
C = []
def cmd(c, **p): C.append({"command": c, "params": p})
def par(n, e): cmd("parameters.add", name=n, expression=e)

par("bb_y0", "-62.4 mm"); par("bb_t", "4 mm"); par("bb_boss", "3 mm"); par("bb_boss_d", "8 mm")
par("bb_z0", "floor_z + 2 mm"); par("bb_z1", "deck_z")
par("bb_col_x0", "88 mm"); par("bb_col_x1", "96 mm"); par("bb_col_y0", "-80 mm")
par("bb_scr_y", "-75 mm")                       # deck screw line, clear of the core edge (Y -69)
par("bb_ins3", "4 mm")                          # M3 heat-set insert hole
par("bb_ins4", "5.6 mm"); par("bb_ins4_h", "10 mm")   # M4 heat-set insert hole
par("bb_p_x0", "-62.5 mm"); par("bb_p_z0", "-45 mm"); par("bb_p_lx", "115 mm")
par("bb_win_z", "36 mm"); par("bb_win_r", "3 mm")     # windows behind the plug edges

cmd("solid.box", name="Web", body_name="BayBracket", operation="new",
    corner=["-bb_col_x0", "bb_y0", "bb_z0"], length="2*bb_col_x0", width="bb_t", height="bb_z1 - bb_z0")
for tag, x0 in (("P", "bb_col_x0"), ("N", "-bb_col_x1")):
    cmd("solid.box", name=f"Column{tag}", operation="join", targets=["BayBracket"],
        corner=[x0, "bb_col_y0", "bb_z0"], length="bb_col_x1 - bb_col_x0",
        width="bb_y0 + bb_t - bb_col_y0", height="bb_z1 - bb_z0")
# windows through the web behind both plug edges, so fingers reach behind the plugs (XZ: y -> -Z)
for tag, xa, xb in (("W", "-bb_col_x0 + 3 mm", "bb_p_x0 - 3 mm"), ("E", "bb_p_x0 + bb_p_lx + 3 mm", "bb_col_x0 - 3 mm")):
    cmd("sketch.create", plane="XZ", offset="bb_y0 + bb_t/2", name=f"Window{tag}Sketch")
    cmd("sketch.rectangle.rounded", p0=[xa, "-bb_win_z"], p1=[xb, "bb_win_z"], radius="bb_win_r")
    cmd("sketch.finish")
    cmd("solid.extrude", distance="bb_t + 2 mm", direction="symmetric", operation="cut", name=f"Window{tag}")
# board holes, positions ASSUMED: 4 corners and 2 by the E-edge plugs (u from the W end, v up from the bottom edge)
CMP = [(4, 4), (111, 4), (4, 86), (111, 86), (104, 30), (104, 60)]
for i, (u, v) in enumerate(CMP):
    x, z = f"bb_p_x0 + {u} mm", f"bb_p_z0 + {v} mm"
    cmd("solid.cylinder", name=f"Boss{i+1}", operation="join", targets=["BayBracket"], diameter="bb_boss_d",
        height="bb_boss", base=[x, "bb_y0 - bb_boss", z], axis="Y")
    cmd("solid.cylinder", name=f"Ins{i+1}", operation="cut", targets=["BayBracket"], diameter="bb_ins3",
        height="bb_boss + bb_t + 2 mm", base=[x, "bb_y0 - bb_boss - 1 mm", z], axis="Y")
# M4 heat-set inserts in the column tops: M4 x 10 from above through the deck
for tag, s in (("P", ""), ("N", "-")):
    cmd("solid.cylinder", name=f"InsTop{tag}", operation="cut", targets=["BayBracket"], diameter="bb_ins4",
        height="bb_ins4_h + 1 mm", base=[f"{s}(bb_col_x0 + bb_col_x1)/2", "bb_scr_y", "bb_z1 - bb_ins4_h"], axis="Z")

cmd("material.assign", bodies=["BayBracket"], material="PLA")
cmd("appearance.assign", bodies=["BayBracket"], color="#1e211f")
cmd("body.print_face", body="BayBracket", point=[0, -58.4, 0])

meta = {
    "bodies": ["BayBracket"],
    "mirror_y": False,
    "material": "PETG-CF, modelled as PLA; dark #1e211f",
    "process": "FDM print lying on its flat +Y face (Y -58.4: web and column backs are coplanar), 192 x 94.25 footprint, 21.6 tall; bosses, windows and M3 insert holes vertical, layers in the web plane; 6 x M3 and 2 x M4 brass heat-set inserts",
    "setups": "Print: +Y face on the bed. CNC variant: -Y face (6 bosses Ø8 x 3, 6 x Ø4 through holes, R3 windows with an end mill <= Ø6 along Y), +Z (2 x Ø5.6 x 10 insert holes), profile from +Z.",
    "notes": [
        "Hangs from the deck underside: two M4 x 10 ISO 4762 from above through Ø4.5 deck holes at (+-92, -75) into M4 heat-set inserts in the end columns.",
        "Computer power board on the -Y face: 6 x M3 x 6 ISO 4762 into M3 heat-set inserts (hole positions assumed).",
    ],
}
(ROOT / "parts" / "bay_board_bracket.json").write_text(json.dumps({"meta": meta, "commands": C}, indent=1) + "\n")
print(len(C), "commands")
