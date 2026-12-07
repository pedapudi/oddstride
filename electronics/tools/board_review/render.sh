#!/bin/bash
# Rebuild the board review page from the current KiCad boards into build/site/ (publish that folder as the artifact).
# boards.json comes from tinfox/solidcraft/scratch/layout_2deck/boards.py (run it after any board change).
# Order: KiCad renders -> mapcheck.py (board outline in each render) -> build_data.py (crops, hotspots, boards.json).
# boards.json and layout_compact.json come from tinfox/solidcraft/scratch/layout_2deck; regenerate them first if a board moved.
set -e
cd "$(dirname "$0")"
mkdir -p build/img build/iso build/site/img
# Render copies: review models attached, user-fitted parts (fuses, standoffs) shown as on an assembled board.
(cd ../.. && tools/.venv/bin/python tools/models3d.py review-copy tools/board_review/build/boards logic pdn pdn2 breakout6 usbpd >/dev/null 2>&1)
E=build/boards
for b in logic pdn pdn2 breakout6 usbpd; do (   # boards render in parallel; each kicad-cli render needs about 1-2 GB
  for s in top bottom; do
    kicad-cli pcb render $E/$b.kicad_pcb -o build/img/${b}_plan_$s.png -w 3200 -h 2500 --quality high --background opaque --side $s --zoom 1.0 >/dev/null
  done
  kicad-cli pcb render $E/$b.kicad_pcb -o build/iso/${b}_top.png -w 2400 -h 1650 --quality high --background opaque --rotate "-40,0,30" --perspective --zoom 0.75 >/dev/null
) & done; wait
(cd build && python3 ../mapcheck.py)
for b in logic pdn pdn2 breakout6 usbpd; do ../.venv/bin/python copper.py $b >/dev/null 2>&1 & done; wait   # per-layer copper images (one board per process: pcbnew fails on a second board)
../.venv/bin/python nets.py logic pdn pdn2 breakout6 usbpd >/dev/null 2>&1     # tracks, vias, pads and net lengths
python3 build_data.py
cp site/index.html build/site/
echo "built build/site (index.html, boards.json, img/)"
