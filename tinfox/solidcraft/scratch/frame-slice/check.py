#!/usr/bin/env python3
"""Check straight access volumes on the proposal without changing shared CAD."""
import json
import subprocess

from model import CAD, FRAME_REVISION, PLUGS, POCKET_Z, ROOT, SC, bare_frame, baseline_parts, build, c, box, insert, sculpt_profiles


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
                      base=[sx*189.8, sy*15, z], diameter=3.5, height=80, axis=d),
                    c("solid.cylinder", body_name=f"Head{tag}", name=f"Head{tag}",
                      base=[sx*189.8, sy*15, z], diameter=7, height=30, axis=d),
                ]
                pairs += [[probe + tag, other] for probe in ("Driver", "Head") for other in body_obstacles]
                pairs += [[probe + tag, "RollHousing (5)"] for probe in ("Driver", "Head")]
    design = build("ToolAudit", commands, CAD / "Service.sc")
    result = inspect(design, "inspect.clearance", dict(pairs=pairs, min_volume=0.01))
    return summarize(result)


def verify_limb_path():
    # The initial 1.5 mm step frees the sleeve locating seats. Compare the
    # sideways travel with the new pockets and the retained tunnel geometry.
    design = build("LimbTravel", [
        insert(CAD / "FrontRightLeg.sc", "TravelLimb", (1.5, 0, 0)),
        insert(CAD / f"{FRAME_REVISION}_wall_front.sc", "FrontWall"),
        insert(CAD / f"{FRAME_REVISION}_stop.sc", "FrontStop"),
        insert(CAD / f"{FRAME_REVISION}_spine.sc", "Spine"),
        insert(CAD / f"{FRAME_REVISION}_floor.sc", "Floor"),
        insert(CAD / f"{FRAME_REVISION}_deck.sc", "Deck"),
    ], CAD / "Pocket.sc")
    items = inspect(design, "inspect.measure", {"names_only": True})["bodies"]
    pockets = [item["name"] for item in items if item["name"].startswith(("Power", "CAN", "Cover"))]
    result = inspect(design, "inspect.sweep_clearance",
                     {"occurrence": "TravelLimb:1", "direction": [0, -1, 0],
                      "from": 0, "to": 100, "step": 2, "clearance": .01,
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


if __name__ == "__main__":
    print(json.dumps({"pocket": verify_pocket(), "tools": verify_hip_tool(),
                      "limb": verify_limb_path(), "installed": verify_installed_frame(),
                      "stop_range": verify_roll_stop()}, indent=2))
