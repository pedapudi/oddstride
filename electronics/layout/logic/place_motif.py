"""Module-cell motif (owner review, 2026-12-06): every XIAO socket carries its own plugs in one arrangement.

Cell, in module coordinates (centre at the origin, USB end toward +x, rotation 0):
  GH8 A  (-18.5, -5.35) rot 0, latch away from the module row (local -y)
  GH8 B  (-18.5, +5.35) rot 0, the same latch direction; A over B at the module's non-USB end
  CAN GH3 (+17.605, +11.0) rot 270, latch toward the east edge, below the USB centre line so
          the 15 mm USB plug path past the module end stays clear
  PHY chain between the module's USB end and the GH3; local recovery/boot parts under the module.
Limbs 1-4 use this cell at x = 88.6 mm, one row each. The supervisor uses the same cell turned
270 degrees in the west strip: its GH8 takes the A slot and its two wire taps take the B side.

  python place_motif.py <in.kicad_pcb> <out.kicad_pcb>   (writes positions next to out)
"""
import sys, csv, math, re
from pathlib import Path
import pcbnew as k

CX = 88.6
ROWS = {1: 12.2, 2: 36.0, 3: 59.8, 4: 88.2}
SUP = (49.8, 55.6, 270)
A_SLOT, B_SLOT = (-18.5, -5.35), (-18.5, 5.35)

POGO = {'BOOT': (1.082, -1.236), 'CANH': (-8.513, -4.047), 'CANL': (-9.983, -5.88), 'D11_RX': (3.862, 5.044),
        'D12_TX': (1.322, 5.044), 'NRST': (6.162, -1.236), 'USB_DM': (3.622, -1.236), 'USB_DP': (3.622, 1.294)}

def limb(n):
    """Every footprint of limb n, in module coordinates: ref -> (x, y, rot)."""
    c = {f'U_XIAO_{n}': (0, 0, 0), f'J_SOCKET_{n}_A': (0, -7.62, 0), f'J_SOCKET_{n}_B': (0, 7.62, 180),
         f'J_EXP_A_{n}': (*A_SLOT, 0), f'J_EXP_B_{n}': (*B_SLOT, 0),
         f'R_QWIIC_SDA_{n}': (-13.0, -0.9, 0), f'R_QWIIC_SCL_{n}': (-13.0, 0.9, 0),
         f'R_XIAO_BOOT0_PD_{n}': (-1.0, -1.236, 90), f'R_REC_BOOT_{n}': (1.3, -3.3, 0), f'R_REC_NRST_{n}': (5.5, -3.3, 0),
         f'C_XIAO_3V3_{n}': (4.79, 10.12, 0), f'D_XIAO_VBUS_{n}': (7.6, 2.1, 0),
         f'R_CAN_RX_SER_{n}': (8.0, 5.044, 0), f'R_CAN_TXD_PU_{n}': (9.0, -1.3, 90), f'C_CAN_PHY_VCC_{n}': (11.3, 2.6, 90),
         f'U_CAN_PHY_{n}': (15.8, 2.0, 0), f'C_CAN_PHY_VIO_{n}': (20.3, 3.9, 90),
         f'J_CAN_BUS_{n}': (17.605, 11.0, 270), f'R_CAN_TERM_{n}': (13.0, 11.0, 270), f'R_CAN_TERMB_{n}': (10.85, 11.0, 270)}
    c.update({f'POGO_XIAO{n}_{p}': (x, y, 0) for p, (x, y) in POGO.items()})
    return c

SUP_POGO = {'MTDI': (8.632, -1.2975), 'MTDO': (8.632, 1.2425), 'EN': (6.092, -1.2975), 'MTMS': (3.552, -1.2975),
            'MTCK': (3.552, 1.2425), 'USB_DM': (1.012, -1.2975), 'USB_DP': (1.012, 1.2425), 'VBAT': (.382, -4.4725)}

def supervisor():
    c = {'U_XIAO_SUP_5': (0, 0, 0), 'J_SOCKET_SUP_5_A': (0, -7.62, 0), 'J_SOCKET_SUP_5_B': (0, 7.62, 180),
         'J_EXP_SUP': (*A_SLOT, 0), 'C_XIAO_SUP_3V3': (4.79, 10.12, 0)}
    c.update({f'POGO_SUP_{p}': (x, y, 0) for p, (x, y) in SUP_POGO.items()})
    return c

def to_board(origin, cell):
    ox, oy, rot = origin
    a = math.radians(rot); ca, sa = round(math.cos(a), 9), round(math.sin(a), 9)
    return {r: (ox + x*ca + y*sa, oy - x*sa + y*ca, (rot + t) % 360) for r, (x, y, t) in cell.items()}

# Parts with their own places (absolute, mm): status lights, sync star, recovery, supervisor support.
FIXED = {
    # north pocket, west strip: lighting header, its fuse and buffer; power light
    'J_SUP_RGB_GPIO': (47.73, 17.46, 0), 'F_AUX_5V': (49.0, 12.5, 180),
    'U_RGB_BUF': (55.5, 21.0, 90), 'C_RGB_BUF': (55.5, 25.2, 0), 'R_RGB_PD': (58.6, 21.0, 90),
    'LED_BI_PWR_12V_5V': (46.0, 3.2, 0), 'R_LED_LOGIC_12V': (43.5, 7.5, 90), 'R_LED_LOGIC_5V': (49.4, 6.6, 0),
    'TP_3V3_CLEAN': (59.5, 3.0, 0),
    # supervisor taps on the B side of its port; supervisor parts under and beside its module
    'TP_SUP_D7': (47.8, 35.4, 90), 'TP_SUP_REC_P5': (47.8, 39.1, 90),
    'D_XIAO_SUP_VBUS': (45.5, 61.5, 90), 'Q_SUP_USB_DM': (46.5, 49.5, 0), 'Q_SUP_USB_DP': (52.5, 49.5, 0),
    'C_SUP_VBAT': (55.1, 53.1, 90),
    # south pocket: supervisor CAN transceiver, recovery expander, reset button, 3.3 V regulator
    'U_SUP_CANFD_PHY': (55.5, 72.5, 0), 'C_SUP_PHY_VCC': (50.5, 73.1, 90), 'C_SUP_PHY_VIO': (60.8, 74.4, 90),
    'R_SUP_CANFD_TXD_PU': (50.5, 69.6, 90), 'R_INT_CANFD_TERM_2': (61.2, 69.6, 90),
    'LED_BI_CANFD_ACT': (45.0, 68.0, 0), 'R_LED_CANFD1_ACT': (45.0, 70.9, 0),
    'SW_BTN_SUP_RST': (46.2, 78.6, 0),
    'U_RECOVERY': (56.0, 82.6, 0), 'C_RECOVERY': (60.9, 80.6, 90), 'R_ORIN_FLT_PU': (61.6, 85.9, 90),
    'Q_REC_BOOT': (56.0, 89.2, 0), 'R_REC_BOOT_PU': (60.6, 89.2, 90), 'R_REC_P5_PD': (51.4, 89.2, 90),
    'R_SUP_I2C_SDA_PU': (48.4, 85.0, 0), 'R_SUP_I2C_SCL_PU': (48.4, 87.0, 0),
    'U_LDO_3V3_CLEAN': (56.5, 97.2, 0), 'C_LDO3V3_IN': (50.3, 99.5, 180), 'C_LDO3V3_OUT': (50.3, 97.2, 180),
    # between rows 3 and 4: the sync star, its light and resistors
    'U_SYNC_STAR_BUF': (81.4, 74.0, 0), 'C_SYNC_BUF': (78.5, 74.0, 90),
    **{f'R_SYNC_{n}': (84.4 + 1.8*i, 74.0, 90) for i, n in enumerate(('1', '2', '3', '4', 'SUP'))},
    'LED_BI_3V3_SYNC': (94.9, 74.6, 0), 'R_LED_SYNC_1KHZ': (95.3, 77.6, 0), 'R_LED_LOGIC_3V3': (95.3, 72.0, 0),
    # internal CAN termination at the limb-1 end of the bus
    'R_INT_CANFD_TERM_1': (CX - 21.5, ROWS[1], 0),
}

def plan():
    pos = {}
    for n, cy in ROWS.items(): pos.update(to_board((CX, cy, 0), limb(n)))
    pos.update(to_board(SUP, supervisor()))
    pos.update(FIXED)
    return pos

def main(src, dst):
    b = k.LoadBoard(src)
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    pos = plan()
    missing = sorted(set(pos) - set(fps))
    if missing: raise SystemExit(f'not on the board: {missing}')
    old = {r: (k.ToMM(fps[r].GetPosition().x), k.ToMM(fps[r].GetPosition().y), fps[r].GetOrientationDegrees()) for r in pos}
    for r, (x, y, t) in pos.items():
        f = fps[r]; f.SetOrientationDegrees(t); f.SetPosition(k.VECTOR2I(k.FromMM(x), k.FromMM(y)))
    k.SaveBoard(dst, b)
    with open(Path(dst).with_name('motif-moves.csv'), 'w', newline='') as fh:
        w = csv.writer(fh); w.writerow(['ref', 'old_x', 'old_y', 'old_rot', 'x', 'y', 'rot'])
        for r in sorted(pos): w.writerow([r, *[round(v, 3) for v in old[r]], *[round(v, 3) for v in pos[r]]])
    print(len(pos), 'footprints placed')

if __name__ == '__main__':
    main(*sys.argv[1:3])
