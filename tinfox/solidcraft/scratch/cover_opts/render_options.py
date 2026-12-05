"""Render the four body-only comparisons with one +Y camera."""
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

from v3_basis import H as V3_H

PRIVATE = Path(__file__).resolve().parent
ROOT = PRIVATE.parents[1]
WIDTH, HEIGHT = 870, 590
CAMERA = json.dumps({"target": [52, 0, 76], "yaw": math.pi, "pitch": 0, "distance": 2500, "fov": 0.149})
OPTIONS = (("today", "today  ·  H 0", 0), ("h63", "H 63", 63),
           ("v1", "V1  ·  H 74.75", 74.75), ("v2", "V2  ·  H 59.81", 59.81),
           ("v3", f"V3  ·  H {V3_H:.2f}", V3_H))


def render(option):
    tag, _, h = option
    source = json.loads((ROOT / "scratch/body_group-lite-el.json").read_text())
    excluded = {"enclosure_rt", "board_stack", "upper_tray", "bay_board_bracket", "block_keeper", "pack_receiver", "m18_pack"}
    commands = []
    for step in source["commands"]:
        p = step["params"]
        part = Path(p["path"]).stem
        if part in excluded:
            continue
        if part == "head_cradle" and tag != "h63":
            p["path"] = str(PRIVATE / f"head_{tag}.sc")
        if part == "lidar_puck":
            p["matrix"] = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, h - 63]
        commands.append(step)
    if tag in ("v2", "v3"):
        obj = "v2_display.obj" if tag == "v2" else "v3.obj"
        commands.append({"command": "file.insert_mesh", "params": {
            "path": str(PRIVATE / obj), "name": "Cover",
            "crease_angle_degrees": 35}})
    else:
        commands.append({"command": "component.insert_design", "params": {
            "path": str(PRIVATE / f"{tag}.sc"), "name": "Cover"}})
    script = PRIVATE / f"side_{tag}.json"
    script.write_text(json.dumps({"commands": commands}, indent=2) + "\n")
    picture = PRIVATE / ("v2_ivory.png" if tag == "v2" else f"view_{tag}.png")
    paint = (["--body", "Enclosure:color=#e9e2d0", "--body", "CoverAccent:color=#c4622d"]
             if tag in ("v2", "v3") else [])
    lane = [index for index, opt in enumerate(OPTIONS) if opt[0] == tag][0]
    processors = sorted(os.sched_getaffinity(0))
    affinity = ",".join(map(str, processors[4*lane:4*(lane+1)] or processors[:4]))
    subprocess.run(["taskset", "-c", affinity, str(ROOT / "bin/sc"), "snapshot", str(script), "--out", str(picture),
                    "--width", str(WIDTH), "--height", str(HEIGHT), "--camera", CAMERA,
                    "--no-grid", "--no-axes", "--quality", "coarse", *paint], cwd=ROOT, check=True, timeout=100,
                   env={**os.environ, "SOLIDCRAFT_GPU": "software", "RAYON_NUM_THREADS": "2"})
    return picture


def compose():
    width = WIDTH
    sheet = Image.new("RGB", (width * len(OPTIONS), HEIGHT), "#eef1f5")
    with Image.open(PRIVATE / "view_h63.png") as reference:
        fixed_margins = reference.copy()
    for i, (tag, _, _) in enumerate(OPTIONS):
        wide = PRIVATE / ("v2_ivory.png" if tag == "v2" else f"view_{tag}.png")
        if wide.exists():
            with Image.open(wide) as panel:
                sheet.paste(panel, (i * width, 0))
        else:
            # The two outer margins contain only fixed fascia and frame geometry.
            with Image.open(PRIVATE / f"side_{tag}.png") as panel:
                image = fixed_margins.copy()
                image.paste(panel, ((width - panel.width) // 2, 0))
                sheet.paste(image, (i * width, 0))
    draw = ImageDraw.Draw(sheet)
    label_font = ImageFont.truetype("DejaVuSans.ttf", 29)
    for i, (_, label, _) in enumerate(OPTIONS):
        draw.text(((i + 0.5) * width, 34), label, fill="#202b36", anchor="mt", font=label_font)
    ground_z = -85
    ground_y = round(HEIGHT * (0.5 + (76 - ground_z) / (2 * 2500 * math.tan(0.149 / 2))))
    draw.line((35, ground_y, sheet.width - 35, ground_y), fill="#8994a2", width=2)
    sheet.save(ROOT / "renders/cover_height_options.png")


if __name__ == "__main__":
    if sys.argv[1:] == ["compose"]:
        compose()
    else:
        tags = set(sys.argv[1:])
        selected = [option for option in OPTIONS if not tags or option[0] in tags]
        with ThreadPoolExecutor(max_workers=min(2, len(selected))) as pool:
            list(pool.map(render, selected))
        if not tags:
            compose()
