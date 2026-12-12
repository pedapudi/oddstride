"""Proposed end-frame change at roll_y 78 (recipe diff, scratch only): cut the top-flange corners on the
chest facet plane so the frame and the skin share one plane. Facet: Y = fr_yc + tan(gam)(145 - X) + tan(beta)(Z - 60),
moved out by the guard difference so the frame keeps fr_g from the roll-swept thighs."""
import json, sys
g = sys.argv[1] if len(sys.argv) > 1 else '5.25'
C = []
def cmd(c, **p): C.append(dict(command=c, params=p))
for n, e in (('roll_y', '78 mm'), ('fr_beta', '28 deg'), ('fr_gam', '20 deg'), ('fr_g', f'{g} mm'),
             ('fr_yc', 'roll_y - 11 mm + (5.25 mm - fr_g)/cos(fr_beta)')):
    cmd('parameters.add', name=n, expression=e)
cmd('file.insert_step', path='/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/endframe78.step',
    name='EndFrame', flatten=True, link=False)
def trace(name, z):
    y = lambda x: f'(fr_yc + tan(fr_gam)*(145 mm - ({x})) + tan(fr_beta)*({z} - 60 mm))'
    cmd('sketch.create', plane='XY', offset=z, name=name)
    cmd('sketch.line', points=[['100 mm', y('100 mm')], ['190 mm', y('190 mm')], ['190 mm', '200 mm'], ['100 mm', '200 mm']], closed=True)
    cmd('sketch.finish')
trace('TrimLow', '30 mm'); trace('TrimHigh', '60 mm')
cmd('solid.loft', sections=[{'sketch': 'TrimLow'}, {'sketch': 'TrimHigh'}], operation='new', body_name='Trim', name='TrimCutter')
cmd('solid.mirror', bodies=['Trim'], plane='XZ', name='TrimMirror')
cmd('solid.combine', target='EndFrame', tools=['Trim', 'Trim (2)'], operation='cut', name='FacetTrim')
# sensor-plate foot screws (v3): two M4 tapped holes, 3.3 drill x 10 / thread 8, from the top face (straight tool from +Z)
for k, sy in ((1, ''), (2, '-')):
    cmd('sketch.create', plane='XY', offset='49.25 mm', name=f'PlateTap{k}')
    cmd('sketch.circle.center', center=['138.7 mm', f'{sy}40 mm'], radius='1.65 mm')
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=f'PlateTap{k}', distance='-10 mm', operation='cut', targets=['EndFrame'], name=f'PlateTap{k}X')
# inward roll stop -45 (owner, 2026-12-05). The carrier's mirrored (lower) lug sits at 108 deg from the vertical at
# roll 0, so it must land on a face 27 deg below the inboard horizontal (180 + 27 = 207) instead of 10. A sector block
# under each end of the stop bar carries that face: r 45 (the bar end arc, 1.5 outside the r 43.5 barrel) to r 55,
# between the old 10 deg face (where it is rooted in the bar) and the new 27 deg face, over the bar's lug length.
# Both faces are radial planes parallel to X, cut by the side of an end mill along X like the existing faces; the
# blocks stay at |Y| >= 23.8, clear of the frame-face screw counterbores (|Y| <= 17) and their straight X access.
for n, e in (('ef_stop_r', '45 mm'), ('ef_stop_ro', '55 mm'), ('ef_stop_b', '10 deg'), ('ef_stop_bi', '27 deg'),
             ('ef_stop_x0', '165.5 mm'), ('ef_stop_x1', '176.9 mm')):
    cmd('parameters.add', name=n, expression=e)
for k, sy in ((1, ''), (2, '-')):
    pt = lambda r, b: [f'{sy}(roll_y - {r}*cos({b}))', f'-{r}*sin({b})']
    cmd('sketch.create', plane='YZ', offset='ef_stop_x0', name=f'InwardStop{k}')
    cmd('sketch.line', points=[pt('ef_stop_r', 'ef_stop_b'), pt('ef_stop_ro', 'ef_stop_b')])
    cmd('sketch.arc.center_point', center=[f'{sy}roll_y', '0 mm'], start='l1.end', end=pt('ef_stop_ro', 'ef_stop_bi'), clockwise=(sy != ''))
    cmd('sketch.line', points=['a1.end', pt('ef_stop_r', 'ef_stop_bi')])
    cmd('sketch.arc.center_point', center=[f'{sy}roll_y', '0 mm'], start='l2.end', end='l1.start', clockwise=(sy == ''))
    cmd('sketch.finish')
    cmd('solid.extrude', sketch=f'InwardStop{k}', distance='ef_stop_x1 - ef_stop_x0', operation='join', targets=['EndFrame'], name=f'InwardStop{k}X')
cmd('appearance.assign', bodies=['EndFrame'], color='#c4c8ca')
json.dump(dict(commands=C), open(f'frame_trim{"" if g == "5.25" else "_" + g}.json', 'w'), indent=1)
