"""Keep-ins and mate strokes from the board footprints' fabrication layer."""
from dataclasses import dataclass
import json
import math
import re

import numpy as np

from dfma_service import BOARDS
from study import HERE, box, paint
from working_boards import mechanical
from working_harness import LEGS


@dataclass(frozen=True)
class Port:
    ref: str
    board: str
    body: tuple
    mouth: tuple
    direction: tuple
    boot_length: float
    boot_width: float
    boot_height: float

    def point(self, stroke):
        return np.array(self.mouth) + stroke * np.array(self.direction)

    def boot(self):
        p0, p1 = self.point(.06), self.point(self.boot_length)
        th = np.abs(BOARDS[self.board].axes[2]) * (self.boot_height / 2)
        w = np.abs(np.cross(self.direction, BOARDS[self.board].axes[2])) * (self.boot_width / 2)
        return np.minimum(p0, p1) - th - w, np.maximum(p0, p1) + th + w

    def commands(self, name):
        lo, hi = self.boot()
        return [box(name, lo.tolist(), hi.tolist())] + paint(name, "#b39469", "PLA")


def fabrication_extents(source, ref):
    pcb = source.read_text()
    part = next(c for c in re.split(r"(?m)^\t(?=\()", pcb)
                if c.startswith("(footprint ")
                and f'(property "Reference" "{ref}"' in c)
    rectangles = re.findall(
        r'\(fp_rect\s+\(start ([-\d.]+) ([-\d.]+)\)\s+'
        r'\(end ([-\d.]+) ([-\d.]+)\)[^\n]*(?:(?!\(fp_).)*?\(layer "F.Fab"\)',
        part, re.S)
    if len(rectangles) != 1:
        raise ValueError((ref, rectangles))
    return tuple(map(float, rectangles[0]))


def port(key, ref, lip, body_h, boot_l, boot_w, boot_h):
    b = BOARDS[key]
    source, _, t, parts = mechanical(b.file)
    f = parts[ref]
    x0, y0, x1, y1 = fabrication_extents(source, ref)
    a = math.radians(f.rotation)
    c, s = round(math.cos(a), 10), round(math.sin(a), 10)

    def point(x, y, z):
        return np.array(b.point(f.x + c*x + s*y, f.y - s*x + c*y, z))

    body_min = point(x0, y0, t)
    body_max = point(x1, y1, t + body_h)
    body = np.minimum(body_min, body_max), np.maximum(body_min, body_max)
    ym = y1 if lip > 0 else y0
    mouth = point((x0+x1)/2, ym, t + body_h/2)
    toward = point((x0+x1)/2, ym+lip, t + body_h/2) - mouth
    return Port(ref, key, body, mouth, toward, boot_l, boot_w, boot_h)


def sources():
    motors = {}
    for leg, (sx, sy) in LEGS.items():
        key = "Front" if sx > 0 else "Rear"
        row = 0 if sx*sy > 0 else 3
        for i, role in enumerate(("Roll", "Hip", "Knee"), 1):
            ref = f"J_LIMB_XT30_2P2_{row+i}"
            motors[leg + role] = port(key, ref, 1, 14, 14, 16, 9)
    links = {key: port(key, "J_LINK", -1, 11, 20, 35, 11) for key in ("Core", "Power")}
    return motors, links


if __name__ == "__main__":
    motors, links = sources()
    meta = {n: {"board": p.board, "reference": p.ref,
                "body": [w.tolist() for w in p.body],
                "face": p.mouth.tolist(), "direction": p.direction.tolist(),
                "boot": [w.tolist() for w in p.boot()]}
            for n, p in (motors | links).items()}
    (HERE / "HarnessConnectorDatums.json").write_text(json.dumps(meta, indent=1) + "\n")
    print(meta["Core"], meta["Power"], meta["FLKnee"])
