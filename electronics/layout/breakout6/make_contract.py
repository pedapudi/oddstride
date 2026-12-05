#!/usr/bin/env python3
"""Write pdn/breakout6 (D77: six-outlet breakout, fitted twice, front and rear) from the frozen pdn/breakout.
Outlets 1..6 with their clips, fuses and D76 indicator parts, the three link pads, C_BRK_BULK, H_BRK_1..5.
The per-outlet circuit is copied unchanged; pdn/breakout is only read."""
import csv, io, re, shutil
from pathlib import Path
E = Path(__file__).resolve().parents[2]
SRC, DST = E / 'pdn' / 'breakout', E / 'pdn' / 'breakout6'
N_OUT, N_HOLE = 6, 6
SIZE = '[91.0, 69]'


def keep(ref):
    m = re.fullmatch(r'(?:J_LIMB_XT30_2P2|F_X30|R_FUSE_X30|LED_FUSE_X30|D_FUSE_X30)_(\d+)|XF_X30_(\d+)_[12]|H_BRK_(\d+)', ref)
    if not m: return True
    if m.group(3): return int(m.group(3)) <= N_HOLE
    return int(m.group(1) or m.group(2)) <= N_OUT


def rows(name):
    return list(csv.reader(io.StringIO((SRC / name).read_text())))


def write(name, data):
    s = io.StringIO(); csv.writer(s, lineterminator='\n').writerows(data); (DST / name).write_text(s.getvalue())


def sub(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


DST.mkdir(exist_ok=True)
if (DST / 'lib.pretty').exists(): shutil.rmtree(DST / 'lib.pretty')
shutil.copytree(SRC / 'lib.pretty', DST / 'lib.pretty')

p = rows('parts.csv'); h = p[0]; note = h.index('notes') if 'notes' in h else len(h) - 1
out = [h]
for r in p[1:]:
    if not keep(r[0]): continue
    if r[0].startswith('P_IN_'): r[note] = 'Cable link only on this board (D77). ' + r[note]
    if r[0] == 'C_BRK_BULK': r[note] = sub(r[note], 'outside the overlap strip', 'outside the 7.5 mm keep-free round them (D77: no overlap strip)')
    out.append(r)
write('parts.csv', out)
write('netlist.csv', [r for r in rows('netlist.csv') if r[0] == 'ref' or keep(r[0])])
write('service.csv', [r for r in rows('service.csv') if r[0] == 'ref' or keep(r[0])])

nc = rows('netclasses.csv'); h = nc[0]
for r in nc[1:]:
    if r[0] in ('MAIN', 'GNDMAIN'):
        assert r[h.index('current_a')] == '100'
        r[h.index('current_a')] = '50'; r[h.index('notes')] = 'half of 100 A, D77; ' + r[h.index('notes')]
write('netclasses.csv', nc)

ss = rows('subsystems.csv'); h = ss[0]
for r in ss[1:]:
    if r[0] == 'LIMB': r[1] = 'Motor ports: 6 XT30(2+2), power only, their fuses'; r[4] = 'three plugs on the N edge and three on the S edge'
    if r[0] == 'LINK': r[4] = 'only the three link pads and their 7.5 mm keep-free; cable link only (D77), no overlap strip'
    if r[0] == 'FEED': r[4] = 'next to the link pads, outside their 7.5 mm keep-free'
write('subsystems.csv', ss)

t = (SRC / 'placement_notes.md').read_text()
t = sub(t, 'Board 1 is two boards: the core (`../`) and this breakout (D49).',
        'Board 1 is the core (`../`) and two copies of this six-outlet breakout, front and rear, one design with no variants (D49, D77).')
t = sub(t, '{"size_mm": [163, 69]}', '{"size_mm": %s}' % SIZE)
t = sub(t, 'six motor plugs on N, six on S', 'three motor plugs on N, three on S')
t = sub(t, '- Overlap strip (posts only): the W end, 23 mm wide, sits under the core with a 10 mm gap. In it only the three link pads and their pours: no plug, fuse, clip, header or capacitor.',
        '- Link strip (D77, cable only): the W end, as wide as the 7.5 mm keep-free round the link pads needs. The board does not sit under the core. In it only the three link pads, their pours and board holes: no plug, fuse, clip, header or capacitor.')
t = sub(t, '(k = 1 to 12)', '(k = 1 to 6)')
t = sub(t, '100 A in total: pours on every layer.', '50 A in total (half of 100 A, D77): pours on every layer.')
t = sub(t, 'Posts: an M5 x 10 brass hex standoff on the top side of each of the three pads, under the core. Cable: the same standoff on each pad as a terminal post, the lug on its top. Screw from below in both cases.',
        'Cable only (D77): an M5 x 10 brass hex standoff on the top side of each pad as a terminal post, the lug on its top, screw from below.')
t = sub(t, 'within 30 mm of the link pads, outside the overlap strip.', 'within 30 mm of the link pads, outside their 7.5 mm keep-free.')
(DST / 'placement_notes.md').write_text(t)
print('pdn/breakout6 written:', {n: len(rows(n)) for n in ('parts.csv', 'netlist.csv')} and
      {n: sum(1 for _ in (DST / n).open()) - 1 for n in ('parts.csv', 'netlist.csv', 'service.csv')})
