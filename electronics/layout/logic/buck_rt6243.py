#!/usr/bin/env python3
"""5 V stages: Richtek RT6243B in place of the TPS56C215; one TMP1075 at the stage land (2026-12-07).

Why: the TPS56C215RNNR (C473372) had 1 in JLC stock, so the board could not be built. Owner: "popular, high
quality parts are by far the preference. less reliance on extended parts is important. supply is a part of DFMA."
No Basic or Preferred buck of 8 A or more exists at JLC. The RT6243BGQVF (C20623218, 4,540 in stock) has the
TPS56C215's pin-out and land pattern (BOOT 1, VIN 2/11, PGND 3-5/8-10, SW 6-7, AGND 12, FB 13, SS 14, EN 15,
PGOOD 16, VCC 17, MODE 18; Richtek DS6243A/B-01 p.2 and the land drawing p.31), the same MODE table (the fitted
200k/10k still selects 400 kHz, forced continuous, the 11.73-15.87 A valley limit), the same 0.6 V reference and
a 6 uA soft-start current (100 nF: 10 ms). Fallbacks in the same land: RTQ2822WGQVF (C5456960, same silicon,
limits specified over junction temperature) and TPS568215RNNR (C473367, 8 A, TI: "pin-to-pin compatible with
TPS56C215").
Changes per stage the RT6243B needs:
  EN: the B version pulls EN low inside (2.5 uA), so an open EN never starts. One divider for both stages,
    100k from +12V_LOGIC and 22k to ground: 2.16 V at 12 V, 2.53 V at the 14.04 V the computer board's
    over-voltage path lets through (under the TI fallback's 6.5 V EN rating); rising threshold 1.3 V max, so both
    stages start above about 7.2 V input. Both stages start together, as they did with EN open.
  FB: Richtek requires 100 ohm between the divider and FB when a feed-forward capacitor is fitted (Table 2 note 2).
    The divider node becomes BUCK5_Bn_FB_DIV.
  Feed-forward: 100 pF C0G (Richtek 100-200 pF for 5 V; TI 100-220 pF), Basic C14858, in place of 220 pF X7R.
Thermal: Richtek's 12 V to 5.5 V, 400 kHz curve reads about 96.7 % at 6 A; the conducted-cooling check budgets
93 % (2.01 W and 2.36 W per stage), so it stays valid.

TMP1075 (C2864807, same part as the power boards) on the supervisor I2C at 0x49 (A0 to 3.3 V; 0x48 is the motor
core's, 0x4A the computer board's), on top over the stage land between the two converters, so the supervisor sees
this board's hottest region for fan control. ALERT open.

usage (from electronics/, after layout/logic/any_xiao.py): tools/.venv/bin/python layout/logic/buck_rt6243.py
"""
import csv, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools'), str(E / 'logic')]
from common import Contract, pcb, nm, mm
from any_xiao import SRC, OUT, WORK, edit_csv, regenerate_schematic, add_part, nets_from_contract, NEW_REFS
from shapely.geometry import Polygon, Point, LineString

R6 = 'Resistor_SMD:R_0603_1608Metric'; C6 = 'Capacitor_SMD:C_0603_1608Metric'
R4 = 'Resistor_SMD:R_0402_1005Metric'   # the new control resistors are 0402 (Basic) so they fit beside the pins they serve
BUCK_NOTE = ('RT6243BGQVF, 400 kHz, forced continuous, 11.73-15.87 A valley limit (MODE 200k/10k), EN from '
             'R_BUCK5_EN_T/B. Same land as TPS56C215. Fallbacks: RTQ2822WGQVF C5456960, TPS568215RNNR C473367')
NEW_PARTS = [
    ['R_BUCK5_EN_T', '100k 1%', '0402WGF1003TCE', 'C25741', R4, 'BUCK1', '1', 'Basic',
     'EN divider top, both stages: RT6243B pulls EN low inside; 2.16 V at 12 V, 2.53 V at 14.04 V'],
    ['R_BUCK5_EN_B', '22k 1%', '0402WGF2202TCE', 'C25768', R4, 'BUCK1', '1', 'Basic', 'EN divider bottom, both stages'],
    ['R_BUCK5_B1_FB_RT', '100R 1%', '0402WGF1000TCE', 'C25076', R4, 'BUCK1', '1', 'Basic',
     'Between divider and FB pin, at the pin; Richtek requires it with a feed-forward capacitor (Table 2 note 2)'],
    ['R_BUCK5_B2_FB_RT', '100R 1%', '0402WGF1000TCE', 'C25076', R4, 'BUCK2', '1', 'Basic',
     'Between divider and FB pin, at the pin; Richtek requires it with a feed-forward capacitor (Table 2 note 2)'],
    ['U_LOGIC_TEMP', 'TMP1075 board temperature', 'TMP1075DGKR', 'C2864807', 'board:VSSOP-8_3x3mm_P0.65mm_DGK',
     'SUPERVISOR', '1', 'Extended', 'Address 0x49 (A0 at 3.3 V, A1 and A2 at GND). Over the 5 V stage land between '
     'the converters; the supervisor reads it for fan control. ALERT open.'],
    ['C_LOGIC_TEMP', '100nF 50V X7R', 'CC0603KRX7R9BB104', 'C14663', C6, 'SUPERVISOR', '1', 'Basic', ''],
]
NEW_PINS = [
    ['R_BUCK5_EN_T', '1', '1', '+12V_LOGIC'], ['R_BUCK5_EN_T', '2', '2', 'BUCK5_EN'],
    ['R_BUCK5_EN_B', '1', '1', 'BUCK5_EN'], ['R_BUCK5_EN_B', '2', '2', 'LOGIC_GND'],
    ['R_BUCK5_B1_FB_RT', '1', '1', 'BUCK5_B1_FB_DIV'], ['R_BUCK5_B1_FB_RT', '2', '2', 'BUCK5_B1_FB'],
    ['R_BUCK5_B2_FB_RT', '1', '1', 'BUCK5_B2_FB_DIV'], ['R_BUCK5_B2_FB_RT', '2', '2', 'BUCK5_B2_FB'],
    ['U_LOGIC_TEMP', '1', 'SDA', 'SUP_I2C_SDA'], ['U_LOGIC_TEMP', '2', 'SCL', 'SUP_I2C_SCL'],
    ['U_LOGIC_TEMP', '3', 'ALERT', ''], ['U_LOGIC_TEMP', '4', 'GND', 'LOGIC_GND'],
    ['U_LOGIC_TEMP', '5', 'A2', 'LOGIC_GND'], ['U_LOGIC_TEMP', '6', 'A1', 'LOGIC_GND'],
    ['U_LOGIC_TEMP', '7', 'A0', '+3V3_CLEAN'], ['U_LOGIC_TEMP', '8', 'V+', '+3V3_CLEAN'],
    ['C_LOGIC_TEMP', '1', '1', '+3V3_CLEAN'], ['C_LOGIC_TEMP', '2', '2', 'LOGIC_GND'],
]
# near points for the free-spot search: EN divider between the two converters' EN pins, each FB resistor at its
# FB pin, the sensor over the land between the stages, its capacitor at its supply pin
# FB resistors: on the old FB run, next to the FB pin (bank 1 on its straight top-layer piece at y 94.9; bank 2 beside
# the pin's via). EN divider: beside bank 1's EN pin; bank 2's EN is reached along the inner-layer power-good path.
# Bank 2: the FB resistor sits beside the divider and the soft-start capacitor turns to lie along pin 14's row
# (FIXED, centre and rotation, checked against the pads around them in any_xiao_links.py), which frees pin 15's
# row for EN. The EN divider sits between the two converters, where both EN vias are within reach.
FIXED = {'R_BUCK5_B2_FB_RT': (13.7, 77.35, 0), 'C_BUCK5_B2_SS': (16.22, 78.2, 180)}
NEAR = {'R_BUCK5_B1_FB_RT': (19.15, 95.1), 'R_BUCK5_EN_T': (14.0, 84.5), 'R_BUCK5_EN_B': (14.0, 86.0),
        'U_LOGIC_TEMP': [(36.0, 88.0), (44.0, 92.0), (45.0, 75.0), (30.0, 102.0), (48.0, 100.0)], 'C_LOGIC_TEMP': None}
REACH = {'R_BUCK5_B1_FB_RT': 1.5, 'R_BUCK5_EN_T': 3, 'R_BUCK5_EN_B': 3, 'U_LOGIC_TEMP': 8, 'C_LOGIC_TEMP': 4}
FB_DIV = {k: f'BUCK5_B{k}_FB_DIV' for k in '12'}


def sources():
    def parts(rows):
        for r in rows:
            if r[0] in ('U_BUCK_5V_BANK1', 'U_BUCK_5V_BANK2'):
                r[1:4] = ['RT6243B 12 A buck', 'RT6243BGQVF', 'C20623218']; r[8] = BUCK_NOTE
            if r[0] in ('C_BUCK5_B1_FF', 'C_BUCK5_B2_FF'):
                r[1:4] = ['100pF 50V C0G', 'CL10C101JB8NNNC', 'C14858']; r[8] = 'Feed-forward, across FB_TOP (Richtek 100-200 pF)'
        return rows + NEW_PARTS
    def netlist(rows):
        for r in rows:
            k = r[0][len('R_BUCK5_B'):][:1] if r[0].startswith(('R_BUCK5_B', 'C_BUCK5_B')) else None
            if r[0] in ('R_BUCK5_B1_FB_TOP', 'R_BUCK5_B1_FB_BOT', 'C_BUCK5_B1_FF') and r[3] == 'BUCK5_B1_FB': r[3] = FB_DIV['1']
            if r[0] in ('R_BUCK5_B2_FB_TOP', 'R_BUCK5_B2_FB_BOT', 'C_BUCK5_B2_FF') and r[3] == 'BUCK5_B2_FB': r[3] = FB_DIV['2']
            if r[0] in ('U_BUCK_5V_BANK1', 'U_BUCK_5V_BANK2') and r[1] == '15': r[3] = 'BUCK5_EN'
        return rows + NEW_PINS
    edit_csv(SRC / 'parts.csv', parts); edit_csv(SRC / 'netlist.csv', netlist)
    for d in (SRC / 'lib.pretty', OUT / 'lib.pretty', WORK / 'lib.pretty'):
        f = 'VSSOP-8_3x3mm_P0.65mm_DGK.kicad_mod'
        if not (d / f).exists(): shutil.copy2(E / 'pdn2/lib.pretty' / f, d / f)


def rip_net(b, net):
    n = 0
    for t in list(b.GetTracks()):
        if t.GetNetname() == net: b.RemoveNative(t); n += 1
    for z in list(b.Zones()):
        if z.GetNetname() == net and not z.GetIsRuleArea(): b.RemoveNative(z); n += 1
    return n


def board(c, root, meta):
    import free_spot as fs
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    W = WORK / 'logic.kicad_pcb'
    b = pcb.LoadBoard(str(W))
    # the old FB run stays and becomes the divider node, except its first piece at the pin, where the 100 ohm goes:
    # bank 1 the top-layer run from pin 13 to (18.2, 94.9); bank 2 the top-layer link from pin 13 to its via
    near_pin = {'1': lambda x, y: x > 18.15 and 94.8 < y < 95.5, '2': lambda x, y: x > 17.5 and 77.6 < y < 77.9}
    for k in '12':
        div = b.FindNet(FB_DIV[k]) or pcb.NETINFO_ITEM(b, FB_DIV[k], max(b.GetNetsByNetcode().keys()) + 1)
        if b.FindNet(FB_DIV[k]) is None: b.Add(div)
        for t in list(b.GetTracks()):
            if t.GetNetname() != f'BUCK5_B{k}_FB': continue
            ends = [(mm(p.x), mm(p.y)) for p in ((t.GetStart(), t.GetEnd()) if t.Type() != pcb.PCB_VIA_T else (t.GetPosition(),))]
            if t.Type() != pcb.PCB_VIA_T and t.GetLayer() == pcb.F_Cu and all(near_pin[k](*e) for e in ends): b.RemoveNative(t)
            else: t.SetNet(b.FindNet(FB_DIV[k]))
    placed = {}
    for ref, xyr in FIXED.items():
        if b.FindFootprintByReference(ref) is None: add_part(c, b, ref, xyr, path(ref))
        fs.move(b, ref, xyr); placed[ref] = xyr; print('placed', ref, xyr)
    for ref, near in NEAR.items():
        if near is None:
            if True:
                u = b.FindFootprintByReference('U_LOGIC_TEMP')
                p = next(q for q in u.Pads() if q.GetNumber() == '8').GetPosition(); near = (mm(p.x), mm(p.y))
        f = add_part(c, b, ref, (150, 150, 0), path(ref))
        nets_from_contract(c, b)
        nears = near if isinstance(near, list) else [near]
        spot = next((s for nr in nears for r in (REACH[ref], REACH[ref] + 2, REACH[ref] + 4) for s in [fs.find(b, ref, nr, reach=r, clear=.15)] if s), None)
        assert spot, ref
        fs.move(b, ref, spot); placed[ref] = spot; print('placed', ref, spot)
    nets_from_contract(c, b)
    def pos(rows):
        return [r for r in rows if r[0] not in placed] + [[k, f'{x:g}', f'{y:g}', f'{a:g}', 'top'] for k, (x, y, a) in placed.items()]
    edit_csv(SRC / 'positions.csv', pos); edit_csv(OUT / 'positions.csv', pos)
    pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(str(W), b)
    from common import overlaps
    print('courtyard overlaps', [o for o in overlaps(b) if any(r in placed for r in o)])


def main():
    NEW_REFS.update(NEAR); NEW_REFS.add('R_BUCK5_B2_FB_RT')
    sources()
    c, root, meta = regenerate_schematic()
    board(c, root, meta)


if __name__ == '__main__':
    main()
