#!/usr/bin/env python3
"""Exploded CAD views of one corner, with callouts added for the review."""
import json
import math
import subprocess

from PIL import Image, ImageDraw, ImageFont

from model import (BUILD, CAD, FRAME_REVISION, HERE, ROOT, SC, CRADLE_SCREW_D,
                   CRADLE_ROW, CRADLE_SEAT_X, CRADLE_SCREW_L, assembly, build, c,
                   housing_path, insert, wall_path)


def fastener(name, x, y, z, length, diameter=4, head=7):
    return [c("solid.cylinder", base=[x, y, z], axis="X", diameter=diameter, height=length, body_name=name),
            c("solid.cylinder", base=[x+length, y, z], axis="X", diameter=head, height=diameter,
              operation="join", targets=[name]),
            c("appearance.assign", bodies=[name], color="#d8a854")]


def cad_views():
    rx = assembly.rot("y", 90)
    motor = ROOT / "purchased/rs06_step.sc"
    stack = [
        insert(wall_path('wall_front'), "Front end wall", (-173.8, 0, 0)),
        insert(CAD / f"{FRAME_REVISION}_stop.sc", "Detached roll stop", (-225, -46, -32)),
        insert(motor, "Roll stator", (97, 68, 0), rx),
        insert(housing_path(), "Cradle", (221, 68, 0)),
        insert(BUILD / "brg_6810.sc", "Inner 6810", (190, 68, 0), rx),
        insert(BUILD / "brg_6810.sc", "Outer 6810", (218, 68, 0), rx),
        insert(BUILD / "roll_retainer.sc", "Roll retainer", (303, 68, 0)),
        insert(CAD / "JointCarrier.sc", "Carrier and journal", (363, 68, 0)),
    ]
    for z in (-25, 25):
        stack += fastener(f"Frame M{CRADLE_SCREW_D} {z:+}", CRADLE_SEAT_X-CRADLE_SCREW_L, CRADLE_ROW, z,
                          CRADLE_SCREW_L, CRADLE_SCREW_D, 10 if CRADLE_SCREW_D==6 else 8.5)
    phase = assembly.P["carrier_os_a"]
    for i in range(6):
        angle = phase+i*math.pi/3
        stack += fastener(f"Output M4 {i+1}", 263, 68+12*math.cos(angle), 12*math.sin(angle), 23)
    assembly.FRAME = "E"
    thigh = build("AttachmentThigh", assembly.group_thigh(1))
    pitch = [
        insert(CAD / "JointCarrier.sc", "Pitch cup"),
        insert(motor, "Hip-pitch motor", (0, assembly.YO-48, 0), assembly.rot("x", -90)),
        insert(thigh, "Thigh and knee", (0, assembly.YO+50, 0)),
    ]
    return build("AttachmentRoll", stack, render_only=True), build("AttachmentPitch", pitch)


def render(path, design, camera, width, height):
    subprocess.run([str(SC), "snapshot", "--in", str(design), "--out", str(path),
                    "--camera", json.dumps(camera), "--no-grid", "--no-axes",
                    "--width", str(width), "--height", str(height), "--quality", "normal"],
                   cwd=ROOT, check=True)


def raw_views():
    stack, pitch = cad_views()
    render(CAD/"AttachmentRoll.png", stack, dict(target=[191, 48, -1], yaw=-.44,
           pitch=.27, distance=817, fov=.35), 1560, 620)
    render(CAD/"AttachmentPitch.png", pitch, dict(target=[0, 24, -68], yaw=-.64,
           pitch=.16, distance=624, fov=.43), 720, 620)


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", size)


INK, FIXED, TURNING = "#172a3a", "#245c79", "#a34b24"


def marker(pen, n, at, targets=(), color=FIXED):
    for x, y in targets:
        pen.line((at, (x, y)), fill=color, width=2)
        pen.ellipse((x-4, y-4, x+4, y+4), fill=color, outline="white", width=1)
    x, y = at
    pen.ellipse((x-15, y-15, x+15, y+15), fill=color, outline="white", width=2)
    pen.text((x, y), str(n), font=font(17, True), fill="white", anchor="mm")


def compose():
    figure = Image.new("RGB", (1510, 1150), "#f2f5f8")
    pen = ImageDraw.Draw(figure)
    pen.text((56, 25), "How one limb attaches", font=font(44, True), fill=INK)
    pen.text((56, 84), "Front corner · Parts are spaced apart to show the two joints",
             font=font(23), fill=INK)
    top = Image.open(CAD/"AttachmentRoll.png").convert("RGB").crop((110, 82, 1365, 528))
    figure.paste(top, (125, 132))
    top_offset = (15, 50)
    anchors = (
        (1, (331, 131), ((354, 200),), FIXED),
        (2, (194, 422), ((254, 362),), FIXED),
        (3, (655, 115), ((702, 226), (668, 370)), FIXED),
        (4, (760, 426), ((750, 379),), FIXED),
        (5, (543, 125), ((554, 212),), FIXED),
        (5, (918, 146), ((920, 227),), FIXED),
        (6, (808, 151), ((800, 240), (855, 245)), FIXED),
        (7, (598, 410), ((625, 297),), TURNING),
        (7, (1149, 163), ((1032, 319), (960, 305)), TURNING),
    )
    def offset(point, shift):
        return (point[0]+shift[0], point[1]+shift[1])
    for n, at, targets, color in anchors:
        marker(pen, n, offset(at, top_offset), [offset(p, top_offset) for p in targets], color)
    # The two screws enter from outside, toward the wall on the left.
    from_x, to_x, y = 792, 710, 451
    pen.line((from_x,y,to_x,y), fill=FIXED, width=3)
    pen.polygon(((to_x,y),(to_x+12,y-6),(to_x+12,y+6)), fill=FIXED)

    box_x, box_y = 55, 610
    lower = Image.open(CAD/"AttachmentPitch.png").convert("RGB")
    lower = lower.resize((576,496), Image.Resampling.LANCZOS)
    figure.paste(lower, (box_x,box_y+38))
    pen.text((box_x,box_y), "Outboard of the roll joint", font=font(25, True), fill=INK)
    marker(pen, 8, (113, 701), ((175,734),(337,810)), TURNING)
    marker(pen, 9, (565, 1009), ((443,934),(422,1040)), TURNING)

    legend = (
        (1, FIXED, "End wall", "The two cradle screws thread into the wall."),
        (2, FIXED, "Roll stop · separate part", "Two other M4 screws hold it to the wall."),
        (3, FIXED, "Cradle with two keyed ears", "The ears seat in pockets and take sideways load."),
        (4, FIXED, f"Two M{CRADLE_SCREW_D} clamp screws", "They go through the ears toward the wall."),
        (5, FIXED, "Roll-motor stator and retainer", "The stator case stays still. The retainer holds the stack."),
        (6, FIXED, "Two 6810 bearings", "Outer rings stay in the cradle. Inner rings turn."),
        (7, TURNING, "Roll output and carrier journal", "Six M4 screws join the output disc to the journal."),
        (8, TURNING, "Hip-pitch motor and its cup", "The cup carries the pitch motor through roll."),
        (9, TURNING, "Thigh and knee", "Both follow roll and also move at their own joints."),
    )
    pen.text((663, 606), "Blue stays with the body", font=font(21, True), fill=FIXED)
    pen.text((1068, 606), "Orange turns in roll", font=font(21, True), fill=TURNING)
    for i, (n, color, title, desc) in enumerate(legend):
        y = 650 + i*53
        marker(pen,n,(677,y+14),color=color)
        pen.text((708,y),title,font=font(20,True),fill=INK)
        pen.text((708,y+24),desc,font=font(17),fill=INK)
    figure.save(HERE/"limb-attach.png")


if __name__ == "__main__":
    raw_views()
    compose()
