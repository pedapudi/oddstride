#!/usr/bin/env python3
"""Generate parts/head_cradle.json, parts/sensor_fascia.json, parts/lidar_puck.json."""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]

def P(name, expr): return {"command": "parameters.add", "params": {"name": name, "expression": expr}}
def C(cmd, **p): return {"command": cmd, "params": p}

# ---------- shared head interface (part-local; should move to params.json) ----------
head_if = [
    P("hd_lx", "165 mm"),             # lidar axis X
    P("hd_lz", "100 mm"),             # lidar base (seat-ring top) Z
    P("hd_fx", "hip_px + 50.1 mm"),   # fascia back face X (272): 4.1 mm ahead of thigh heads (hip_px + 46)
    P("hd_sz", "28 mm"),              # fascia screw Z (+-), at Y 0
]

# ---------------- cradle ----------------
cr = head_if + [
    P("hd_ring_t", "7 mm"), P("hd_ring_ro", "48 mm"), P("hd_ring_ri", "34 mm"), P("hd_lh_r", "41 mm"),
    P("hd_web", "20 mm"),
    P("hd_foot_x0", "146 mm"), P("hd_foot_hy", "36 mm"), P("hd_foot_t", "9.2 mm"),
    P("hd_root_x", "160 mm"), P("hd_root_y", "28 mm"), P("hd_cb_d", "8.5 mm"), P("hd_cb_depth", "4.4 mm"),
    P("hd_leg_t", "14 mm"), P("hd_leg_x0", "hd_fx - hd_leg_t"), P("hd_leg_zb", "-35 mm"), P("hd_fil", "8 mm"),
    P("hd_top_fz", "62 mm"), P("hd_rnd", "12 mm"),
    P("hd_g_x", "209 mm"), P("hd_g_z", "hd_lz - hd_ring_t"),
    P("hd_rear_x", "128 mm"), P("hd_rear_z", "56 mm"),
    P("hd_rdx", "hd_fx - hd_g_x"), P("hd_rdz", "hd_g_z - hd_top_fz"),
    P("hd_rL", "sqrt(hd_rdx^2 + hd_rdz^2)"),
    P("hd_rt", "hd_rnd*(hd_rL - hd_rdz)/hd_rdx"),
    P("hd_nut_af", "7.2 mm"), P("hd_nut_d", "4 mm"),
    # profile in XZ: sketch (x, y) = (X, -Z)
    C("sketch.create", plane="XZ", name="SpineProfile"),
    C("sketch.line", points=[["hd_foot_x0", "-pad_z1"], ["hd_leg_x0 - hd_fil", "-pad_z1"]]),
    C("sketch.arc.center_point", center=["hd_leg_x0 - hd_fil", "hd_fil - pad_z1"], start="l1.end",
      end=["hd_leg_x0", "hd_fil - pad_z1"], clockwise=False),
    C("sketch.line", points=["a1.end", ["hd_leg_x0", "-hd_leg_zb"], ["hd_fx", "-hd_leg_zb"],
                             ["hd_fx", "hd_rt - hd_top_fz"]]),
    C("sketch.arc.center_point", center=["hd_fx - hd_rnd", "hd_rt - hd_top_fz"], start="l4.end",
      end=["hd_fx - hd_rt*hd_rdx/hd_rL", "-(hd_top_fz + hd_rt*hd_rdz/hd_rL)"], clockwise=True),
    C("sketch.line", points=["a2.end", ["hd_g_x", "-hd_g_z"], ["hd_rear_x", "-hd_g_z"],
                             ["hd_foot_x0", "-hd_rear_z"], "l1.start"]),
    C("sketch.finish"),
    C("solid.extrude", distance="hd_web", direction="symmetric", operation="new",
      body_name="HeadCradle", name="Spine"),
    C("solid.box", length="pad_x1 - hd_foot_x0", width="2*hd_foot_hy", height="hd_foot_t",
      center=["(hd_foot_x0 + pad_x1)/2", 0, "pad_z1 + hd_foot_t/2"], operation="join", name="RootFoot"),
    C("sketch.create", plane="XY", offset="hd_g_z", name="SeatRingSketch"),
    C("sketch.circle.center", center=["hd_lx", "0 mm"], radius="hd_ring_ro"),
    C("sketch.circle.center", center=["hd_lx", "0 mm"], radius="hd_ring_ri"),
    C("sketch.finish"),
    C("solid.extrude", distance="hd_ring_t", operation="join", name="SeatRing"),
    # root screws: M4 clearance + 8.5 x 4.4 counterbore from +Z
    C("solid.cylinder", diameter="m4_clear", height="hd_foot_t + 2 mm",
      base=["hd_root_x", "hd_root_y", "pad_z1 - 1 mm"], axis="Z", operation="cut", name="RootHole"),
    C("solid.cylinder", diameter="hd_cb_d", height="hd_cb_depth + 1 mm",
      base=["hd_root_x", "hd_root_y", "pad_z1 + hd_foot_t - hd_cb_depth"], axis="Z", operation="cut",
      name="RootCbore"),
    C("solid.pattern.rectangular", features=["RootHole", "RootCbore"], dir1=[0, -1, 0], count1=2,
      spacing1="2*hd_root_y", name="RootHoles"),
    # lidar M3 x 8 from below: 3.4 through + 6.5 x 3.4 counterbore in the ring underside
    C("solid.cylinder", diameter="m3_clear", height="hd_ring_t + 2 mm",
      base=["hd_lx + hd_lh_r*cos(45 deg)", "hd_lh_r*sin(45 deg)", "hd_g_z - 1 mm"], axis="Z",
      operation="cut", name="LidarHole"),
    C("solid.cylinder", diameter="6.5 mm", height="3.4 mm + 1 mm",
      base=["hd_lx + hd_lh_r*cos(45 deg)", "hd_lh_r*sin(45 deg)", "hd_g_z - 1 mm"], axis="Z",
      operation="cut", name="LidarCbore"),
    C("solid.pattern.circular", features=["LidarHole", "LidarCbore"],
      axis={"origin": ["hd_lx", 0, 0], "dir": [0, 0, 1]}, count=4, name="LidarHoles"),
    # fascia screws: M4 clearance along X through the leg, hex nut pockets from the leg back face
    C("solid.cylinder", diameter="m4_clear", height="hd_leg_t + 2 mm",
      base=["hd_leg_x0 - 1 mm", 0, "hd_sz"], axis="X", operation="cut", name="FasciaHoleT"),
    C("solid.cylinder", diameter="m4_clear", height="hd_leg_t + 2 mm",
      base=["hd_leg_x0 - 1 mm", 0, "-hd_sz"], axis="X", operation="cut", name="FasciaHoleB"),
    C("sketch.create", plane="YZ", offset="hd_leg_x0", name="NutPockets"),
    C("sketch.polygon.circumscribed", center=[0, 28], radius="hd_nut_af/2", sides=6, angle=90),
    C("sketch.polygon.circumscribed", center=[0, -28], radius="hd_nut_af/2", sides=6, angle=90),
    C("sketch.finish"),
    C("solid.extrude", distance="hd_nut_d", operation="cut", name="NutPocket"),
    C("solid.fillet", edges=[[175.5, 10, 47.4], [175.5, -10, 47.4]], radius=3, name="FootWebR3"),
    C("solid.fillet", edges=[[258, 10, -10], [258, -10, -10]], radius=4, name="LegBackR4"),
    C("material.assign", bodies=["HeadCradle"], material="PLA"),
    C("appearance.assign", bodies=["HeadCradle"], color="#e9e2d0"),
]
cradle = {"meta": {
    "bodies": ["HeadCradle"], "mirror_y": False,
    "material": "PETG-CF (modelled as PLA), printed",
    "process": "FDM, printed on its side (Y vertical) so the spine's XZ profile lies in the layers; supports under the lower half of the seat ring and root foot. CNC variant from 112 x 96 x 135 block.",
    "setups": "+Y and -Y: spine profile (end mill along Y, R8 inner fillet, R12 round), ring and foot side faces, ring underside and foot top beside the spine. +Z: ring top and bore, root counterbores 8.5 x 4.4 and 4.5 drills, lidar 3.4 drills, foot/spine R3 corners. -Z: lidar counterbores 6.5 x 3.4 in the ring underside (open below at |Y| 29), foot underside. -X: nut pockets 7.2 AF x 4 and 4.5 drills in the leg back face."},
    "commands": cr}

# ---------------- fascia + bezel + camera stand-ins ----------------
fs = head_if + [
    P("fs_t", "10 mm"), P("fs_hw", "100 mm"), P("fs_hh", "35 mm"), P("fs_r", "14 mm"), P("fs_crown", "2 mm"),
    P("fs_R", "(fs_hh^2 + fs_crown^2)/(2*fs_crown)"),
    P("fs_xe", "hd_fx + fs_t - fs_R + sqrt(fs_R^2 - (fs_hh + 2 mm)^2)"),
    P("bz_hw", "89 mm"), P("bz_hh", "20 mm"), P("bz_r", "8 mm"), P("bz_t", "5 mm"), P("bz_gap", "0.2 mm"),
    P("wn_hw", "84 mm"), P("wn_hh", "16 mm"), P("wn_r", "6 mm"),
    P("cam_y", "60 mm"), P("cam_d", "22 mm"),
    P("fs_cb_x", "hd_fx + fs_t - (fs_R - sqrt(fs_R^2 - hd_sz^2)) - 4.4 mm"),
    C("sketch.create", plane="YZ", offset="hd_fx", name="FasciaOutline"),
    C("sketch.rectangle.rounded", p0=["-fs_hw", "-fs_hh"], p1=["fs_hw", "fs_hh"], radius="fs_r"),
    C("sketch.finish"),
    C("solid.extrude", distance="fs_t", operation="new", body_name="SensorFascia", name="FasciaPlate"),
    # vertical crown: cut everything in front of an arc through the centre front and the edges
    C("sketch.create", plane="XZ", name="CrownSketch"),
    C("sketch.arc.center_point", center=["hd_fx + fs_t - fs_R", "0 mm"], start=["fs_xe", "-(fs_hh + 2 mm)"],
      end=["fs_xe", "fs_hh + 2 mm"], clockwise=False),
    C("sketch.line", points=["a1.end", ["hd_fx + fs_t + 10 mm", "fs_hh + 2 mm"],
                             ["hd_fx + fs_t + 10 mm", "-(fs_hh + 2 mm)"], "a1.start"]),
    C("sketch.finish"),
    C("solid.extrude", distance="2*fs_hw + 20 mm", direction="symmetric", operation="cut",
      targets=["SensorFascia"], name="Crown"),
    C("sketch.create", plane="YZ", offset="hd_fx", name="BezelPocketSketch"),
    C("sketch.rectangle.rounded", p0=["-(bz_hw + bz_gap)", "-(bz_hh + bz_gap)"],
      p1=["bz_hw + bz_gap", "bz_hh + bz_gap"], radius="bz_r + bz_gap"),
    C("sketch.finish"),
    C("solid.extrude", distance="bz_t", operation="cut", targets=["SensorFascia"], name="BezelPocket"),
    C("sketch.create", plane="YZ", offset="hd_fx", name="WindowSketch"),
    C("sketch.rectangle.rounded", p0=["-wn_hw", "-wn_hh"], p1=["wn_hw", "wn_hh"], radius="wn_r"),
    C("sketch.finish"),
    C("solid.extrude", distance="fs_t + 2 mm", operation="cut", targets=["SensorFascia"], name="Window"),
    C("solid.cylinder", diameter="m4_clear", height="fs_t + 4 mm", base=["hd_fx - 1 mm", 0, "hd_sz"],
      axis="X", operation="cut", targets=["SensorFascia"], name="FsHole"),
    C("solid.cylinder", diameter="8.5 mm", height="10 mm", base=["fs_cb_x", 0, "hd_sz"],
      axis="X", operation="cut", targets=["SensorFascia"], name="FsCbore"),
    C("solid.pattern.rectangular", features=["FsHole", "FsCbore"], dir1=[0, 0, -1], count1=2,
      spacing1="2*hd_sz", name="FsHoles"),
    # straight 3 mm key ports to the hip M4 x 40 heads (Y +-15, Z +-25)
    C("solid.cylinder", diameter="5 mm", height="fs_t + 4 mm", base=["hd_fx - 1 mm", "ear_y + roll_y", "ear_z"],
      axis="X", operation="cut", targets=["SensorFascia"], name="KeyPort"),
    C("solid.pattern.rectangular", features=["KeyPort"], dir1=[0, -1, 0], count1=2,
      spacing1="2*(ear_y + roll_y)", dir2=[0, 0, -1], count2=2, spacing2="2*ear_z", name="KeyPorts"),
    # bezel insert, seated in the back pocket, clamped between the window lip and the cradle leg
    C("sketch.create", plane="YZ", offset="hd_fx", name="BezelSketch"),
    C("sketch.rectangle.rounded", p0=["-bz_hw", "-bz_hh"], p1=["bz_hw", "bz_hh"], radius="bz_r"),
    C("sketch.circle.center", center=["cam_y", "0 mm"], diameter="cam_d + 0.4 mm"),
    C("sketch.circle.center", center=["-cam_y", "0 mm"], diameter="cam_d + 0.4 mm"),
    C("sketch.circle.center", center=["0 mm", "0 mm"], diameter="8.4 mm"),
    C("sketch.finish"),
    C("solid.extrude", distance="bz_t", operation="new", body_name="SensorBezel", name="Bezel"),
    C("solid.cylinder", diameter="cam_d", height="4.5 mm", base=["hd_fx", "cam_y", 0], axis="X",
      operation="new", body_name="CamL", name="CamLBarrel"),
    C("solid.cylinder", diameter="cam_d", height="4.5 mm", base=["hd_fx", "-cam_y", 0], axis="X",
      operation="new", body_name="CamR", name="CamRBarrel"),
    C("solid.cylinder", diameter="8 mm", height="4 mm", base=["hd_fx + 0.5 mm", 0, 0], axis="X",
      operation="new", body_name="CamCentre", name="CentreSensor"),
    C("material.assign", bodies=["SensorFascia", "SensorBezel"], material="PLA"),
    C("appearance.assign", bodies=["SensorFascia"], color="#e9e2d0"),
    C("appearance.assign", bodies=["SensorBezel"], color="#12201f"),
    C("appearance.assign", bodies=["CamL", "CamR", "CamCentre"], color="#111111"),
]
fascia = {"meta": {
    "bodies": ["SensorFascia", "SensorBezel", "CamL", "CamR", "CamCentre"], "mirror_y": False,
    "material": "PETG-CF (modelled as PLA), printed; cameras are stand-ins",
    "process": "FDM: fascia printed back face (X 272) down, window lip bridges 5-6 mm; bezel printed flat.",
    "setups": "Fascia: -X: back pocket 178.4 x 44.4 x 5 (R8.2), window profile through, 4.5 drills. +X: crown (ball/flat end mill along X, or along Y as a 2D profile), counterbores 8.5 to X 276.3. Bezel: one 2D profile along X (outline R8, 3 holes)."},
    "commands": fs}

# ---------------- lidar stand-in ----------------
ld = [P("hd_lx", "165 mm"), P("hd_lz", "100 mm"), P("ld_lh_r", "41 mm"),
    C("solid.cylinder", radius="45 mm", height="8 mm", base=["hd_lx", 0, "hd_lz"], axis="Z",
      operation="new", body_name="LidarPuck", name="LidarBase"),
    C("solid.cylinder", radius="38 mm", height="40 mm", base=["hd_lx", 0, "hd_lz + 8 mm"], axis="Z",
      operation="join", name="LidarHead"),
    C("solid.cylinder", diameter="2.5 mm", height="6 mm",
      base=["hd_lx + ld_lh_r*cos(45 deg)", "ld_lh_r*sin(45 deg)", "hd_lz"], axis="Z",
      operation="cut", name="LidarTap"),
    C("solid.pattern.circular", features=["LidarTap"], axis={"origin": ["hd_lx", 0, 0], "dir": [0, 0, 1]},
      count=4, name="LidarTaps"),
    C("material.assign", bodies=["LidarPuck"], material="Aluminum"),
    C("appearance.assign", bodies=["LidarPuck"], color="#8a8d90"),
]
lidar = {"meta": {"bodies": ["LidarPuck"], "mirror_y": False,
    "material": "stand-in envelope (purchased lidar)", "process": "purchased",
    "setups": "n/a (purchased). 4 x M3 tapped 2.5 x 6 on r 41 in the base underside (stand-in pattern)."},
    "commands": ld}

for name, d in [("head_cradle", cradle), ("sensor_fascia", fascia), ("lidar_puck", lidar)]:
    (ROOT / "parts" / f"{name}.json").write_text(json.dumps(d, indent=1) + "\n")
    print("wrote", name)
