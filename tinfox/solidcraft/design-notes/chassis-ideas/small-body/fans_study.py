"""Owner update: high-speed Noctua-class fans, 5 W each; three 120 x 120 x 25 or two 140 x 140 x 25 if there is room.
Places each size where it can physically sit in the small body (layout.json), measures what that costs, checks the
leg sweep, and sizes the air need from the heat (cooling/REPORT.md method: flow from heat, sealed duct, blow in
through a filter).   ../../../.venv/bin/python fans_study.py  -> fans.json, fans.svg"""
import json, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import small_body as S
L = json.load(open(HERE / 'layout.json'))
D, PV = L['derived'], {k: v['value'] for k, v in L['params'].items()}
sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v9'); sys.argv = sys.argv[:1]
import sweep9

skin, hi, ho = PV['skin'], D['half_in'], D['half_out']
roof, roof_in, belly_in, floor = PV['roof'], D['roof_in'], D['belly_in'], D['floor']
inner_h = roof_in - belly_in
x_fwd = (PV['pack'][1], PV['shell_x'] - skin)          # full-height bay: pack front to the front end wall
x_all = (-PV['shell_x'] + skin, PV['shell_x'] - skin)  # belly length between the end walls

# ---- air need from heat (same constants as cooling2.py; fan power ends up in the air it moves)
RHOC = 1.2 * 1005.0
HEAT = dict(logic=16.6, core=20.8, pdn2=19.0, opi=7.0)
def need(n_fans, dT=10.0):
    P = sum(HEAT.values()) + 5.0 * n_fans
    return round(P / RHOC / dT * 1000, 2), round(P, 1)

def sweep_box(a, b, n=9):
    g = [np.linspace(a[i], b[i], n) for i in range(3)]
    P = np.array([(x, y, z) for x in g[0] for y in g[1] for z in g[2]
                  if x in (a[0], b[0]) or y in (a[1], b[1]) or z in (a[2], b[2])])
    d = sweep9.swept(P, step=1.0)
    i = int(np.argmin(d))
    return round(float(d[i]), 2), [round(float(v), 1) for v in P[i]]

R = {}
for size in (120.0, 140.0):
    t = 25.0
    o = {}
    # belly: fan flat under the core, 5 mm plenum to the face-down parts, grille+filter 3.2 below it
    depth = t + 5.0 + 3.2
    pod_half = size / 2 + skin
    n_belly = int((x_all[1] - x_all[0]) // (size + 2))
    o['belly'] = dict(fits_count_by_length=n_belly, pod_half_width=pod_half,
                      widens_by=round(max(0.0, 2 * (pod_half - ho)), 1), deeper_by=round(depth, 1),
                      belly_z=round(floor - depth, 1))
    a, b = (-size / 2 - skin, -pod_half, floor - depth), (size / 2 + skin, pod_half, floor)
    o['belly']['sweep_one_centred'] = sweep_box(a, b)
    if n_belly >= 2:
        a2, b2 = (x_all[0], -pod_half, floor - depth), (x_all[1], pod_half, floor)
        o['belly']['sweep_two'] = sweep_box(a2, b2)
    # roof: fan flat above the boards (PDN2 and logic reach the under-track line), +1 air, skin over a grille
    n_roof = int((x_fwd[1] - x_fwd[0]) // (size + 2))
    rise = round(D['under_track'] + 1.0 + t + skin - roof, 1)
    o['roof'] = dict(fits_count_by_length=n_roof, roof_rise=rise, roof_z=round(roof + rise, 1),
                     width_ok=size <= 2 * hi, flat_top_lost_mm2=round(size * size * max(1, n_roof)),
                     track_lost_mm=round(min(size, PV['track_x'][1] - PV['track_x'][0])))
    # flank: fan standing outboard of the board bay (the core fills the bay width at the bottom)
    o['flank'] = dict(fits_height=size <= inner_h, inner_height=round(inner_h, 1),
                      per_flank=int((x_fwd[1] - x_fwd[0]) // (size + 2)),
                      width_one_side=round(2 * ho + t + skin, 1), width_both=round(2 * (ho + t + skin), 1))
    if size <= inner_h:
        a, b = (x_fwd[0], ho, belly_in), (x_fwd[0] + size + 2, ho + t + skin, roof_in)
        o['flank']['sweep'] = sweep_box(a, b)
    R[f'{size:.0f}'] = o
R['need_L_s_at_10K'] = {f'{n} fans': need(n) for n in (1, 2, 3)}
R['basis'] = ('heat from cooling2.py (logic 16.6, core 20.8, pdn2 19.0, Orange Pi 7.0 W) plus 5 W per fan; '
              '10 K rise over 35 C inlet; the binding board allowance (logic, 12.8 K in REPORT.md) is above it')
json.dump(R, open(HERE / 'fans.json', 'w'), indent=1)
print(json.dumps(R, indent=1))


def draw(R):
    s = S.Svg(-260, -150, 800, 340)
    D_, B = S.derive(S.V)
    # left: section at x = 0 with all three homes for a 120 fan
    du = -130
    sec = S.section_outline(S.V, D_, 0.0)
    s.poly([(u + du, v) for u, v in sec], 'shell')
    for b in B:
        if b['a'][0] <= 0 <= b['b'][0] and b['kind'] in ('board', 'sink'):
            u0, v0, u1, v1 = S.proj(b, 'section')
            s.rect(u0 + du, v0, u1 + du, v1, b['kind'])
    rb = R['120']['belly']
    s.rect(du - rb['pod_half_width'], rb['belly_z'], du + rb['pod_half_width'], floor, 'fan', 4)
    s.text(du, rb['belly_z'] + 12, 'belly 120: +33 deep, sweep 6.6', 'n', 'middle')
    rr = R['120']['roof']
    s.rect(du - 62, roof, du + 62, rr['roof_z'], 'old', 3)
    s.text(du, rr['roof_z'] + 5, f'roof 120: roof +{rr["roof_rise"]:.0f}, 120 of track lost', 'm', 'middle')
    s.rect(du + ho, belly_in, du + ho + 27.4, roof_in, 'old', 3)
    s.text(du + ho + 30, 0, 'flank 120:', 'm')
    s.text(du + ho + 30, -11, f'width {R["120"]["flank"]["width_one_side"]:.0f}', 'm')
    s.text(du + ho + 30, -22, f'(both: {R["120"]["flank"]["width_both"]:.0f});', 'm')
    s.text(du + ho + 30, -33, f'sweep {R["120"]["flank"]["sweep"][0]:.1f} < 5.25', 'm')
    for sy in (-1, 1):
        s.circle(du + sy * PV['roll_y'], 0, PV['can_r'], 'ref')
    s.text(du, -140, 'Section x = 0: where a 120 × 25 fan can go', 'm', 'middle')
    # right: side view of the belly option with the air path
    k = 0.85
    dx = 330
    def P(x, z):
        return (dx + k * x, k * z)
    sh = S.side_shell(S.V, D_)
    s.poly([P(x, z) for x, z in sh], 'shell')
    for b in B:
        if b['kind'] in ('board', 'sink', 'pack', 'deck'):
            u0, v0, u1, v1 = S.proj(b, 'side')
            if b['kind'] == 'fan':
                continue
            s.rect(*P(u0, v0), *P(u1, v1), b['kind'])
    s.rect(*P(-62.4, rb['belly_z']), *P(62.4, floor), 'fan', 3)
    for path in (((0, -78), (0, -55), (-75, -50), (-80, 20), (-100, 30), (-122, 30)),
                 ((10, -78), (10, -55), (75, -50), (80, 25), (40, 52), (0, 40), (-40, 50), (-52, 62))):
        s.line([P(x, z) for x, z in path], 'flow')
    s.text(dx - 0.0, k * -100, 'Filtered inlet, fan blowing in; air runs under the face-down core,', 'm', 'middle')
    s.text(dx, k * -100 - 12, 'rises at both ends, crosses the boards and leaves by flank slots', 'm', 'middle')
    s.text(dx, k * -100 - 24, '(rear right, as the 60 mm exhaust; and high left, ahead of the packs). Side at 0.85 scale.', 'm', 'middle')
    s.text(-250, 175, 'Fans for the small body: 120 × 25 homes and the air path', 'h')
    s.text(-250, 160, f'Need from heat at a 10 K rise: {R["need_L_s_at_10K"]["1 fans"][0]} L/s with one 5 W fan, '
           f'{R["need_L_s_at_10K"]["3 fans"][0]} with three. 140 mm: no home (inner width 134, inner height 121).')
    s.scale_bar(470, -140)
    s.save(HERE / 'fans.svg', 'Fan options')

draw(R)
