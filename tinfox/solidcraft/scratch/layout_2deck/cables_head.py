"""Harness for the adopted layout: hat (pdn2 + front breakout) with the Orange Pi in the head (cooling2 fix_noopi).
Body runs that do not touch the computer are unchanged from cables.py (same waypoints, 5 % slack, 25 mm hinge loop).
Computer runs change because the Orange Pi is in the head:
  - D14: one USB-C cable carries the Orange Pi's 5 V and its USB 2.0 host link. Body end: logic J_USBC_UPSTREAM_DATA
    (bank 1 +5V_SYS, the hub's upstream port). It leaves through the deck window, runs on the bay floor under the hat
    breakout and goes through the front-wall grommet and the neck to the Orange Pi's power port.
  - Every USB device on the logic hub reaches the Orange Pi over that same cable, so a USB radio or a USB-UART lidar
    adapter on a hub port needs no grommet crossing. That is why the sub-GHz radio and the C1 default to hub ports.
  - Camera ribbons, the camera IMU lead, the L2 UART and GNSS are head-internal (head layout not drawn: lengths there
    are set by the head, not by the body).
Grommet: 30 x 15 mm (layout.py, Z 54..69, |Y| <= 15). Writes cables_head.json."""
import json, math
from pathlib import Path
import cables as CB            # body runs and helpers (re-writes cables.json unchanged)

HERE = Path(__file__).resolve().parent
c, run, plen = CB.c, CB.run, CB.plen
GROMMET, NECK, CM, CP = CB.GROMMET, CB.NECK, CB.CM, CB.CP
OPI_HEAD = (440.0, 0.0, 80.0)                  # head layout not drawn: Orange Pi port taken at the camera station
to_head = lambda end: [GROMMET, *NECK, end]
floor_fwd = lambda p: [p, (p[0], p[1], 55.0), (128.0, max(-30.0, min(30.0, p[1])), 56.0)]   # deck window -> bay floor

KEEP = ('L2 12 V', 'pdn2 XT60', 'fan ', 'pdn2 QWIIC', 'pdn2 J_LINK', 'front breakout')
R = [dict(r, route='body') for r in CB.R if r['name'].startswith(KEEP)]
for r in R:
    if r['name'].startswith('L2 12 V'):
        r.update(grommet=True, od_mm=4.5, plug_mm=(10.2, 5.1), note='pdn2 XT30 (hat) -> -Y rear corner -> bay floor -> grommet; '
                 'two-core 18 AWG jacketed lead; the XT30 male end passes the grommet')
usb = c('logic:J_USBC_UPSTREAM_DATA')
R.append(dict(run('Orange Pi USB-C (D14): logic J_USBC_UPSTREAM_DATA -> Orange Pi J_USBC_PWR', floor_fwd(usb) + to_head(OPI_HEAD),
                  note='5 V 3 A + USB 2.0; 3 A-rated cable, 20 AWG power pair; straight plug at the logic, angled plug in the head'),
              route='body + neck', grommet=True, od_mm=4.0, plug_mm=(12.4, 6.5)))
rad = (97.0, 67.0, 75.0)
R.append(dict(run('sub-GHz radio (USB) -> logic hub J_USBC_DATA_15W_1', [rad, (97.0, 40.0, 52.0), c('logic:J_USBC_DATA_15W_1')],
                  note='default: radio stays on the +Y fence seat; reaches the Orange Pi through the hub and the D14 cable'),
              route='body', grommet=False, od_mm=3.5))
R.append(dict(run('  alt: sub-GHz radio -> Orange Pi USB 3 port (head)', [rad, (97.0, 30.0, 56.0), (128.0, 20.0, 56.0)] + to_head(OPI_HEAD),
                  note='only if the radio needs USB 3 bandwidth or a dedicated host port'),
              route='body + neck', grommet=True, od_mm=4.0, alt=True))
lid = json.loads((HERE / 'lidar.json').read_text()); s = next(r['seat'] for r in lid if abs(r['seat']['h'] - 44.1) < 0.2)
seat = [(s['x'], s['y'], s['z0'] + 5), (s['x'], s['y'], 90.0), (CM[0], CM[1], 85.0), (CM[0], CM[1], 45.0)]
R.append(dict(run('C1 (XH2.54-5P) + its USB-UART adapter -> logic hub J_USBC_DATA_15W_2', seat + [c('logic:J_USBC_DATA_15W_2')], hinge=True,
                  note='default: 5 V and 460800 baud UART over USB through the hub; adapter rides on the deck-window edge'),
              route='hat -> body', grommet=False, od_mm=3.5))
R.append(dict(run('  alt: C1 UART -> Orange Pi header (head)', seat + [(40.0, -60.0, 45.0), (128.0, -30.0, 56.0)] + to_head(OPI_HEAD), hinge=True,
                  note='direct UART; adds a grommet crossing and a 0.8 m UART run'),
              route='hat -> body + neck', grommet=True, od_mm=3.0, alt=True))
for nm, note in (('camera ribbons CSI0 / CSI1 -> Orange Pi (bottom-side CSI)', '15- or 22-pin FPC per the board; stock 0.1-0.15 m'),
                 ('camera IMU (ICM20948, 4-pin I2C) -> Orange Pi header TWI0 pins 3/5 + 3V3 + GND', 'camera cable connector type open'),
                 ('L2 UART (GH1.25-4) -> Orange Pi header UART', ''),
                 ('GNSS module (UART) -> Orange Pi header', 'antenna on the head top behind a radio-transparent cover, '
                  'away from the lidar motor; a body-top antenna would add one grommet lead (about 3 mm OD)')):
    R.append(dict(name=nm, m=None, hinge=False, route='head', grommet=False, note=note))

thru = [r for r in R if r.get('grommet') and not r.get('alt')]
alt = [r for r in R if r.get('grommet') and r.get('alt')]
area = 30 * 15
fill = lambda rs: sum(math.pi / 4 * r['od_mm'] ** 2 for r in rs) / area
gr = dict(opening_mm=(30, 15), area_mm2=area, through_default=[r['name'] for r in thru],
          fill_default=round(fill(thru), 3), fill_with_alternates=round(fill(thru + alt), 3),
          largest_plug_mm=max((r['plug_mm'] for r in thru if 'plug_mm' in r), key=lambda p: p[0] * p[1]),
          note='plugs pass one at a time; the grommet is split so it closes around the cables after they are pulled through')
out = dict(runs=R, hinge_crossings=[r['name'] for r in R if r['hinge'] and not r.get('alt')], grommet=gr,
           fixed_grommet_to_head_m=round(plen([GROMMET, *NECK, OPI_HEAD]) / 1e3, 3))
(HERE / 'cables_head.json').write_text(json.dumps(out, indent=1))
for r in R:
    m = f"{r['m']:6.3f} m" if r['m'] is not None else '  head  '
    print(f"{m}  {'H' if r['hinge'] else ' '}{'G' if r.get('grommet') else ' '}  {r['name']}")
print('hinge crossings', len(out['hinge_crossings']), '| grommet', gr['through_default'], 'fill', gr['fill_default'], 'with alts', gr['fill_with_alternates'])
