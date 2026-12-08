#!/usr/bin/env python3
"""Logic board circuit simplification (2026-12-07): three Extended types fewer, and fan protection that holds D84.

Owner (2026-12-07): "Continue simplifying the circuits too, because it's possible you need extended parts because
the circuit itself is over engineered and can be simplified because it's solving problems that don't exist."

La  Status LEDs. The three red/green TJ-S1615 LEDs (Extended) become five single red KT-0603R (C2286, Basic, the
    LED already on pdn2 and the core). Every indication, anode net and series resistor stays; the CAN activity LED
    still sinks into the supervisor's TX pin. Each new LED sits where the half it replaces was, so the existing
    anode and cathode copper lands on its pads.
Lb  Board temperature sensor. U_LOGIC_TEMP (TMP1075, 0x49) and C_LOGIC_TEMP leave; fan control uses 0x48, 0x4A and
    the module die sensors, as before L73.
Lc  Orange Pi port (owner, 2026-12-07: "orange pi simplification: yes proceed"). U_USBC_UP_CC's own OUT switch
    (pins 14-15, 3 A Rp, limit 3.16-3.64 A, cold until a sink attaches) feeds USB_HOST_VBUS_RAW, as on the camera
    ports (L71). U_EFUSE_SBC_HDR and its seven support parts leave; UFP is left open; C_SBCHDR_OUT becomes the
    10 uF OUT capacitor. Board: the eFuse's place becomes a USB_HOST_VBUS_RAW F.Cu landing that runs from the
    existing receptacle pour down the freed column west of the controller and east to the OUT pads. The REF
    resistor, which sat in that path, moves north beside its pins (9-10) and is rerouted.
Fan Each fan header (D84, owner: 2 A continuous) gets its own TPS259470A eFuse in place of the 1812 PTC. A PTC
    that holds 2.2-2.4 A at the 55.5 C ceiling trips near 7 A at 25 C and above 8 A in the cold: it cannot open a
    fan-cable short before the pdn2 logic outlet (8.51 A minimum) limits, so the short would brown out this
    board; and it would let a 4-7 A overload through the 4 A KK contact. The eFuse limits at 2.45-3.12 A
    (1.2 kohm) in microseconds and retries. The TPS259470A type stays on the board (Lc frees it), so the
    fan fix adds no Extended type. EN through 470k from the 12 V (TPS25947 6.3 note 2), OVLO at ground, 10 nF DVDT,
    10 uF at the output for the cable's inductive kick, as on the earlier pdn2 fan eFuses.

usage (from electronics/): tools/.venv/bin/python layout/logic/circuit_cuts.py sources|board|route|adopt
Replaced sources go to logic/superseded/before-circuit-cuts/, replaced outputs to
tools/out/logic/superseded/before-circuit-cuts/.
"""
import csv, json, re, shutil, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE), str(E / 'layout/pdn2')]
from common import Contract, pcb, pad_shape, LAYERS, dump, shape
from gen import schematic
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union

mm, nm = pcb.ToMM, pcb.FromMM
NAME = 'logic'
SRC, OUT = E / NAME, E / 'tools/out' / NAME
KEEP_SRC, KEEP_OUT = SRC / 'superseded/before-circuit-cuts', OUT / 'superseded/before-circuit-cuts'
WORK = OUT / 'cuts-work'
G = 'LOGIC_GND'

GONE = ('LED_BI_PWR_12V_5V LED_BI_CANFD_ACT LED_BI_3V3_SYNC '                                   # La
        'U_LOGIC_TEMP C_LOGIC_TEMP '                                                             # Lb
        'U_EFUSE_SBC_HDR R_SBCHDR_ILM C_SBCHDR_DVDT C_SBCHDR_IN R_SBCHDR_EN_PU R_SBCUSB_EN_B '   # Lc
        'Q_SBCUSB_EN R_UP_ATTACH_PU '
        'F_FAN_1 F_FAN_2').split()                                                               # fan
PIN_NETS = {('U_USBC_UP_CC', '14'): 'USB_HOST_VBUS_RAW', ('U_USBC_UP_CC', '15'): 'USB_HOST_VBUS_RAW',
            ('U_USBC_UP_CC', '19'): ''}
VALUES = {'C_SBCHDR_OUT': ('10uF 25V X5R', 'CL21A106KAYNNNE', 'C15850', 'Basic',
                           'TPS25810 OUT capacitor for the Orange Pi port, 10 uF ceramic per the datasheet (8.2.1.1.1), '
                           'as on the camera ports. Alternative: TCC0805X5R106K250FT C5448891 (Extended); '
                           'CSA0805X5R106K250MT C20070397 (Extended)')}
NOTES = {'U_USBC_UP_CC': 'Own VBUS switch feeds the Orange Pi port (2026-12-07): OUT 14-15 to VBUS, 3 A Rp, limit '
                         '3.16-3.64 A, cold until a sink attaches; UFP open. Alternative: TPS25810ATWRVCRQ1 C2674419 '
                         '(Extended)'}
LED = 'Red LED, KT-0603R (C2286, Basic), replaces a red/green TJ-S1615 half (2026-12-07). Fallback: SZYY0603R (C434419, Extended, check brightness match)'
LEDS = {  # ref: (anode net, cathode net, subsystem, label, position)
    'LED_LOGIC_12V': ('LED_LOGIC_12V_A', G, 'POWER_IN', '12 V', (31.6, 16.85, 0)),
    'LED_LOGIC_5V': ('LED_LOGIC_5V_A', G, 'POWER_IN', '5 V', (31.6, 18.35, 0)),
    'LED_CANFD1_ACT': ('SUP_TWAI_ACT_LED_A', 'SUP_TWAI1_TX_NET', 'SUP_CAN', 'CAN TX: lit while the supervisor sends dominant bits; the TX pin sinks it', (45.0, 68.45, 0)),
    'LED_LOGIC_3V3': ('LED_LOGIC_3V3_A', G, 'SYNC', '3.3 V', (94.6, 74.25, 0)),      # each beside its resistor (R_LED_LOGIC_3V3 north,
    'LED_SYNC_1KHZ': ('LED_SYNC_1KHZ_A', G, 'SYNC', '1 kHz sync', (94.6, 75.75, 0)),  # R_LED_SYNC_1KHZ south); anodes rerouted
}
FAN = {1: (29.39, 12.3, 0), 2: (43.58, 12.3, 180)}   # eFuse centres on the PTC axes: IN from the 12 V pad's side (south), OUT
# north; header 2's is turned so its ILM and DVDT side faces the free west (F_AUX_5V is close east)
EF = 'TPS259470A eFuse for fan header {k} (D84, 2 A continuous; 2026-12-07, replaces the 1812 PTC): limit 2.45-3.12 A with R_FAN{k}_ILM, auto-retry; AUXOFF, FLT and ITIMER open. Same type as the camera and Orange Pi eFuses it outlived. Alternative: TPS259472ARPWR C3662789 (Extended)'
NEW_PARTS = (
    [dict(ref=r, value='Red LED', mpn='KT-0603R', lcsc='C2286', footprint='LED_SMD:LED_0603_1608Metric', subsystem=v[2],
          populate='1', **{'class': 'Basic'}, notes=f'{v[3]}. {LED}') for r, v in LEDS.items()]
    + [p for k in (1, 2) for p in (
        dict(ref=f'U_EFUSE_FAN_{k}', value='TPS259470A eFuse', mpn='TPS259470ARPWR', lcsc='C3662799',
             footprint='board:VQFN-HR-10_RPW0010A_2x2mm', subsystem='FANS', populate='1', **{'class': 'Extended'}, notes=EF.format(k=k)),
        dict(ref=f'R_FAN{k}_ILM', value='1.2k 1%', mpn='0603WAF1201T5E', lcsc='C22765', footprint='Resistor_SMD:R_0603_1608Metric',
             subsystem='FANS', populate='1', **{'class': 'Basic'}, notes='Fan eFuse current limit 3334/1200 = 2.78 A nominal. Alternative: RC0603FR-071K2L C22558 (Extended)'),
        dict(ref=f'C_FAN{k}_DVDT', value='10nF 50V X7R', mpn='0603B103K500NT', lcsc='C57112', footprint='Capacitor_SMD:C_0603_1608Metric',
             subsystem='FANS', populate='1', **{'class': 'Basic'}, notes='Fan eFuse output slew 0.2 V/ms. Alternative: CC0603KRX7R9BB103 C100042 (Extended)'),
        dict(ref=f'R_FAN{k}_EN', value='470k 1%', mpn='0603WAF4703T5E', lcsc='C23178', footprint='Resistor_SMD:R_0603_1608Metric',
             subsystem='FANS', populate='1', **{'class': 'Basic'}, notes='Fan eFuse enable from the 12 V: 350k or more above 5 V (TPS25947 6.3 note 2). Alternative: RC0603FR-07470KL C114622 (Extended)'),
        dict(ref=f'C_FAN{k}_OUT', value='10uF 25V X5R', mpn='CL21A106KAYNNNE', lcsc='C15850', footprint='Capacitor_SMD:C_0805_2012Metric',
             subsystem='FANS', populate='1', **{'class': 'Basic'}, notes='Fan header 12 V: holds the output up against the cable inductance when the eFuse opens. Alternative: TCC0805X5R106K250FT C5448891 (Extended)'))])
NEW_PINS = ([dict(ref=r, pad='1', pin_name='K', net=v[1]) for r, v in LEDS.items()]
            + [dict(ref=r, pad='2', pin_name='A', net=v[0]) for r, v in LEDS.items()]
            + [dict(ref=f'U_EFUSE_FAN_{k}', pad=p, pin_name=n, net=net) for k in (1, 2) for p, n, net in (
                ('1', 'EN_UVLO', f'FAN{k}_EN'), ('2', 'OVLO', G), ('3', 'AUXOFF', ''), ('4', 'FLT', ''), ('5', 'IN', '+12V_LOGIC'),
                ('6', 'OUT', f'FAN{k}_12V'), ('7', 'DVDT', f'FAN{k}_DVDT'), ('8', 'GND', G), ('9', 'ILM', f'FAN{k}_ILM'), ('10', 'ITIMER', ''))]
            + [dict(ref=r, pad=p, pin_name=p, net=net) for k in (1, 2) for r, a, b in (
                (f'R_FAN{k}_ILM', f'FAN{k}_ILM', G), (f'C_FAN{k}_DVDT', f'FAN{k}_DVDT', G), (f'R_FAN{k}_EN', '+12V_LOGIC', f'FAN{k}_EN'),
                (f'C_FAN{k}_OUT', f'FAN{k}_12V', G)) for p, net in (('1', a), ('2', b))])
# Fan passives. Each eFuse has its ground pin 8 between ILM (pin 9) and DVDT (pin 7), so the ILM resistor and the
# DVDT capacitor sit one either side of pin 8's axis, leaving pin 8 a straight run to its own ground via between them.
# Fan 2 is fan 1 turned half round, but its east side has the ARGB PTC and its +5 V landing, so the EN resistor sits
# on the 12 V landing south of the eFuse and EN runs down to it; ground pin 2 takes a via north-east of the pin.
# C_FAN1_OUT sits west of the output column under the header, pad 1 on the column (east of it the ILM resistor and
# the PWM transistor leave no room); the FAN 1 label moves east so its
# 6 mm verify box (D40) clears the capacitor's courtyard. C_FAN2_OUT sits by its column. R_USBUP_REF: in the place of the removed C_SBCHDR_IN, east of
# the controller's north face; REF_RTN (pin 9, east) takes the inner path to the south pad, REF (pin 10, west) the
# outer path round it to the north pad, so the two do not cross.
NEAR = {'R_FAN1_ILM': (32.45, 11.15, 0), 'C_FAN1_DVDT': (32.45, 13.45, 0), 'R_FAN1_EN': (27.0, 11.5, 90), 'C_FAN1_OUT': (27.4, 8.6, 180),
        'R_FAN2_ILM': (40.55, 13.6, 180), 'C_FAN2_DVDT': (41.0, 9.9, 90), 'R_FAN2_EN': (43.9, 14.9, 0), 'C_FAN2_OUT': (38.1, 5.1, 90),
        'R_USBUP_REF': (17.3, 44.5, 270)}
# Copper drawn here rather than left to the finisher, whose pairwise search does not see the escape order above
# (points in mm; 0.2 mm tracks, ground 0.3 mm, its class minimum; a via at the end of each ground run)
WIRES = [('FAN1_ILM', [(30.29, 12.07), (30.75, 12.07), (31.4, 11.4)]),
         ('FAN1_DVDT', [(30.29, 13.0), (30.75, 13.0), (31.2, 13.45), (31.5, 13.45)]),
         (G, [(30.29, 12.53), (30.75, 12.53), (31.3, 12.45)]),
         ('FAN2_ILM', [(42.68, 12.53), (42.22, 12.53), (41.57, 13.2)]),
         ('FAN2_DVDT', [(42.68, 11.6), (42.22, 11.6), (41.3, 10.9)]),
         (G, [(42.68, 12.07), (42.22, 12.07), (41.67, 12.15)]),
         (G, [(44.48, 12.53), (44.95, 12.53), (45.3, 12.2)]),
         ('FAN2_EN', [(44.48, 13.0), (44.8, 13.0), (44.8, 14.9)]),
         ('USBUP_REF', [(13.65, 47.67), (13.65, 45.35), (16.48, 45.35), (16.48, 43.675), (17.3, 43.675)]),
         ('USBUP_REF_RTN', [(14.15, 47.67), (14.15, 45.9), (17.3, 45.9), (17.3, 45.325)])]   # clear of the 12 V via at (15.72, 46.52)
VIAS = [(G, 31.3, 12.45), (G, 41.67, 12.15), (G, 45.3, 12.2),
        # Lc: the Orange Pi's 3 A now enters the TPS25810's IN pins 2-6 from the bank-2 sheet east of them, which one via
        # fed (3.0 A against power_check's 1 A per via); four more along the pins join it to the In3 bank-2 plane
        # (a ground track on In4 at y 49.7 leaves no room between 49.05 and 50.4)
        ('+5V_USBC_BANK2', 16.3, 47.1), ('+5V_USBC_BANK2', 16.6, 48.25), ('+5V_USBC_BANK2', 16.7, 49.05), ('+5V_USBC_BANK2', 16.6, 50.4)]
# TP_5V_BANK2 sat on the removed eFuse's input sheet, now inside the VBUS landing. The bank-2 sheet west of the
# landing is taken by the USB 2 label, so it moves to the bank-2 sheet by camera port 2 (free_spot.find on bank-2 fill)
TP_BANK2 = (11.6, 64.7)
LABEL_FAN1_X = 32.2   # was 30.66, the header centre; the box 29.2-35.2 stays under the header, clear of Q_FAN_1_PWM
SR = lambda ref, *v: dict(zip(('ref', 'kind', 'part', 'what_it_switches', 'continuous_a', 'peak_a', 'peak_time', 'voltage_v', 'rating_a',
                               'rating_v', 'rating_basis', 'margin', 'min_margin', 'heat', 'evidence', 'result'), (ref, *v)))
SR_ROWS = {
    'U_USBC_UP_CC': SR('U_USBC_UP_CC', 'electronic', 'TPS25810RVCR', 'Orange Pi USB-C 5 V through its own VBUS switch (OUT pins 14-15)', '3.0', '3.64',
                       'current limit 3.16-3.64 A (CHG = CHG_HI = high), thermal cycling above 135 C, retry', '5.2', '3.0', '6.5',
                       'recommended continuous OUT current 3 A; IOS min 3.16 A over TJ -40..125 C', '1.0', '1.0',
                       '0.41 W at 46 mOhm (TJ <= 85 C); as the camera ports (camera-port-checks/gate.json)',
                       'TPS25810 sections 6.3 and 6.5; owner 2026-12-07 "orange pi simplification: yes proceed"', 'pass'),
    'J_USBC_UPSTREAM_DATA': SR('J_USBC_UPSTREAM_DATA', 'connector', 'TYPE-C-31-M-12', 'Orange Pi 5 V USB-C source', '3', '3.64', 'TPS25810 current limit',
                               '5.5', '5', '20', 'DC, all VBUS pins', '1.374', '1.2', 'none', 'HRO drawing note 4-1: 5 A 20 V', 'pass'),
    **{f'J_FAN_{k}': SR(f'J_FAN_{k}', 'connector', '470531000', f'Fan header {k}: D84 2 A continuous', '2.0', '3.12', 'until the eFuse limits',
                        '13.9', '4', '250', '4 A per contact with 22 AWG (as recorded for the same header on the computer power board)', '1.28', '1.2', 'none',
                        'Molex KK 254 47053 (C240840); maker sheet not read here', 'pass') for k in (1, 2)},
}
SR_NEW = [SR(f'U_EFUSE_FAN_{k}', 'electronic', 'TPS259470ARPWR', f'Fan header {k} 12 V', '2.0', '3.12',
             'current limit 2.45-3.12 A until thermal shutdown, then retry', '13.9', '5.5', '23', 'continuous rating; 45 mohm over -40 to 125 C',
             '2.75', '1.2', '0.18 W at 2 A', 'TPS25947 sections 6.3-6.5; limit 3334/1200 ohm', 'pass') for k in (1, 2)]
CLASS_CURRENT = {'P12V_FAN': ('3.12', 'Fan eFuse output: the most its current limit passes (1.2 kohm, 3334/R x 1.11/0.99).'),
                 'P5V_SBC': ('3.64', 'Orange Pi port: the TPS25810 current limit, 3.16-3.64 A.')}


def rows(path):
    with path.open(newline='') as f: return list(csv.DictReader(f))


def write(path, rs, head):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, head, lineterminator='\n'); w.writeheader(); w.writerows(rs)


def backup():
    KEEP_SRC.mkdir(parents=True, exist_ok=True); KEEP_OUT.mkdir(parents=True, exist_ok=True)
    for n in ('parts.csv', 'netlist.csv', 'netclasses.csv', 'switch_ratings.csv', 'positions.csv', 'placement_notes.md',
              'verify.py', 'power_check.py', 'test_verify.py', 'CHANGES.md', 'DECISIONS.md'):
        if not (KEEP_SRC / n).exists(): shutil.copy2(SRC / n, KEEP_SRC / n)
    for p in [OUT / f'{NAME}.kicad_pcb', OUT / 'positions.csv', *OUT.glob('*.kicad_sch'), OUT / 'schematic.net',
              OUT / 'nc-map.json', OUT / 'schematic-check.json', OUT / 'manifest.json', OUT / 'top.png', OUT / 'bottom.png']:
        if p.exists() and not (KEEP_OUT / p.name).exists(): shutil.copy2(p, KEEP_OUT / p.name)


def sources():
    """Edit the contract from the kept copies, so a second run gives the same result."""
    backup()
    P = rows(KEEP_SRC / 'parts.csv'); head = list(P[0])
    assert set(GONE) <= {p['ref'] for p in P}
    P = [p for p in P if p['ref'] not in GONE]
    for p in P:
        if p['ref'] in VALUES: p['value'], p['mpn'], p['lcsc'], p['class'], p['notes'] = VALUES[p['ref']]
        if p['ref'] in NOTES: p['notes'] = NOTES[p['ref']]
    write(SRC / 'parts.csv', P + NEW_PARTS, head)
    N = rows(KEEP_SRC / 'netlist.csv'); head = list(N[0])
    N = [n for n in N if n['ref'] not in GONE]
    for n in N:
        if (n['ref'], n['pad']) in PIN_NETS: n['net'] = PIN_NETS[n['ref'], n['pad']]
    write(SRC / 'netlist.csv', N + NEW_PINS, head)
    C = rows(KEEP_SRC / 'netclasses.csv')
    for c in C:
        if c['class'] in CLASS_CURRENT: c['current_a'], c['notes'] = CLASS_CURRENT[c['class']]
    write(SRC / 'netclasses.csv', C, list(C[0]))
    S = rows(KEEP_SRC / 'switch_ratings.csv'); head = list(S[0])
    write(SRC / 'switch_ratings.csv', [SR_ROWS.get(s['ref'], s) for s in S if s['ref'] not in GONE] + SR_NEW, head)
    # placement rules that name a removed part go
    text = (SRC / 'placement_notes.md').read_text()     # the rule filter is idempotent; prose edits made after it stay
    a = text.index('```json') + len('```json'); z = text.index('```', a)
    block = text[a:z]; n0 = len(json.loads(block)['close'])
    # drop the rule objects as text, so the rest of the block keeps its layout
    for m in reversed(list(re.finditer(r'\n  \{\n(?:   .*\n)*?  \},?', block))):
        r = json.loads(m.group(0).strip().rstrip(','))
        if r.get('ref') in GONE or r.get('target') in GONE: block = block[:m.start()] + block[m.end():]
    cfg = json.loads(block)    # still valid JSON: the last rule is not among those dropped
    (SRC / 'placement_notes.md').write_text(text[:a] + block + text[z:])
    print('placement rules dropped', n0 - len(cfg['close']))
    c = Contract(SRC); root, meta = schematic(c)
    (OUT / 'cuts-meta.json').write_text(json.dumps({'root': root, 'meta': meta}))
    print('sources: parts', len(c.parts), 'pins', len(c.pins), 'nets', len(c.nets))


def item_poly(t):
    if t.Type() == pcb.PCB_VIA_T:
        p = t.GetPosition(); return Point(mm(p.x), mm(p.y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
    a, e = t.GetStart(), t.GetEnd()
    return LineString([(mm(a.x), mm(a.y)), (mm(e.x), mm(e.y))]).buffer(mm(t.GetWidth()) / 2)


def add_zone(b, net, layer, geom, prio, name):
    z = pcb.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetAssignedPriority(prio); z.SetZoneName(name)
    z.SetLocalClearance(nm(.16)); z.SetMinThickness(nm(.16)); z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in list(geom.exterior.coords)[:-1]: o.Append(nm(x), nm(y))
    b.Add(z); return z


def place(c, b, ref, xyr, root, meta):
    f = c.footprint(c.byref[ref]); f.SetPosition(pcb.VECTOR2I(nm(xyr[0]), nm(xyr[1]))); f.SetOrientationDegrees(xyr[2])
    f.SetPath(pcb.KIID_PATH('/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']))
    f.Reference().SetVisible(False); f.Value().SetVisible(False); b.Add(f)
    for p in f.Pads():
        row = c.pins[ref, p.GetNumber()]; p.SetPinFunction(row['pin_name']); p.SetPinType('passive')
        p.SetNet(net_of(b, row['net'] or c.nc_names[ref, p.GetNumber()]))
    return f


def net_of(b, name):
    n = b.FindNet(name)
    if n is None: n = pcb.NETINFO_ITEM(b, name); b.Add(n); n = b.FindNet(name)
    return n


def board():
    from link_xt30 import dangling, fill
    import free_spot as fs
    c = Contract(SRC); m = json.loads((OUT / 'cuts-meta.json').read_text()); root, meta = m['root'], m['meta']
    WORK.mkdir(exist_ok=True)
    for n in (f'{NAME}.kicad_pro', f'{NAME}.kicad_dru'):
        shutil.copy2(OUT / n, WORK / n)
    # the library table lists the libraries the parts use, as gen.py writes it; the single LEDs add LED_SMD
    used = sorted({p['footprint'].split(':', 1)[0] for p in c.parts})
    (WORK / 'fp-lib-table').write_text('(fp_lib_table\n' + ''.join(
        f'(lib (name "{n}") (type KiCad) (uri "{"${KIPRJMOD}/lib.pretty" if n == "board" else f"/usr/share/kicad/footprints/{n}.pretty"}") (options "") (descr ""))\n'
        for n in used) + ')\n')
    shutil.copy2(KEEP_OUT / f'{NAME}.kicad_pcb', WORK / f'{NAME}.kicad_pcb')
    b = pcb.LoadBoard(str(WORK / f'{NAME}.kicad_pcb'))
    base = dangling(b)
    for ref in GONE: b.RemoveNative(b.FindFootprintByReference(ref))
    live = set(c.nets)
    gone_t = [t for t in b.GetTracks() if t.GetNetname() and t.GetNetname() not in live and not t.GetNetname().startswith('unconnected-')]
    for t in gone_t: b.RemoveNative(t)
    gone_z = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() and z.GetNetname() not in live
              and not z.GetNetname().startswith('unconnected-')]
    for z in gone_z: b.RemoveNative(z)
    print('tracks of removed nets', len(gone_t), '; zones of removed nets', len(gone_z))
    # pads that change net
    for (ref, num), net in PIN_NETS.items():
        p = next(q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == num)
        p.SetNet(net_of(b, net or c.nc_names[ref, num])); p.SetPinFunction(c.pins[ref, num]['pin_name'])
    for f in b.GetFootprints():
        r = c.byref.get(f.GetReference())
        if r and f.GetValue() != r['value']: f.SetValue(r['value'])

    # Lc: the REF resistor leaves the OUT pads' west side; its copper is rerouted by the finisher
    ref_t = [t for t in b.GetTracks() if t.GetNetname() in ('USBUP_REF', 'USBUP_REF_RTN', 'LED_SYNC_1KHZ_A', 'LED_LOGIC_3V3_A')]
    for t in ref_t: b.RemoveNative(t)
    # The VBUS landing: from the receptacle pour (ends at y 43.66, x <= 9.22) through the freed eFuse place and down
    # the column west of the controller, then east along the OUT pads (14 at y 49.85, 15 at 50.35; pads 13 and 16
    # 0.5 mm either side leave y 49.62-50.58). Other-net copper is cut out with 0.2 mm; bank-2 vias inside it fed
    # only the removed eFuse input and go.
    cand = unary_union([box(4.8, 41.9, 6.6, 43.4), box(4.8, 43.3, 10.15, 49.2), box(9.45, 43.3, 10.15, 50.58), box(9.45, 49.62, 13.30, 50.58)])
    vias = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == '+5V_USBC_BANK2' and cand.intersects(item_poly(t))]
    for v in vias: b.RemoveNative(v)
    print('bank-2 vias in the VBUS landing removed', [(round(mm(v.GetPosition().x), 2), round(mm(v.GetPosition().y), 2)) for v in vias])
    other = [pad_shape(p, pcb.F_Cu) for f in b.GetFootprints() for p in f.Pads()
             if p.IsOnLayer(pcb.F_Cu) and p.GetNetname() != 'USB_HOST_VBUS_RAW']
    other += [item_poly(t) for t in b.GetTracks() if t.GetNetname() != 'USB_HOST_VBUS_RAW' and (t.Type() == pcb.PCB_VIA_T or t.GetLayer() == pcb.F_Cu)]
    inside = [g for g in other if g.intersects(cand)]
    land = cand.difference(unary_union(inside).buffer(.2))
    land = max(getattr(land, 'geoms', [land]), key=lambda g: g.intersection(box(12.6, 49.7, 13.3, 50.5)).area)
    land = land.simplify(.01)
    for z in list(b.Zones()):    # bank-2 sheets around the eFuse place fed only its input
        if not z.GetIsRuleArea() and z.GetNetname() == '+5V_USBC_BANK2' and z.IsOnLayer(pcb.F_Cu) and box(4.5, 40.5, 10.5, 52).contains(shape(z.Outline())):
            print('bank-2 sheet removed', [round(v, 2) for v in shape(z.Outline()).bounds]); b.RemoveNative(z)
    # Zones of one net at different priorities only abut after the fill (no overlap, so no connection): each landing
    # is drawn into the outline of the same-net zone it joins instead. VBUS: the removed eFuse's output landing, which
    # runs to the receptacle; raised to 300 over the bank-2 sheets it now crosses.
    def grow(name, geom, prio=None):
        z = next(z for z in b.Zones() if z.GetZoneName() == name and z.IsOnLayer(pcb.F_Cu))
        g = shape(z.Outline()).union(geom).simplify(.005)
        assert g.geom_type == 'Polygon', name
        o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
        for x, y in list(g.exterior.coords)[:-1]: o.Append(nm(x), nm(y))
        if prio: z.SetAssignedPriority(prio)
        z.SetMinThickness(min(z.GetMinThickness(), nm(.16))); z.CacheBoundingBox()
        print('grown', name, 'priority', z.GetAssignedPriority(), 'area %.1f' % g.area)
    vz = [z for z in b.Zones() if z.GetNetname() == 'USB_HOST_VBUS_RAW' and z.GetAssignedPriority() == 247]
    assert len(vz) == 1; vz[0].SetZoneName('USB_HOST_VBUS_RAW TPS25810 OUT landing')
    grow('USB_HOST_VBUS_RAW TPS25810 OUT landing', land, 300)
    landings = [('USB_HOST_VBUS_RAW', land)]
    print('VBUS landing area %.1f mm2, narrowest about %.2f mm' % (land.area, max(w for w in (.1 * i for i in range(1, 20)) if not land.buffer(-w / 2).is_empty)))

    # fan eFuses on the PTC axes; IN (bar x -0.25) from the south, OUT (bar x +0.25) to the north
    for k, (x, y, r) in FAN.items():
        place(c, b, f'U_EFUSE_FAN_{k}', (x, y, r), root, meta)
        s = 1 if r == 0 else -1          # OUT bar at x + 0.25 s, IN bar at x - 0.25 s
        ox, ix = sorted((x + .1 * s, x + .4 * s)), sorted((x - .4 * s, x - .1 * s))
        out = unary_union([box(x - 1.05, y - 3.0, x + 1.05, y - 1.36), box(ox[0], y - 1.4, ox[1], y - 1.1)])
        inn = unary_union([box(x - 1.7, y + 1.36, x + 1.7, y + 3.0), box(ix[0], y + 1.1, ix[1], y + 1.4)])
        landings.append((f'FAN{k}_12V', out)); landings.append(('+12V_LOGIC', inn))
        grow(f'FAN{k}_12V output', out)
        grow('+12V_LOGIC fan feed', inn)
    for ref, (x, y, r) in ((r, v[4]) for r, v in LEDS.items()):
        place(c, b, ref, (x, y, r), root, meta)
    for ref, xyr in NEAR.items():
        if ref == 'R_USBUP_REF': fs.move(b, ref, xyr)
        else: place(c, b, ref, xyr, root, meta)
    from common import overlaps
    lab = [t for t in b.GetDrawings() if t.GetClass() == 'PCB_TEXT' and t.GetText() == 'FAN 1']
    assert len(lab) == 1; lab[0].Move(pcb.VECTOR2I(nm(LABEL_FAN1_X - 30.66), 0))
    fs.move(b, 'TP_5V_BANK2', (*TP_BANK2, b.FindFootprintByReference('TP_5V_BANK2').GetOrientationDegrees()))
    assert land.distance(Point(*TP_BANK2)) > 1
    new = set(NEAR) | set(LEDS) | {f'U_EFUSE_FAN_{k}' for k in FAN} | {'TP_5V_BANK2'}
    print('courtyard overlaps', [o for o in overlaps(b) if set(o) & new])
    fill(b)
    k = 0
    while True:      # copper left dangling by the removed parts
        now = dangling(b) - base
        dead = [t for t in b.GetTracks() if t.m_Uuid.AsString() in now]
        if not dead: break
        for t in dead: b.RemoveNative(t)
        k += len(dead)
    print('stubs removed', k)
    for net, pts in WIRES:
        n = b.FindNet(net)
        for a, e in zip(pts, pts[1:]):
            t = pcb.PCB_TRACK(b); t.SetStart(pcb.VECTOR2I(nm(a[0]), nm(a[1]))); t.SetEnd(pcb.VECTOR2I(nm(e[0]), nm(e[1])))
            t.SetWidth(nm(.3 if net == G else .2)); t.SetLayer(pcb.F_Cu); t.SetNet(n); b.Add(t)
    for net, x, y in VIAS:
        v = pcb.PCB_VIA(b); v.SetPosition(pcb.VECTOR2I(nm(x), nm(y))); v.SetWidth(nm(.6)); v.SetDrill(nm(.3))
        v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet(net)); b.Add(v)
    fill(b); pcb.SaveBoard(str(WORK / f'{NAME}.kicad_pcb'), b)
    for p in OUT.glob('*.kicad_sch'): shutil.copy2(p, WORK / p.name)
    if not (WORK / 'lib.pretty').exists(): shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    (WORK / 'base-dangling.json').write_text(json.dumps(sorted(base)))


def island_vias(b):
    """A ground via for each outer-layer ground fill island that holds a ground pad but no via or through-hole pin."""
    from common import shape as shp
    b.BuildConnectivity()
    anchors = [Point(mm(v.GetPosition().x), mm(v.GetPosition().y)) for v in b.GetTracks() if v.Type() == pcb.PCB_VIA_T and v.GetNetname() == G]
    anchors += [Point(mm(q.GetPosition().x), mm(q.GetPosition().y)) for f in b.GetFootprints() for q in f.Pads() if q.GetNetname() == G and q.GetDrillSize().x]
    gpads = [Point(mm(q.GetPosition().x), mm(q.GetPosition().y)) for f in b.GetFootprints() for q in f.Pads() if q.GetNetname() == G]
    other = [pad_shape(q, l) for f in b.GetFootprints() for q in f.Pads() if q.GetNetname() != G for l in LAYERS if q.IsOnLayer(l)]
    other += [Point(mm(q.GetPosition().x), mm(q.GetPosition().y)).buffer(mm(q.GetDrillSize().x) / 2 + .05) for f in b.GetFootprints() for q in f.Pads() if q.GetDrillSize().x]
    other += [item_poly(t) for t in b.GetTracks() if t.GetNetname() != G or t.Type() == pcb.PCB_VIA_T]
    other = unary_union(other); added = []
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != G: continue
        for l in (pcb.F_Cu, pcb.B_Cu):
            if not z.IsOnLayer(l): continue
            g = shp(z.GetFilledPolysList(l))
            for part in getattr(g, 'geoms', [g]):
                if part.is_empty or any(part.contains(a) for a in anchors) or not any(part.contains(q) for q in gpads): continue
                room = part.buffer(-.3).difference(other.buffer(.5))
                if room.is_empty: print(' island at', [round(v, 1) for v in part.bounds], 'has no room for a via'); continue
                p = room.representative_point()
                v = pcb.PCB_VIA(b); v.SetPosition(pcb.VECTOR2I(nm(p.x), nm(p.y))); v.SetWidth(nm(.6)); v.SetDrill(nm(.3))
                v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet(G)); b.Add(v)
                anchors.append(p); added.append((round(p.x, 2), round(p.y, 2)))
    return added


def route_stage():
    import route
    from link_xt30 import drc, summary, dangling, unstub, fill
    c = Contract(SRC); c.out = WORK; c.pcb = WORK / f'{NAME}.kicad_pcb'; c.config['max_expansions'] = 80_000_000
    tmp = WORK / f'{NAME}.kicad_pcb'
    rep = drc(WORK, NAME, 'start'); print('start: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    base = set(json.loads((WORK / 'base-dangling.json').read_text()))
    for attempt in range(4):
        b = pcb.LoadBoard(str(tmp))
        if not rep['unconnected_items']: break
        eng = route.Engine(c, b); added = []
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
    for n in (f'{NAME}.kicad_pcb', 'fp-lib-table'): shutil.copy2(WORK / n, OUT / n)
    b = pcb.LoadBoard(str(OUT / f'{NAME}.kicad_pcb'))
    new = list(NEAR) + list(LEDS) + [f'U_EFUSE_FAN_{k}' for k in FAN] + ['TP_5V_BANK2']
    for path in (OUT / 'positions.csv', SRC / 'positions.csv'):
        rs = [r for r in rows(path) if r['ref'] not in GONE]; have = {r['ref'] for r in rs}
        rs += [dict(ref=ref, x=0, y=0, rotation=0, side='top') for ref in new if ref not in have]
        for r in rs:
            if r['ref'] in new:
                f = b.FindFootprintByReference(r['ref']); q = f.GetPosition()
                r.update(x=round(mm(q.x), 3), y=round(mm(q.y), 3), rotation=(lambda a: int(a) if a == int(a) else a)(round(f.GetOrientationDegrees(), 3) % 360))
        write(path, rs, ['ref', 'x', 'y', 'rotation', 'side'])
    notes = SRC / 'placement_notes.md'; t = notes.read_text()
    old = '"J_FAN_1": {"text": "FAN 1", "x": 30.66,'
    if old in t: notes.write_text(t.replace(old, f'"J_FAN_1": {{"text": "FAN 1", "x": {LABEL_FAN1_X},'))
    c = Contract(SRC); mf = json.loads(c.manifest.read_text())
    mf.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets)); dump(c.manifest, mf)
    print('adopted; DRC', s)


if __name__ == '__main__':
    {'sources': sources, 'board': board, 'route': route_stage, 'adopt': adopt}[sys.argv[1]]()
