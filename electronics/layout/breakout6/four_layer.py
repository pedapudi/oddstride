#!/usr/bin/env python3
"""Convert the routed six-layer breakout6 (D88 copper, fixed legends) to four layers and clear the D76 clip gaps.

Owner decision (2026-12-06, #6): JLC four-layer stack, 2 oz outer / 1 oz inner.
  F.Cu  components, 0.3 mm indicator tracks, outlet / VBUS_MOTOR / PWR_GND pours (unchanged)
  In1   PWR_GND plane, unbroken (the D88 outlet 1 and 5 branches leave it)
  In2   VBUS_MOTOR plane; every D88 outlet branch is an island in it
  B.Cu  outlet / VBUS_MOTOR / PWR_GND pours (unchanged)
The six-layer In3 (PWR_GND) and In4 (VBUS_MOTOR) planes are dropped. The board carries no CAN (D74).

Outlet 2's In3 branch crossed outlet 1's branch, so on the single branch layer it now starts at two vias in the
outlet 2 pour east of outlet 1's branch instead of the plug pin.

Clip gaps (placement_notes: 3 mm from clip metal to other metal). The column-0 stack sits between clip columns
whose 4.4 mm keep-off circles (1.4 mm pad + 3.0 mm) are staggered: west X1 at y 17.45/20.85 and X4 at 32.55/35.95,
east VBUS_MOTOR at 25.25/28.65 and X5 at 40.35/43.75. A 1206 standing between the X4 west pair and the VM east pair
cannot clear both, so R_FUSE_X30_1 moves horizontally into the free band between the column-0 fuses (y 26.7-29.8,
where no clip circle reaches) and the outlet 4 resistor takes the X4 band (y 32.5-36.5) where only its VM pad
faces another net. LED_FUSE_X30_1 turns so its X1 cathode faces its own clip; R_FUSE_X30_3 moves 0.15 mm north.
Run from electronics/tools with the tool environment.
"""
import argparse, json, re, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parent.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(E / 'tools')); sys.path.insert(0, str(E / 'layout/pdn'))
from common import LAYERS, nm, mm, vec, fill, pad_shape
from build_copper import track, via
from copper import add_zone
import pcbnew as pcb
from shapely.geometry import LineString, Point

IN2 = 2   # LAYERS index
KEEP = (pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.B_Cu)
TO_IN2 = ('D88 outlet 1 reservoir branch', 'D88 outlet 5 reservoir branch', 'D88 outlet 3 bypass west of H_BRK_3')
DROP = ('PWR_GND plane In3.Cu', 'VBUS_MOTOR plane In4.Cu', 'D88 outlet 2 reservoir branch')
PLACE = {   # ref: (x, y, rotation); pads were checked against the clip circles (see the docstring)
    'LED_FUSE_X30_1': (43.4, 23.125, 270), 'D_FUSE_X30_1': (43.65, 27.3, 90), 'R_FUSE_X30_1': (33.8, 28.25, 0),
    'R_FUSE_X30_4': (44.5, 34.5, -90), 'D_FUSE_X30_4': (43.4, 40.8, -90),
}
R3_DY = -0.15
TICK_DX = -4.9    # the outlet 4 tick boxes (y 28.0) move west, between fiducial 1 and R_FUSE_X30_1

# 4-layer stack: 2 oz outer, 1 oz inner, 7628 prepreg; core trimmed to 1.6 mm total (fabricator confirms).
STACK = [('F.Cu', .07), ('dielectric 1', 'prepreg', .2104), ('In1.Cu', .035), ('dielectric 2', 'core', .95),
         ('In2.Cu', .035), ('dielectric 3', 'prepreg', .2104), ('B.Cu', .07)]
STACK_NAME = 'JLC04161H-7628; requested 2 oz outer / 1 oz inner; verify dielectric build with fabricator'


def stackup_sexp():
    s = '(stackup (layer "F.SilkS" (type "Top Silk Screen")) (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))'
    for item in STACK:
        if len(item) == 2:
            s += f'(layer "{item[0]}" (type "copper") (thickness {item[1]}))'
        else:
            mat = 'FR4' if item[1] == 'core' else '7628'
            s += f'(layer "{item[0]}" (type "{item[1]}") (thickness {item[2]}) (material "{mat}") (epsilon_r 4.4) (loss_tangent 0.02))'
    return s + '(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01)) (layer "B.SilkS" (type "Bottom Silk Screen")) (copper_finish "ENIG") (dielectric_constraints no))'


def replace_stackup(path):
    text = path.read_text()
    i = text.index('(stackup'); depth = 0
    for j in range(i, len(text)):
        depth += {'(': 1, ')': -1}.get(text[j], 0)
        if depth == 0: break
    text = text[:i] + stackup_sexp() + text[j + 1:]
    text = re.sub(r'\(property "Stackup" "[^"]*"\)', f'(property "Stackup" "{STACK_NAME}")', text)
    path.write_text(text)


def xy(p): return (round(mm(p.x), 4), round(mm(p.y), 4))


def at(b, ref, num):
    return xy(next(p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == str(num)).GetPosition())


def layers(b):
    zones = {z.GetZoneName(): z for z in b.Zones() if not z.GetIsRuleArea()}
    for name in DROP + TO_IN2:
        if name not in zones: raise ValueError(f'source board lacks zone {name!r}')
    for name in DROP: b.RemoveNative(zones[name])
    for name in TO_IN2: zones[name].SetLayer(pcb.In2_Cu)
    for z in b.Zones():
        if z.GetIsRuleArea():
            ls = pcb.LSET()
            for l in KEEP:
                if z.IsOnLayer(l): ls.AddLayer(l)
            z.SetLayerSet(ls)
        elif not any(z.IsOnLayer(l) for l in KEEP): raise ValueError(f'zone {z.GetZoneName()} left on a dropped layer')
    for t in b.GetTracks():
        if t.Type() != pcb.PCB_VIA_T and t.GetLayer() not in KEEP: raise ValueError('track on a dropped layer')
    # Outlet 2 reservoir: two vias drop from the outlet 2 pour east of outlet 1's branch, and the In2 branch runs
    # north of C_OUT_2 between the ground stitches at (69, 10.5) and (69, 15) (2.0 mm each), so it does not
    # wall off the VBUS_MOTOR plane round the column 2 rail clips.
    for y in (12.05, 13.35): via(b, 'VBUS_X30_2', (65.9, y))
    path = ((65.9, 12.7), (71.0, 12.7), (71.0, 17.4), at(b, 'C_OUT_2', 1))
    add_zone(b, 'VBUS_X30_2', LineString(path).buffer(1.1), IN2, 6, 'D88 outlet 2 reservoir branch', clearance=.5)
    b.SetCopperLayerCount(4)


def indicators(b):
    for t in list(b.GetTracks()):
        if t.GetNetname() in ('FLED_X30_1', 'FLED_X30_4'): b.RemoveNative(t)
    for ref, (x, y, r) in PLACE.items():
        f = b.FindFootprintByReference(ref); f.SetPosition(vec(x, y)); f.SetOrientationDegrees(r)
    # Outlet 3: move the resistor and the two track points on its row.
    r3 = b.FindFootprintByReference('R_FUSE_X30_3'); old = xy(r3.GetPosition())
    row = old[1] - 1.4625
    r3.SetPosition(vec(old[0], old[1] + R3_DY))
    for t in b.GetTracks():
        if t.GetNetname() == 'FLED_X30_3':
            for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
                p = xy(get())
                if abs(p[1] - row) < 1e-3: put(vec(p[0], p[1] + R3_DY))
    # Outlet 1: the resistor row runs at y 27.0, midway between the stitching-via rows at y 25.5 and 28.5;
    # the LED anode joins it down a lane at x 41.95 west of the diode, which it enters from the north-west.
    la, dk, rf = at(b, 'LED_FUSE_X30_1', 2), at(b, 'D_FUSE_X30_1', 1), at(b, 'R_FUSE_X30_1', 2)
    track(b, 'FLED_X30_1', [rf, (36.5, 27.0), (42.5, 27.0), (dk[0], 27.0 + dk[0] - 42.5), dk])
    track(b, 'FLED_X30_1', [la, (41.95, la[1]), (41.95, 27.0)])
    # Outlet 4: resistor down to a lane at x 44.9 east of the diode, on to the LED anode; diode cathode taps it.
    r4, d4, l4 = at(b, 'R_FUSE_X30_4', 2), at(b, 'D_FUSE_X30_4', 1), at(b, 'LED_FUSE_X30_4', 2)
    track(b, 'FLED_X30_4', [r4, (44.9, r4[1] + .4), (44.9, l4[1] - .4), (l4[0] + .56, l4[1])])
    track(b, 'FLED_X30_4', [(l4[0] + .56, l4[1]), l4])
    track(b, 'FLED_X30_4', [d4, (44.9, d4[1])])
    # A stitching via goes if it lands in a moved indicator pad or within 0.6 mm of another net's pad or new track.
    lines = [LineString([xy(t.GetStart()), xy(t.GetEnd())]) for t in b.GetTracks()
             if t.Type() == pcb.PCB_TRACE_T and t.GetNetname() in ('FLED_X30_1', 'FLED_X30_4')]
    pads = [(p.GetNetname(), pad_shape(p, pcb.F_Cu)) for ref in PLACE for p in b.FindFootprintByReference(ref).Pads()]
    def clash(v):
        disk = Point(xy(v.GetPosition())).buffer(.4)
        return (any(disk.distance(g) < (0 if n == v.GetNetname() else .6) + 1e-6 for n, g in pads)
                or min(l.distance(disk) for l in lines) < .15 + .6)
    gone = [v for v in b.GetTracks() if v.Type() == pcb.PCB_VIA_T and not v.GetNetname().startswith('FLED') and clash(v)]
    print('stitching vias removed under the indicator routes:', sorted((v.GetNetname(), xy(v.GetPosition())) for v in gone))
    for v in gone: b.RemoveNative(v)
    # Outlet 4 tick boxes (row y 28.0) shift west.
    moved = 0
    for d in b.GetDrawings():
        if d.GetLayer() != pcb.F_SilkS: continue
        x, y = xy(d.GetPosition())
        if 27.3 <= y <= 28.05 and 28.0 <= x <= 34.2 and (d.GetClass() == 'PCB_SHAPE' or d.GetText() in ('20', '40')):
            d.Move(vec(TICK_DX, 0)); moved += 1
    if moved != 4: raise ValueError(f'expected 4 tick-box items, moved {moved}')


def positions(path, b):
    lines = path.read_bytes().decode().split('\r\n')
    out = []
    for line in lines:
        ref = line.split(',')[0]
        if ref in PLACE or ref == 'R_FUSE_X30_3':
            f = b.FindFootprintByReference(ref); x, y = xy(f.GetPosition())
            line = f'{ref},{x:g},{y:g},{f.GetOrientationDegrees():.1f},top'
        out.append(line)
    path.write_bytes('\r\n'.join(out).encode())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path, help='routed six-layer board (superseded/six-layer/breakout6.kicad_pcb)')
    ap.add_argument('--target', type=Path, default=E / 'tools/out/breakout6/breakout6.kicad_pcb')
    ap.add_argument('--positions', type=Path, default=E / 'tools/out/breakout6/positions.csv')
    a = ap.parse_args()
    # Edit and refill beside the committed project and rules (a bare SaveBoard next to the
    # project would rewrite it with KiCad defaults); only the board file is copied out.
    work = E / 'tools/.work/breakout6-four-layer'
    work.mkdir(parents=True, exist_ok=True)
    out = E / 'tools/out/breakout6'
    for name in ('breakout6.kicad_pro', 'breakout6.kicad_dru', 'fp-lib-table'):
        shutil.copyfile(out / name, work / name)
    shutil.copytree(out / 'lib.pretty', work / 'lib.pretty', dirs_exist_ok=True)
    pcb_path = work / 'breakout6.kicad_pcb'
    shutil.copyfile(a.source, pcb_path)
    b = pcb.LoadBoard(str(pcb_path))
    if b.GetCopperLayerCount() != 6: raise ValueError('source must be the six-layer board')
    indicators(b)
    layers(b)
    if not pcb.SaveBoard(str(pcb_path), b): raise OSError(pcb_path)
    replace_stackup(pcb_path)
    b = pcb.LoadBoard(str(pcb_path))
    if b.GetCopperLayerCount() != 4: raise ValueError('layer count not saved')
    fill(b)
    if not pcb.SaveBoard(str(pcb_path), b): raise OSError(pcb_path)
    shutil.copyfile(pcb_path, a.target)
    positions(a.positions, b)
    manifest = a.target.parent / 'manifest.json'
    if manifest.exists():
        m = json.loads(manifest.read_text())
        m['stackup'] = 'JLC04161H-7628, four layers, requested 2oz outer / 1oz inner; adjusted core thickness requires fabricator confirmation'
        manifest.write_text(json.dumps(m, indent=2) + '\n')
    print('saved', a.target)


if __name__ == '__main__':
    main()
