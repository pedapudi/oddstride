# Exploded view

Source of the "Tinfox exploded view" artifact: an interactive three.js view of a Tinfox assembly. A slider pulls modules apart. Each module moves away from the assembly centre along the line through its own centre, scaled (0.9, 1.25, 2.3) in x, y and z so the stacked pieces separate. You can click a part to name it, and hide modules.

The current model is chassis E (frames/E.json). Each module is one physical piece, or a purchased unit (a board with its sink and fan, a pack, a sled, the controls, the cables with their plugs). To rebuild:
1. `TINFOX_ASM_TAG=e ./assemble.py --lite --frame=E all` builds `build/asm_lite_E_e/tinfox.sc`.
2. `bin/sc run --in build/asm_lite_E_e/tinfox.sc --out <dir>/tinfox.glb --chord 0.4` (one heavy job at a time; look at `free -g` first).
3. `python3 build_parts.py <dir>` writes `<dir>/site/parts.json`. It maps every mesh node to a module and a label by body name; leg bodies go by their occurrence (FL_, FR_, RL_, RR_). It prints any node it cannot place.
4. `base64 -w0 <dir>/tinfox.glb > <dir>/site/tinfox.glb.txt`. The artifact host does not serve `.glb`, so the page decodes the base64 text. Keep it under about 15 MB.
5. Copy `site/index.html` beside them and publish the folder. The module list and its descriptions are the `GROUPS` table in `index.html`.

The round 3 concept version (body names `I<n>` mapped through `scratch/layout_2deck/layout_belly_top.json`) is kept in `superseded/`.
