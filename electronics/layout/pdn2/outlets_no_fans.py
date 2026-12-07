#!/usr/bin/env python3
"""pdn2 at 150 W: no fan feeds, no total-current shed, outlet limits for the computer loads (2026-12-06).

Owner: fans move to the logic board; a Jetson runs from 12V EXT ("future robots power computers like a jetson from the
12V EXT"); the supply rating drops from 240 W to 150 W ("proceed with 150W").

Board edits, in place on the adopted board (rerunnable from pdn2/superseded/before-140w/):
- removed: both fan eFuses with their limit resistors and capacitors, the MAX31790 and its bypass, the four drive and
  four speed-signal transistors with their resistors, both fan headers, the INA190A3 total-current monitor with its
  filter, threshold and pull-up resistors, R_LOGIC_ILM_B (one 150 ohm resistor now sets the logic limit), eight of
  the fifteen input ceramics (C_BUCK_HF_8 to _15) and one raw-rail polymer (C_RAW_4);
- U_USB_CUT channel 1 (the total-current comparator) is parked as U_BRAKE_SHED channel 2 already is: + input to
  ground, - input to the 2.5 V reference, output open. Channel 2 (the first thermal shed) is unchanged;
- D_USB_SHED keeps the thermal-shed leg; its current-shed cathode is left open;
- values: R_LOGIC_ILM 150 ohm (logic limit 8.51-10.81 A), R_USBC_ILM 910 ohm (12V EXT limit 5.73-6.81 A), the buck's
  FC-SE2918-100M on the same land, R_BUCK_RT 75 kohm (133.3 kHz), R_BUCK_ILIM 649 ohm;
- silk: the two fan labels go; each outlet label moves under its own plug and gives the guaranteed current (D105):
  "12V EXT 5.7A" and "12V LOGIC 8.5A"; the link power label reads "LINK PWR 5.2A".
Copper of removed nets goes, with the zones and rule areas that belonged to removed parts; route stubs left dangling
are removed after the board's finisher router has joined the two re-assigned comparator pins.

usage (from electronics/): tools/.venv/bin/python layout/pdn2/outlets_no_fans.py [--adopt]
"""
import copy, csv, json, shutil, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
from common import Contract, pcb, dump
from gen import schematic
import route
from link_xt30 import drc, summary, fill, dangling, unstub, island_vias

mm, nm = pcb.ToMM, pcb.FromMM
NAME = 'pdn2'
SRC, OUT = E / NAME, E / 'tools/out' / NAME
REF = E / NAME / 'superseded' / 'before-140w'
WORK = OUT / 'outlets-work'
ZONE_NAMES = {'+12V_SUP U_FAN_EFUSE_1 via landing', '+12V_SUP U_FAN_EFUSE_2 via landing',
              'J_PDN_NOCTUA_FAN_1 drill copper clearance', 'J_PDN_NOCTUA_FAN_2 drill copper clearance'}
# Each outlet label sits just below its own plug outline, centred on it (the two used to share the gap between the
# plugs, so neither line could be told apart). Both use 1.2 mm text so the longer one clears the board edge.
# Guaranteed (lowest) limits: 12V EXT 5.73 A, logic 8.51 A.
# The link power label gives the supply's draw at the lowest pack voltage: 150 W plus 5.5 W loss at 30 V, 5.2 A.
TEXT = {'FAN1 2A': None, 'FAN2 2A': None, '12V EXT': ('12V EXT 5.7A', (115.55, 20.0), 1.2),
        '12 V TO LOGIC': ('12V LOGIC 8.5A', (115.55, 43.7), 1.2), 'LINK PWR 9A': ('LINK PWR 5.2A', None, None)}


def build():
    WORK.mkdir(exist_ok=True)
    shutil.copy2(OUT / 'fp-lib-table', WORK / 'fp-lib-table')
    if (WORK / 'lib.pretty').exists(): shutil.rmtree(WORK / 'lib.pretty')
    shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    for n in (f'{NAME}.kicad_pro', f'{NAME}.kicad_dru'): shutil.copy2(REF / n, WORK / n)
    c = Contract(SRC); draft = copy.copy(c); draft.out = WORK
    root, meta = schematic(draft)
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    parts = {p['ref']: p for p in c.parts}
    pins = {}
    for r in csv.DictReader(open(SRC / 'netlist.csv')): pins[r['ref'], r['pad']] = r['net']
    live = {n for n in pins.values() if n}

    b = pcb.LoadBoard(str(REF / f'{NAME}.kicad_pcb'))
    base = dangling(b)
    gone = [f for f in b.GetFootprints() if f.GetReference() not in parts]
    print('removing', len(gone), 'footprints:', ' '.join(sorted(f.GetReference() for f in gone)))
    for f in gone: b.RemoveNative(f)
    # Re-assigned pads keep their copper only where the net is unchanged.
    for f in b.GetFootprints():
        ref = f.GetReference(); p = parts[ref]
        f.SetPath(pcb.KIID_PATH(path(ref)))
        if f.GetValue() != p['value']: print(' value', ref, f.GetValue(), '->', p['value']); f.SetValue(p['value'])
        for q in f.Pads():
            num = q.GetNumber()
            if not num: continue
            if not pins[ref, num] and q.GetNetname().startswith('unconnected-'): continue   # already open (numbered per pad)
            want = pins[ref, num] or draft.nc_names[ref, num]
            if q.GetNetname() != want:
                if b.FindNet(want) is None: b.Add(pcb.NETINFO_ITEM(b, want, max(b.GetNetsByNetcode().keys()) + 1))
                print(' pad', ref, num, q.GetNetname(), '->', want); q.SetNet(b.FindNet(want))
    dead = 0
    for t in list(b.GetTracks()):
        if t.GetNetname() and t.GetNetname() not in live: b.RemoveNative(t); dead += 1
    zones = 0
    for z in list(b.Zones()):
        if z.GetZoneName() in ZONE_NAMES or (not z.GetIsRuleArea() and z.GetNetname() not in live):
            b.RemoveNative(z); zones += 1
    print('removed', dead, 'tracks and vias of removed nets;', zones, 'zones and rule areas')
    for g in list(b.GetDrawings()):
        if isinstance(g, pcb.PCB_TEXT) and g.GetLayer() == pcb.F_SilkS and g.GetText() in TEXT:
            new = TEXT[g.GetText()]
            if new is None: b.RemoveNative(g)
            else:
                g.SetText(new[0])
                if new[1]: g.SetPosition(pcb.VECTOR2I(nm(new[1][0]), nm(new[1][1])))
                if new[2]: g.SetTextSize(pcb.VECTOR2I(nm(new[2]), nm(new[2]))); g.SetTextThickness(nm(.2))
    fill(b)
    tmp = WORK / f'{NAME}.kicad_pcb'; pcb.SaveBoard(str(tmp), b)
    rep = drc(WORK, NAME, 'placed'); print('placed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    c.out = OUT; c.config['max_expansions'] = 80_000_000
    # Removing stubs can leave a short piece of an old route cut off from its pad (it ended on two vias, so it was
    # not dangling); the finisher then joins it again. Repeat route -> unstub until nothing is open.
    for cycle in range(3):
        for attempt in range(3):
            if not rep['unconnected_items']: break
            b = pcb.LoadBoard(str(tmp)); eng = route.Engine(c, b); added = []
            failed = route.route_open(c, b, eng, rep, time.monotonic() + 500, added); eng.close()
            print('finisher pass', attempt + 1, 'added', len(added), 'items; failed', len(failed), failed, flush=True)
            fill(b); pcb.SaveBoard(str(tmp), b)
            rep = drc(WORK, NAME, f'routed{cycle}{attempt}'); print('routed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
        b = pcb.LoadBoard(str(tmp)); print('stubs removed', unstub(b, base)); fill(b)
        print('ground island vias', island_vias(b)); fill(b); pcb.SaveBoard(str(tmp), b)
        rep = drc(WORK, NAME, 'final'); print('final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
        if not rep['unconnected_items']: break


def adopt():
    rep = json.loads((WORK / 'drc-final.json').read_text())
    if summary(rep)[:3] != (0, 0, 0): raise SystemExit(f'not adopted: final DRC {summary(rep)}')
    for src in [WORK / f'{NAME}.kicad_pcb', *WORK.glob('*.kicad_sch'), WORK / 'schematic.net', WORK / 'nc-map.json', WORK / 'schematic-check.json']:
        shutil.copy2(src, OUT / src.name)
    for stale in OUT.glob('sheet_*.kicad_sch'):
        if not (WORK / stale.name).exists():
            (OUT / 'superseded' / 'before-140w').mkdir(parents=True, exist_ok=True); shutil.move(stale, OUT / 'superseded' / 'before-140w' / stale.name)
    shutil.copy2(WORK / 'drc-final.json', OUT / 'routing-drc.json')
    keep = {p['ref'] for p in csv.DictReader(open(SRC / 'parts.csv'))}
    for p in (OUT / 'positions.csv', HERE / 'positions.csv'):
        with p.open(newline='') as f: rows = [r for r in csv.DictReader(f) if r['ref'] in keep or not r['ref']]
        with p.open('w', newline='') as f:
            w = csv.DictWriter(f, ['ref', 'x', 'y', 'rotation', 'side'], lineterminator='\n'); w.writeheader(); w.writerows(rows)
    c = Contract(SRC)
    m = json.loads(c.manifest.read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets))
    dump(c.manifest, m)
    print(NAME, 'adopted')


if __name__ == '__main__':
    adopt() if '--adopt' in sys.argv else build()
