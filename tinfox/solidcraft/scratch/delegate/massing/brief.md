# Fast massing model for Tinfox body variations

## Hard rules (read first)
- **Work only in `tinfox/solidcraft/scratch/massing/` and write renders only as `tinfox/solidcraft/renders/massing_*.png`. Delete nothing. No git commands. No sudo. Never stop processes by name.**
- Do not touch `parts/`, `frames/`, `build/`, `params.json`, `export/`, Fusion files or anything in `electronics/`. Read them freely.
- Fundamentals, not brute force: every dimension comes from a stated requirement (pack size, board areas, clearances), with no searching or fitting to a picture. No design-brand names. No attribution text.

## Why
The owner wants to see body variations quickly. SolidCraft feature modelling is too slow for this. Build a lightweight **massing model**: a Python script that assembles the real leg and hip meshes with simple parametric volumes (boxes, rounded boxes, extruded rounded profiles) for the body. It renders a variant in seconds and reports the deciding numbers. A chosen direction gets modelled properly in SolidCraft later; this is for looking and comparing only.

## Inputs
- Leg, hip and current body meshes: `export/urdf/` (URDF with link meshes and joint origins) and `export/mjcf/`. Pose the legs through the URDF joint transforms. Stand, sit and the level tuck (roll 0, hip 80, knee -150), plus roll ±62° at stand and tuck. The meshes may predate the latest leg edits; say so on the image.
- The current study numbers and geometry: `scratch/top/form.txt`, `scratch/top/mass.json`, `scratch/delegate/top/report.md` (packs on top), `scratch/delegate/belly/report2.md` (V2), `design-notes/battery-pack.md`.
- FORGE 8.0 pack: 134.6 x 86.4 x 88.9 mm, 1.08 kg. Rails and terminals are on the pack's top face, and the release buttons are on both sides near that face. Dimensions of the rails, latch and buttons are unknown: use a stated allowance.
- Electronics: the five boards' outlines and heights from `scratch/top/form.txt`. The total board area is 50,750 mm² before connectors.
- Tools: `tinfox/.venv` has trimesh and vtk (offscreen rendering). Use what renders fastest offscreen.

## The variations (the owner's words: "lower the belly a little bit to get more room. add a belly pan if that's cleaner"; "the battery terminals can just be on top and the battery packs can be upside down. leave enough room to reach the release"; "recess the packs into the back as much as possible to lower their height")
Start from the packs-on-top study and change:
1. **Packs inverted and upright**, not on their side: the receiver's terminals face up in the deck, and each pack mounts upside down onto it, so the pack's base becomes the top surface. Choose the rail direction (along X or Y) by withdrawal path and button reach. Leave finger room to squeeze both release buttons (state the gap).
2. **Packs recessed into the back** as far as the electronics and the belly allow: sink the receivers into a trough so the exposed pack height is as small as possible. Report the pack-top Z, and what sets it.
3. **Belly lowered a little,** with a belly pan if that reads cleaner, to make room for the recess and for the electronics on fewer levels. The limit is ground clearance at tuck and sit, and leg and thigh clearance at the tuck and roll extremes. Report it.

Make three variants that span the trade, derived, not swept:
- **A:** packs inverted, no recess, belly lowered just enough to put all five boards on one level.
- **B:** packs inverted, recessed to the depth the belly drop in A allows.
- **C:** maximum recess, with the belly drop that the tuck clearance permits and a belly pan.
For each, report: pack-top Z, belly bottom Z, ground clearance at stand, tuck and sit, the closest leg gap at the extremes, the electronics floor area against 50,750 mm² (and the number of levels), finger room at the release buttons, and the CoM change from the mass ledger.

## Output
- `renders/massing_studio.png` (three-quarter) and `renders/massing_side.png`: today, the packs-on-top study, and A, B, C, from the same camera, with labels and a small "massing model" tag.
- `renders/massing_section.png`: a YZ section of A, B and C through a pack, with the electronics.
- `scratch/massing/massing.py`: one script, one parameter block per variant, and a `--variant` flag. It is reusable for the owner's next variations, so keep it simple.
- Final message, under 300 words: the table of numbers, which constraint binds in each variant, and the commands to re-render.
