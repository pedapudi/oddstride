"""Build the proposed D91 contract from the fitted D88 circuit tables."""
import csv
from pathlib import Path

source = Path('pdn')
target = Path('tools/out/pdn/.work/d91/pdn')


def read(name):
    with (source / name).open(newline='') as stream:
        reader = csv.DictReader(stream)
        return reader.fieldnames, list(reader)


def write(name, headings, entries):
    with (target / name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, headings, lineterminator='\n')
        writer.writeheader()
        writer.writerows(entries)


part_fields, parts = read('parts.csv')
pin_fields, pins = read('netlist.csv')
references = {part['ref']: part for part in parts}
keep = {'U_OFF_CMP', 'Q_OFF_SENSE', 'R_OFF_GATE', 'Q_OFF_HOLD', 'R_OFF_P6', 'C_OFF_BYP'}
removed = {ref for ref in references if '_OFF_' in ref and ref not in keep}
removed |= {'D_OFF_OR', 'D_OFF_RESET'}
parts = [p for p in parts if p['ref'] not in removed]
pins = [p for p in pins if p['ref'] not in removed]
gnd = 'PWR_GND'
v5 = 'BTN_5V'
reset = 'BTN_CLR_N'
pb = 'BUTTON_N'
fused = 'VBAT_PROT'
switched = 'AUX_SWITCHED'
drain = 'VBAT_AUX_DRAIN'
aux = 'VBAT_AUX'
res0603 = 'Resistor_SMD:R_0603_1608Metric'
cap0603 = 'Capacitor_SMD:C_0603_1608Metric'


def rewired(ref, pad, net, pin_name=None):
    row = next(p for p in pins if p['ref'] == ref and p['pad'] == str(pad))
    row['net'] = net
    if pin_name:
        row['pin_name'] = pin_name


def add(ref, value, mpn, lcsc, footprint, rows, catalog='Extended', notes=''):
    item = dict(ref=ref, value=value, mpn=mpn, lcsc=lcsc, footprint=footprint,
                subsystem='AUX', populate='1', notes=notes, **{'class': catalog})
    parts.append(item)
    for pad, (name, net) in enumerate(rows, 1):
        pins.append(dict(ref=ref, pad=str(pad), pin_name=name, net=net))


def clone(ref, template, first, second):
    p = references[template]
    add(ref, p['value'], p['mpn'], p['lcsc'], p['footprint'], [('1', first), ('2', second)], p['class'])


def resistor(ref, ohms, marking, lcsc, a, b, catalog='Basic'):
    add(ref, ohms + ' 1%', marking, lcsc, res0603, [('1', a), ('2', b)], catalog)


for ref in ('J_MASTER_PWR_SCREW', 'SW_ONBOARD_MASTER_PWR'):
    references[ref]['notes'] = (
        'Momentary contact to ground. A short press requests shutdown through the supervisor.'
        if ref.startswith('J_') else 'Latching service lockout. OFF grounds the hardware latch reset.')
rewired('J_MASTER_PWR_SCREW', 2, pb, 'BUTTON_N')
rewired('SW_ONBOARD_MASTER_PWR', 1, '', 'RUN')
rewired('SW_ONBOARD_MASTER_PWR', 2, reset, 'COMMON')
rewired('SW_ONBOARD_MASTER_PWR', 3, gnd, 'LOCK')
rewired('Q_PCOFF', 3, reset)
references['Q_PCOFF']['notes'] = 'Expander P4 clears the power latch once DONE is low.'
for key in ('value', 'mpn', 'lcsc', 'footprint', 'class'):
    references['U_OFF_CMP'][key] = references['U_SOFT_CMP'][key]
references['U_OFF_CMP']['notes'] = 'Compare the dry button and the single hardware long-press ramp.'
references['Q_OFF_SENSE']['notes'] = 'Report the button on expander P6 and discharge the ramp on release.'
references['Q_OFF_HOLD']['notes'] = 'Apply SYS_PWR_EN only while the power latch is set.'
for pad, net in enumerate(('BTN_CLK', 'BTN_SENSE', 'BTN_TRIP', gnd, 'BTN_TRIP', 'BTN_RC', reset, v5), 1):
    rewired('U_OFF_CMP', pad, net)
rewired('C_OFF_BYP', 1, v5)
rewired('Q_OFF_SENSE', 2, 'BTN_CLK')
rewired('Q_OFF_SENSE', 3, 'BTN_RESET')
rewired('Q_OFF_SENSE', 5, pb)

for pin in pins:
    if pin['net'] == fused and pin['ref'] == 'XF_AUX_1':
        pin['net'] = switched

add('U_BTN_LDO', 'TPS7A4001 100V standby regulator', 'TPS7A4001DGNR', 'C55006',
    'board:TPS7A4001_MSOP8',
    [('OUT', v5), ('FB', 'BTN_FB'), ('NC', ''), ('GND', gnd), ('EN', 'VBAT_PROT'),
     ('NC', ''), ('NC', ''), ('IN', 'VBAT_PROT'), ('EP', gnd)])
add('U_BTN_POR', 'SGM803B 2.93V timed open-drain reset', 'SGM803B-SXN3LG/TR', 'C699597',
    'Package_TO_SOT_SMD:SOT-23', [('GND', gnd), ('RESET', reset), ('VCC', v5)])
add('U_BTN_LATCH', 'SN74HCS74 with asynchronous clear', 'SN74HCS74DR', 'C2862638',
    'Package_SO:SOIC-14_3.9x8.7mm_P1.27mm',
    [('CLR1', reset), ('D1', v5), ('CLK1', 'BTN_CLK'), ('PRE1', v5),
     ('Q1', 'BTN_RUN'), ('Q1_N', ''), ('GND', gnd), ('Q2_N', ''), ('Q2', ''),
     ('PRE2', v5), ('CLK2', gnd), ('D2', gnd), ('CLR2', gnd), ('VCC', v5)])
add('Q_BTN_EN', '2N7002 60V', '2N7002', 'C8545', 'Package_TO_SOT_SMD:SOT-23',
    [('G', 'BTN_RUN'), ('S', gnd), ('D', 'OFF_HOLD_GATE')], 'Basic')
resistor('R_BTN_LDO_H', '330kohm', '0603WAF3303T5E', 'C23137', v5, 'BTN_FB')
clone('R_BTN_LDO_L', 'R_AUX_EN', 'BTN_FB', gnd)
clone('C_BTN_LDO_IN', 'C_AUX_HF', 'VBAT_PROT', gnd)
clone('C_BTN_LDO_OUT', 'C_B5_OUT1', v5, gnd)
clone('C_BTN_LATCH', 'C_TMP', v5, gnd)
clone('R_BTN_CLR', 'R_PCOFF_S', v5, reset)
clone('R_BTN_PB', 'R_B5_T', v5, pb)
clone('R_BTN_CLK', 'R_AUX_EN', v5, 'BTN_CLK')
clone('R_BTN_PIN_H', 'R_UV_SER', pb, 'BTN_SENSE')
clone('R_BTN_PIN_L', 'R_AUX_EN', 'BTN_SENSE', gnd)
clone('R_BTN_T_H', 'R_AUX_EN', v5, 'BTN_TRIP')
clone('R_BTN_T_L', 'R_AUX_EN', 'BTN_TRIP', gnd)
clone('R_BTN_T_HYS', 'R_V5_KILL', reset, 'BTN_TRIP')
resistor('R_BTN_T', '15Mohm', 'SCR0603F15M', 'C3016111', 'BTN_CLK', 'BTN_T_SER', 'Extended')
clone('R_BTN_T_FINE', 'R_V5_KILL', 'BTN_T_SER', 'BTN_RC')
clone('R_BTN_RESET', 'R_PCOFF_S', 'BTN_RC', 'BTN_RESET')
clone('C_BTN_T', 'C_OFF_MOTOR', 'BTN_RC', gnd)
clone('C_BTN_T2', 'C_OFF_MOTOR', 'BTN_RC', gnd)
clone('C_BTN_DEBOUNCE', 'C_HS_BST', 'BTN_SENSE', gnd)

add('U_AUX_SWITCH', 'TPS2490 latched link power switch', 'TPS2490DGSR', 'C139631',
    'Package_SO:VSSOP-10_3x3mm_P0.5mm',
    [('EN', 'SYS_PWR_EN'), ('VREF', 'AUX_FEED_REF'), ('PROG', 'AUX_FEED_PROG'),
     ('TIMER', 'AUX_FEED_TIMER'), ('GND', gnd), ('PG', 'AUX_EN'),
     ('OUT', switched), ('GATE', 'AUX_FEED_DRIVE'), ('SENSE', drain), ('VCC', fused)])
add('Q_AUX_SWITCH', 'ISC035N10NM5LF2 100V 3.5mohm linear FET', 'ISC035N10NM5LF2ATMA1', 'C22408528',
    'board:BSC040_TDSON8',
    [('S', switched), ('S', switched), ('S', switched), ('G', 'AUX_FEED_GATE'), ('D', drain)])
add('R_AUX_SH', '3mohm 1% 3W', 'LRS2512-3WR003F', 'C481528',
    'Resistor_SMD:R_2512_6332Metric', [('VIN', fused), ('DRAIN', drain)])
clone('R_AUX_PROG_H', 'R_PCOFF_S', 'AUX_FEED_REF', 'AUX_FEED_PROG')
resistor('R_AUX_PROG_L', '1kohm', '0603WAF1001T5E', 'C21190', 'AUX_FEED_PROG', gnd)
resistor('R_AUX_SLEW', '1kohm', '0603WAF1001T5E', 'C21190', 'AUX_FEED_DRIVE', 'AUX_FEED_SLEW')
clone('R_AUX_SW_GATE', 'R_ID_G1', 'AUX_FEED_DRIVE', 'AUX_FEED_GATE')
clone('C_AUX_SLEW', 'C_AUX_HF', 'AUX_FEED_SLEW', gnd)
add('C_AUX_SW_TIMER', '1nF 50V X7R', 'CL10B102KB8NNNC', 'C1588',
    cap0603, [('1', 'AUX_FEED_TIMER'), ('2', gnd)], 'Basic')
clone('C_AUX_SW_IN', 'C_AUX_HF', fused, gnd)
clone('D_AUX_OUT', 'D_ID_GND', aux, gnd)

classes, sets = read('netclasses.csv')
for cls in sets:
    if cls['class'] == 'AUX':
        cls['nets'] += f' {switched} {drain}'
    if cls['class'] == 'V5':
        cls['nets'] += f' {v5}'
pins.extend(dict(ref=ref, pad='', pin_name='paste', net='') for ref in ('U_BTN_LDO', 'Q_AUX_SWITCH'))
write('parts.csv', part_fields, parts)
write('netlist.csv', pin_fields, pins)
write('netclasses.csv', classes, sets)
print(f'{len(removed)} removed, {len(parts) - len(references) + len(removed)} added')
