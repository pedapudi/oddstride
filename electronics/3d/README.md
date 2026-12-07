# Review 3D models

`tinfox.3dshapes/` holds simple VRML models for footprints that have no 3D model, so board renders show what each part is. Examples are yellow XT plugs with their mating faces, ATO fuses in their rating colour, ferrite inductors with their terminals, purple polymer capacitors, brass link standoffs and green terminal blocks.

`../tools/models3d.py` generates them from each footprint's own geometry (F.Fab outline, pads, mating side) plus a short style table of heights, colours and key features. They are review models, not mechanical references; heights marked "est." in the script are estimates.

- After a board is regenerated, run `tools/.venv/bin/python tools/models3d.py attach <board>` from `electronics/`. It writes the models and adds the missing model references to `tools/out/<board>/<board>.kicad_pcb`.
- `models3d.py review-copy <dir> <board>...` writes render copies with the models attached and user-fitted parts (fuses, standoffs) shown. KiCad hides DNP parts in renders.
- The board review page (`tools/board_review/render.sh`) renders from those copies.
