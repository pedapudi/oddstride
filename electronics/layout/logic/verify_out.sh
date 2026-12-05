#!/bin/bash
# Run the frozen logic/verify.py against the output placement (tools/out/logic/positions.csv) and the placed/routed board.
# The frozen folder is copied to a scratch place; only positions.csv is replaced.
E=/home/sunil/git/oddstride/electronics
V=${SCRATCH:-/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/layout/logic}/vcopy
rm -rf $V; mkdir -p $V; cp -r $E/logic $V/logic; ln -s $E/pdn $V/pdn; ln -s $E/pdn2 $V/pdn2
cp $E/tools/out/logic/positions.csv $V/logic/positions.csv
cd $E/tools && TMPDIR="$PWD/.work" XDG_CONFIG_HOME="$PWD/.work/config" XDG_CACHE_HOME="$PWD/.cache" XDG_DATA_HOME="$PWD/.work/data" PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python $V/logic/verify.py $E/tools/out/logic/logic.kicad_pcb
