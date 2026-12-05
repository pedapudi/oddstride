#!/bin/sh
# One combined integration pass with the fast checker (python-fcl on 0.05 mm meshes) on both frames.
# Run after ./build.py --all and ./assemble.py --lite all (and --frame=A). One job at a time, 4 cores.
# Confirm natively in SolidCraft only pairs flagged as contacts or within 0.1 mm of a limit:
#   checks/fastcheck.py compare --frame F --pose "kit:N" --pairs "A|B"
cd "$(dirname "$0")/.." || exit 1
for F in ${FRAMES:-B A}; do X="--frame $F"; DX=1.5
  taskset -c 0-3 checks/fastcheck.py export $X --force-export
  taskset -c 0-3 checks/fastcheck.py static $X --near 1
  taskset -c 0-3 checks/fastcheck.py sweep  $X
  for L in FL FR RL RR; do taskset -c 0-3 checks/fastcheck.py removal $X --leg $L --dx $DX --slope -0.35 --dist 225; done
  taskset -c 0-3 checks/fastcheck.py path $X --move '^M18Pack$' --path "0,0,0;0,220,0" --skip '^SideDoor$' --label packR
  taskset -c 0-3 checks/fastcheck.py path $X --move '^M18Pack \(PackRight:2\)$' --path "0,0,0;0,220,0" --skip '^SideDoor$' --label packL
  taskset -c 0-3 checks/fastcheck.py path $X --move '^(Enclosure|CoverAccent)$' --path "0,0,0;0,0,120" --label cover
  taskset -c 0-3 checks/fastcheck.py path $X --move '^SideDoor$' --path "0,0,0;0,40,0" --label doorPlusY
  taskset -c 0-3 checks/fastcheck.py path $X --move '^SideDoor \(DoorPlusY:2\)$' --path "0,0,0;0,-40,0" --label panelMinusY
  taskset -c 0-3 checks/fastcheck.py access $X --holes '^RollHousing' --dia 8.04 --label hipbolts
  taskset -c 0-3 checks/fastcheck.py access $X --holes '^Deck$' --dia 4.5 --skip '^(Enclosure|CoverAccent)$' --label deck
  taskset -c 0-3 checks/fastcheck.py access $X --holes '^(Enclosure|CoverAccent)$' --dia 4.5 --label cover
done
