# Board review page

Source of the "Tinfox board review" artifact. The owner comments on individual parts there; Claude reads the threads and answers them. The page shows the four custom boards (logic, pdn, pdn2, breakout6), rendered from the KiCad projects in `../out/`, with every connector, fuse, switch, IC, transistor and LED as a selectable hotspot carrying its value, footprint, position, height, D40 service class and plug direction.

- `render.sh` rebuilds everything into `build/site/` (ignored by git).
- `mapcheck.py` finds each board outline in its render, so footprint coordinates map to image pixels. The bottom view is mirrored in x. Pass board names as arguments to draw check overlays (`chk_*.png`).
- `build_data.py` crops the renders and writes `boards.json`. It reads part boxes from `tinfox/solidcraft/scratch/layout_2deck/boards.json` and service classes from the `service_rules` in `layout_compact.json`.
- `site/index.html` is the page; it loads `boards.json` and `img/`.

KiCad has no 3D models for some footprints (XT30, XT60, blade-fuse clips, some USB-C), which render as bare pads. The page states the coverage per board.
