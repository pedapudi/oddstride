#!/usr/bin/env python3
"""Core power board (electronics/tools/out/pdn/pdn.kicad_pcb) in chassis E body coordinates.

The board hangs parts-down (all parts on F.Cu face -z). Its plate side (heatsink) faces up. The mapping is the
proper rotation that keeps the heatsink clear of PDN2 and the Orange Pi (scratch/chassis_e/NOTES.md, Core):
    body x = 65 - board x,   body y = 58 - board y      (board 130 x 116, KiCad y down)
Check: the F-side normal is -(x_b cross y_b); with x_b -> -X and y_b -> -Y that is -Z (parts down), so the map is a
rotation, not a mirror. Writes core_map.json: every footprint's courtyard box in body x/y, and the service items
with their mating or tool direction in body coordinates.
"""
import json, pathlib, pcbnew
PCB = pathlib.Path(__file__).resolve().parents[5] / "electronics/tools/out/pdn/pdn.kicad_pcb"
HX, HY = 65.0, 58.0
to_body = lambda bx, by: (round(HX - bx, 2), round(HY - by, 2))
# board-frame direction -> body direction (both axes flip)
dir_body = {"+bx": "-x", "-bx": "+x", "+by": "-y", "-by": "+y"}

SERVICE = {   # ref: (kind, mating / tool direction in board frame, note)
    "P_BAT_PLUS": ("M5 post", "down", "battery +, lug on the post end; M5x8 from below, 8 mm spanner on the post hex"),
    "P_BAT_MINUS": ("M5 post", "down", "battery -"),
    "P_OUT_PLUS": ("M5 post", "down", "to both breakouts (lug pair)"),
    "P_OUT_MINUS": ("M5 post", "down", "to both breakouts (lug pair)"),
    "P_OUT_MINUS_2": ("M5 post", "down", "second ground to both breakouts"),
    "J_BRAKE_DUMP": ("KF950 2-way", "-bx", "brake resistor; screws face down, wires enter along the mating direction"),
    "F_BRAKE": ("ATO fuse", "down", "pulls straight down, 40 mm free"),
    "F_AUX": ("ATO fuse", "down", "link fuse; pulls straight down, 40 mm free"),
    "J_LINK_PWR": ("XT30PW(2+2) right angle", "+bx", "link to PDN2; plug gripped above and below"),
    "J_LINK_SIG": ("GH5 horizontal", "+bx", "link signals to PDN2; latch faces down"),
    "J_BAT_MID": ("GH4 horizontal", "+by", "pack mid-point / ID"),
    "J_ESTOP": ("GH3 horizontal", "+by", "e-stop"),
    "J_MASTER_PWR": ("GH2 horizontal", "+by", "power button"),
    "SW_ONBOARD_ARM": ("slide switch", "+by", "bench arm switch, actuator at the edge"),
    "SW_ONBOARD_MASTER_PWR": ("slide switch", "+by", "bench master switch, actuator at the edge"),
}


def bbox_courtyard(fp):
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayerName() == "F.Courtyard":
            b = g.GetBoundingBox()
            xs += [pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetRight())]
            ys += [pcbnew.ToMM(b.GetTop()), pcbnew.ToMM(b.GetBottom())]
    if not xs:
        b = fp.GetBoundingBox(False, False)
        xs = [pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetRight())]; ys = [pcbnew.ToMM(b.GetTop()), pcbnew.ToMM(b.GetBottom())]
    return min(xs), max(xs), min(ys), max(ys)


def main():
    b = pcbnew.LoadBoard(str(PCB))
    out = {"mapping": "body x = 65 - board x, body y = 58 - board y; parts face -z", "parts": {}, "service": {}, "mounts": []}
    for fp in b.GetFootprints():
        ref = fp.GetReference()
        p = fp.GetPosition(); bx, by = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
        x0, x1, y0, y1 = bbox_courtyard(fp)
        X0, Y0 = to_body(x1, y1); X1, Y1 = to_body(x0, y0)
        rec = {"board": [round(bx, 2), round(by, 2), round(fp.GetOrientationDegrees(), 1)], "body": list(to_body(bx, by)),
               "box": [X0, X1, Y0, Y1], "fp": str(fp.GetFPID().GetLibItemName())}
        out["parts"][ref] = rec
        if ref.startswith("H_MOUNT"):
            out["mounts"].append(list(to_body(bx, by)))
        if ref in SERVICE:
            k, d, note = SERVICE[ref]
            out["service"][ref] = {**rec, "kind": k, "dir": dir_body.get(d, d), "note": note}
    (pathlib.Path(__file__).with_name("core_map.json")).write_text(json.dumps(out, indent=1))
    for r, s in out["service"].items():
        print(f"{r:24s} {s['kind']:24s} body {s['body']}  box x {s['box'][0]}..{s['box'][1]} y {s['box'][2]}..{s['box'][3]}  dir {s['dir']}")
    print("mounts", out["mounts"])


if __name__ == "__main__":
    main()
