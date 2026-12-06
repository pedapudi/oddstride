"""Cable and ribbon lengths for the round-2 layout (polylines through the stated waypoints, 5 % routing slack, 25 mm
hinge loop for every lead that leaves the hat). Hat leads cross the hinge line at the hat's two rear corners
(X -28..-20, |Y| 75..95), the only places beside pdn2 within reach of the hinge axis. Below-deck runs between the top
band and the bottom face use the -Y chase beside the box web ahead of the fans (X 26..94, Y -73..-97).
Fixed path into the head: fence front-wall grommet (X 144.45, Z 54..69) -> neck root (X 231.9, Z ~92) -> along the
neck (Z ~95) -> head connectors (X ~440, Z ~70-75; camera FPC sockets and L2 port positions assumed, not drawn).
Writes cables.json."""
import json, math
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
L = json.loads((HERE / 'layout.json').read_text())
BX = {b['n']: b for b in L['boxes']}
SLACK, LOOP = 1.05, 25.0
GROMMET = (144.45, 0.0, 61.0)
NECK = [(231.9, 0.0, 92.0), (430.0, 0.0, 95.0)]
CAM, L2 = (440.0, 0.0, 70.0), (440.0, 0.0, 75.0)
CM, CP = (-24.0, -88.0), (-24.0, 88.0)        # hat rear corners where hat leads cross the hinge line


def c(n, dz=0.0):
    b = BX[n]; a, e = np.array(b['a']), np.array(b['b']); m = (a + e) / 2; m[2] += dz; return tuple(m)


def plen(pts): return sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))


def run(name, pts, hinge=False, note=''):
    raw = plen(pts) + (LOOP if hinge else 0.0)
    return dict(name=name, m=round(raw * SLACK / 1e3, 3), hinge=hinge, note=note)


o = L['opi']
csi0, csi1 = (o['x0'] + 15, o['y0'] + 8.5, 30.0), (o['x1'] - 15, o['y0'] + 8.5, 30.0)
hdr = (0.5 * (o['x0'] + o['x1']), o['y0'] + 3.0, 36.0)
to_head = lambda end: [GROMMET, *NECK, end]
bay_in = lambda p: [p, (p[0], 50.0, 55.0), (128.0, 30.0, 56.0)]          # up through the deck opening, along the bay floor
R = []
for nm, p in (('camera ribbon CSI0', csi0), ('camera ribbon CSI1', csi1)):
    R.append(run(nm, bay_in(p) + to_head(CAM), note='bay floor under the hat breakout (its lowest part Z 69.9)'))
R.append(run('L2 UART (GH1.25-4) to Orange Pi header', bay_in(hdr) + to_head(L2)))
R.append(run('camera IMU I2C to Orange Pi header', bay_in(hdr) + to_head(CAM)))
xt30 = c('pdn2:J_PDN_EXT_XT30'); xt60 = c('pdn2:J_UMBILICAL_PDN_XT60')
R.append(run('L2 12 V: pdn2 EXT XT30 -> head', [xt30, (CM[0], CM[1], 85.0), (CM[0], CM[1], 56.0), (128.0, -30.0, 56.0)] + to_head(L2),
             hinge=True, note='along the -Y fence wall at the bay floor; 10 W'))
R.append(run('pdn2 XT60 umbilical -> logic J_UMBILICAL_LOGIC_XT60', [xt60, (CM[0], CM[1], 85.0), (CM[0], CM[1], 45.0),
             (60.0, -88.0, 40.0), c('logic:J_UMBILICAL_LOGIC_XT60')], hinge=True))
for k, f in (('1', (-64.5, -85.4, 30.0)), ('2', (-4.5, -85.4, 30.0))):
    h = c(f'pdn2:J_PDN_NOCTUA_FAN_{k}')
    R.append(run(f'fan {k}: pdn2 J_PDN_NOCTUA_FAN_{k} -> NF-A6x25', [h, (CM[0], CM[1], 85.0), (CM[0], CM[1], 40.0), f], hinge=True,
                 note='Noctua lead 0.2 m + extension'))
R.append(run('pdn2 QWIIC -> logic J_QWIIC_SUP_PDN', [c('pdn2:J_PDN_TELEM_QWIIC'), (CP[0], CP[1], 85.0), (CP[0], CP[1], 45.0),
             c('logic:J_QWIIC_SUP_PDN')], hinge=True))
R.append(run('pdn2 J_LINK -> core J_LINK', [c('pdn2:J_LINK'), (CP[0], CP[1], 85.0), (CP[0], CP[1], 0.0), (0.0, 80.0, 0.0),
             (0.0, -60.0, 0.0), (60.0, -82.0, 0.0), (76.0, -82.0, -43.0)], hinge=True,
             note='down the +Y rear corner, across the box behind the sinks, down the -Y chase'))
for pst in ('P_IN_PLUS', 'P_IN_MINUS', 'P_IN_MINUS_2'):
    R.append(run(f'front breakout {pst} <- core P_OUT', [(16.9, -53.5, -45.0), (40.0, -85.0, -45.0), (40.0, -85.0, 40.0),
                 (CM[0], CM[1], 45.0), (CM[0], CM[1], 85.0), c(f'breakout6_front:{pst}', -10)], hinge=True))
for i in range(1, 7):
    q = c(f'breakout6_front:J_LIMB_XT30_2P2_{i}'); sy = 1 if q[1] > 0 else -1; cr = CP if sy > 0 else CM
    R.append(run(f'front breakout XT30_{i} -> front leg (roll actuator rear face)', [q, (cr[0], cr[1], 85.0), (cr[0], cr[1], 45.0),
                 (60.0, sy * 60.0, 46.0), (100.0, sy * 78.0, 42.0)], hinge=True))
lid = json.loads((HERE / 'lidar.json').read_text()); s = next(r['seat'] for r in lid if abs(r['seat']['h'] - 44.1) < 0.2)
R.append(run('C1 (XH2.54-5P) -> Orange Pi UART', [(s['x'], s['y'], s['z0'] + 5), (s['x'], s['y'], 90.0), (CM[0], CM[1], 85.0),
             (CM[0], CM[1], 45.0), (0.0, 50.0, 40.0), hdr], hinge=True))
R.append(run('sub-GHz module -> Orange Pi SPI/UART', [(97.0, 67.0, 75.0), (70.0, 62.0, 52.0), hdr]))
for r in R: print(f"{r['m']:6.3f} m  {'hinge ' if r['hinge'] else '      '}{r['name']}")
fixed = plen([GROMMET, *NECK, CAM])
print('grommet -> camera connector (fixed part of every head run):', round(fixed / 1e3, 3), 'm; body front (X 145.45) -> camera',
      round(plen([(145.45, 0, 61), *NECK, CAM]) / 1e3, 3))
(HERE / 'cables.json').write_text(json.dumps(dict(runs=R, slack=SLACK, hinge_loop_mm=LOOP, fixed_grommet_to_camera_m=round(fixed / 1e3, 3),
                                                  hinge_crossings=sum(r['hinge'] for r in R)), indent=1))
