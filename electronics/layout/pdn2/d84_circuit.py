"""Apply the D84 changes to the archived D81 circuit and placement contract."""
import csv
import json
from pathlib import Path
import shutil

from build_noiso import OUTPUT, ROOT_DIR

SRC = ROOT_DIR / 'pdn2'
WORK = OUTPUT / 'thermal-work'
ARCHIVE = SRC / 'superseded/d81-before-d84'
PCB_ARCHIVE = OUTPUT / 'superseded/d81-before-d84'
R0603 = 'Resistor_SMD:R_0603_1608Metric'
C0603 = 'Capacitor_SMD:C_0603_1608Metric'
SO8 = 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm'
SOT23 = 'Package_TO_SOT_SMD:SOT-23'
GND = 'GND'
V5 = 'PROT_5V'
REF = 'CUT_REF'

REMOVED = {'R_IMON', 'R_IMON2'}
OLD_SIGNAL_COPPER = {'LOGIC_IMON', 'IMON_M', 'IMON_F', 'CUT_REF', 'USBC_EN'}

# Backside mask windows (left, top, right, bottom) and insulated clamp axes.
PLATE_WINDOWS = (
    (31.5, 53.0, 53.6, 69.5),  # controller, two buck switches and valley shunt
    (40.2, 45.0, 53.6, 53.0),  # high-side drain plane and input capacitors
    (55.0, 43.0, 76.3, 61.9),  # inductor termination lands
    (91.7, 51.0, 111.2, 63.0), # series switch and total-current shunt
    (101.0, 12.0, 111.4, 40.7), # USB-C converter power stages
)
CLAMPS = [(55.5, 38.5), (42.0, 72.6), (87.4, 61.6), (105.6, 66.2)]

BUCK_BOM = {
    'R_BUCK_RT': ('C23254', '82kohm 1%'),
    'R_BUCK_FB_T': ('C705756', '28kohm 0.1%'),
    'R_BUCK_FB_B': ('C6277173', '2kohm 0.1%'),
    'R_BUCK_COMP': ('C23189', '5.6kohm 1%'),
    'C_BUCK_COMP_Z': ('C1622', '47nF 50V X7R'),
    'C_BUCK_COMP_P': ('C1620', '470pF 50V X7R'),
    'R_BUCK_FF': ('C13167', '2.7kohm 1%'),
}


def snapshot(source, archive, name):
    archive.mkdir(parents=True, exist_ok=True)
    target = archive / name
    if not target.exists():
        shutil.copyfile(source / name, target)
    return target


def read(path):
    with path.open(newline='') as handle:
        return list(csv.DictReader(handle))


def write(path, rows):
    with path.open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def set_buck_parts(parts, catalog):
    for ref,(code,value) in BUCK_BOM.items():
        item = catalog[code]
        assert item['status']=='listed' and item['stock']>0,code
        parts[ref].update(value=value,mpn=item['mpn'],lcsc=code,**{'class':item['class_']})


def update():
    catalog = json.loads((WORK / 'catalog.json').read_text())
    parts = {row['ref']: row for row in read(snapshot(SRC, ARCHIVE, 'parts.csv'))
             if row['ref'] not in REMOVED}
    pins = {(r['ref'], r['pad']): r for r in read(snapshot(SRC, ARCHIVE, 'netlist.csv'))
            if r['ref'] not in REMOVED}
    placement = {row['ref']: row for row in read(snapshot(OUTPUT, PCB_ARCHIVE, 'positions.csv'))
                 if row['ref'] not in REMOVED}

    def position(ref, x, y, angle=0):
        placement[ref] = dict(ref=ref, x=x, y=y, rotation=angle, side='top')

    def connect(ref, pad, name, net):
        pins[ref, str(pad)] = dict(ref=ref, pad=str(pad), pin_name=name, net=net)

    def redefine(ref, assignments):
        for pad, name, net in assignments:
            connect(ref, pad, name, net)

    def change(ref, code, value, notes=''):
        item = catalog[code]
        assert item['status'] == 'listed' and item['stock'] > 0, code
        parts[ref].update(value=value, mpn=item['mpn'], lcsc=code, notes=notes, **{'class': item['class_']})

    def add(ref, code, value, footprint, xy, nets, notes=''):
        parts[ref] = dict(ref=ref, value=value, footprint=footprint, subsystem='POWER', populate='1')
        change(ref, code, value, notes)
        position(ref, *xy)
        for idx, (pin, net) in enumerate(nets, 1):
            connect(ref, idx, pin, net)

    def resistor(ref, code, value, xy, a, b):
        add(ref, code, f'{value}ohm 1%', R0603, xy, [('1', a), ('2', b)])

    def bypass(ref, xy):
        add(ref, 'C14663', '100nF 50V X7R', C0603, xy, [('1', V5), ('2', GND)])

    for idx in (1, 2):
        change(f'R_FAN_ILM_{idx}', 'C22765', '1.2kohm 1%')
        change(f'R_FAN_ILM_B_{idx}', 'C22962', '220ohm 1%')
        parts[f'J_PDN_NOCTUA_FAN_{idx}']['notes'] = '2 A continuous for daisy-chained fans'
    change('R_BUCK_ILIM', 'C23179', '470ohm 1%')
    change('C_BUCK_FF', 'C53987', '4.7nF 50V X7R')
    set_buck_parts(parts,catalog)
    change('R_CUT_REF', 'C22765', '1.2kohm 1%', 'References and open-collector pull-ups are powered before the buck starts')
    change('R_IMON_S', 'C21190', '1kohm 1%', 'Isolates the current monitor from the 470 pF filter')
    parts['U_USB_CUT']['notes'] = 'Compare total current and the first over-temperature threshold'
    redefine('U_USB_CUT', [
        (1, 'OUT1', 'CURRENT_OK'), (2, 'IN1-', 'TOTAL_FILTER'), (3, 'IN1+', 'CURRENT_THRESHOLD'),
        (5, 'IN2+', 'THERM_SHED_THRESHOLD'), (6, 'IN2-', 'THERM_SENSE'),
        (7, 'OUT2', 'TEMP_OK'), (8, 'VCC', V5),
    ])
    connect('R_CUT_REF', 1, '1', V5)
    connect('C_USB_CUT', 1, '1', V5)
    connect('R_IMON_S', 1, '1', 'TOTAL_MONITOR')
    connect('R_IMON_S', 2, '2', 'TOTAL_FILTER')
    connect('C_IMON', 1, '1', 'TOTAL_FILTER')
    connect('U_LOGIC_EFUSE', 9, 'IMON', '')
    connect('U_OVP', 6, 'SHDN', 'BUCK_EN')

    # Kelvin pickoffs share the physical lands used by the OVP current monitor.
    add('U_OUT_SENSE', 'C2058578', 'INA190A3 total current', 'Package_TO_SOT_SMD:SOT-363_SC-70-6',
        (109.2, 50.95, 180), [('REF', GND), ('GND', GND), ('VS', V5),
                             ('IN+', 'OVP_SENSE'), ('IN-', '+12V_SUP'), ('OUT', 'TOTAL_MONITOR')])
    bypass('C_OUT_SENSE', (112.0, 50.1, 90))
    resistor('R_PROT_FEED', 'C22859', '10', (24.9, 17.45), '+5V_LINK', V5)

    resistor('R_TOTAL_REF', 'C25804', '10k', (78, 36.4), REF, 'CURRENT_THRESHOLD')
    resistor('R_TOTAL_GND', 'C4184', '20k', (81.0, 37.4), 'CURRENT_THRESHOLD', GND)
    resistor('R_TOTAL_HYS', 'C22790', '12k', (77.5, 28.3), 'CURRENT_OK', 'CURRENT_THRESHOLD')
    resistor('R_TOTAL_PU', 'C23162', '4.7k', (77.5, 26.5), REF, 'CURRENT_OK')

    add('RT_BUCK', 'C13564', '10kohm 1% NTC', R0603, (44.9, 53.5, 90),
        [('1', REF), ('2', 'THERM_SENSE')], 'Sense the PCB adjacent to the high-side MOSFET drain')
    resistor('R_THERM_GND', 'C23162', '4.7k', (74.5, 37.45), 'THERM_SENSE', GND)
    resistor('R_SHED_REF', 'C23153', '39k', (86.5, 36.6), REF, 'THERM_SHED_THRESHOLD')
    resistor('R_SHED_GND', 'C23254', '82k', (86.5, 38.4), 'THERM_SHED_THRESHOLD', GND)
    resistor('R_SHED_HYS', 'C23178', '470k', (88.3, 33.0, 90), 'TEMP_OK', 'THERM_SHED_THRESHOLD')
    resistor('R_SHED_PU', 'C31850', '22k', (85.8, 28.0), REF, 'TEMP_OK')
    add('D_USB_SHED', 'C2826572', 'BAT54A common anode', SOT23, (80.1, 41.0),
        [('K1', 'CURRENT_OK'), ('K2', 'TEMP_OK'), ('A', 'USBC_EN')])

    add('U_OTP', 'C2869804', 'LM2903B hardware shutdown', SO8, (68.2, 32.4),
        [('OUT1', 'OTP_OFF'), ('IN1-', 'THERM_STOP_THRESHOLD'), ('IN1+', 'THERM_STOP_HYS'),
         ('GND', GND), ('IN2+', GND), ('IN2-', 'THERM_STOP_THRESHOLD'), ('OUT2', ''), ('VCC', V5)])
    bypass('C_OTP', (68.0, 28.6))
    resistor('R_STOP_REF', 'C23153', '39k', (72.8, 33.8, 90), REF, 'THERM_STOP_THRESHOLD')
    resistor('R_STOP_GND', 'C25808', '120k', (72.8, 37.0, 90), 'THERM_STOP_THRESHOLD', GND)
    resistor('R_STOP_IN', 'C25804', '10k', (63.6, 32.5, 90), 'THERM_SENSE', 'THERM_STOP_HYS')
    resistor('R_STOP_HYS', 'C23178', '470k', (64.9, 29.2), 'OTP_OFF', 'THERM_STOP_HYS')
    resistor('R_STOP_PU', 'C31850', '22k', (64.9, 27.4), V5, 'OTP_OFF')
    add('Q_OTP', 'C20917', 'AO3400A enable pull-down', SOT23, (69.9, 37.7),
        [('G', 'OTP_OFF'), ('S', GND), ('D', 'BUCK_EN')],
        'Opens the 12 V disconnect and disables the buck on thermal shutdown')

    for idx, xy in enumerate(CLAMPS, 1):
        ref = f'H_THERM_{idx}'
        parts[ref] = dict(ref=ref, value='M2 insulated thermal clamp', mpn='', lcsc='',
                          footprint='MountingHole:MountingHole_2.2mm_M2', subsystem='POWER',
                          populate='0', notes='Non-plated. Fit dielectric shoulder washer and align with chassis hard stop.',
                          **{'class': 'none'})
        position(ref, *xy)
        connect(ref, '', 'mechanical', '')

    write(SRC / 'parts.csv', list(parts.values()))
    write(SRC / 'netlist.csv', list(pins.values()))
    write(OUTPUT / 'positions.csv', list(placement.values()))
    snapshot(OUTPUT, PCB_ARCHIVE, 'pdn2.kicad_pcb')


if __name__ == '__main__':
    update()
