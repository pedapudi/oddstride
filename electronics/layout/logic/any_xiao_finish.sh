#!/bin/bash
# Supervisor rework, 5 V stage swap and header rework (2026-12-07): rebuild the work board from the sources and
# lay the copper the three scripts removed. Run from electronics/. One heavy job at a time.
# --adopt (after a clean DRC and verify) copies the work board into tools/out/logic.
#   any_xiao.py      module-independent supervisor (restores sources from superseded/before-any-xiao first)
#   buck_rt6243.py   RT6243B 5 V stages, EN divider, FB series resistors, TMP1075
#   headers.py       J_SBC_SYNC and the ARGB header with pin names
set -e
cd "$(dirname "$0")/../.."; source layout/logic/finish-checks/env.sh
PY=tools/.venv/bin/python; W=tools/out/logic/any-xiao-work/logic.kicad_pcb
if [ "$1" == "--adopt" ]; then
  # adopt the checked work board: refuses unless DRC reads 0 errors, 0 unconnected, 0 parity. The board it replaces is
  # already kept in superseded/before-any-xiao (any_xiao.py's backup). Positions are rewritten from the board.
  $PY - $W <<'PY'
import csv, json, shutil, sys
from pathlib import Path
sys.path[:0] = ['tools']
from common import pcb
w = Path(sys.argv[1]); out = Path('tools/out/logic')
d = json.loads(w.with_name('logic-drc.json').read_text())
n = (sum(v['severity'] == 'error' for v in d['violations']), len(d['unconnected_items']), len(d['schematic_parity']))
if n != (0, 0, 0): raise SystemExit(f'not adopted: DRC {n}')
for name in ('logic.kicad_pcb', 'logic.kicad_dru'): shutil.copy2(w.parent / name, out / name)
b = pcb.LoadBoard(str(out / 'logic.kicad_pcb')); mm = pcb.ToMM
for p in (Path('logic/positions.csv'), out / 'positions.csv'):
    rows = list(csv.DictReader(p.open(newline=''))); k = 0
    for r in rows:   # rows whose part moved take the board's place; the rest keep their text
        f = b.FindFootprintByReference(r['ref'])
        if f is None: raise SystemExit(f'{r["ref"]} not on the board')
        q = f.GetPosition(); a = round(f.GetOrientationDegrees(), 3) % 360
        if abs(float(r['x']) - mm(q.x)) + abs(float(r['y']) - mm(q.y)) > 1e-3 or abs((float(r['rotation']) - a + 180) % 360 - 180) > 1e-3:
            r.update(x=round(mm(q.x), 3), y=round(mm(q.y), 3), rotation=int(a) if a == int(a) else a); k += 1
    print(p, 'rows moved', k)
    with p.open('w', newline='') as fh:
        wr = csv.DictWriter(fh, ['ref', 'x', 'y', 'rotation', 'side'], lineterminator='\n'); wr.writeheader(); wr.writerows(rows)
print('adopted', w)
PY
  exit
fi
REF=tools/out/logic/superseded/before-any-xiao/logic.kicad_pcb
if [ "$1" != "--route-only" ]; then
  $PY layout/logic/any_xiao.py; $PY layout/logic/buck_rt6243.py; $PY layout/logic/alternatives_notes.py $W; $PY layout/logic/headers.py
  $PY layout/logic/motif_finish.py unstub $W $REF SUP_I2C_SDA,+3V3_CLEAN
  $PY layout/logic/motif_fanout.py $W R_SUP_I2C_SDA_PU,R_SUP_I2C_SCL_PU,J_QWIIC_SUP_PDN,J_LOGIC_OLED_I2C,J_EXP_SUP,U_RECOVERY,C_RECOVERY,R_REC_P7_PU,R_SUP_CANFD_TXD_PU,R_LED_CANFD1_ACT,U_SUP_CANFD_PHY,C_SUP_PHY_VIO,J_USBC_SUP,D_XIAO_SUP_VBUS,R_BUCK5_EN_T,R_BUCK5_EN_B,U_LOGIC_TEMP,C_LOGIC_TEMP
fi
$PY layout/logic/any_xiao_links.py $W
# short local runs first, so the long ones route around them. Pours of these nets stay whole (KEEP): a run through
# them would split them (the 12 V input pours, the fan outputs, the camera port VBUS). Ground and the 5 V and 3.3 V
# pours cover most of the top layer and have planes beneath, so runs may pass through them
KEEP=+12V_LOGIC,FAN1_12V,FAN2_12V,USBC_DATA_15W_1_VBUS,USBC_DATA_15W_2_VBUS
S=BUCK5_EN:R_BUCK5_EN_B.1:R_BUCK5_EN_T.2,BUCK5_EN:R_BUCK5_EN_B.1:@17.2/96.25
S=$S,+3V3_CLEAN:U_LOGIC_TEMP.8:R_SUP_I2C_SDA_PU.1,LOGIC_5V_PGOOD:@57.75/83.58:@12.2/92.95
S=$S,XIAO_SUP_USB_DM:J_USBC_SUP.B7:J_USBC_SUP.A7,XIAO_SUP_USB_DP:J_USBC_SUP.A6:J_USBC_SUP.B6
S=$S,XIAO_SUP_USB_DM:Q_SUP_USB_DM.3:J_USBC_SUP.B7,XIAO_SUP_USB_DP:Q_SUP_USB_DP.3:J_USBC_SUP.B6
S=$S,XIAO_SUP_VBUS_5V_IN:D_XIAO_SUP_VBUS.1:U_XIAO_SUP_5.14
S=$S,SBC_SYNC_RAW:J_SBC_SYNC.2:R_SYNC_PULLDOWN.1
S=$S,SUP_TWAI1_RX_NET:U_XIAO_SUP_5.9:U_SUP_CANFD_PHY.4,SUP_TWAI1_TX_NET:U_XIAO_SUP_5.10:U_SUP_CANFD_PHY.1
S=$S,SUP_REC_P5:J_EXP_SUP.7:TP_SUP_REC_P5.1,SUP_REC_P5:J_EXP_SUP.7:U_RECOVERY.10
S=$S,SUP_I2C_SCL:U_XIAO_SUP_5.6:@56.91/79.06
S=$S,SUP_I2C_SDA:U_LOGIC_TEMP.1:R_SUP_I2C_SDA_PU.2,SUP_I2C_SCL:U_LOGIC_TEMP.2:R_SUP_I2C_SCL_PU.2
S=$S,SUP_FAN2_TACH:R_FAN_2_TACH.2:U_XIAO_SUP_5.7
S=$S,SUP_FAN_PWM:U_XIAO_SUP_5.8:TP_SUP_D7.1,SUP_FAN_PWM:TP_SUP_D7.1:R_FAN_PWM_PD.1,SUP_FAN_PWM:R_FAN_PWM_PD.1:Q_FAN_1_PWM.1,SUP_FAN_PWM:Q_FAN_1_PWM.1:Q_FAN_2_PWM.1
S=$S,SBC_SYNC_RAW:R_SYNC_PULLDOWN.1:U_SYNC_STAR_BUF.2
S=$S,XIAO4_USB_DM:U_USB_HUB_2.7:POGO_XIAO4_USB_DM.1,XIAO4_USB_DP:U_USB_HUB_2.8:POGO_XIAO4_USB_DP.1
ROUTE_DEADLINE=${ROUTE_DEADLINE:-300} $PY layout/logic/motif_finish.py signal $W "$S" "$KEEP"
$PY layout/logic/motif_finish.py necks $W
$PY layout/logic/motif_finish.py unstub $W $REF SUP_I2C_SDA,+3V3_CLEAN
bash layout/logic/drc_summary.sh $W
