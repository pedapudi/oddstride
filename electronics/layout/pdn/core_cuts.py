#!/usr/bin/env python3
"""Motor core (pdn): fewer JLC Extended types and the owner's 2026-12-07 decisions, one item at a time.

Owner, 2026-12-07: "core's 39 extended parts: fix this. consult with neon and astra." JLC charges about $3 for each
Extended type per order; Basic and Preferred types carry no fee. Each item edits the sources (pdn/parts.csv,
pdn/netlist.csv) and then the adopted board (tools/out/pdn/pdn.kicad_pcb) in a work folder, checks it with KiCad DRC
and schematic parity after a refill, and is adopted on its own. The board before the first item is in
pdn/superseded/before-core-cuts/.

Items (the records are in pdn/CHANGES.md and pdn/DECISIONS.md):
  handfit  the eleven PA100V22M6X9 radial polymers (C49233038) are fitted by the owner (owner: "sure, i can do
           that"): populate 0, DNP and exclude-from-position on the board, and their pour-joined pads get 0.6 mm
           thermal-relief spokes with a 0.5 mm gap so an ordinary iron heats them.

usage (from electronics/): tools/.venv/bin/python layout/pdn/core_cuts.py ITEM [--sources | --adopt]
  --sources  apply ITEM's parts.csv / netlist.csv edits (idempotent)
  (none)     build ITEM's board in layout/pdn/work/core-cuts/ITEM/ from the adopted board and run DRC
  --adopt    copy the work board, sheets and nets into tools/out/pdn/ (needs DRC 0/0/0)
"""
import copy, csv, json, math, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
from common import Contract, pcb, dump, pad_shape, shape, LAYERS, LAYER_NAMES
from gen import schematic
from shapely.ops import unary_union

mm, nm = pcb.ToMM, pcb.FromMM
SRC, OUT = E / 'pdn', E / 'tools/out/pdn'
ROOT_WORK = HERE / 'work' / 'core-cuts'                 # ignored by git (electronics/.gitignore)


def rows(path):
    with path.open(newline='', encoding='utf-8') as f: return list(csv.DictReader(f))


def write(path, head, data):
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, head, lineterminator='\n'); w.writeheader(); w.writerows(data)


def P(v): return (round(mm(v.x), 3), round(mm(v.y), 3))
def vec(p): return pcb.VECTOR2I(nm(p[0]), nm(p[1]))


# ------------------------------------------------------------------------------------------------------ handfit
POLYMERS = ['C_VBUS_BULK_3'] + [f'C_BRAKE_BULK_{k}' for k in range(1, 11)]
HAND_NOTE = ('User fitted, through-hole, hand solder (2026-12-07, owner: "sure, i can do that"): removes the last JLC '
             'through-hole type, its Extended loading fee and the through-hole soldering charge; see HAND-FIT.md. '
             'Fallback: back to populate 1 (JLC fits it). ')
SPOKE, GAP = .6, .5


def sources_handfit():
    path = SRC / 'parts.csv'
    parts = rows(path); head = list(parts[0])
    for r in parts:
        if r['ref'] in POLYMERS and r['populate'] != '0':
            r['populate'] = '0'; r['value'] += ', user fitted'; r['notes'] = HAND_NOTE + r['notes']
    write(path, head, parts)
    print('sources: handfit', len(POLYMERS), 'parts')


def ipc_width(amps, temp=20):
    """IPC-2221 external-layer width (mm) of 2 oz copper for amps at a temp K rise."""
    area = (amps / (.048 * temp ** .44)) ** (1 / .725)
    return area / (2 * 1.378) * .0254


def pad_connections(b, refs):
    """Width of own-net copper crossed by a loop 0.25 mm outside each pad (inside the relief gap), per layer, and its
    2 oz equivalent (outer layers 2 oz, inner 1 oz)."""
    cu, out = {}, {}
    for r in refs:
        f = b.FindFootprintByReference(r); res = []
        for p in f.Pads():
            n = p.GetNetname()
            if not n or n.startswith('unconnected'): continue
            per = []
            for li, l in enumerate(LAYERS):
                if (n, li) not in cu:
                    g = [shape(z.GetFilledPolysList(l)) for z in b.Zones()
                         if not z.GetIsRuleArea() and z.GetNetname() == n and z.IsOnLayer(l)]
                    cu[n, li] = unary_union([x for x in g if not x.is_empty]) if g else None
                c = cu[n, li]; loop = pad_shape(p, l).buffer(.25).exterior.buffer(.005)
                per.append(0. if c is None or c.is_empty else round(c.intersection(loop).area / .01, 2))
            res.append(dict(pad=p.GetNumber(), net=n, by_layer=dict(zip(LAYER_NAMES, per)),
                            equivalent_2oz_mm=round(sum(w * (1 if li in (0, 5) else .5) for li, w in enumerate(per)), 2)))
        out[r] = res
    return out


def board_handfit(c, b, work):
    # Before: every ground pin already had the planes' 0.6 mm relief except C_VBUS_BULK_3 pin 2 (solid to all six
    # layers); the + pins were solid to F.Cu (2 oz) and In3 (C_BRAKE_BULK_1/2) or to In1 and In4 (C_BRAKE_BULK_4..10).
    # Those get spokes. C_BRAKE_BULK_3 and C_VBUS_BULK_3 pin 1 join one 1 oz inner pour only and solder easily, as the
    # 47 uF cans' + pins (HAND-FIT.md); relieving C_VBUS_BULK_3 pin 1 left its narrow In1 neck without a spoke.
    keep = {('C_BRAKE_BULK_3', '1'), ('C_VBUS_BULK_3', '1')}
    done = []
    for ref in POLYMERS:
        f = b.FindFootprintByReference(ref)
        f.SetValue(c.byref[ref]['value'])
        f.SetAttributes(f.GetAttributes() | pcb.FP_DNP | pcb.FP_EXCLUDE_FROM_POS_FILES)
        for p in f.Pads():
            if p.GetAttribute() != pcb.PAD_ATTRIB_PTH or (ref, p.GetNumber()) in keep: continue
            if p.GetNetname() == 'PWR_GND' and ref != 'C_VBUS_BULK_3': continue     # already the planes' relief
            p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_THERMAL)
            p.SetLocalThermalSpokeWidthOverride(nm(SPOKE)); p.SetThermalGap(nm(GAP))
            if ref == 'C_VBUS_BULK_3': p.SetThermalSpokeAngleDegrees(45)          # In4 tracks leave room at 45 deg
            done.append(f'{ref}.{p.GetNumber()}')
    return dict(relieved=done)


def check_handfit(b, work):
    conn = pad_connections(b, POLYMERS)
    # D88/P45: worst can ripple 108 % of the 2.6 A rating at the tolerance corner, 2.8 A
    need = round(ipc_width(2.8), 2)
    for r, res in conn.items():
        print(f'{r:16s} need {need} mm  ' + '  '.join(f"{x['pad']}:{x['net'][:12]} {x['equivalent_2oz_mm']}" for x in res))
    dump(work / 'polymer-pads.json', dict(spoke_mm=SPOKE, gap_mm=GAP, ripple_a=2.8, need_2oz_mm=need, pads=conn))
    return min(x['equivalent_2oz_mm'] for r, res in conn.items() for x in res if (r, x['pad']) != ('C_VBUS_BULK_3', '1')) >= need


HANDFIT_DRU = ('(rule "hand-fit core polymer ground pin: In4 tracks leave room for one spoke; five other layers carry it"\n'
               '  (condition "A.memberOfFootprint(\'C_VBUS_BULK_3\') || B.memberOfFootprint(\'C_VBUS_BULK_3\')")\n'
               '  (constraint min_resolved_spokes 1))\n')

ITEMS = {
    'handfit': dict(sources=sources_handfit, board=board_handfit, check=check_handfit, dru=HANDFIT_DRU),
}


# -------------------------------------------------------------------------------------------------- build / adopt
def drc(work, tag):
    report = work / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(work / 'pdn.kicad_pcb')], check=True, capture_output=True)
    return json.loads(report.read_text())


def summary(rep):
    return (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
            len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))


def build(item):
    import route
    spec = ITEMS[item]; work = ROOT_WORK / item
    work.mkdir(parents=True, exist_ok=True)
    base = work / 'base' / 'pdn.kicad_pcb'                              # the adopted board this item starts from, with
    if not base.exists():                                                 # its project and rules (LoadBoard reads the
        base.parent.mkdir(exist_ok=True)                                  # design rules from the .kicad_pro beside it)
        for n_ in ('pdn.kicad_pcb', 'pdn.kicad_pro', 'pdn.kicad_dru'): shutil.copy2(OUT / n_, base.parent / n_)
    shutil.copy2(OUT / 'fp-lib-table', work / 'fp-lib-table')
    if (work / 'lib.pretty').exists(): shutil.rmtree(work / 'lib.pretty')
    shutil.copytree(OUT / 'lib.pretty', work / 'lib.pretty')
    for n_ in ('pdn.kicad_pro', 'pdn.kicad_dru'): shutil.copy2(OUT / n_, work / n_)
    if spec.get('dru') and spec['dru'] not in (work / 'pdn.kicad_dru').read_text():
        with (work / 'pdn.kicad_dru').open('a') as f: f.write(spec['dru'])
    c = Contract(SRC); draft = copy.copy(c); draft.out = work
    root, meta = schematic(draft)
    c.meta_path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    b = pcb.LoadBoard(str(base))
    info = spec['board'](c, b, work)
    pcb.SaveBoard(str(work / 'pdn.kicad_pcb'), b)
    b = pcb.LoadBoard(str(work / 'pdn.kicad_pcb'))      # fill from a fresh load
    pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(str(work / 'pdn.kicad_pcb'), b)
    tag = 'placed'; rep = drc(work, tag)
    print('placed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    c.out = work; c.config['max_expansions'] = 80_000_000
    for attempt in range(3):
        if not rep['unconnected_items']: break
        b = pcb.LoadBoard(str(work / 'pdn.kicad_pcb')); eng = route.Engine(c, b); added = []
        failed = route.route_open(c, b, eng, rep, time.monotonic() + 600, added); eng.close()
        print('finisher pass', attempt + 1, 'added', len(added), 'items; failed', len(failed), failed, flush=True)
        pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(str(work / 'pdn.kicad_pcb'), b)
        tag = f'routed{attempt}'; rep = drc(work, tag)
        print('routed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    shutil.copy2(work / f'drc-{tag}.json', work / 'drc-final.json')
    for v in rep['violations']:
        if v['severity'] == 'error': print('  ', v['type'], v['description'], [i['description'] for i in v['items']])
    for v in rep['schematic_parity']: print('   parity', v.get('description'), [i['description'] for i in v.get('items', [])])
    if spec.get('check'):
        ok = spec['check'](pcb.LoadBoard(str(work / 'pdn.kicad_pcb')), work); print('item check:', 'pass' if ok else 'FAIL')
    return rep


def adopt(item):
    spec = ITEMS[item]; work = ROOT_WORK / item
    rep = json.loads((work / 'drc-final.json').read_text())
    if summary(rep)[:3] != (0, 0, 0): raise SystemExit(f'not adopted: final DRC {summary(rep)}')
    for src in [work / 'pdn.kicad_pcb', work / 'pdn.kicad_dru', *work.glob('*.kicad_sch'), work / 'schematic.net',
                work / 'nc-map.json', work / 'schematic-check.json']:
        if src.exists(): shutil.copy2(src, OUT / src.name)
    shutil.copy2(work / 'drc-final.json', OUT / 'checks-drc.json')
    b = pcb.LoadBoard(str(OUT / 'pdn.kicad_pcb'))
    p = OUT / 'positions.csv'
    with p.open(newline='') as f: pos = list(csv.DictReader(f))
    pos = [r for r in pos if r['ref'] in {f.GetReference() for f in b.GetFootprints()}]
    have = {r['ref'] for r in pos}
    for f in b.GetFootprints():
        ref = f.GetReference()
        if ref not in have and ref in spec.get('new', {}) or ref in spec.get('moved', ()):
            row = dict(ref=ref, x=round(mm(f.GetPosition().x), 3), y=round(mm(f.GetPosition().y), 3),
                       rotation=f.GetOrientationDegrees(), side='bottom' if f.IsFlipped() else 'top')
            pos = [r for r in pos if r['ref'] != ref] + [row]
    with p.open('w', newline='') as f:
        w = csv.DictWriter(f, ['ref', 'x', 'y', 'rotation', 'side'], lineterminator='\n'); w.writeheader(); w.writerows(pos)
    c = Contract(SRC)
    m = json.loads(c.manifest.read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets))
    dump(c.manifest, m)
    print('pdn adopted:', item)


if __name__ == '__main__':
    item = sys.argv[1]
    if '--sources' in sys.argv: ITEMS[item]['sources']()
    elif '--adopt' in sys.argv: adopt(item)
    else: build(item)
