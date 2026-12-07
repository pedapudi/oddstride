#!/bin/bash
# Pass A and B on the logic board (2026-12-06), from the adopted motif board to a checked candidate.
#   layout/logic/pass_a.sh            run from electronics/; works in tools/out/logic/passA-work/
# Every step is a script with its reasons in its docstring:
#   motif_silk.py      cell labels into the strip between the A and B plugs (outside every courtyard)
#   xt30_board.py      D103: the two 12 V XT60s become XT30s; displaced parts move; two power joins (mend)
#   motif_fiducial.py  fiducial 1 off the outlet body
#   motif_finish.py    unstub / signal / vias: the finisher for the copper the moves opened
#   motif_fanout.py    ground drops for the moved parts
#   via_standard.py    every via 0.3/0.6 (power_check.py re-derived via rule)
#   cell_strip.py      limb 1's CAN-FD terminator out of the label strip, beside limb 1's CAN contacts
#   pgood_route.py     LOGIC_5V_PGOOD without its detour (Pass B)
#   label_spots.py     plug labels clear of copper, courtyards and each other
#   via_nudge.py       stitching vias out from under a label with no other clear place
set -e
E=$(cd "$(dirname "$0")/../.." && pwd); cd "$E"
source layout/logic/finish-checks/env.sh
S=/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad
P=tools/.venv/bin/python; L=layout/logic; W=tools/out/logic/passA-work; B=$W/logic.kicad_pcb
q() { grep -v "Debug\|GetWidth\|leak\|destr\|waiting" || true; }
cp tools/out/logic/superseded/before-passA/logic.kicad_pcb $B     # the motif board as adopted before this pass
$P $L/motif_silk.py $B | q
cp $B $W/ref0.kicad_pcb
HEAVY_GB=6 $S/heavy.sh $P $L/xt30_board.py $W 2>&1 | q
$P $L/motif_fiducial.py $B 1 2>&1 | q
$P $L/motif_finish.py unstub $B $W/ref0.kicad_pcb 2>&1 | q
HEAVY_GB=8 $S/heavy.sh $P $L/motif_finish.py signal $B "ORIN_EN:Q_ORIN_REARM.3:R_ORIN_EN_B.1,ORIN_REARM:R_ORIN_REARM_PD.1:Q_ORIN_REARM.1,ORIN_REARM:Q_ORIN_REARM.1:U_RECOVERY.11" 2>&1 | q
$P $L/motif_fanout.py $B R_ORIN_REARM_PD,Q_ORIN_REARM 2>&1 | q
$P $L/via_standard.py $B 2>&1 | q
VIA_FIELDS="${VIA_FIELDS:-+5V_USBC_BANK2 24.8 69.0 27.8 72.8 2 26.6 71.0}"     # 'net x0 y0 x1 y1 count nx ny' per line: fields power_check.py finds short of vias
while read -r f; do [ -n "$f" ] && $P $L/motif_finish.py vias $B $f 2>&1 | q; done <<< "$VIA_FIELDS"
cp $B $W/ref1.kicad_pcb
$P $L/cell_strip.py $B 2>&1 | q
$P $L/motif_finish.py unstub $B $W/ref1.kicad_pcb 2>&1 | q
HEAVY_GB=8 $S/heavy.sh $P $L/motif_finish.py signal $B "XIAO_INTERNAL_CANFD2_H:R_INT_CANFD_TERM_1.1:POGO_XIAO1_CANH.1,XIAO_INTERNAL_CANFD2_L:R_INT_CANFD_TERM_1.2:POGO_XIAO1_CANL.1" 2>&1 | q
cp $B $W/ref2.kicad_pcb
$P layout/logic/motif_route.py rip $B $B LOGIC_5V_PGOOD 2>&1 | q
HEAVY_GB=8 $S/heavy.sh $P $L/motif_finish.py signal $B "LOGIC_5V_PGOOD:TP_5V_PGOOD.1:R_5V_PGOOD_PU.2,LOGIC_5V_PGOOD:R_5V_PGOOD_PU.2:U_BUCK_5V_BANK2.16" 2>&1 | q
# the bank-1 leg keeps the 12 V pours whole: run freely, it split the bank-1 input pour round C_BUCK5_B1_IN4
HEAVY_GB=8 $S/heavy.sh $P $L/motif_finish.py signal $B "LOGIC_5V_PGOOD:R_5V_PGOOD_PU.2:U_BUCK_5V_BANK1.16" "+12V_LOGIC" 2>&1 | q
$P $L/pgood_route.py $B $W/ref2.kicad_pcb 2>&1 | q
HEAVY_GB=8 $S/heavy.sh $P $L/motif_finish.py signal $B "LOGIC_5V_PGOOD:@31.6/82.1:U_BUCK_5V_BANK1.16" 2>&1 | q
$P $L/label_spots.py $B "${LABEL_MOVES:-12V IN@16.9,6.0,90;JETSON@25.3,6.0,90;USB 1@4.16,65.5;BAT@31.6,108.75;SYNC@35.29,106.07}" 2>&1 | q
# USB 2 has no clear place among the bank-2 via rows north of its plug: four stitching vias step aside in their pours
$P $L/via_nudge.py $B "1.95,48.05>1.95,48.95;3.75,48.05>7.0,48.05;5.55,48.05>5.55,48.95;3.2,46.7>3.2,46.0" 2>&1 | q
$P $L/label_spots.py $B "USB 2@4.16,47.5,0;CAN1@105.4,18.05;CAN2@105.4,41.85;CAN3@105.4,65.65;CAN4@105.4,94.05;SUPV@55.15,28.9" 2>&1 | q
$P $L/label_spots.py $B "CAN3@106.2,65.95;12V IN@16.8,6.0,90" 2>&1 | q     # after the 0.1 mm courtyard margin
$L/drc_summary.sh $B $W/drc-final.json | head -n 12
