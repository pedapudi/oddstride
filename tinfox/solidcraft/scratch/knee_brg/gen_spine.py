"""Write parts/shin_spine.json (usage: gen_spine.py [OUTDIR] [suffix])."""
import json, pathlib, sys
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H))
from spine_lib import plate_cmds, C
out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else H.parents[1] / "parts"; suf = sys.argv[2] if len(sys.argv) > 2 else ""
B = "ShinSpine"
cmds = plate_cmds(B) + [C("material.assign", bodies=[B], material="Aluminum"), C("appearance.assign", bodies=[B], color="#b8bcc2")]
meta = {"bodies": [B], "mirror_y": True,
        "material": "6061-T6 plate 0.500 in (12.7 mm), laser or waterjet cut, deburred (6063-T52 not recommended: 133 MPa peak vs 145 yield)",
        "process": "2D profile from flat stock (hub ring R21.5, flush with the shin hub rim between the thigh cheeks, outline in scratch/knee_brg/spine_outline.json) (DXF build/dxf/shin_spine.dxf); no machining beyond deburring; one per leg, same part "
                   "left and right (flat, symmetric about its mid-plane: the right-hand build is the same plate).",
        "setups": "Single 2D cut normal to Y: outline (convex corners R3, concave R2), Ø17 hub bore, 2 x Ø8.2 clamp-sleeve holes, "
                  "Ø4.5 foot cross-pin hole, rod-fan and horn-gap notches. Hub bore and holes cut in the same pass, position "
                  "tolerance ±0.1 (none is a bearing seat: the Ø17 bore clears the Ø15 knee spacer by 1 mm radially; the 6201 inner-ring faces sit 0.05 mm off the plate face).",
        "placement": "Shin rigid group, as built (y 64.65 .. 77.35, centred on the split plane y 71); right leg: shin_spine_R as built. "
                     "Trapped between the shin halves in 6.4 mm pockets milled/printed from each split face (outline +0.15); "
                     "dowelled by the two M4 clamp sleeves (Ø8 through Ø8.2) and the foot M4 cross pin (Ø4.5); the upper clamp "
                     "nylock bears on the plate face. The 9.6 x 12.7 tang is the core of the Ø16 foot stub (corners at r 7.96, "
                     "flush inside the foot socket)."}
out.joinpath(f"shin_spine{suf}.json").write_text(json.dumps({"meta": meta, "commands": cmds}, indent=1) + "\n")
print("wrote", out / f"shin_spine{suf}.json")
