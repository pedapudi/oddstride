#!/usr/bin/env python3
"""PDN2 circuit simplification (2026-12-07): four Extended types and 18 fitted parts fewer.

Owner (2026-12-07): "Continue simplifying the circuits too, because it's possible you need extended parts because
the circuit itself is over engineered and can be simplified because it's solving problems that don't exist."

A  Gate bias. U_GATE_BIAS (LP2951) and its four passives leave. D_GATE_BIAS feeds the LM5146 VCC straight from
   +12V_SUP, the datasheet's own connection (LM5146 8.3.3, Figure 8-2: VOUT or an auxiliary rail of 8-13 V through
   a diode). The purpose of the external bias, keeping the gate charge off the 58.8 V input, is kept.
B  12V EXT soft-off. U_USB_IOX (TCA9534), C_USB_IOX, Q_USB_SEQUENCE_OFF and R_USB_SEQUENCE_PD leave. U_BUCK_TEMP's
   ALERT already pulls the 12V EXT enable low; the supervisor writes THIGH = TLOW = -128 C (comparator mode, SBOS854
   7.4.4.1: ALERT stays active until the temperature falls below TLOW) and writes the limits back to release it.
   Power-up defaults (80/75 C, POL 0) leave the outlet on, as the expander's reset state did.
C  Second thermal stage. RT_BUCK, R_THERM_GND, R_STOP_IN, R_STOP_HYS, R_STOP_PU, Q_OTP, U_OTP and C_OTP leave. The
   battery UVLO moves to the parked U_OV_CMP channel 2 (IN2+ VBAT_UV_SENSE, IN2- the threshold, OUT2 BUCK_EN), with
   unchanged values. The threshold divider R_STOP_REF/R_STOP_GND stays: the bare 2.5 V reference would sit outside
   the LM2903B common-mode range (VCC - 2.0 V over temperature, 2.15 V at the 4.15 V lowest supply). Its net
   THERM_STOP_THRESHOLD becomes CMP_THRESHOLD.
D  Link I2C. U_LINK_I2C (TCA9517), C_LINK_5V and C_LINK_3V3 leave; Q_I2C_SDA and Q_I2C_SCL (BSS138, C7420339,
   Preferred) form the usual FET level shifter: gate on +3V3_TELEM, source on the 3.3 V side, drain on the 5 V side.

usage (from electronics/): tools/.venv/bin/python layout/pdn2/circuit_cuts.py sources|board|route|adopt
Replaced sources go to pdn2/superseded/before-circuit-cuts/, replaced outputs to
tools/out/pdn2/superseded/before-circuit-cuts/.
"""
import csv, json, shutil, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE), str(E / 'layout/logic')]
from common import Contract, pcb, pad_shape, LAYERS, dump
from gen import schematic
from shapely.geometry import Point, box
from shapely.ops import unary_union

mm, nm = pcb.ToMM, pcb.FromMM
NAME = 'pdn2'
SRC, OUT = E / NAME, E / 'tools/out' / NAME
KEEP_SRC, KEEP_OUT = SRC / 'superseded/before-circuit-cuts', OUT / 'superseded/before-circuit-cuts'
WORK = OUT / 'cuts-work'

GONE = ('U_GATE_BIAS R_GATE_BIAS_TOP R_GATE_BIAS_BOTTOM C_GATE_BIAS_IN C_GATE_BIAS_OUT '     # A
        'U_USB_IOX C_USB_IOX Q_USB_SEQUENCE_OFF R_USB_SEQUENCE_PD '                         # B
        'RT_BUCK R_THERM_GND R_STOP_IN R_STOP_HYS R_STOP_PU Q_OTP U_OTP C_OTP '              # C
        'U_LINK_I2C C_LINK_5V C_LINK_3V3').split()                                            # D
RENAME_NET = {'THERM_STOP_THRESHOLD': 'CMP_THRESHOLD'}
PIN_NETS = {('D_GATE_BIAS', '2'): '+12V_SUP', ('U_OV_CMP', '5'): 'VBAT_UV_SENSE', ('U_OV_CMP', '7'): 'BUCK_EN'}
SHIFT = ('Link I2C level shifter ({s}), replaces the TCA9517 (2026-12-07): gate on +3V3_TELEM, source on the 3.3 V '
         'telemetry side, drain on the 5 V link side. Either side pulls the other low through the channel or body '
         'diode; with the 3.3 V side unpowered the FET is off and the 5 V bus is free. Preferred (no loading fee), '
         'the logic board USB-switch type. Fallback: BSS138-7-F (C40912, Extended, same SOT-23 pin-out); BSS138 '
         '(C78284, Extended)')
NEW_PARTS = [dict(ref=f'Q_I2C_{s}', value='BSS138', mpn='BSS138', lcsc='C7420339', footprint='Package_TO_SOT_SMD:SOT-23',
                  subsystem='POWER', populate='1', **{'class': 'Preferred'}, notes=SHIFT.format(s=s)) for s in ('SDA', 'SCL')]
NEW_PINS = [dict(ref=f'Q_I2C_{s}', pad=p, pin_name=n, net=net) for s in ('SDA', 'SCL')
            for p, n, net in (('1', 'G', '+3V3_TELEM'), ('2', 'S', f'PDN_I2C_{s}'), ('3', 'D', f'PDN_PRI_I2C_{s}'))]
NEAR = {'Q_I2C_SDA': (26.8, 10.6), 'Q_I2C_SCL': (30.6, 10.6)}   # the TCA9517's place, between the two GH plugs' runs
THRESHOLD = ('Comparator threshold divider: 2.006 V from the LM4040A (ratio 0.80229) for the output overvoltage trip '
             '(12.37-13.14 V) and the battery UVLO (25.75 V on). It keeps the LM2903B inputs inside VCC - 2.0 V at the '
             '4.15 V lowest supply; the bare 2.5 V reference would not be. The stage-2 thermal cutoff it also set left '
             'on 2026-12-07. 72 uA from the LM4040A. ')
NOTES = {
    'D_GATE_BIAS': 'LM5146 VCC straight from the protected 12 V (LM5146 Figure 8-2, external bias 8-13 V): 11.0-12.1 V '
                   'in operation, about 13.9 V at most in the welded-switch fault (14 V absolute maximum). Replaces the '
                   'LP2951 bias regulator (2026-12-07). Fallback: B5819W (C64885, Preferred)',
    'U_OV_CMP': 'Channel 1 opens the output disconnect on raw-rail overvoltage (TPS48111 has no OV input). Channel 2 is '
                'the battery UVLO on BUCK_EN (moved from U_OTP, 2026-12-07). Fallback: LM393BIDR (C2865059, same die and '
                'pinout, -40 to 85 C; check the 85 C body limit)',
    'U_BUCK_TEMP': 'Address 0x4A (A1 at 3.3 V, A2 and A0 at GND). Senses the ground pour north of the buck input bank; '
                   'the supervisor reads it to set the logic-board fan speed. ALERT on the 12V EXT enable: the thermal '
                   'stage (power-up 80/75 C) and, with THIGH = TLOW = -128 C written, the D85 soft-off (replaces the '
                   'TCA9534 P2, 2026-12-07). Fallback: TMP1075DSGR (C2870250, WSON; new footprint)',
    'R_STOP_REF': THRESHOLD + 'Fallback: the previous pair RT0603BRD0729K4L (C861288) with RT0603BRD07120KL (C705720): '
                  'rerun verify.py',
    'R_STOP_GND': THRESHOLD + 'Same type as R_BUCK_FB_T and R_OVP_OV_B. Fallback: AT0603BRD0728KL (C855763, same 0.1 % '
                  '25 ppm 0603)',
    'R_VBAT_UV_B': 'Battery undervoltage divider (comparator U_OV_CMP channel 2). Fallback: RC0603FR-0713KL (C137796, '
                   'Same value, size, tolerance and dielectric; drop-in)',
    'C_BUCK_VCC': 'LM5146 VCC bypass, 1206 50 V X7R; 11-12 V bias from the protected rail. Fallback: CL21B475KAFNNNE '
                  '(C98195) or CC0805KKX7R8BB475 (C354262), 0805 footprint',
}
SR_NEW = [dict(ref=f'Q_I2C_{s}', part='BSS138', kind='signal', switches=f'link I2C {s} level shifter', i_cont_a='0.0035',
               i_peak_a='0.0035', t_peak_s='60', v_max_v='5.35', rating_a='0.34', rating_v='50',
               rating_note='340 mA continuous drain current (C7420339 listing)', margin='97.14', target='1.1', heat_w='0',
               heat_note='Signal', evidence='BSS138 C7420339; bus sink current about 3 mA', result='PASS') for s in ('SDA', 'SCL')]


def rows(path):
    with path.open(newline='') as f: return list(csv.DictReader(f))


def write(path, rs, head):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, head, lineterminator='\n'); w.writeheader(); w.writerows(rs)


def backup():
    KEEP_SRC.mkdir(parents=True, exist_ok=True); KEEP_OUT.mkdir(parents=True, exist_ok=True)
    for n in ('parts.csv', 'netlist.csv', 'netclasses.csv', 'switch_ratings.csv', 'verify.py', 'buck_analysis.py',
              'protection.py', 'power_sequence.py', 'CHANGES.md', 'DECISIONS.md'):
        if not (KEEP_SRC / n).exists(): shutil.copy2(SRC / n, KEEP_SRC / n)
    for p in [OUT / f'{NAME}.kicad_pcb', OUT / 'positions.csv', *OUT.glob('*.kicad_sch'), OUT / 'schematic.net',
              OUT / 'nc-map.json', OUT / 'schematic-check.json', OUT / 'manifest.json', OUT / 'top.png', OUT / 'bottom.png']:
        if p.exists() and not (KEEP_OUT / p.name).exists(): shutil.copy2(p, KEEP_OUT / p.name)
    if not (KEEP_OUT / 'layout-positions.csv').exists(): shutil.copy2(E / 'layout/pdn2/positions.csv', KEEP_OUT / 'layout-positions.csv')


def sources():
    """Edit the contract from the kept copies, so a second run gives the same result."""
    backup()
    P = rows(KEEP_SRC / 'parts.csv'); head = list(P[0])
    assert set(GONE) <= {p['ref'] for p in P}
    P = [p for p in P if p['ref'] not in GONE]
    for p in P:
        if p['ref'] in NOTES: p['notes'] = NOTES[p['ref']]
    write(SRC / 'parts.csv', P + NEW_PARTS, head)
    N = rows(KEEP_SRC / 'netlist.csv'); head = list(N[0])
    N = [n for n in N if n['ref'] not in GONE]
    for n in N:
        n['net'] = RENAME_NET.get(n['net'], n['net'])
        if (n['ref'], n['pad']) in PIN_NETS: n['net'] = PIN_NETS[n['ref'], n['pad']]
    write(SRC / 'netlist.csv', N + NEW_PINS, head)
    C = rows(KEEP_SRC / 'netclasses.csv'); write(SRC / 'netclasses.csv', [c for c in C if c['class'] != 'GATEBIAS'], list(C[0]))
    S = rows(KEEP_SRC / 'switch_ratings.csv'); head = list(S[0])
    write(SRC / 'switch_ratings.csv', [s for s in S if s['ref'] not in GONE] + SR_NEW, head)
    c = Contract(SRC); root, meta = schematic(c)       # sheets, schematic.net and its check into tools/out/pdn2
    (OUT / 'cuts-meta.json').write_text(json.dumps({'root': root, 'meta': meta}))
    print('sources: parts', len(c.parts), 'pins', len(c.pins), 'nets', len(c.nets))


def item_poly(t):
    if t.Type() == pcb.PCB_VIA_T:
        p = t.GetPosition(); return Point(mm(p.x), mm(p.y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
    from shapely.geometry import LineString
    a, e = t.GetStart(), t.GetEnd()
    return LineString([(mm(a.x), mm(a.y)), (mm(e.x), mm(e.y))]).buffer(mm(t.GetWidth()) / 2)


def touching(b, pad, net):
    """Tracks and vias of `net` that touch `pad` on a layer they share."""
    out = []
    for t in b.GetTracks():
        if t.GetNetname() != net: continue
        lays = [l for l in LAYERS if pad.IsOnLayer(l) and (t.Type() == pcb.PCB_VIA_T or t.GetLayer() == l)]
        if any(pad_shape(pad, l).intersects(item_poly(t)) for l in lays): out.append(t)
    return out


def board():
    from link_xt30 import dangling, unstub, fill
    import free_spot as fs
    c = Contract(SRC); m = json.loads((OUT / 'cuts-meta.json').read_text()); root, meta = m['root'], m['meta']
    WORK.mkdir(exist_ok=True)
    for n in (f'{NAME}.kicad_pro', f'{NAME}.kicad_dru', 'fp-lib-table'):   # the board's own rules for every fill
        shutil.copy2(OUT / n, WORK / n)
    shutil.copy2(KEEP_OUT / f'{NAME}.kicad_pcb', WORK / f'{NAME}.kicad_pcb')
    b = pcb.LoadBoard(str(WORK / f'{NAME}.kicad_pcb'))
    base = dangling(b)
    # renamed net: a new net code, every pad, track, via and zone moved to it
    for old, new in RENAME_NET.items():
        nn = pcb.NETINFO_ITEM(b, new, max(b.GetNetsByNetcode().keys()) + 1); b.Add(nn); nn = b.FindNet(new)
        k = 0
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.GetNetname() == old: p.SetNet(nn); k += 1
        for t in b.GetTracks():
            if t.GetNetname() == old: t.SetNet(nn); k += 1
        for z in b.Zones():
            if z.GetNetname() == old: z.SetNet(nn); k += 1
        print('renamed', old, '->', new, k, 'items')
    # pads that change net: the old net's copper on them goes first
    ripped = 0
    for (ref, num), net in PIN_NETS.items():
        p = next(q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == num)
        old = p.GetNetname()
        for t in touching(b, p, old): b.RemoveNative(t); ripped += 1
    for ref in GONE: b.RemoveNative(b.FindFootprintByReference(ref))
    live = set(c.nets)
    gone_t = [t for t in b.GetTracks() if t.GetNetname() not in live and t.GetNetname()]
    for t in gone_t: b.RemoveNative(t)
    gone_z = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() and z.GetNetname() not in live]
    for z in gone_z: b.RemoveNative(z)
    print('pad copper ripped', ripped, '; tracks of removed nets', len(gone_t), '; zones of removed nets', len(gone_z))
    # dangling copper left by the removed parts goes, except the +12V_SUP run that fed the LP2951 input: it now
    # carries the LM5146 bias, and the finisher joins D_GATE_BIAS to its end
    k = 0
    while True:
        dead = [t for t in b.GetTracks() if t.m_Uuid.AsString() in dangling(b) - base and t.GetNetname() != '+12V_SUP']
        if not dead: break
        for t in dead: b.RemoveNative(t)
        k += len(dead)
    print('stubs removed', k)
    # new parts in the translator's place
    for ref, near in NEAR.items():
        f = c.footprint(c.byref[ref]); f.SetPosition(pcb.VECTOR2I(nm(150), nm(150)))
        f.SetPath(pcb.KIID_PATH('/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']))
        f.Reference().SetVisible(False); f.Value().SetVisible(False); b.Add(f)
        for p in f.Pads():
            row = c.pins[ref, p.GetNumber()]; p.SetPinFunction(row['pin_name']); p.SetPinType('passive')
            p.SetNet(b.FindNet(row['net']))
        spot = fs.find(b, ref, near, reach=6, size=tuple(c.config['size_mm']))
        assert spot, ref
        fs.move(b, ref, spot); print('placed', ref, spot)
    for (ref, num), net in PIN_NETS.items():
        p = next(q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == num)
        p.SetNet(b.FindNet(net)); p.SetPinType('passive'); p.SetPinFunction(c.pins[ref, num]['pin_name'])
    for f in b.GetFootprints():      # values and paths from the contract
        r = c.byref.get(f.GetReference())
        if r and f.GetValue() != r['value']: f.SetValue(r['value'])
    from common import overlaps
    print('courtyard overlaps', [o for o in overlaps(b) if set(o) & set(NEAR)])
    fill(b); pcb.SaveBoard(str(WORK / f'{NAME}.kicad_pcb'), b)
    for p in OUT.glob('*.kicad_sch'): shutil.copy2(p, WORK / p.name)
    if not (WORK / 'lib.pretty').exists(): shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    (WORK / 'base-dangling.json').write_text(json.dumps(sorted(base)))


def route_stage():
    import route
    from link_xt30 import drc, summary, dangling, unstub, fill, island_vias
    c = Contract(SRC); c.out = WORK; c.pcb = WORK / f'{NAME}.kicad_pcb'; c.config['max_expansions'] = 80_000_000
    c.classes['VBAT_AUX']['clearance'] = .61      # outer-layer battery spacing (pdn2.kicad_dru), held on every layer here
    # signal runs on F.Cu, In2 and In3 only: B.Cu carries the plate-contact copper under the B.Mask windows, where a
    # run of another net would be exposed beside it (solder-mask bridge)
    c.config['track_layer_mask'] = 1 | 4 | 8
    tmp = WORK / f'{NAME}.kicad_pcb'
    rep = drc(WORK, NAME, 'start'); print('start: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    base = set(json.loads((WORK / 'base-dangling.json').read_text()))
    for attempt in range(4):
        if not rep['unconnected_items']: break
        b = pcb.LoadBoard(str(tmp)); eng = route.Engine(c, b); added = []
        for d in b.GetDrawings():     # the plate-contact windows: no via or B.Cu run of another net inside them
            if d.GetLayer() == pcb.B_Mask:
                bb = d.GetBoundingBox()
                eng.poly(box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())), -1, 5, .2)
        failed = route.route_open(c, b, eng, rep, time.monotonic() + 600, added); eng.close()
        print('finisher pass', attempt + 1, 'added', len(added), 'failed', failed[:8], flush=True)
        if not added: break
        fill(b); pcb.SaveBoard(str(tmp), b)
        rep = drc(WORK, NAME, f'routed{attempt}'); print('routed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    b = pcb.LoadBoard(str(tmp)); print('stubs removed', unstub(b, base)); fill(b)
    print('ground island vias', island_vias(b)); fill(b); pcb.SaveBoard(str(tmp), b)
    rep = drc(WORK, NAME, 'final'); print('final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    for v in rep['violations']:
        if v['severity'] == 'error': print('E', v['type'], [(i['description'][:70], round(i['pos']['x'], 2), round(i['pos']['y'], 2)) for i in v['items']])
    for u in rep['unconnected_items']: print('U', [(i['description'][:70], round(i['pos']['x'], 2), round(i['pos']['y'], 2)) for i in u['items']])
    for u in rep['schematic_parity']: print('P', u['description'], [i['description'][:60] for i in u['items']])


def adopt():
    from link_xt30 import summary
    rep = json.loads((WORK / 'drc-final.json').read_text())
    s = summary(rep)
    if s[:3] != (0, 0, 0): raise SystemExit(f'not adopted: DRC {s}')
    shutil.copy2(WORK / f'{NAME}.kicad_pcb', OUT / f'{NAME}.kicad_pcb')
    b = pcb.LoadBoard(str(OUT / f'{NAME}.kicad_pcb'))
    for path in (OUT / 'positions.csv', E / 'layout/pdn2/positions.csv'):
        rs = [r for r in rows(path) if r['ref'] not in GONE]; have = {r['ref'] for r in rs}
        for ref in NEAR:
            if ref not in have: rs.append(dict(ref=ref, x=0, y=0, rotation=0, side='top'))
        for r in rs:
            f = b.FindFootprintByReference(r['ref']); q = f.GetPosition(); a = round(f.GetOrientationDegrees(), 3) % 360
            if r['ref'] in NEAR: r.update(x=round(mm(q.x), 3), y=round(mm(q.y), 3), rotation=float(a))
        write(path, rs, ['ref', 'x', 'y', 'rotation', 'side'])
    c = Contract(SRC); mf = json.loads(c.manifest.read_text())
    mf.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets)); dump(c.manifest, mf)
    print('adopted; DRC', s)


if __name__ == '__main__':
    {'sources': sources, 'board': board, 'route': route_stage, 'adopt': adopt}[sys.argv[1]]()
