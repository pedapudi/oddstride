#!/usr/bin/env python3
"""Write the usbpd board contract (electronics/usbpd/*.csv) from the pdn2 start state; rerunnable.

Owner (2026-12-05): "since the wiring is all done for this, can you preserve this circuit and PCB layout as a
separate optional board? let the interface be a 12V input" and "can you use a simple esp32 as the MCU? flashing
pads are impractical. should it have a USB C port for flashing?"

The 87 parts that left pdn2 keep their references, values and pin rows (layout/pdn2/ref-before-ext). Nets that
crossed into the rest of pdn2 are re-homed here:
  PDN_I2C_SDA/SCL -> I2C_SDA/SCL   bus now driven by the ESP32-C3 (IO4/IO5) with its own 4.7 k pull-ups
  CUT_REF, PROT_5V -> +3V3         port thermistor shed: both dividers and the comparator on one rail, so the
                                   ~95 C trip is ratiometric and unchanged
  USBC_EN -> USB_ALIVE             an over-temperature trip now pulls the heartbeat node low, which opens every
                                   CC line through Q_USB_CC1/Q_USB_CC2 (no eFuse on this board)
  USB_HB, PDN_PD2_EN               driven by ESP32-C3 IO6 and IO7 instead of the pdn2 expander P0/P1
New parts: XT30 male input with reverse-polarity PMOS and bulk, BAT54C OR of 12 V and PROG VBUS, a 3.3 V buck
(TPS560430X), the ESP32-C3-MINI-1 and the PROG USB-C sink.

usage (from electronics/): python3 layout/usbpd/contract.py
"""
import csv, shutil
from pathlib import Path

E = Path(__file__).resolve().parents[2]
REF = E / 'layout/pdn2/ref-before-ext'
DST = E / 'usbpd'
PDN2 = E / 'pdn2'
NETMAP = {'PDN_I2C_SDA': 'I2C_SDA', 'PDN_I2C_SCL': 'I2C_SCL', 'CUT_REF': '+3V3', 'PROT_5V': '+3V3', 'USBC_EN': 'USB_ALIVE'}
PFIELDS = ['ref', 'value', 'mpn', 'lcsc', 'footprint', 'subsystem', 'populate', 'class', 'notes']
R0603, C0603 = 'Resistor_SMD:R_0603_1608Metric', 'Capacitor_SMD:C_0603_1608Metric'


def rcsv(p):
    with p.open(newline='') as f: return list(csv.DictReader(f))


def wcsv(p, rows, fields):
    with p.open('w', newline='') as f:
        w = csv.DictWriter(f, fields, lineterminator='\n'); w.writeheader(); w.writerows(rows)


def moved():
    old = {r['ref'] for r in rcsv(REF / 'parts.csv')}
    now = {r['ref'] for r in rcsv(PDN2 / 'parts.csv')}
    return sorted(old - now - {'R_USBC_ILM2'})


def subsystem(ref):
    if ref.startswith(('U_PDN_PD_', 'J_PDN_USBC', 'L_PD_')) or ref[:5] in ('C_PD1', 'C_PD2', 'R_PD1', 'R_PD2', 'Q_PD1', 'Q_PD2', 'U_PD1', 'U_PD2'):
        return 'PD'
    return 'SAFE'


# ref, value, mpn, lcsc, footprint, subsystem, class, notes, {pad: (pin_name, net)}
def P(ref, value, mpn, lcsc, fp, sub, cls, notes, pins):
    return ref, dict(ref=ref, value=value, mpn=mpn, lcsc=lcsc, footprint=fp, subsystem=sub,
                     populate='0' if ref.startswith('H_MOUNT') else '1',    # unplated holes: not assembled (as pdn2)
                     **{'class': cls}, notes=notes), pins


def r10k(ref, a, b, sub, notes):
    return P(ref, '10kohm 1%', '0603WAF1002T5E', 'C25804', R0603, sub, 'Basic', notes, {'1': ('1', a), '2': ('2', b)})


MCU_PINS = {1: 'GND', 2: 'GND', 3: '3V3', 4: 'NC', 5: 'IO2', 6: 'IO3', 7: 'NC', 8: 'EN', 9: 'NC', 10: 'NC', 11: 'GND',
            12: 'IO0', 13: 'IO1', 14: 'GND', 15: 'NC', 16: 'IO10', 17: 'NC', 18: 'IO4', 19: 'IO5', 20: 'IO6', 21: 'IO7',
            22: 'IO8', 23: 'IO9', 24: 'NC', 25: 'NC', 26: 'IO18', 27: 'IO19', 28: 'NC', 29: 'NC', 30: 'RXD0', 31: 'TXD0',
            32: 'NC', 33: 'NC', 34: 'NC', 35: 'NC', **{k: 'GND' for k in range(36, 54)}}
MCU_NETS = {'GND': 'GND', '3V3': '+3V3', 'EN': 'MCU_EN', 'IO2': 'MCU_IO2', 'IO8': 'MCU_IO8', 'IO9': 'MCU_IO9',
            'IO4': 'I2C_SDA', 'IO5': 'I2C_SCL', 'IO6': 'USB_HB', 'IO7': 'PDN_PD2_EN', 'IO18': 'USB_DN', 'IO19': 'USB_DP'}

NEW = [
    P('J_IN', 'XT30PW-M 12 V input, right angle', 'XT30PW-M30.G.Y', 'C431092', 'board:XT30PW-M', 'INPUT', 'Extended',
      'male load side; mates the pdn2 12V EXT outlet (11.5-12.9 V, limited to 4.34-5.17 A upstream); 15 A, 500 V',
      {'1': ('+', '+12V_IN'), '2': ('-', 'GND'), 'MP': ('peg', '')}),
    P('Q_IN_RP', 'AO4407A -30 V P-MOSFET reverse-polarity switch', 'AO4407A', 'C2841482', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
      'INPUT', 'Extended', 'drain to the plug, source to the load; gate to ground: on through the body diode, off when reversed; 9.5 mOhm at 10 V',
      {'1': ('S', '+12V_USBC'), '2': ('S', '+12V_USBC'), '3': ('S', '+12V_USBC'), '4': ('G', 'IN_GATE'),
       '5': ('D', '+12V_IN'), '6': ('D', '+12V_IN'), '7': ('D', '+12V_IN'), '8': ('D', '+12V_IN')}),
    r10k('R_IN_G', 'IN_GATE', 'GND', 'INPUT', 'holds the input PMOS gate at ground; |Vgs| <= 13.2 V against 25 V'),
    P('C_IN_BULK', '220uF 35V polymer', 'MA35V220M8X9', 'C46550469', 'board:CP_D8_H9', 'INPUT', 'Extended',
      'input bulk for both MPQ4242B stages: 48 mOhm source characteristic impedance with 0.5 uH of cable, far below the 2.8 Ohm converter input',
      {'1': ('+', '+12V_USBC'), '2': ('-', 'GND')}),
    P('D_PWR', 'BAT54C common cathode, 12 V / PROG VBUS OR', 'BAT54C,215', 'C37704', 'Package_TO_SOT_SMD:SOT-23', 'INPUT', 'Extended',
      'MCU supply from the 12 V input or the PROG port; the PROG VBUS never reaches the PD ports',
      {'1': ('A1', '+12V_USBC'), '2': ('A2', 'PROG_VBUS'), '3': ('K', 'VIN_3V3')}),
    P('U_3V3', 'TPS560430X 3.3 V buck, 1.1 MHz PFM', 'TPS560430XDBVR', 'C524782', 'Package_TO_SOT_SMD:SOT-23-6', 'INPUT', 'Extended',
      '4-36 V in, 600 mA; replaces an LDO that would dissipate 0.33-0.41 W from 12.9 V',
      {'1': ('CB', '3V3_CB'), '2': ('GND', 'GND'), '3': ('FB', '3V3_FB'), '4': ('EN', 'VIN_3V3'), '5': ('VIN', 'VIN_3V3'), '6': ('SW', '3V3_SW')}),
    P('C_3V3_IN', '10uF 50V X5R', 'CL31A106KBHNNNE', 'C13585', 'Capacitor_SMD:C_1206_3216Metric', 'INPUT', 'Basic', 'buck input',
      {'1': ('1', 'VIN_3V3'), '2': ('2', 'GND')}),
    P('C_3V3_HF', '100nF 50V X7R', 'CC0603KRX7R9BB104', 'C14663', C0603, 'INPUT', 'Basic', 'buck input, at VIN and GND pins',
      {'1': ('1', 'VIN_3V3'), '2': ('2', 'GND')}),
    P('C_3V3_CB', '100nF 50V X7R', 'CC0603KRX7R9BB104', 'C14663', C0603, 'INPUT', 'Basic', 'bootstrap, CB to SW (TPS560430 pin 1)',
      {'1': ('1', '3V3_CB'), '2': ('2', '3V3_SW')}),
    P('L_3V3', '10uH 1.5 A shielded', 'SWPA4030S100MT', 'C38117', 'Inductor_SMD:L_Sunlord_SWPA4018S', 'INPUT', 'Extended',
      'Sunlord SWPA40xx series share one 4.0 x 4.0 land pattern; ripple 0.23 A at 13.2 V; saturation 2.4 A over the 0.98 A valley limit',
      {'1': ('1', '3V3_SW'), '2': ('2', '+3V3')}),
    P('R_3V3_FBT', '47kohm 1%', '0603WAF4702T5E', 'C25819', R0603, 'INPUT', 'Basic', 'Vout = 1.0 V x (1 + 47k/20k) = 3.35 V; 3.25-3.45 V at the corners',
      {'1': ('1', '+3V3'), '2': ('2', '3V3_FB')}),
    P('R_3V3_FBB', '20kohm 1%', '0603WAF2002T5E', 'C4184', R0603, 'INPUT', 'Basic', 'feedback bottom',
      {'1': ('1', '3V3_FB'), '2': ('2', 'GND')}),
    P('C_3V3_OUT', '22uF 25V X5R', 'CL21A226MAQNNNE', 'C45783', 'Capacitor_SMD:C_0805_2012Metric', 'INPUT', 'Basic',
      'buck output (TPS560430 table: 22 uF at 3.3 V, 1.1 MHz) and the module bulk',
      {'1': ('1', '+3V3'), '2': ('2', 'GND')}),
    P('U_MCU', 'ESP32-C3-MINI-1 (4 MB flash), radio disabled', 'ESP32-C3-MINI-1-N4', 'C2838502', 'board:ESP32-C3-MINI-1', 'CTRL', 'Extended',
      'IO4 SDA, IO5 SCL, IO6 heartbeat, IO7 port-2 enable, IO18/IO19 native USB Serial/JTAG for flashing',
      {str(k): (n, MCU_NETS.get(n, '')) for k, n in MCU_PINS.items()}),
    P('C_MCU', '100nF 50V X7R', 'CC0603KRX7R9BB104', 'C14663', C0603, 'CTRL', 'Basic', 'at module 3V3 pin 3',
      {'1': ('1', '+3V3'), '2': ('2', 'GND')}),
    r10k('R_MCU_EN', '+3V3', 'MCU_EN', 'CTRL', 'EN RC delay (Espressif: 10 k and 1 uF)'),
    P('C_MCU_EN', '1uF 50V X5R', 'CL10A105KB8NNNC', 'C15849', C0603, 'CTRL', 'Basic', 'EN RC delay', {'1': ('1', 'MCU_EN'), '2': ('2', 'GND')}),
    r10k('R_MCU_IO2', '+3V3', 'MCU_IO2', 'CTRL', 'strap: GPIO2 high for SPI and USB download boot'),
    r10k('R_MCU_IO8', '+3V3', 'MCU_IO8', 'CTRL', 'strap: GPIO8 high so download mode is possible'),
    r10k('R_MCU_IO9', '+3V3', 'MCU_IO9', 'CTRL', 'strap: GPIO9 high boots from flash; USB Serial/JTAG enters download mode without a button'),
    P('R_I2C_SDA', '4.7kohm 1%', '0603WAF4701T5E', 'C23162', R0603, 'CTRL', 'Basic', 'I2C pull-up to 3.3 V', {'1': ('1', '+3V3'), '2': ('2', 'I2C_SDA')}),
    P('R_I2C_SCL', '4.7kohm 1%', '0603WAF4701T5E', 'C23162', R0603, 'CTRL', 'Basic', 'I2C pull-up to 3.3 V', {'1': ('1', '+3V3'), '2': ('2', 'I2C_SCL')}),
    P('J_PROG', 'USB-C receptacle PROG (sink, USB 2.0)', 'TYPE-C-31-M-12', 'C165948', 'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12',
      'PROG', 'Extended', 'flashing and console only; its VBUS feeds the MCU buck through D_PWR and no other node',
      {'A1': ('GND', 'GND'), 'A4': ('VBUS', 'PROG_VBUS'), 'A5': ('CC1', 'PROG_CC1'), 'A6': ('DP1', 'USB_DP'), 'A7': ('DN1', 'USB_DN'),
       'A8': ('SBU1', ''), 'A9': ('VBUS', 'PROG_VBUS'), 'A12': ('GND', 'GND'), 'B1': ('GND', 'GND'), 'B4': ('VBUS', 'PROG_VBUS'),
       'B5': ('CC2', 'PROG_CC2'), 'B6': ('DP2', 'USB_DP'), 'B7': ('DN2', 'USB_DN'), 'B8': ('SBU2', ''), 'B9': ('VBUS', 'PROG_VBUS'),
       'B12': ('GND', 'GND'), 'S1': ('shield', 'GND'), '': ('mechanical', '')}),
    P('R_PROG_CC1', '5.1kohm 1%', '0603WAF5101T5E', 'C23186', R0603, 'PROG', 'Basic', 'Rd: sink only', {'1': ('1', 'PROG_CC1'), '2': ('2', 'GND')}),
    P('R_PROG_CC2', '5.1kohm 1%', '0603WAF5101T5E', 'C23186', R0603, 'PROG', 'Basic', 'Rd: sink only', {'1': ('1', 'PROG_CC2'), '2': ('2', 'GND')}),
    P('U_PROG_ESD', 'USBLC6-2SC6 ESD, D+ D- VBUS', 'USBLC6-2SC6', 'C2827654', 'Package_TO_SOT_SMD:SOT-23-6', 'PROG', 'Extended',
      'IEC 61000-4-2 on the PROG data lines and VBUS',
      {'1': ('IO1', 'USB_DP'), '2': ('GND', 'GND'), '3': ('IO2', 'USB_DN'), '4': ('IO2', 'USB_DN'), '5': ('VBUS', 'PROG_VBUS'), '6': ('IO1', 'USB_DP')}),
    P('H_MOUNT_1', 'M3 hole', '', '', 'MountingHole:MountingHole_3.2mm_M3', 'MOUNT', 'none', 'board mounting, unplated; the pdn2 H_MOUNT_5 position',
      {'': ('hole', '')}),
    P('H_MOUNT_2', 'M3 hole', '', '', 'MountingHole:MountingHole_3.2mm_M3', 'MOUNT', 'none', 'board mounting, unplated; within 25 mm of the input plug',
      {'': ('hole', '')}),
]
NOTES = {
    'U_USB_TEMP': 'Independent port thermistor shed: either channel hot pulls USB_ALIVE low and opens every CC line. Supply and dividers on +3V3 (ratiometric).',
    'D_USB_TEMP': 'Either thermal channel pulls the heartbeat node low',
    'C_USB_TEMP': 'comparator supply decoupling',
    'R_PD2_EN': 'chip 2 held disabled until the MCU drives IO7 high',
}


def main():
    DST.mkdir(exist_ok=True); (DST / 'lib.pretty').mkdir(exist_ok=True)
    refs = moved()
    parts = [r for r in rcsv(REF / 'parts.csv') if r['ref'] in refs]
    for r in parts:
        r['subsystem'] = subsystem(r['ref'])
        if r['ref'] in NOTES: r['notes'] = NOTES[r['ref']]
        if r['ref'] == 'U_USB_TEMP': r['value'] = 'LM2903B port temperature comparator'
    rows = []
    for r in rcsv(REF / 'netlist.csv'):
        if r['ref'] in refs:
            r['net'] = NETMAP.get(r['net'], r['net']); rows.append(r)
    for ref, part, pins in NEW:
        parts.append(part)
        rows += [dict(ref=ref, pad=k, pin_name=v[0], net=v[1]) for k, v in pins.items()]
    wcsv(DST / 'parts.csv', parts, PFIELDS)
    wcsv(DST / 'netlist.csv', rows, ['ref', 'pad', 'pin_name', 'net'])
    wcsv(DST / 'subsystems.csv', [
        dict(subsystem='INPUT', title='12 V input, reverse-polarity switch, bulk and 3.3 V supply', edge='W', neighbors='PD CTRL', notes='Shared ground'),
        dict(subsystem='CTRL', title='ESP32-C3 settings writer, heartbeat and port thermal shed', edge='W', neighbors='INPUT PROG PD', notes='Shared ground'),
        dict(subsystem='PROG', title='USB-C flashing port', edge='W', neighbors='CTRL', notes='Sink only'),
        dict(subsystem='PD', title='Two MPQ4242B USB-C PD ports (from pdn2)', edge='E', neighbors='INPUT CTRL', notes='Shared ground'),
        dict(subsystem='SAFE', title='Heartbeat CC cutoff and port thermistors (from pdn2)', edge='C', neighbors='CTRL PD', notes='Shared ground'),
        dict(subsystem='MOUNT', title='Board mounting holes', edge='C', neighbors='', notes=''),
    ], ['subsystem', 'title', 'edge', 'neighbors', 'notes'])
    nc = rcsv(REF / 'netclasses.csv'); fields = list(nc[0]); keep = []
    for r in nc:
        if r['class'] == 'USB12':
            r.update(nets='+12V_IN +12V_USBC PDN_PD*_SW1 PDN_PD*_SW2', current_a='5.2',
                     notes='track_mm is the narrowest pad to reach; input limited upstream to 5.17 A; needs about 1.1 mm of 2 oz outer copper for 20 K')
        if r['class'] in ('USB12', 'PDOUT', 'SIG', 'GNDMAIN', 'USB temperature sensing'): keep.append(r)
    keep.insert(3, dict(zip(fields, ['V3V3', '+3V3 VIN_3V3 3V3_SW PROG_VBUS', '0.6', '0.3', '0.2', '0.3', '0.6', 'track', '', '',
                                     'MCU supply: under 0.1 A; 0.6 A is the buck limit'])))
    wcsv(DST / 'netclasses.csv', keep, fields)
    shutil.copy2(REF / 'usb_settings.csv', DST / 'usb_settings.csv')
    for n in ('QFN-22_4x5_MPQ4242', 'IND_SRP1265', 'CP_D8_H9', 'R_2512_MCSF_4Pad', 'USB_C_Receptacle_GCT_USB4105'):
        shutil.copy2(PDN2 / 'lib.pretty' / f'{n}.kicad_mod', DST / 'lib.pretty' / f'{n}.kicad_mod')
    print(len(parts), 'parts,', len(rows), 'pins;', len(refs), 'from pdn2')


if __name__ == '__main__':
    main()
