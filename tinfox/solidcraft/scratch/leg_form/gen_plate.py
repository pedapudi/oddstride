"""Write parts/thigh_fork_plate.json: one flat 6061-T6 plate, 4 mm, laser cut; two per leg (inner y 50..54 as built,
outer y 88..92 = the same part translated +38 mm in y). Usage: python3 gen_plate.py [outdir]"""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from formlib import C, P, f4, mm
from gen_thigh import plate_sketch, L0
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).parents[2] / "parts"
B = "ThighForkPlate"
cmds = [P("th_pl_t", "5 mm"), P("th_pl_in0", "cheek_in_y1 - th_pl_t"), P("th_cl_x", "0 mm"), P("th_cl_z", f"knee_z * {f4(68 / L0)}")]
cmds += plate_sketch("PlateSketch", "th_pl_in0") + [C("sketch.finish"),
         C("solid.extrude", distance="th_pl_t", operation="new", body_name=B, name="Plate"),
         C("solid.cylinder", diameter="8.4 mm", base=["0 mm", "th_pl_in0 - 1 mm", "knee_z"], height="th_pl_t + 2 mm", axis="Y",
           operation="cut", name="KneeHole"),
         C("solid.cylinder", diameter="4.5 mm", base=["th_cl_x", "th_pl_in0 - 1 mm", "th_cl_z"], height="th_pl_t + 2 mm", axis="Y",
           operation="cut", name="ClampHole"),
         C("material.assign", bodies=[B], material="Aluminum"),
         C("appearance.assign", bodies=[B], color="#b8bcc2")]
meta = {"bodies": [B], "mirror_y": True, "material": "6061-T6 plate 5 mm (laser or waterjet cut, deburred)",
        "process": "2D profile cut from flat stock; no machining beyond deburring; two per leg (inner and outer cheek).",
        "setups": "Single 2D cut (straight through the 5 mm sheet); holes Ø8.4 (M8 knee bolt) and Ø4.5 (M4 clamp) cut in the same pass.",
        "placement": "inner plate as built (y 49 .. 54, +Y face = inner cheek face y 54); outer plate = same part translated "
                     "+39 mm in y (y 88 .. 93, -Y face = outer cheek face y 88). Captured in the thigh halves' plate pockets; "
                     "clamped plate - Ø8 x 34 tube - plate by the M4 x 45 clamp at (0, -68) and plate - Ø12 x 34 axle sleeve - plate "
                     "by the M8 knee bolt."}
OUT.joinpath("thigh_fork_plate.json").write_text(json.dumps({"meta": meta, "commands": cmds}, indent=1) + "\n")
print("wrote", OUT / "thigh_fork_plate.json")
