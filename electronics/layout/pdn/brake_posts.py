#!/usr/bin/env python3
"""Brake resistor on two M5 posts (owner, 2026-12-07) on the motor core boards (pdn and pdn_mcu).

HELD CANDIDATE, NOT ADOPTED (2026-12-07). Needs P_BRAKE_PLUS/P_BRAKE_MINUS rows in parts.csv and netlist.csv
(reverted). On pdn it gives DRC 0/0/0, but the posts sit in P_BAT_MINUS's 14.5 mm keep-free circle, remove 11 of
its north ring vias, and cut the 60 A battery return (measure.py 'P_OUT_MINUS + _2 -> P_BAT_MINUS') from 28.0 to
17.2 mm (26.0 mm with the inner rings removed, which adds a 0.2 mm pour-clearance DRC error) against 28.0 needed.

J_BRAKE_DUMP (KF950-9.5-2P screw terminal, C475106) gives way to P_BRAKE_PLUS (BRAKE_POS, its pad 1) and
P_BRAKE_MINUS (BRAKE_DRAIN, its pad 2): board:LINK_M5_STANDOFF, the battery and link post joint (14 mm pad,
5.3 mm plated hole, 12 vias at 6 mm radius joining all six layers, pad solid to the pours).

Where the posts go, and why there. Each post needs a 15 mm circle (its courtyard, 7.5 mm radius) on the
brake copper. The terminal's corner is bounded by H_MOUNT_1 and C_BRAKE_BULK_1/_2 to the north,
D_BRAKE_FREEWHEEL to the east (courtyard from x 20.3), C_BRAKE_BULK_3 and P_BAT_MINUS to the south and the
west edge. Inside those bounds the only spot for a post centre is x 7.5..12.86, y 14.3..22.1 once the
14.5 mm battery-post keep-free circle is honoured, so two posts 15 mm apart cannot both keep it.
  P_BRAKE_PLUS  (12.75, 14.5): as far north-east as the courtyards allow (D_BRAKE_FREEWHEEL's at x 20.3,
                C_BRAKE_BULK_1's to the north). It sits on the BRAKE_POS pour (F.Cu, In3.Cu) next to the
                freewheel tab; its south half lies in the drain corridor, whose pour steps round it.
  P_BRAKE_MINUS (7.5, 28.7): 15.1 mm from P_BRAKE_PLUS, at the west edge (pad edge 0.5 mm from it), on the
                BRAKE_DRAIN pour and the B.Cu drain strip. Its courtyard clears P_BAT_MINUS's courtyard
                (centres 15.37 mm apart, pads 1.37 mm apart) but lies inside that post's 14.5 mm keep-free
                circle (placement_notes D66): an owner decision, written in CHANGES.md.
Both lugs leave over the west edge; the posts' hex drivers come from above and the screws from below.

Other board changes:
- Other-net vias inside a post's copper clearance go (P_BAT_MINUS's north ring vias under P_BRAKE_MINUS).
- Fiducial 1 sat inside P_BRAKE_PLUS's pad; add_fiducials.py's own rule re-places it.
- The BRAKE R legend moves to the west edge between the posts, with a + and a - by each post.
No track moves; the pours are refilled.

usage (from electronics/): tools/.venv/bin/python layout/pdn/brake_posts.py pdn|pdn_mcu [--adopt]
"""
import copy, csv, json, math, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
from common import Contract, pcb, dump
from gen import schematic

mm, nm = pcb.ToMM, pcb.FromMM
POSTS = {'P_BRAKE_PLUS': (12.75, 14.5), 'P_BRAKE_MINUS': (7.5, 28.7)}
REMOVED = 'J_BRAKE_DUMP'
PAD_R = 7.0                  # LINK_M5_STANDOFF pad radius
# Legend: font as the other post legends (1.2 mm, 0.18 mm line)
LEGEND = [('BRAKE R', (1.55, 14.0), 90.0), ('+', (3.7, 14.5), 0.0), ('-', (2.7, 21.7), 0.0)]

_src = (HERE / 'add_fiducials.py').read_text().rsplit('\nmain()', 1)[0]
fid = {'__file__': str(HERE / 'add_fiducials.py'), '__name__': 'add_fiducials'}
exec(compile(_src, 'add_fiducials.py', 'exec'), fid)


def vec(p): return pcb.VECTOR2I(nm(p[0]), nm(p[1]))
def P(v): return (round(mm(v.x), 3), round(mm(v.y), 3))


def paths(name):
    src, out = E / name, E / 'tools/out' / name
    return src, out, src / 'superseded/before-brake-posts', out / 'brake-work'


def drc(work, name, tag):
    report = work / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(work / f'{name}.kicad_pcb')], check=True, capture_output=True)
    return json.loads(report.read_text())


def summary(rep):
    return (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
            len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))


def clear_post_copper(b, c, ref, centre):
    """Remove other-net vias whose copper reaches into the post pad's clearance; a track there is an error."""
    net = c.pins[ref, '1']['net']
    gone = []
    for t in list(b.GetTracks()):
        if t.GetNetname() == net: continue
        gap = max(c.classes.get(net, {}).get('clearance', .2), c.classes.get(t.GetNetname(), {}).get('clearance', .2))
        if t.Type() == pcb.PCB_VIA_T:
            d = math.dist(P(t.GetPosition()), centre) - mm(t.GetWidth(pcb.F_Cu)) / 2 - PAD_R
            if d < gap + .05:
                gone.append((t.GetNetname(), P(t.GetPosition()))); b.RemoveNative(t)
        else:
            from shapely.geometry import LineString, Point
            seg = LineString([P(t.GetStart()), P(t.GetEnd())])
            if seg.distance(Point(centre)) - mm(t.GetWidth()) / 2 - PAD_R < gap + .05:
                raise ValueError(f'{t.GetNetname()} track {P(t.GetStart())}-{P(t.GetEnd())} crosses {ref}')
    return gone


def clear_same_net(b, ref, net, centre):
    """Same-net vias are kept only where their drills clear the post's centre hole and its 12 via holes."""
    holes = [centre] + [(centre[0] + 6 * math.cos(math.radians(30 * k)), centre[1] + 6 * math.sin(math.radians(30 * k)))
                        for k in range(12)]
    gone = []
    for t in list(b.GetTracks()):
        if t.Type() != pcb.PCB_VIA_T or t.GetNetname() != net: continue
        p = P(t.GetPosition())
        if math.dist(p, centre) < 2.65 + .15 + .5 or any(math.dist(p, h) < .3 + .15 + .5 for h in holes[1:]):
            gone.append(p); b.RemoveNative(t)
    return gone


def build(name):
    src, out, before, work = paths(name)
    work.mkdir(exist_ok=True)
    shutil.copy2(out / 'fp-lib-table', work / 'fp-lib-table')
    if (work / 'lib.pretty').exists(): shutil.rmtree(work / 'lib.pretty')
    shutil.copytree(out / 'lib.pretty', work / 'lib.pretty')
    for n in (f'{name}.kicad_pro', f'{name}.kicad_dru'): shutil.copy2(before / n, work / n)
    c = Contract(src); draft = copy.copy(c); draft.out = work
    root, meta = schematic(draft)
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    b = pcb.LoadBoard(str(before / f'{name}.kicad_pcb'))

    keep = []                                   # Python handles of removed items (freeing them breaks iteration)
    old = b.FindFootprintByReference(REMOVED)
    old_pads = [(q.GetNetname(), P(q.GetPosition())) for q in old.Pads()]
    keep.append(old); b.RemoveNative(old)
    for net, p in old_pads:                     # nothing but pours reached the terminal
        if any(t.GetNetname() == net and p in (P(t.GetStart()), P(t.GetEnd())) for t in b.GetTracks()):
            raise ValueError(f'a track ends on {REMOVED} at {p}')

    report = {}
    for ref, xy in POSTS.items():
        report[ref] = dict(other_net_vias_removed=clear_post_copper(b, c, ref, xy),
                           same_net_vias_removed=clear_same_net(b, ref, c.pins[ref, '1']['net'], xy))
        f = c.footprint(c.byref[ref])
        f.SetPosition(vec(xy)); f.SetOrientationDegrees(0)
        f.SetPath(pcb.KIID_PATH(path(ref))); f.Reference().SetVisible(False); f.Value().SetVisible(False)
        f.SetAttributes(b.FindFootprintByReference('P_BAT_MINUS').GetAttributes())   # through hole, not fitted (hardware)
        b.Add(f)
        for p in f.Pads():
            row = c.pins[ref, p.GetNumber()]
            p.SetPinFunction(row['pin_name']); p.SetPinType('passive'); p.SetNet(b.FindNet(row['net']))
            # Inner rings only where a brake pour meets them: on the ground planes (In1, In2, In4) the barrels
            # pass as plain plated holes, so the battery return keeps its plane between the holes.
            p.SetRemoveUnconnected(True); p.SetKeepTopBottom(True)

    # Fiducial 1: remove the old mark, re-place it by add_fiducials.py's rule (free point nearest its NW target)
    fold = None
    for z in list(b.Zones()):
        if z.GetIsRuleArea() and z.GetZoneName() == 'Fiducial 1 clearance':
            q = z.GetBoundingBox().GetCenter(); fold = (mm(q.x), mm(q.y)); keep.append(z); b.RemoveNative(z)
    for d in list(b.GetDrawings()):
        if isinstance(d, pcb.PCB_SHAPE) and d.GetShape() == pcb.SHAPE_T_CIRCLE and d.GetLayer() in (pcb.F_Cu, pcb.F_Mask):
            q = d.GetCenter()
            if abs(mm(q.x) - fold[0]) < .01 and abs(mm(q.y) - fold[1]) < .01: keep.append(d); b.RemoveNative(d)
    (x, y), = fid['find'](b, fid['occupied'](b), 130.0, 116.0, fid['TARGETS']['pdn'][:1])
    fid['add_mark'](b, x, y, 1)
    report['fiducial 1'] = [fold, (round(x, 3), round(y, 3))]

    # Legend
    old_txt = [d for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetText() == 'BRAKE R']
    if len(old_txt) != 1: raise ValueError('BRAKE R legend not found once')
    proto = old_txt[0]
    for text, xy, angle in LEGEND:
        t = pcb.PCB_TEXT(b); t.SetLayer(pcb.F_SilkS); t.SetText(text)
        t.SetTextSize(proto.GetTextSize()); t.SetTextThickness(nm(.18)); t.SetTextAngleDegrees(angle)
        t.SetHorizJustify(pcb.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcb.GR_TEXT_V_ALIGN_CENTER)
        t.SetPosition(vec(xy)); b.Add(t)
    keep.append(proto); b.RemoveNative(proto)

    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(str(work / f'{name}.kicad_pcb'), b)
    (work / 'brake-posts.json').write_text(json.dumps(report, indent=1))
    print(json.dumps(report))
    rep = drc(work, name, 'final'); print(f'{name} final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    for v_ in rep['violations']:
        if v_['severity'] == 'error': print(' ', v_['type'], v_['description'], [i['description'] for i in v_['items']])
    for u in rep['unconnected_items'][:10]: print('  unconnected', [i['description'] for i in u['items']])
    return rep


def adopt(name):
    src, out, before, work = paths(name)
    rep = json.loads((work / 'drc-final.json').read_text())
    if summary(rep)[:3] != (0, 0, 0): raise SystemExit(f'not adopted: final DRC {summary(rep)}')
    for f in [work / f'{name}.kicad_pcb', *work.glob('*.kicad_sch'), work / 'schematic.net', work / 'nc-map.json',
              work / 'schematic-check.json']:
        shutil.copy2(f, out / f.name)
    shutil.copy2(work / 'drc-final.json', out / 'checks-drc.json')
    p = out / 'positions.csv'
    if p.exists():
        with p.open(newline='') as f: rows = list(csv.DictReader(f))
        rows = [r for r in rows if r['ref'] != REMOVED and r['ref'] not in POSTS]
        rows += [dict(ref=r, x=xy[0], y=xy[1], rotation=0.0, side='top') for r, xy in POSTS.items()]
        with p.open('w', newline='') as f:
            w = csv.DictWriter(f, ['ref', 'x', 'y', 'rotation', 'side'], lineterminator='\n'); w.writeheader(); w.writerows(rows)
    c = Contract(src)
    m = json.loads(c.manifest.read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets))
    dump(c.manifest, m)
    print(name, 'adopted')


if __name__ == '__main__':
    board = sys.argv[1]
    if board not in ('pdn', 'pdn_mcu'): raise SystemExit(__doc__)
    adopt(board) if '--adopt' in sys.argv else build(board)
