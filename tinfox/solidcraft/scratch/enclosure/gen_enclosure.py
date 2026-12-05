#!/usr/bin/env python3
"""Generate parts/enclosure.json: the printed electronics cover (body frame, in place)."""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
C = []
def cmd(c, **p): C.append({"command": c, "params": p})
def par(n, e): cmd("parameters.add", name=n, expression=e)

par("en_x0", "-145 mm"); par("en_x1", "114 mm"); par("en_hy", "frame_half_y")
par("en_z0", "deck_z + sheet_t"); par("en_top", "96 mm")
par("en_wall", "2.8 mm"); par("en_r", "10 mm"); par("en_tr", "3 mm")
# screw columns: front ones fill the corner (on the corner arc centre), rear ones sit inboard of the end frame
par("en_col_y", "en_hy - en_r")
par("en_colf_x", "en_x1 - en_r"); par("en_colf_r", "8.5 mm")
par("en_colr_x", "-128 mm"); par("en_colr_r", "5 mm")
par("en_cb_d", "8.5 mm"); par("en_cb_h", "4.4 mm")
# gates, display, vents, pockets for the rear deck screw heads
par("en_gf_hy", "34 mm"); par("en_gf_h", "23.5 mm")
par("en_gr_hy", "30 mm"); par("en_gr_h", "15.5 mm"); par("en_gate_r", "4 mm")
par("en_disp_x", "72 mm"); par("en_disp_lx", "40 mm"); par("en_disp_ly", "25 mm"); par("en_disp_r", "3 mm")
cmd("parameters.add", name="en_vent_n", expression="11", unit=""); par("en_vent_p", "8 mm")  # first slot X -116, Z 64..80, 3.5 wide
par("en_head_x", "-(frame_face_x - frame_t/2)"); par("en_hd_y0", "56 mm"); par("en_hd_dy", "16 mm")
par("en_pk_d", "9 mm"); par("en_pk_h", "5.5 mm")

# 1. outer block with R10 vertical corners drawn in the sketch
cmd("sketch.create", plane="XY", offset="en_z0", name="CoverOutline")
cmd("sketch.rectangle.rounded", p0=["en_x0", "-en_hy"], p1=["en_x1", "en_hy"], radius="en_r")
cmd("sketch.finish")
cmd("solid.extrude", distance="en_top - en_z0", operation="new", body_name="Enclosure", name="CoverBlock")
# 2. top perimeter round (one tangent chain), then shell open at the bottom
cmd("solid.fillet", edges=[[0, 97, 96]], radius="en_tr", name="TopRound")
cmd("solid.shell", faces=[[0, 0, 52.425]], thickness="en_wall", name="CoverShell")
# 3. screw columns, joined to walls and roof
for tag, sy in (("L", "en_col_y"), ("R", "-en_col_y")):
    cmd("solid.cylinder", name=f"ColF{tag}", operation="join", targets=["Enclosure"], radius="en_colf_r",
        height="en_top - en_z0 - 1 mm", base=["en_colf_x", sy, "en_z0"], axis="Z")
    cmd("solid.cylinder", name=f"ColR{tag}", operation="join", targets=["Enclosure"], radius="en_colr_r",
        height="en_top - en_z0 - 1 mm", base=["en_colr_x", sy, "en_z0"], axis="Z")
    yc = "en_col_y + 4.25 mm" if tag == "L" else "-(en_col_y + 4.25 mm)"
    cmd("solid.box", name=f"ColRib{tag}", operation="join", targets=["Enclosure"],
        center=["en_colr_x", yc, "(en_top - 1 mm + en_z0)/2"],
        length="2*en_colr_r", width="8.5 mm", height="en_top - en_z0 - 1 mm")
# 4. M4 clearance holes and Ø8.5 x 4.4 head counterbores from the roof
for tag, sx, sy in (("FL", "en_colf_x", "en_col_y"), ("FR", "en_colf_x", "-en_col_y"),
                    ("RL", "en_colr_x", "en_col_y"), ("RR", "en_colr_x", "-en_col_y")):
    cmd("solid.cylinder", name=f"Hole{tag}", operation="cut", targets=["Enclosure"], diameter="m4_clear",
        height="en_top - en_z0 + 2 mm", base=[sx, sy, "en_z0 - 1 mm"], axis="Z")
    cmd("solid.cylinder", name=f"Cbore{tag}", operation="cut", targets=["Enclosure"], diameter="en_cb_d",
        height="en_cb_h + 1 mm", base=[sx, sy, "en_top - en_cb_h"], axis="Z")
# 5. display window in the roof
cmd("sketch.create", plane="XY", offset="en_top - 10 mm", name="DisplaySketch")
cmd("sketch.rectangle.rounded", p0=["en_disp_x - en_disp_lx/2", "-en_disp_ly/2"],
    p1=["en_disp_x + en_disp_lx/2", "en_disp_ly/2"], radius="en_disp_r")
cmd("sketch.finish")
cmd("solid.extrude", distance="12 mm", operation="cut", name="DisplayWindow")
# 6. cable gates in the bottom edge of the front and rear walls (YZ plane: x -> +Y, y -> +Z)
cmd("sketch.create", plane="YZ", offset="en_x1 - 6 mm", name="FrontGateSketch")
cmd("sketch.rectangle.rounded", p0=["-en_gf_hy", "en_z0 - 8 mm"], p1=["en_gf_hy", "en_z0 + en_gf_h"], radius="en_gate_r")
cmd("sketch.finish")
cmd("solid.extrude", distance="12 mm", operation="cut", name="FrontGate")
cmd("sketch.create", plane="YZ", offset="en_x0 - 6 mm", name="RearGateSketch")
cmd("sketch.rectangle.rounded", p0=["-en_gr_hy", "en_z0 - 8 mm"], p1=["en_gr_hy", "en_z0 + en_gr_h"], radius="en_gate_r")
cmd("sketch.finish")
cmd("solid.extrude", distance="12 mm", operation="cut", name="RearGate")
# 7. pockets in the rear wall's inner bottom edge for the six deck-to-frame M4 heads
for i in range(3):
    for s in ("", "-"):
        cmd("solid.cylinder", name=f"HeadPocket{i}{'R' if s else 'L'}", operation="cut", targets=["Enclosure"],
            diameter="en_pk_d", height="en_pk_h + 1 mm",
            base=["en_head_x", f"{s}(en_hd_y0 + {i}*en_hd_dy)", "en_z0 - 1 mm"], axis="Z")
# 8. vent slots through both long walls (XZ plane: x -> +X, y -> -Z), patterned along X
cmd("sketch.create", plane="XZ", offset="0 mm", name="VentSketch")
cmd("sketch.slot.overall", p0=[-116, -80], p1=[-116, -64], width=3.5)  # slot creator takes numbers only
cmd("sketch.finish")
cmd("solid.extrude", distance="2*en_hy + 10 mm", direction="symmetric", operation="cut", name="VentSlot")
cmd("solid.pattern.rectangular", features=["VentSlot"], dir1=[1, 0, 0], count1="en_vent_n",
    spacing1="en_vent_p", name="VentField")
# 9. material, look, print face (roof on the bed, open side up)
cmd("material.assign", bodies=["Enclosure"], material="PLA")
cmd("appearance.assign", bodies=["Enclosure"], color="#e9e2d0")
cmd("body.print_face", body="Enclosure", point=[0, 0, 96])

meta = {
    "bodies": ["Enclosure"],
    "mirror_y": False,
    "material": "PETG-CF, modelled as PLA; ivory #e9e2d0",
    "process": "FDM print, roof on the bed (open side up), no supports; 259 x 194 x 43.6 in a 325 x 320 x 325 volume",
    "setups": "Print: roof face on the bed, walls grow up (+Z of print = -Z of body). CNC variant: +Z (roof face: display window, 4 x Ø4.5 holes with Ø8.5 x 4.4 counterbores, top R3 round with a ball/corner-round tool); -Z (open bottom: pocket out the cavity with an end mill <= Ø14 for the R7.2 inner corners, 6 head pockets Ø9 x 5.5, columns left standing); +X and -X (gate notches, R4 corners, end mill <= Ø8); +Y and -Y (vent slots 3.5 wide, Ø3 end mill through the 2.8 wall).",
    "notes": [
        "Four M4 x 45 ISO 4762 from the roof into M4-tapped deck holes at (104, +-87) and (-128, +-87).",
        "Rear wall bottom has six Ø9 x 5.5 pockets over the existing deck-to-frame M4 heads at X -138.95, |Y| 56/72/88 (wall left 1.4 to 1.6 mm there).",
    ],
}
(ROOT / "parts" / "enclosure.json").write_text(json.dumps({"meta": meta, "commands": C}, indent=1) + "\n")
print(len(C), "commands")
