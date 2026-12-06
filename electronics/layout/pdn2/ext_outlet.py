#!/usr/bin/env python3
"""Replace the two USB-C PD ports with a through-hole XT30 12V EXT outlet; rerunnable.

Owner (2026-12-05): "can this circuit be replaced with extensibility in mind? can a through hole XT30
(or XT60) footprint be added in this place?" and "preserve this circuit and PCB layout as a separate
optional board". The PD section moves to the usbpd board (layout/usbpd/build.py reads the start state
saved here). This board keeps the outlet protection and the total-current shed.

Removed: both MPQ4242B stages and everything that serves only them (converters, inductors, sense
amplifiers, CC switches, I2C pass transistors, heartbeat pump and CC cutoff, PD-2 enable pull-down,
the per-port thermistor shed U_USB_TEMP with its NTCs, divider, diodes and decoupling, R_USBC_ILM2).
Kept: U_USBC_EFUSE with its EN divider, dV/dt and slew parts; the total-current and thermal shed
U_USB_CUT with U_CUT_REF and the IMON filter; the brake shed; U_USB_IOX (0x20) because P3 still reads
the LTC4368 fault (P37) and P2 still drives the outlet off request (P28) through Q_USB_SEQUENCE_OFF.

Outlet limit, TPS2597 eq. 7 (RILM = 5747 / ILIM) with the datasheet 1.65 kOhm corners (-8.4 %, +6.6 %)
and the 1 % resistor: R_USBC_ILM 1.2 kOhm (C22765, Basic) gives 4.34-5.17 A. The upper bound is the
240 W supply less the D84 guaranteed load: 20 - 14.65 = 5.35 A, so the outlet at its limit and every
guaranteed branch at its maximum stay inside the supply rating even before the shed acts. The shed
(14.75-16.17 A, hysteresis >= 7.04 A) is unchanged and still exceeds the outlet maximum.

New parts: J_PDN_EXT_XT30 (XT30PW-F20.G.Y, C2913282) at the former USB-C edge, D_EXT_CLAMP (B5819W,
C8598, Basic) from the outlet to ground at the eFuse output (TPS2597 layout guidance: Schottky on OUT
for negative spikes when the fast-trip interrupts cable inductance during a hot-plug).

usage (from electronics/): tools/.venv/bin/python layout/pdn2/ext_outlet.py
"""
import csv, json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools'), str(E / 'pdn2')]
from common import Contract, pcb, hashfile, LAYERS, electrical_pad
from gen import schematic
from copper_prune import prune
import route

SRC = E / 'pdn2'
OUT = E / 'tools/out/pdn2'
REF = HERE / 'ref-before-ext'
WORK = OUT / 'ext-work'
SRC_FILES = ('parts.csv', 'netlist.csv', 'netclasses.csv', 'service.csv', 'switch_ratings.csv',
             'subsystems.csv', 'usb_settings.csv')
LAYOUT_FILES = ('positions.csv', 'layout.json')
OUT_FILES = ('pdn2.kicad_pcb', 'pdn2.kicad_pro', 'pdn2.kicad_dru', 'manifest.json', 'layout.json',
             'positions.csv', 'nc-map.json')
mm, nm = pcb.ToMM, pcb.FromMM

KEEP_USBPD = {'U_USBC_EFUSE', 'R_USBC_ILM', 'C_USBC_DVDT', 'R_USBC_EN_T', 'R_USBC_EN_B', 'C_USBC_EN',
              'U_USB_IOX', 'C_USB_IOX', 'Q_USB_SEQUENCE_OFF', 'R_USB_SEQUENCE_PD', 'U_USB_CUT',
              'U_CUT_REF', 'R_CUT_REF', 'R_IMON_S', 'C_IMON', 'C_USB_CUT', 'C_FAN_DVDT_1', 'C_FAN_DVDT_2'}
PORT_THERMAL = {'U_USB_TEMP', 'C_USB_TEMP', 'D_USB_TEMP', 'RT_USB_1', 'RT_USB_2', 'R_USB_TEMP_REF_T',
                'R_USB_TEMP_REF_B', 'R_USB_TEMP_T_1', 'R_USB_TEMP_T_2', 'R_USB_TEMP_H_1', 'R_USB_TEMP_H_2',
                'R_USB_TEMP_PU_1', 'R_USB_TEMP_PU_2'}
RENAME = {'+12V_USBC': '+12V_EXT'}
XT30 = ('J_PDN_EXT_XT30', 131.45, 31.0, -90.0)       # pads at x 131.45, y 28.5/33.5: mating face 14.05 ahead = 145.5 (0.5 mm inside the edge, as the XT60)
CLAMP = ('D_EXT_CLAMP', 120.4, 37.0, 0.0)          # cathode (pad 1) inside the outlet pour, anode east of it on the ground pour
LABEL = ('12V EXT', 127.6, 21.6)


def removed_refs(parts):
    return sorted(r['ref'] for r in parts
                  if (r['subsystem'] == 'USBPD' and r['ref'] not in KEEP_USBPD) or r['ref'] in PORT_THERMAL
                  or r['ref'] == 'R_USBC_ILM2')


def backup():
    REF.mkdir(parents=True, exist_ok=True)
    if not (REF / 'pdn2.kicad_pcb').exists():
        for n in SRC_FILES: shutil.copy2(SRC / n, REF / n)
        for n in LAYOUT_FILES: shutil.copy2(HERE / n, REF / ('layout-' + n))
        for n in OUT_FILES: shutil.copy2(OUT / n, REF / n)
    for n in SRC_FILES: shutil.copy2(REF / n, SRC / n)
    for n in LAYOUT_FILES: shutil.copy2(REF / ('layout-' + n), HERE / n)
    shutil.copy2(REF / 'layout.json', OUT / 'layout.json')
    shutil.copy2(REF / 'positions.csv', OUT / 'positions.csv')


def rcsv(path):
    with path.open(newline='') as f: return list(csv.DictReader(f))


def wcsv(path, rows, fields):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, fields, lineterminator='\n'); w.writeheader(); w.writerows(rows)


def sources():
    parts = rcsv(SRC / 'parts.csv'); fields = list(parts[0])
    gone = set(removed_refs(parts))
    out = []
    for r in parts:
        if r['ref'] in gone: continue
        if r['subsystem'] == 'USBPD': r['subsystem'] = 'EXT12'
        if r['ref'] == 'R_USBC_ILM':
            r.update(value='1.2kohm 1%', mpn='0603WAF1201T5E', lcsc='C22765', **{'class': 'Basic'},
                     notes='TPS2597 eq. 7: 5747/1200 = 4.79 A nominal; 4.34-5.17 A with the 1.65k corners and 1 %; top <= 20 - 14.65 = 5.35 A')
        elif r['ref'] == 'U_USBC_EFUSE':
            r['notes'] = '12V EXT outlet limit 4.34-5.17 A (active current limit, auto-retry); pin 3 may float; FLT, ITIMER open'
        elif r['ref'] == 'U_USB_IOX':
            r['notes'] = 'Address 0x20. P2 12V EXT off request, P3 LTC4368 fault input. P0, P1 and P4-P7 are unused: firmware drives them as outputs, low.'
        elif r['ref'] == 'Q_USB_SEQUENCE_OFF':
            r['value'] = 'AO3400A 12V EXT off pull-down'; r['notes'] = 'P2 high turns off the 12V EXT outlet (soft-off request, P28)'
        elif r['ref'] == 'R_USB_SEQUENCE_PD':
            r['notes'] = '12V EXT off command defaults inactive at reset'
        elif r['ref'] == 'C_USBC_EN':
            r['notes'] = 'The outlet comes back slowly, so it cannot flutter at the cut'
        elif r['ref'] == 'U_USB_CUT':
            r['notes'] = 'Compare total current and the first over-temperature threshold; sheds the 12V EXT outlet'
        out.append(r)
    out.append(dict(ref='J_PDN_EXT_XT30', value='XT30PW-F 12V EXT outlet, right angle', mpn='XT30PW-F20.G.Y', lcsc='C2913282',
                    footprint='board:XT30PW-F', subsystem='EXT12', populate='1', **{'class': 'Extended'},
                    notes='female source side, touch-safe; 15 A, 500 V (Amass sheet V1.2); limited to 5.17 A by U_USBC_EFUSE'))
    out.append(dict(ref='D_EXT_CLAMP', value='B5819W 40 V 1 A Schottky', mpn='B5819W SL', lcsc='C8598',
                    footprint='Diode_SMD:D_SOD-123', subsystem='EXT12', populate='1', **{'class': 'Basic'},
                    notes='outlet to ground at the eFuse output: clamps the negative spike when the fast-trip interrupts cable current (TPS2597 layout guidance)'))
    wcsv(SRC / 'parts.csv', out, fields)

    net = rcsv(SRC / 'netlist.csv'); nf = list(net[0]); rows = []
    for r in net:
        if r['ref'] in gone: continue
        r['net'] = RENAME.get(r['net'], r['net'])
        if r['ref'] == 'R_USBC_ILM' and r['pad'] == '2': r['net'] = 'GND'
        if r['ref'] == 'U_USB_IOX' and r['pad'] in ('4', '5'): r['net'] = ''
        rows.append(r)
    rows += [dict(ref='J_PDN_EXT_XT30', pad='1', pin_name='+', net='+12V_EXT'),
             dict(ref='J_PDN_EXT_XT30', pad='2', pin_name='-', net='GND'),
             dict(ref='J_PDN_EXT_XT30', pad='MP', pin_name='peg', net=''),
             dict(ref='D_EXT_CLAMP', pad='1', pin_name='K', net='+12V_EXT'),
             dict(ref='D_EXT_CLAMP', pad='2', pin_name='A', net='GND')]
    wcsv(SRC / 'netlist.csv', rows, nf)

    nc = rcsv(SRC / 'netclasses.csv'); cf = list(nc[0]); keep = []
    for r in nc:
        if r['class'] in ('PDOUT', 'USB temperature sensing'): continue
        if r['class'] == 'USB12':
            r.update({'class': 'EXT12', 'nets': '+12V_EXT', 'current_a': '5.2',
                      'notes': 'track_mm is the narrowest pad to reach; 12V EXT outlet at its 5.17 A limit top; needs about 1.1 mm of 2 oz outer copper for 20 K'})
        keep.append(r)
    wcsv(SRC / 'netclasses.csv', keep, cf)

    sv = rcsv(SRC / 'service.csv'); sf = list(sv[0])
    sv = [r for r in sv if not r['ref'].startswith('J_PDN_USBC_PD_')]
    sv.insert(1, dict(ref='J_PDN_EXT_XT30', kind='XT30', pitch_mm='23.5', above_mm='20', cable_mm='15', screw_mm='25',
                      front_mm='', pull_N='30', label='12V EXT'))
    wcsv(SRC / 'service.csv', sv, sf)

    sw = rcsv(SRC / 'switch_ratings.csv'); wf = list(sw[0])
    for r in sw:
        if r['ref'] == 'U_USBC_EFUSE':
            r.update(switches='12V EXT outlet; limit 4.34 to 5.17 A', i_cont_a='4.34', i_peak_a='5.17', margin='1.61', heat_w='0.49')
    sw.insert(1, dict(ref='J_PDN_EXT_XT30', part='XT30PW-F', kind='connector', switches='12V EXT outlet', i_cont_a='5.17',
                      i_peak_a='12.4', t_peak_s='0.000001', v_max_v='13.2', rating_a='15', rating_v='500', rating_note='15 A',
                      margin='2.9', target='2', heat_w='0.04', heat_note='both contacts, 0.8 mOhm each',
                      evidence='XT30PW-F sheet C2913282 (Amass V1.2)', result='PASS'))
    wcsv(SRC / 'switch_ratings.csv', sw, wf)

    sub = rcsv(SRC / 'subsystems.csv'); bf = list(sub[0])
    for r in sub:
        if r['subsystem'] == 'USBPD':
            r.update(subsystem='EXT12', title='12 V electronic fuse and 12V EXT outlet', neighbors='POWER FANS')
        r['neighbors'] = r['neighbors'].replace('USBPD', 'EXT12')
    wcsv(SRC / 'subsystems.csv', sub, bf)
    (SRC / 'usb_settings.csv').unlink(missing_ok=True)       # moved to usbpd/usb_settings.csv

    for path in (HERE / 'layout.json', OUT / 'layout.json'):
        cfg = json.loads(path.read_text())
        cfg['close'] = [r for r in cfg.get('close', []) if r['ref'] not in gone and r['target'] not in gone]
        path.write_text(json.dumps(cfg, indent=2) + '\n')
    for path in (HERE / 'positions.csv', OUT / 'positions.csv'):
        pos = [r for r in rcsv(path) if r['ref'] not in gone]
        pos += [dict(ref=XT30[0], x=XT30[1], y=XT30[2], rotation=XT30[3], side='top'),
                dict(ref=CLAMP[0], x=CLAMP[1], y=CLAMP[2], rotation=CLAMP[3], side='top')]
        wcsv(path, pos, ['ref', 'x', 'y', 'rotation', 'side'])
    shutil.copy2(SRC / 'lib.pretty/XT30PW-F.kicad_mod', OUT / 'lib.pretty/XT30PW-F.kicad_mod')
    return gone


def drc(path, tag):
    report = WORK / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(path)], check=True, capture_output=True)
    return json.loads(report.read_text())


def fill(b):
    pcb.ZONE_FILLER(b).Fill(b.Zones())


def zone(b, net, layer, pts, prio, name):
    z = pcb.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetAssignedPriority(prio); z.SetZoneName(name)
    z.SetLocalClearance(nm(.2)); z.SetMinThickness(nm(.2)); z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(nm(x), nm(y))
    b.Add(z)


def main():
    backup(); gone = sources()
    c = Contract(SRC); WORK.mkdir(exist_ok=True); c.out = WORK
    root, meta = schematic(c)
    for p in WORK.iterdir():
        if p.suffix == '.kicad_sch' or p.name in ('schematic.net', 'schematic-check.json', 'nc-map.json'):
            shutil.copy2(p, OUT / p.name)
    for p in OUT.glob('sheet_*.kicad_sch'):
        if not (WORK / p.name).exists(): p.unlink()

    b = pcb.LoadBoard(str(REF / 'pdn2.kicad_pcb'))
    before = {t.m_Uuid.AsString() for t in b.GetTracks()}
    nets_after = set(c.nets)
    lost_members = set(); boxes = []
    for f in list(b.GetFootprints()):
        if f.GetReference() in gone:
            bb = f.GetBoundingBox(False); boxes.append((mm(bb.GetLeft()) - 1, mm(bb.GetTop()) - 1, mm(bb.GetRight()) + 1, mm(bb.GetBottom()) + 1))
            for p in f.Pads():
                if p.GetNetname() and p.GetNetname() != 'GND': lost_members.add(RENAME.get(p.GetNetname(), p.GetNetname()))
            b.RemoveNative(f)
    # Outlet copper: keep the eFuse-output escape (pad 6 -> via -> B.Cu -> four vias), drop the rest.
    near_efuse = lambda x, y: 115.0 <= x <= 120.0 and 43.5 <= y <= 49.5
    for t in list(b.GetTracks()):
        n = t.GetNetname()
        if n == '+12V_USBC':
            s, e = t.GetStart(), t.GetEnd()
            if near_efuse(mm(s.x), mm(s.y)) and near_efuse(mm(e.x), mm(e.y)): continue
            b.RemoveNative(t)
        elif n and n not in nets_after and not n.startswith('unconnected-'):
            b.RemoveNative(t)
    for z in list(b.Zones()):
        name = z.GetZoneName()
        if (not z.GetIsRuleArea() and (z.GetNetname() == '+12V_USBC' or (z.GetNetname() and z.GetNetname() not in nets_after))) \
                or name.startswith('J_PDN_USBC_PD_'):
            b.RemoveNative(z)
    ext = pcb.NETINFO_ITEM(b, '+12V_EXT'); b.Add(ext)
    for t in b.GetTracks():
        if t.GetNetname() == '+12V_USBC': t.SetNet(ext)
    # Board graphics that belonged to the PD stages: USB-C labels, bulk-capacitor '+', MPQ4242B pin-1 dots,
    # and the rear thermal-pad openings of the USB-C power-stage window (104-118 x 11.8-41.6).
    for d in list(b.GetDrawings()):
        bb = d.GetBoundingBox(); x0, y0, x1, y1 = mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())
        txt = d.GetText() if isinstance(d, pcb.PCB_TEXT) else ''
        if d.GetLayer() == pcb.F_SilkS and (txt.startswith('USB-C') or (txt == '+' and x0 > 120 and y1 < 40)
                                             or (not txt and 112 < x0 < 114 and y1 < 40)):
            b.RemoveNative(d)
        elif d.GetLayer() == pcb.B_Mask and x0 >= 103.9 and x1 <= 118.1 and y0 >= 11.8 and y1 <= 41.6:
            b.RemoveNative(d)
    # New parts.
    for ref, x, y, rot in (XT30, CLAMP):
        part = c.byref[ref]
        f = c.footprint(part); b.Add(f)
        f.SetPosition(pcb.VECTOR2I(nm(x), nm(y))); f.SetOrientationDegrees(rot)
        f.Reference().SetVisible(False); f.Value().SetVisible(False)
    # Every footprint: schematic path and pad nets from the regenerated contract, as gen.py assigns them.
    for f in b.GetFootprints():
        ref = f.GetReference()
        if ref not in c.byref: continue
        m = meta[ref]; f.SetPath(pcb.KIID_PATH('/' + root + '/' + m['sheet'] + '/' + m['uuid']))
        if f.GetValue() != c.byref[ref]['value']: f.SetValue(c.byref[ref]['value'])
        counts = {}
        for p in f.Pads(): counts[p.GetNumber()] = counts.get(p.GetNumber(), 0) + 1
        seen = {}
        for p in f.Pads():
            if not electrical_pad(p): continue
            row = c.pins[ref, p.GetNumber()]; net = row['net']
            if not net:
                k = p.GetNumber(); seen[k] = seen.get(k, 0) + 1
                net = c.nc_names[(ref, k)] + (f'_{seen[k]}' if counts[k] > 1 else '')
            if b.FindNet(net) is None: b.Add(pcb.NETINFO_ITEM(b, net))
            if p.GetNetname() != net: p.SetNet(b.FindNet(net))
            p.SetPinFunction(row['pin_name'])
    # Outlet pour, F.Cu and B.Cu: eFuse output vias (y 44-44.3) north along x 117-119.8, then east to XT30 pad 1.
    poly = [(115.3, 45.35), (115.3, 43.2), (117.0, 43.2), (117.0, 26.9), (133.3, 26.9), (133.3, 30.1),
            (119.8, 30.1), (119.8, 45.35)]
    # F.Cu keeps the reference tongue onto the north end of eFuse pad 6 (x 116.95-117.55 to y 46.2), so the
    # output current enters the pour directly; the 0.3 mm south escape via alone is rated 2 A (thermal check).
    tongue = [(115.3, 45.5), (115.3, 43.2), (117.0, 43.2), (117.0, 26.9), (133.3, 26.9), (133.3, 30.1),
              (119.8, 30.1), (119.8, 45.5), (117.55, 45.5), (117.55, 46.2), (116.95, 46.2), (116.95, 45.5)]
    for layer, outline in ((pcb.F_Cu, tongue), (pcb.B_Cu, poly)):
        zone(b, '+12V_EXT', layer, outline, 40, f'+12V_EXT {b.GetLayerName(layer)}')
    # Silk label.
    t = pcb.PCB_TEXT(b); t.SetText(LABEL[0]); t.SetLayer(pcb.F_SilkS); t.SetPosition(pcb.VECTOR2I(nm(LABEL[1]), nm(LABEL[2])))
    t.SetTextSize(pcb.VECTOR2I(nm(1.5), nm(1.5))); t.SetTextThickness(nm(.25)); b.Add(t)
    # Ground stitching left under the new parts or inside the outlet pour is removed; planes keep their other vias.
    keep_out = [(mm(bb.GetLeft()) - .3, mm(bb.GetTop()) - .3, mm(bb.GetRight()) + .3, mm(bb.GetBottom()) + .3)
                for bb in (b.FindFootprintByReference(r).GetBoundingBox(False) for r in (XT30[0], CLAMP[0]))]
    keep_out += [(114.7, 42.6, 120.4, 45.95), (116.4, 26.3, 120.4, 45.95), (116.4, 26.3, 133.9, 30.7)]
    inside = lambda x, y, r: any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in r)
    for t in list(b.GetTracks()):
        if t.GetNetname() != 'GND': continue
        if any(inside(mm(q.x), mm(q.y), keep_out) for q in (t.GetStart(), t.GetEnd())): b.RemoveNative(t)
    fill(b)
    region = lambda t: any(inside(mm(q.x), mm(q.y), boxes) for q in (t.GetStart(), t.GetEnd()))
    only = {t.m_Uuid.AsString() for t in b.GetTracks()
            if t.GetNetname() in lost_members | {'+12V_EXT'} or (t.GetNetname() == 'GND' and region(t))}
    print('pruned', prune(b, lost_members | {'+12V_EXT', 'GND'}, only))
    fill(b)
    tmp = WORK / 'pdn2.kicad_pcb'; pcb.SaveBoard(str(tmp), b)
    for n in ('pdn2.kicad_pro', 'pdn2.kicad_dru'): shutil.copy2(REF / n, WORK / n)
    shutil.copy2(OUT / 'fp-lib-table', WORK / 'fp-lib-table')
    if (WORK / 'lib.pretty').exists(): shutil.rmtree(WORK / 'lib.pretty')
    shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    rep = drc(tmp, 'pruned')
    if rep['unconnected_items']:
        # Join the islands that the deleted pads used to bridge, with the board's own finisher router.
        b = pcb.LoadBoard(str(tmp)); c.out = OUT
        eng = route.Engine(c, b); added = []
        import time
        failed = route.route_open(c, b, eng, rep, time.monotonic() + 300, added); eng.close()
        print('finisher added', len(added), 'items; failed', failed)
        fill(b); pcb.SaveBoard(str(tmp), b)
        for n in ('pdn2.kicad_pro', 'pdn2.kicad_dru'): shutil.copy2(REF / n, WORK / n)
        b = pcb.LoadBoard(str(tmp))
        print('pruned after routing', prune(b, lost_members | {'+12V_EXT'}, {t.m_Uuid.AsString() for t in b.GetTracks() if t.GetNetname() in lost_members | {'+12V_EXT'}}))
        fill(b); pcb.SaveBoard(str(tmp), b)
        for n in ('pdn2.kicad_pro', 'pdn2.kicad_dru'): shutil.copy2(REF / n, WORK / n)
    # Overlapping stubs (a short segment lying along its neighbour toward a deleted pad) pass the geometric test;
    # KiCad's own connectivity calls them dangling. Remove those on the affected nets that were not dangling at the start.
    def dangling(board):
        board.BuildConnectivity(); cn = board.GetConnectivity()
        return {t.m_Uuid.AsString() for t in board.GetTracks() if cn.TestTrackEndpointDangling(t, False)}
    base = dangling(pcb.LoadBoard(str(REF / 'pdn2.kicad_pcb')))
    b = pcb.LoadBoard(str(tmp)); n = 0
    while True:
        now = dangling(b) - base
        dead = [t for t in b.GetTracks() if t.GetNetname() in lost_members | {'+12V_EXT'} and t.m_Uuid.AsString() in now]
        if not dead: break
        for t in dead: b.RemoveNative(t)
        n += len(dead)
    print('stubs removed', n)
    fill(b); pcb.SaveBoard(str(tmp), b)
    for n in ('pdn2.kicad_pro', 'pdn2.kicad_dru'): shutil.copy2(REF / n, WORK / n)
    rep = drc(tmp, 'final')
    print('DRC', sum(v['severity'] == 'error' for v in rep['violations']), 'errors,', len(rep['unconnected_items']), 'unconnected,',
          len(rep['schematic_parity']), 'parity,', sum(v['severity'] == 'warning' for v in rep['violations']), 'warnings')
    shutil.copy2(tmp, OUT / 'pdn2.kicad_pcb')
    for n in ('pdn2.kicad_pro', 'pdn2.kicad_dru'): shutil.copy2(REF / n, OUT / n)
    m = json.loads((OUT / 'manifest.json').read_text()); m['inputs'] = c.input_hashes()
    m['parts'] = len(c.parts); m['nets'] = len(c.nets); m['pins'] = len(c.pins)
    (OUT / 'manifest.json').write_text(json.dumps(m, indent=2, sort_keys=True) + '\n')
    print('removed', len(gone), 'parts; board', hashfile(OUT / 'pdn2.kicad_pcb')[:12])


if __name__ == '__main__':
    main()
