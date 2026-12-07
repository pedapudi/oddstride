# usage: bash render.sh ROUND   (run from this folder; one SolidCraft job at a time under the heavy lock)
set -e
cd "$(dirname "$0")"
R=round$1; mkdir -p $R
L=${HEAVY_LOCK:-${TMPDIR:-/tmp}/tinfox-heavy.lock}
B=/home/sunil/git/oddstride/tinfox/solidcraft/bin/sc
python3 gen_v10.py && python3 gen_v10.py cap && python3 asm_v10.py
ulimit -v 16000000
flock $L bash -c "for j in body_v10 group_v10 tinfox_v10 body_v10_cap group_v10_cap tinfox_v10_cap l2_only; do [ -f \$j.json ] && $B run \$j.json --save \$j.sc --quiet 2>&1 | tail -2; done"
LOW='{"target":[200,0,-30],"distance":1600,"yaw":-0.5,"pitch":0.07,"fov":0.43}'
L2CAM='{"target":[0,0,30],"distance":215,"yaw":-0.65,"pitch":0.45,"fov":0.42}'
for v in studio side front top rear; do flock $L bash snap.sh tinfox_v10.sc $R/$v.png $v; done
flock $L bash snap.sh tinfox_v10.sc $R/lowfront.png "$LOW"
if [ -f tinfox_v10_cap.sc ]; then
  flock $L bash snap.sh tinfox_v10_cap.sc $R/cap_studio.png studio
  flock $L bash snap.sh tinfox_v10_cap.sc $R/cap_front.png front
fi
if [ -f l2_only.sc ]; then
  flock $L bash snap.sh l2_only.sc $R/l2_check.png "$L2CAM"
fi
ls -la $R
