"""Native standing assembly and cutaway for the anchor-defined harness."""
import argparse
from dataclasses import replace
import json
import math
import time

from PIL import Image, ImageDraw, ImageFont
import numpy as np

from port_layout import DIR, LEGS, MATE_THICKNESS, MATE_WIDTH, ROLE, ROOT, STOCK_KNEE_PORTS, VENDOR, cmd, ins, layout, make, placed_frame, read, study
from bundles import sampled_commands
from fixed_design import fixed_design
from segment_check import installed_segments, poses
from segment_model import flex_segments, plug_depth, pull_eye, static_segments
from port_routes import frontrear


def plug_commands(label,motion_rev=False):
    _, lower = frontrear(label)
    for i, p in enumerate(layout()[label][3], 1):
        name = f"{label}Plug{i}"
        is_lower = f"Mate{label}{i}" == lower
        if label.endswith("Knee") and not is_lower:
            continue
        depth = plug_depth(label[:2], label[2:], is_lower,motion_rev)
        yield cmd("sketch.create", name=name+"Profile",
                  plane=dict(origin=p.mouth.tolist(), x_dir=p.tangent.tolist(), y_dir=p.axial.tolist()))
        yield cmd("sketch.rectangle.rounded", p0=[-MATE_WIDTH/2,-MATE_THICKNESS/2],
                  p1=[MATE_WIDTH/2,MATE_THICKNESS/2], radius=.6)
        yield cmd("sketch.finish")
        yield cmd("solid.extrude", distance=depth, body_name=name, operation="new")
        if motion_rev and label=="FRHip" and is_lower:
            start,stop,width,thickness=pull_eye()
            normal=np.cross(p.tangent,p.outward)
            origin=p.mouth-thickness/2*normal
            yield cmd("sketch.create",name="FrontRightPullEyeProfile",
                      plane=dict(origin=origin.tolist(),x_dir=p.tangent.tolist(),y_dir=p.outward.tolist()))
            yield cmd("sketch.rectangle.rounded",p0=[-width/2,start],p1=[width/2,stop],radius=1.)
            yield cmd("sketch.circle.center",center=[0.,stop-2.4],radius=1.2)
            yield cmd("sketch.finish")
            yield cmd("solid.extrude",distance=thickness,body_name="FrontRightPullEye",operation="new")
            yield cmd("solid.combine",target=name,tools=["FrontRightPullEye"],operation="join")
        yield from study.paint(name, "#303c3e", "PLA")


def cable_commands(segment):
    if segment.frame == "pitch":
        return sampled_commands(segment.name, segment.leg, segment.envelope_diameter, segment.sections)
    tail = replace(segment.tail(),diameter=segment.envelope_diameter)
    if not any(hasattr(s, "radius_2d") for s in segment.sections):
        return tail.commands()
    # Sweep individual analytical sections. The native kernel can reject
    # an interpolating spline through a cylindrical elbow and its lead-in.
    commands = []
    for i, section in enumerate(segment.sections):
        name = f"{segment.name}Span{i}"
        if hasattr(section, "radius_2d"):
            try_steps = max(2, math.ceil(section.length / 3.))
            points = section.sample(try_steps)
            for j, span in enumerate(zip(points, points[1:])):
                commands.extend(replace(tail, name=f"{name}_{j}", sections=(span,)).commands())
        else:
            commands.extend(replace(tail, name=name, sections=(section,)).commands())
    return commands


def snapshot(assembly, name, camera, width, height):
    study.run("port_harness/" + name, "snapshot", "--in", DIR / (assembly + ".sc"),
              "--out", DIR / (name + ".png"), "--width", width, "--height", height,
              "--no-grid", "--no-axes", "--quality", "normal", "--camera", json.dumps(camera))


def model(motion_rev=False, release=False):
    from mechanical_release import integrated_skins, release_pan
    prefix="Release" if release else "Anchor" if motion_rev=="anchors" else "Motion" if motion_rev else "Segment"
    integrated=release and integrated_skins()
    study.ENV["TINFOX_ASM_TAG"] = "harness_"+prefix.lower()
    kin, references, _ = installed_segments()
    name, q = next(poses(kin, references, False))
    assert name == "Stand0"
    stationary = kin.deltas(q)
    from verify import frame_id
    by_leg = {leg: [] for leg in LEGS}
    for segment in static_segments(kin,motion_rev):
        occ = frame_id(kin, segment.leg, segment.frame)
        by_leg[segment.leg].append((occ, segment))
    for segment in flex_segments(kin, q, stationary,motion_rev):
        by_leg[segment.leg].append((0, segment))
    cables = []
    for leg, routes in by_leg.items():
        for occ in sorted({key for key, _ in routes}):
            group = f"{prefix}Routes{leg}{occ}"
            make(group, [c for key, s in routes if key == occ for c in cable_commands(s)])
            params = {"path": str(DIR / (group + ".sc")), "name": group}
            if occ:
                params["matrix"] = np.asarray(stationary[occ])[:3, :].ravel().tolist()
            cables.append((leg, cmd("component.insert_design", **params)))
    _, motors, _, _ = fixed_design()
    make(prefix+"Boots", [c for key, m in motors.items() for c in m.commands("Boot" + key)])
    make(prefix+"Plugs", [c for label in layout() for c in plug_commands(label,motion_rev)])
    replacements = {
        "CloseFixedOutlets": prefix+"Boots",
        "ClosePanLeadPass": "MotionPortPanClear" if motion_rev=="anchors" else prefix+"PortPanClear",
        "CloseUpperWithLink": "SegmentPortCrownClear",
        "CloseBayChannel": "SegmentPortBayClear",
        "MotorPlugs": prefix+"Plugs",
    }
    if release:
        replacements["ClosePanLeadPass"]=release_pan()
        replacements["CloseUpperWithLink"]="ReleaseRightGlandSkin" if integrated else "ReleaseCrown"
        if integrated:
            replacements["CloseAccessDoor"]="ReleaseLeftGlandSkin"
        else:
            replacements["CloseSplitSeals"]="AnchorGlands"
        for leg in LEGS:
            group,motor,source=ROLE["Knee"]
            recipe=read(ROOT/"assemblies"/(source+("_R" if leg.endswith("R") else "")+".json"))
            _,r,location,_=layout()[leg+"Knee"]
            mount=np.linalg.inv(placed_frame(leg,"Knee"))@np.vstack((np.column_stack((r,location)),[0.,0.,0.,1.]))
            for command in recipe:
                if command["params"].get("name")==motor:
                    command["params"].update(path=str(VENDOR),matrix=mount[:3,:].ravel().tolist())
            name="Release"+leg+"KneeModule"
            make(name,recipe)
            replacements[leg+"_"+group]=name
    seals = []
    for leg in LEGS:
        for side in ("Top", "Bottom"):
            name = leg + side
            candidates = [DIR / (stem + ".sc") for stem in (
                "Segment" + name + "GlandClear", name + "GlandClear", name + "Gland")]
            if motion_rev=="anchors" and (DIR/("Anchor"+name+"GlandClear.stl")).is_file():
                candidates.insert(0,DIR/("Anchor"+name+"GlandClear.sc"))
            candidates.append(DIR.parent / ("CloseSeal" + name + ".sc"))
            source = next(p for p in candidates
                          if p.is_file() and (not p.stem.startswith("Segment") or p.with_suffix(".stl").is_file()))
            seals.append(ins(source, name))
    if not release:
        make(prefix+"Glands", seals)
        replacements["CloseSplitSeals"] = prefix+"Glands"
    for view in ("Installed", "Cutaway"):
        recipe = []
        for command in read(DIR / (view + ".json")):
            label = command["params"].get("name")
            if label in ("MotorTails", "MovingBows"):
                continue
            if integrated and label=="CloseSplitSeals":
                continue
            if label in replacements:
                stem = replacements[label]
                source = DIR / (stem + ".sc")
                if source.is_file() and (not stem.endswith("Clear") or source.with_suffix(".stl").is_file()):
                    targets = {"ClosePanLeadPass": ("Motion" if motion_rev=="anchors" else prefix)+"MachinedPan",
                               "CloseUpperWithLink": "CrownWithTail",
                               "CloseBayChannel": "PrintBay"}
                    if view == "Cutaway" and label in targets:
                        cut = prefix+"Image" + label
                        make(cut, [study.box(prefix+"Cutaway", [-190,-150,-83], [150,-2,130],
                                             "cut", targets[label])], source)
                        source = DIR / (cut + ".sc")
                    command["params"]["path"] = str(source)
            recipe.append(command)
        make(prefix + view, recipe + [insert for _, insert in cables])
    focus_leg="FR" if motion_rev else "FL"
    focus = [insert for leg, insert in cables if leg == focus_leg]
    for role in ROLE:
        _, r, t, _ = layout()[focus_leg + role]
        focus.append(cmd("component.insert_design", path=str(VENDOR), name=focus_leg + role,
                         matrix=np.column_stack((r, t)).ravel().tolist()))
        focus.extend(plug_commands(focus_leg+role,motion_rev))
    make(prefix+"PortDetail", focus)


def render(motion_rev=False, release=False):
    prefix="Release" if release else "Anchor" if motion_rev=="anchors" else "Motion" if motion_rev else "Segment"
    snapshot(prefix+"Cutaway", prefix+"HarnessView",
             dict(target=[-2, 0, -13], distance=1580, yaw=.55, pitch=.67, fov=.435), 1400, 820)
    detail=(dict(target=[168, -61, -17], distance=465, yaw=.85, pitch=-.56, fov=.50)
            if motion_rev else dict(target=[168, 61, -17], distance=465, yaw=-.85, pitch=-.56, fov=.50))
    snapshot(prefix+"PortDetail", prefix+"DetailView", detail, 720, 600)
    canvas = Image.new("RGB", (1650, 800), "#f1f5f4")
    draw = ImageDraw.Draw(canvas)
    face = lambda size: ImageFont.truetype("DejaVuSans.ttf", size)
    draw.text((24, 13), "Chassis D motor harness", font=ImageFont.truetype("DejaVuSans-Bold.ttf", 28), fill="#24363b")
    caption=("Standing cutaway · Recessed raceways and motor exits" if motion_rev
             else "Standing cutaway · Bundles between shared anchors")
    draw.text((25, 51), caption, font=face(18), fill="#435c62")
    with Image.open(DIR / (prefix+"HarnessView.png")) as img:
        canvas.paste(img.crop((205, 74, 1160, 820)).resize((930, 726)), (0, 74))
    with Image.open(DIR / (prefix+"DetailView.png")) as img:
        canvas.paste(img, (930, 134))
    draw.text((954, 91), "Front-right motor ports" if motion_rev else "Front-left motor ports", font=face(23), fill="#24363b")
    draw.text((954, 750), "Roll and pitch bundles with their connector breakouts", font=face(17), fill="#435c62")
    dest = ROOT / "renders/chassisD_harness.png"
    if dest.exists():
        archive = DIR / "superseded" / str(time.time_ns())
        archive.mkdir(parents=True)
        dest.rename(archive / dest.name)
    canvas.save(dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--render-only", action="store_true")
    parser.add_argument("--motion", action="store_true")
    parser.add_argument("--anchors", action="store_true")
    parser.add_argument("--release", action="store_true")
    args=parser.parse_args()
    if args.release and not STOCK_KNEE_PORTS:
        parser.error("--release requires the stock-knee port layout")
    revision="anchors" if args.anchors or args.release else args.motion
    if not args.render_only:
        model(revision,args.release)
    render(revision,args.release)
