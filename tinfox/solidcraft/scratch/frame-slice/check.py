#!/usr/bin/env python3
"""Check straight access volumes on the proposal without changing shared CAD."""
import json
import subprocess

from model import (CAD, FRAME_REVISION, PLUGS, POCKET_Z, RELEASE_MM, ROOT, SC,
                   CRADLE_SCREW_D, CRADLE_SCREW_L, CRADLE_WASHER_OD, CRADLE_WASHER_T,
                   bare_frame, baseline_parts, build, c, box, insert, sculpt_profiles)


def inspect(design, command, params):
    output = subprocess.check_output(
        [str(SC), "exec", "--in", str(design), command, json.dumps(params)], cwd=ROOT, text=True)
    return json.loads(output)


def verify_pocket():
    commands = []
    pairs = []
    pocket_obstacles = ["Belly", "BreakoutFront", "BreakoutRear", "PDN2", "Core", "BellyFan",
                        "Pdn2Booster", "Lid", "Nose", "Dock", "TunnelFront", "TunnelRear", "Floor", "Deck"]
    for sx in (-1, 1):
        for sy in (-1, 1):
            site = f"{sx:+d}{sy:+d}"
            installed = [f"{tag}_{site}_{end}" for tag in ("Power1", "Power2", "Power3", "CAN")
                         for end in ("socket", "plug")]
            for i, (x, width, thick, length) in enumerate(PLUGS, 1):
                name = f"PullGauge_{site}_{i}"
                # A mated pair slides from |Y|=63 to 84. Include 0.25 mm clearance on each side.
                commands += box(name, sx*x, sy*73.5, POCKET_Z, width+.5, 21+thick+.5, length+.5, "#eeaa65")
                pairs += [[name, other] for other in pocket_obstacles]
                own_pair = installed[(i-1)*2:i*2]
                pairs += [[name, other] for other in installed if other not in own_pair]
    # The four covers have to come off before these paths exist.
    commands += [insert(CAD / f"{FRAME_REVISION}_floor.sc", "AuditFloor"),
                 insert(CAD / f"{FRAME_REVISION}_deck.sc", "AuditDeck")]
    design = build("PocketAudit", commands, CAD / "Pocket.sc")
    result = inspect(design, "inspect.clearance", dict(pairs=pairs, min_volume=0.01))
    return summarize(result)


def summarize(result):
    return {key: result[key] for key in ("bodies", "pairs_checked", "pairs_pruned", "overlaps", "unchecked")}


def verify_hip_tool():
    commands = []
    body_obstacles = ["Stop", "Stop (2)", "Brow", "Nose", "Dock", "Lid", "TunnelFront", "TunnelRear",
                      "Wall", "Wall (2)", "RollHousing", "RollHousing (2)", "RollHousing (3)", "RollHousing (4)",
                      "Carrier", "RollRetainer", "RollRetainer (2)", "RollRetainer (3)", "RollRetainer (4)"]
    pairs = []
    # Replace the exploded front-right housing by the installed full leg.
    commands += [insert(CAD / "FrontRightLeg.sc", "FR installed")]
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (-25, 25):
                tag = f"{sx:+d}{sy:+d}_{z:+d}"
                d = [sx, 0, 0]
                commands += [
                    c("solid.cylinder", body_name=f"Driver{tag}", name=f"Driver{tag}",
                      base=[sx*189.8, sy*15, z], diameter=4.7, height=80, axis=d),
                    c("solid.cylinder", body_name=f"Head{tag}", name=f"Head{tag}",
                      base=[sx*189.8, sy*15, z], diameter=CRADLE_WASHER_OD, height=30, axis=d),
                ]
                pairs += [[probe + tag, other] for probe in ("Driver", "Head") for other in body_obstacles]
                pairs += [[probe + tag, "RollHousing (5)"] for probe in ("Driver", "Head")]
    design = build("ToolAudit", commands, CAD / "Service.sc")
    result = inspect(design, "inspect.clearance", dict(pairs=pairs, min_volume=0.01))
    return summarize(result)


def verify_limb_path(axial=False):
    # Unseat the ear keys along X before moving the complete limb sideways.
    design = build("LimbAxialRelease" if axial else "LimbTravel", [
        insert(CAD / "FrontRightLeg.sc", "TravelLimb", (0 if axial else RELEASE_MM, 0, 0)),
        insert(CAD / f"{FRAME_REVISION}_wall_front.sc", "FrontWall"),
        insert(CAD / f"{FRAME_REVISION}_stop.sc", "FrontStop"),
        insert(CAD / f"{FRAME_REVISION}_spine.sc", "Spine"),
        insert(CAD / f"{FRAME_REVISION}_floor.sc", "Floor"),
        insert(CAD / f"{FRAME_REVISION}_deck.sc", "Deck"),
    ], CAD / "Pocket.sc")
    items = inspect(design, "inspect.measure", {"names_only": True})["bodies"]
    pockets = [item["name"] for item in items if item["name"].startswith(("Power", "CAN", "Cover"))]
    result = inspect(design, "inspect.sweep_clearance",
                     {"occurrence": "TravelLimb:1", "direction": [1,0,0] if axial else [0,-1,0],
                      "from": .02 if axial else 0, "to": RELEASE_MM if axial else 100,
                      "step": .5 if axial else 2, "clearance": .01,
                      "against": pockets + ["Belly", "TunnelFront", "Wall", "Stop", "Spine", "Floor", "Deck"]})
    return {key: result[key] for key in ("steps", "pairs_tested", "pairs_culled", "pairs")}


def verify_installed_frame():
    envelope = ("Belly", "Lid", "Nose", "Dock", "Brow", "TTrack", "TTrack (2)",
                "TunnelFront", "TunnelRear", "Pack", "Pack (2)", "RubberBase", "RubberBase (2)",
                "Pdn2Carrier", "Pdn2Standoffs", "Core", "CoreSink", "Logic", "LogicSink",
                "PDN2", "BellyFan", "Pdn2Booster", "LogicSinkFan", "BreakoutFront", "BreakoutRear")
    structure = ("Wall", "Wall (2)", "Floor", "Deck", "Spine", "Stop", "Stop (2)")
    pairs = [[part, neighbor] for part in structure for neighbor in envelope]
    pairs += [[a, b] for i, a in enumerate(structure) for b in structure[i+1:]]
    result = {}
    sculpted = {part: CAD / f"{FRAME_REVISION}_{part}.sc" for part in sculpt_profiles.PARTS}
    for variant, parts in ((FRAME_REVISION, sculpted), ("Edge", baseline_parts())):
        design = build(f"{variant}PackageAudit", bare_frame(parts), CAD / "Pocket.sc")
        result[variant] = summarize(inspect(design, "inspect.clearance",
                                            dict(pairs=pairs, min_volume=.02)))
    return result


def verify_spine_brow():
    result = inspect(CAD/f"{FRAME_REVISION}PackageAudit.sc", "inspect.clearance",
                     {"pairs": [["Spine", "Brow"]], "clearance": 4, "min_volume": .001})
    return summarize(result) | {"near": result["near"]}


def verify_cradle_tips():
    commands = []
    pairs = []
    obstacles = ("TunnelFront", "TunnelRear", "Belly", "BreakoutFront", "BreakoutRear",
                 "PDN2", "Core", "Logic", "Deck", "Floor", "Spine")
    for sx,part in ((-1,"wall_rear"),(1,"wall_front")):
        wall_inner = 173.8-sculpt_profiles.WALL_THICKNESS[part]
        screw_tip = 173.8+16+CRADLE_WASHER_T-CRADLE_SCREW_L
        for sy in (-1,1):
            for z in (-25,25):
                name = f"CradleTip_{sx:+d}{sy:+d}_{z:+d}"
                commands.append(c("solid.cylinder", body_name=name, name=name,
                                  base=[sx*wall_inner,sy*15,z], axis=[-sx,0,0],
                                  diameter=CRADLE_SCREW_D, height=wall_inner-screw_tip))
                pairs.extend([name,neighbor] for neighbor in obstacles)
    design = build("CradleTipAudit",commands,CAD/f"{FRAME_REVISION}PackageAudit.sc")
    result = inspect(design,"inspect.clearance",{"pairs":pairs,"min_volume":.001,"clearance":2})
    return summarize(result) | {"near":result["near"]}


def verify_cradle_washers():
    seat_depth = .05
    results = {}
    for motor in ("RS02","RS06"):
        features = [insert(CAD/f"Pocket{motor}Housing.sc","Housing",(250.25,68,0))]
        pairs = []
        for i,z in enumerate((-25,25)):
            name = f"WasherSeat{i}"
            # Sample just inside the seating face using the minimum washer OD
            # and maximum ID. The overlapping volume measures supported area.
            features += [c("solid.cylinder",base=[189.8-seat_depth,15,z],diameter=14.57,
                           height=seat_depth,axis="X",body_name=name),
                         c("solid.cylinder",base=[189.74,15,z],diameter=5.48,height=.07,
                           axis="X",operation="cut",targets=[name])]
            pairs.append(["RollHousing",name])
        design = build(f"M5{motor}WasherAudit",features)
        result = inspect(design,"inspect.clearance",{"pairs":pairs,"min_volume":.0001})
        results[motor] = {"supported_area_mm2":[p['volume_mm3']/seat_depth for p in result['overlaps']],
                          "unchecked":result['unchecked']}
    return results


def verify_roll_stop():
    design = build("RollStopsAudit", [
        insert(CAD / f"{FRAME_REVISION}_wall_front.sc", "Front wall"),
        insert(CAD / f"{FRAME_REVISION}_stop.sc", "Front stop"),
    ], CAD / "FrontRightLeg.sc")
    result = inspect(design, "inspect.sweep_clearance",
                     {"occurrence": "FR_carrier:1", "joint": "FR_roll",
                      "from": -62, "to": 62, "step": 4, "clearance": .001,
                      "against": ["Wall", "Stop"]})
    return {key: result[key] for key in ("steps", "pairs_tested", "pairs_culled", "pairs")}


def verify_insets():
    results = {}
    for motor in ("RS02", "RS06"):
        design = build(f"{motor}InsetFit", [
            insert(CAD/f"{FRAME_REVISION}_wall_front.sc", "Wall"),
            insert(CAD/f"{FRAME_REVISION}_stop.sc", "Stop"),
            insert(CAD/f"Pocket{motor}Housing.sc", "Housing", (250.25,68,0)),
        ])
        results[motor] = summarize(inspect(design, "inspect.clearance", {
            "pairs": [["Wall","RollHousing"],["Stop","RollHousing"],["Wall","Stop"]],
            "min_volume": .001}))
    return results


if __name__ == "__main__":
    print(json.dumps({"pocket": verify_pocket(), "tools": verify_hip_tool(),
                      "release_mm": RELEASE_MM,
                      "limb": verify_limb_path(), "axial_release": verify_limb_path(axial=True),
                      "installed": verify_installed_frame(), "brow": verify_spine_brow(),
                      "cradle_tips": verify_cradle_tips(), "cradle_washers": verify_cradle_washers(),
                      "insets": verify_insets(),
                      "stop_range": verify_roll_stop()}, indent=2))
