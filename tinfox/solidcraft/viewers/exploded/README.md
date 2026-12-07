# Exploded view

Source of the "Tinfox exploded view" artifact: an interactive three.js view of a Tinfox assembly. A slider pulls modules apart. Each module moves away from the assembly centre along the line through its own centre, scaled (0.9, 1.25, 2.3) in x, y and z so the stacked decks separate. You can click a part to name it, and hide modules.

To rebuild from an assembly `.sc`:
1. `bin/sc run --in <assembly>.sc --out <dir>/tinfox.glb --chord 0.4` (under the heavy-job lock).
2. `python3 build_parts.py <dir>` writes `<dir>/site/parts.json`. It maps every mesh node to a module and a label. Internals named `I<n>` are box `n` of `scratch/layout_2deck/layout_belly_top.json`; change that path for another layout.
3. `base64 -w0 tinfox.glb > site/tinfox.glb.txt`. The artifact host does not serve `.glb`, so the page decodes the base64 text.
4. Copy `site/index.html` beside them and publish the folder.
