#!/usr/bin/env python3
"""Place the D81 motor CAN clusters and reserve the hub-to-hub USB corridor."""
import csv
import json
from pathlib import Path

base = Path(__file__).resolve().parents[2]
path = base/'logic/positions.csv'
previous = base/'layout/logic/ref/before-d81-circuit/positions.csv'
with previous.open(newline='') as f:
    rows = list(csv.DictReader(f))
with (base/'logic/parts.csv').open(newline='') as f:
    retained = {r['ref'] for r in csv.DictReader(f)}
rows = [r for r in rows if r['ref'] in retained]
positions = {r['ref']: r for r in rows}


def put(ref, x, y, rotation):
    positions[ref].update(x=round(x,3), y=round(y,3), rotation=rotation)


# H and L leave each east-facing transceiver in header pin order. The small
# input group faces the module, the fixed shunts sit directly across the pair.
for i in range(1,5):
    y = float(positions[f'J_CAN_BUS_{i}']['y'])
    put(f'U_CAN_PHY_{i}', 91.45, y, 0)
    put(f'R_CAN_TXD_PU_{i}', 85.9, y-(4.0 if i==4 else 2.05), 0)
    put(f'C_CAN_PHY_VCC_{i}', 86.65, y+(.6 if i!=4 else -.55), 90)
    put(f'C_CAN_PHY_VIO_{i}', 94.25, y+3.9, 180)
    put(f'R_CAN_TERM_{i}', 98.95 if i!=3 else 97.95, y, 270)
    put(f'R_CAN_TERMB_{i}', 101.15 if i!=3 else 100.15, y, 270)

# A top-layer pair descends between the Hub 2 lead rows. Its approach passes
# east of the mounting-hole return cutout. Keep the oscillator and decoupling
# on the outside edge so neither enters that corridor.
put('Y_USB_HUB2', 33.8, 53.35, 90)
put('D_XIAO_SUP_VBUS', 38.4, 45.5, 180)
put('C_USB_HUB2_DEC', 33.4, 56.4, 180)
put('C_USB_HUB2_V5', 24.1, 50.8, 90)
put('TP_5V_SYS', 90.0, 106.0, 0)

with path.open('w',newline='') as f:
    writer=csv.DictWriter(f, rows[0].keys(), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)

notes = base/'logic/placement_notes.md'
prose, machine = notes.read_text().split('```json\n',1)
raw, end = machine.split('```',1)
config = json.loads(raw)
labels = config['service']['labels']
labels['J_CAN_BUS_1'].update(x=102.5,y=23.9,rot=0)
labels['J_CAN_BUS_4'].update(x=101.7,y=90.6,rot=0)
notes.write_text(prose+'```json\n'+json.dumps(config,indent=1)+'\n```'+end)
