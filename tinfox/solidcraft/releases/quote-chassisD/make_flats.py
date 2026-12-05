#!/usr/bin/env python3
"""Develop the three Chassis D sheet blanks for a fabrication quote.

Run from the model directory. See README.md for bend and hole release notes.
"""
import json
from math import pi
from pathlib import Path

DEST = Path(__file__).resolve().parent
ROOT = DEST.parents[1]
K_FACTOR = 0.42


def allowance(radius, thickness):
    """Neutral-axis arc length at 90 degrees."""
    return pi / 2 * (radius + K_FACTOR * thickness)


def holes(part):
    recipe = ROOT / f"parts/chassis_d_{part}.json"
    for op in json.loads(recipe.read_text())["commands"]:
        params = op["params"]
        if op["command"] == "solid.cylinder" and params["operation"] == "cut":
            yield params


class Flat:
    def __init__(self):
        self.entities = []

    def line(self, layer, a, b):
        self.entities += [0, "LINE", 8, layer, 10, a[0], 20, a[1], 30, 0, 11, b[0], 21, b[1], 31, 0]

    def outline(self, vertices):
        for a, b in zip(vertices, vertices[1:] + vertices[:1]):
            self.line("CUT", a, b)

    def circle(self, layer, x, y, r):
        self.entities += [0, "CIRCLE", 8, layer, 10, x, 20, y, 30, 0, 40, r]

    def write(self, name):
        layers = ["CUT", "BEND_UP", "BEND_DOWN", "POST_BEND"]
        header = [0, "SECTION", 2, "HEADER", 9, "$ACADVER", 1, "AC1015", 9, "$INSUNITS", 70, 4, 0, "ENDSEC"]
        tables = [0, "SECTION", 2, "TABLES", 0, "TABLE", 2, "LAYER", 70, len(layers)]
        for n, layer in enumerate(layers, 1):
            tables += [0, "LAYER", 2, layer, 70, 0, 62, n, 6, "CONTINUOUS"]
        tables += [0, "ENDTAB", 0, "ENDSEC"]
        records = header + tables + [0, "SECTION", 2, "ENTITIES"] + self.entities + [0, "ENDSEC", 0, "EOF"]
        output = "\n".join(f"{value:.6f}" if isinstance(value, float) else str(value) for value in records)
        (DEST / f"{name}_flat.dxf").write_text(output + "\n")


def spine_hat():
    length = 129.95
    web_tangent = 19.5
    side = 16
    ba = allowance(3, 2.5)
    half_width = web_tangent + ba + side
    flat = Flat()
    flat.outline([(-length, -half_width), (length, -half_width),
                  (length, half_width), (-length, half_width)])
    for sign in (-1, 1):
        y = sign * (web_tangent + ba / 2)
        flat.line("BEND_DOWN", (-length, y), (length, y))
    for hole in holes("spine_hat"):
        x, y, _ = hole["base"]
        flat.circle("CUT", x, y, hole["radius"])
    flat.write("spine_hat")


def spine_closure():
    radius, thickness = 3, 2.5
    setback = radius + thickness
    ba = allowance(radius, thickness)
    tangent = 132.45 - setback
    half_length = tangent + ba + 24 - setback
    half_width = 25
    floor_z = -29.5
    flat = Flat()
    flat.outline([(-half_length, -half_width), (half_length, -half_width),
                  (half_length, half_width), (-half_length, half_width)])
    for sign in (-1, 1):
        x = sign * (tangent + ba / 2)
        flat.line("BEND_UP", (x, -half_width), (x, half_width))
    for hole in holes("spine_closure"):
        x, y, z = hole["base"]
        r = hole["radius"]
        if hole["axis"] == "Z":
            flat.circle("CUT", x, y, r)
        else:
            height = z - floor_z
            flat_x = (1 if x > 0 else -1) * (tangent + ba + height - setback)
            flat.circle("POST_BEND" if height - r < setback else "CUT", flat_x, y, r)
    flat.write("spine_closure")


def pack_bridge():
    radius, thickness = 3.175, 3.175
    ba = allowance(radius, thickness)
    # The upper bend turns from the upper deck surface down to the outer
    # tongue face. The lower bend returns the tongue to the spine plane.
    start = -76.825 - radius - thickness
    vertical = 47.225 - (-5.5) - 2 * (radius + thickness)
    lower_tangent = -80 + radius + thickness
    flat_lap = start + 2 * ba + vertical
    flat_tip = flat_lap + (-61 - lower_tangent)
    # Open bend reliefs keep the tongue at full width past the bend.
    # The adjacent rail fingers stay in the plane of the upper deck.
    relief_x = start - thickness / 2
    relief_y = 23.5 + thickness
    flat = Flat()
    flat.outline([
        (-131.65, -80), (-82, -80), (-82, -77.7), (-62.85, -77.7),
        (-62.85, -30.7), (-82, -30.7), (-82, -relief_y), (relief_x, -relief_y),
        (relief_x, -23.5), (flat_tip, -23.5), (flat_tip, 23.5),
        (relief_x, 23.5), (relief_x, relief_y), (-82, relief_y), (-82, 30.7), (-62.85, 30.7),
        (-62.85, 77.7), (-82, 77.7), (-82, 80), (-131.65, 80),
    ])
    flat.line("BEND_DOWN", (start + ba / 2, -23.5), (start + ba / 2, 23.5))
    flat.line("BEND_UP", (flat_lap - ba / 2, -23.5), (flat_lap - ba / 2, 23.5))
    for hole in holes("pack_bridge"):
        x, y, _ = hole["base"]
        r = hole["radius"]
        if hole["name"] == "BridgeM4":
            flat.circle("POST_BEND" if x - r < lower_tangent else "CUT", flat_lap + x - lower_tangent, y, r)
        else:
            flat.circle("POST_BEND" if hole["name"] == "GatePinSeat" else "CUT", x, y, r)
    flat.write("pack_bridge")


if __name__ == "__main__":
    spine_hat()
    spine_closure()
    pack_bridge()
