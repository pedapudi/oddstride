"""Board 2 (pdn2) finishing pass: the LAST step of the rebuild, applied to the routed board that
copper_pdn2.py + repair_pdn2.py leave in tools/out/pdn2/pdn2.kicad_pcb. Hand-placed copper, no router.

Reapplying the finishing pass preserves the resulting copper geometry.
  1. Both MPQ4242B stages get the same south fan-out for pins 17 to 21 (two via rows, 0.6/0.3 vias, 0.2 tracks):
     pin 17 (AGND) runs SW into C_PDk_VCC pad 2, which carries a filled via-in-pad to the In1/In4 planes;
     pin 18 (VCC) runs S down x 105.65 to C_PDk_VCC pad 1 and R_PDk_PS pad 1 (C_PDk_VCC moved 0.3 mm W to
     open that lane); pin 19 (ICOMP) via 1.075 mm below the pin row; pin 20 (PS) jogs E then into R_PDk_PS
     pad 2, which carries a via-in-pad to the PS trunk; pin 21 (ISN) unchanged.
     PDN_PD2_PS trunk on In2: R_PD2_PS pad 2 -> E out of the stage 2 pocket -> around the E end of the
     stage 2 CC/VCC In2 lines (x 129.3) -> N between the stages -> x 110.95 -> under stage 1 -> pin 8 via.
     Stage 1 VCC on B.Cu is moved to x 107.75 so the pin 8 via has room; stage 2 ISP via moves 0.3 mm SW.
  2. LOGIC_IMON: pin 9 of U_LOGIC_EFUSE runs S between the 0603 rows (C_LOGIC_RTRY and R_LED_12V moved
     0.1 mm E) to a via below the rows, then B.Cu to the existing IMON via; the R_LED_12V +12V_SUP feed is
     redrawn around the S side.
  3. PDN_ISOB_I2C_SDA: via-in-pad in Q_PD2_SDA pad 3, In2 W along y 28.3 (between the inductors) to x 90.5,
     a 1.4 mm B.Cu hop across the ISOB SCL trunk, into the SDA trunk.
  4. LOGIC_GND F.Cu islands: filled via-in-pad in each ground pad that an island serves.
  5. Two-ended e-fuse feeds and wider VIN and OUT copper at both USB-C stages.
  6. Stage ground vias, assembly markings and fiducials. Remove three dangling tracks.
usage: finish_pdn2.py [--power-only] [--check]
--power-only applies item 5 to a board that already has the signal finishing pass.
--check leaves the board on disk untouched."""
import sys, os, csv, argparse
TOOLS = '/home/sunil/git/oddstride/electronics/tools'
sys.path.insert(0, TOOLS); os.chdir(TOOLS)
from common import *
from shapely.geometry import Point, LineString, box
from shapely.ops import unary_union
ap = argparse.ArgumentParser()
ap.add_argument('--check', action='store_true')
ap.add_argument('--power-only', action='store_true')
A = ap.parse_args()
PCB = f'{TOOLS}/out/pdn2/pdn2.kicad_pcb'
b = pcb.LoadBoard(PCB)
LY = dict(zip(LAYER_NAMES, LAYERS))
EPS = 0.006
FP = {f.GetReference(): f for f in b.GetFootprints()}

def same(p, q): return abs(p[0] - q[0]) < EPS and abs(p[1] - q[1]) < EPS
def xy(v): return (mm(v.x), mm(v.y))
def tracks(): return [t for t in b.GetTracks() if t.Type() != pcb.PCB_VIA_T]
def vias(): return [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T]

removed = []
GRAVE = []                                        # keep removed items alive: freeing their wrappers corrupts the board
def rm_track(net, layer, a, e):
    for t in tracks():
        if t.GetNetname() == net and t.GetLayer() == LY[layer]:
            s, f = xy(t.GetStart()), xy(t.GetEnd())
            if (same(s, a) and same(f, e)) or (same(s, e) and same(f, a)): b.Remove(t); GRAVE.append(t); removed.append(('T', net, layer, a, e))
def rm_via(net, p):
    for v in vias():
        if v.GetNetname() == net and same(xy(v.GetPosition()), p): b.Remove(v); GRAVE.append(v); removed.append(('V', net, p))

added = []
def track(net, layer, pts, w=0.2):
    for a, e in zip(pts, pts[1:]):
        rm_track(net, layer, a, e)                 # idempotent: drop an identical earlier copy
        t = pcb.PCB_TRACK(b); t.SetStart(vec(*a)); t.SetEnd(vec(*e)); t.SetWidth(nm(w)); t.SetLayer(LY[layer])
        t.SetNet(b.FindNet(net)); b.Add(t); added.append(('T', net, layer, a, e, w))
def via(net, p, d=0.6, drill=0.3, tag=''):
    rm_via(net, p)
    v = pcb.PCB_VIA(b); v.SetPosition(vec(*p)); v.SetWidth(nm(d)); v.SetDrill(nm(drill)); v.SetViaType(pcb.VIATYPE_THROUGH)
    v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet(net)); b.Add(v); added.append(('V', net, p, d, tag))
def move(ref, x, y):
    FP[ref].SetPosition(vec(x, y))
    MOVED[ref] = (round(x, 3), round(y, 3))
MOVED = {}
VIP = []                                          # via-in-pad list for the fab notes
def vip(ref, num, p, net):
    via(net, p, tag=f'{ref}.{num}'); VIP.append((ref, num, net, p))

GND, SUP = 'LOGIC_GND', '+12V_SUP'

def pad(ref, num):
    return next(p for p in FP[ref].Pads() if p.GetNumber() == str(num))


def union_pour(zone, copper):
    polygon = pcb.SHAPE_POLY_SET()
    polygon.NewOutline()
    for x, y in list(copper.exterior.coords)[:-1]:
        polygon.Append(nm(x), nm(y))
    zone.Outline().BooleanAdd(polygon)


def existing_pour(net, layer, anchor):
    matches = [
        zone for zone in b.Zones()
        if not zone.GetIsRuleArea() and zone.GetNetname() == net and zone.GetLayer() == layer
        and shape(zone.Outline()).covers(Point(anchor))
    ]
    if len(matches) != 1:
        raise ValueError(f'Expected one {net} pour on {b.GetLayerName(layer)} at {anchor}, got {len(matches)}')
    return matches[0]


def power_via_bank(ref, centres, overlap_y, mouth_y, inner_feed=None):
    landing_pad = pad(ref, 5)
    x, _ = xy(landing_pad.GetPosition())
    half_width = mm(landing_pad.GetSize().x) / 2
    # The mouth starts beyond the adjacent fuse pads. A common F.Cu landing
    # fans out from the input pin to the south via pair.
    rings = [Point(p).buffer(0.42, 8) for p in centres]
    mouth = LineString([(x - half_width, mouth_y), (x + half_width, mouth_y)])
    stem = box(x - half_width, overlap_y, x + half_width, mouth_y)
    landing = unary_union([*rings, mouth]).convex_hull.union(stem)
    name = f'{SUP} {ref} via landing'
    top = next((zone for zone in b.Zones() if zone.GetZoneName() == name), None)
    if top is None:
        top = pcb.ZONE(b)
        top.SetLayer(pcb.F_Cu)
        top.SetNet(b.FindNet(SUP))
        top.SetZoneName(name)
        top.SetLocalClearance(nm(0.2))
        top.SetMinThickness(nm(0.2))
        top.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
        top.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
        top.SetAssignedPriority(30)
        b.Add(top)
    else:
        top.Outline().RemoveAllContours()
    union_pour(top, landing)
    if inner_feed is not None:
        # Widen the toe of the existing 0.8 mm In3 finger to cover the bank.
        inner = existing_pour(SUP, pcb.In3_Cu, centres[0])
        union_pour(inner, unary_union([inner_feed, *rings]).convex_hull)
    if not any(v.GetNetname() == SUP and same(xy(v.GetPosition()), centres[0]) for v in vias()):
        raise ValueError(f'Missing original {SUP} transition at {centres[0]}')
    for position in centres[1:]:
        via(SUP, position, d=0.8, drill=0.4)
    print(ref, 'supply via centres:', centres)


def finish_power():
    # Keep the two south input barrels. The third input barrel feeds the north
    # end through B.Cu. Move the neighbouring output barrel north by 0.30 mm
    # to clear the new input barrel and keep access to the In3 output pour.
    usb = '+12V_USBC'
    rm_via(SUP, (113.3, 49.25))
    rm_via(usb, (113, 44.3))
    via(usb, (113, 44.0), d=0.8, drill=0.4)
    power_via_bank('U_USBC_EFUSE', [(112.2, 49.25), (112.75, 50.2)], 48.13, 48.65)
    via(SUP, (112.75, 44.98))
    track(SUP, 'F.Cu', [(112.75, 45.98), (112.75, 44.98)], 0.30)
    track(SUP, 'B.Cu', [(112.75, 44.98), (112.75, 49.10)], 0.60)

    # The open south-east corner takes an output via and a B.Cu path to the
    # existing north bank. Keep the terminal trace centred until past pad 7.
    usb_south = (113.65, 48.85)
    via(usb, usb_south)
    track(usb, 'F.Cu', [(113.25, 48.20), (113.25, 48.50), (113.60, 48.85), usb_south], 0.30)
    track(usb, 'B.Cu', [usb_south, (113.65, 44.65), (114.0, 44.30)], 0.50)
    for fan, x in ((1, 43.4), (2, 63.4)):
        rm_via(SUP, (x + 0.9, 11.3))
        centres = [(x, 11.5), (x - 0.9, 11.55)]
        power_via_bank(f'U_FAN_EFUSE_{fan}', centres, 10.43, 10.82,
                       box(x - 0.4, 10.2, x + 0.4, 11.1))
        input_north = (x, 7.25 if fan == 1 else 7.10)
        via(SUP, input_north, d=0.8, drill=0.4)
        track(SUP, 'F.Cu', [(x, 8.25), input_north], 0.30)
        out = f'FAN{fan}_12V'
        north = (44.90, 6.60) if fan == 1 else (65.15, 7.35)
        south = (x + 0.90, 11.15)
        via(out, north)
        via(out, south)
        track(out, 'F.Cu', [(x + 0.5, 10.50), (x + 0.5, 10.75), south], 0.30)
        # In2 crosses under the fan 1 enable track on B.Cu. Fan 2 uses B.Cu
        # to clear the PWM diagonal on In2.
        track(out, 'In2.Cu' if fan == 1 else 'B.Cu',
              [south, (south[0], north[1] + north[0] - south[0]), north], 0.50)
        if fan == 2:
            # The original offset zone meets beside the north input via.
            # Bridge above its 0.60 mm clearance radius on the output side.
            fan_pour = existing_pour(out, pcb.F_Cu, north)
            union_pour(fan_pour, box(63.5, 6.05, 65.4, 7.25))

    # The old offset steps meet across only 0.05 mm in Y. The 0.40 mm
    # bridges overlap both sides and exceed the 0.30 mm VIN/OUT class width.
    for stage, dy in ((1, 0), (2, 19.3)):
        out = existing_pour(f'PDN_PD{stage}_VOUT', pcb.F_Cu, (109.25, 16.325 + dy))
        vin = existing_pour('+12V_USBC', pcb.F_Cu, (109.25, 19.675 + dy))
        union_pour(out, box(109.05, 16.10 + dy, 109.70, 16.50 + dy))
        union_pour(vin, box(109.05, 19.50 + dy, 109.70, 19.90 + dy))


def finish_stage_ground():
    # The In2 power-share trace used to cross 0.4 mm north of the PGND row.
    # A 0.6 mm via and 0.2 mm trace need 0.60 mm centreline spacing.
    old = [(110.95, 18.2), (110.35, 17.6), (106.6, 17.6), (106.0, 17.0)]
    for start, end in zip(old, old[1:]):
        rm_track('PDN_PD2_PS', 'In2.Cu', start, end)
    track('PDN_PD2_PS', 'In2.Cu',
          [(110.95, 18.2), (110.95, 17.9), (110.35, 17.3), (106.3, 17.3), (106.0, 17.0)])
    for stage in (1, 2):
        ref = f'U_PDN_PD_{stage}'
        x, y = xy(pad(ref, 2).GetPosition())
        # Pad 2 is the exposed power ground land. A 2.10 x 0.40 mm land
        # fits two 0.30 mm drills, fully inside at 1.00 mm pitch.
        for offset in (-0.5, 0.5):
            vip(ref, 2, (x + offset, y), GND)
        via(GND, (x + 1.5, y))
        via(GND, (105.0, y + 4.15))  # adjacent to the AGND escape
        hf = f'C_PD{stage}_HF'
        vip(hf, 2, xy(pad(hf, 2).GetPosition()), GND)
        o3_x, o3_y = xy(pad(f'C_PD{stage}_O3', 2).GetPosition())
        o3_via = (o3_x, o3_y + 0.775)
        track(GND, 'F.Cu', [(o3_x, o3_y + 0.30), o3_via], 0.24)
        via(GND, o3_via)


def circle(layer, position, radius):
    item = pcb.PCB_SHAPE(b)
    item.SetShape(pcb.SHAPE_T_CIRCLE)
    item.SetStart(vec(*position))
    item.SetEnd(vec(position[0] + radius, position[1]))
    item.SetWidth(0)
    item.SetFilled(True)
    item.SetLayer(layer)
    b.Add(item)


def board_text(label, position, height=1.5, angle=0, width=None):
    item = pcb.PCB_TEXT(b)
    item.SetText(label)
    item.SetPosition(vec(*position))
    item.SetTextSize(vec(width or height, height))
    item.SetTextThickness(nm(0.20 if height == 1.5 else 0.16))
    item.SetTextAngleDegrees(angle)
    item.SetLayer(pcb.F_SilkS)
    b.Add(item)


def finish_markings():
    labels = {
        'I2C 3.3V': ((44.1, 22.15), 90),
        'FAN2 3A': ((73.8, 7.0), 90),
        'USB-C1 3A': ((135.0, 6.4), 0),
        'USB-C2 3A': ((135.0, 26.0), 0),
        '12 V TO LOGIC': ((132.3, 51.4), 0),
        '17.5 A MAX': ((132.3, 53.8), 0),
    }
    caps = {
        'C_ISO12_OUT_B': (0, -3.75), 'C_ISO12_OUT_C': (0, -3.75),
        'C_ISO12_OUT_D': (1.6, 3.25), 'C_PD1_OB': (0.36, 2.60), 'C_PD2_OB': (0.36, 2.60),
    }
    fiducials = ((12.0, 5.0), (95.0, 5.0), (120.5, 70.1))
    dots = []
    for stage in (1, 2):
        vin = pad(f'U_PDN_PD_{stage}', 1)
        if vin.GetNetname() != '+12V_USBC':
            raise ValueError(f'Unexpected VIN pin at USB-C stage {stage}')
        x, y = xy(vin.GetPosition())
        dots.append((x + 1.41, y - 0.30))
    for item in list(b.GetDrawings()):
        if item.GetClass() == 'PCB_TEXT' and item.GetLayer() == pcb.F_SilkS:
            replace = item.GetText() in (*labels, '+', '12 V')
        elif item.GetClass() == 'PCB_SHAPE' and item.GetShape() == pcb.SHAPE_T_CIRCLE and item.IsFilled():
            positions = dots if item.GetLayer() == pcb.F_SilkS else fiducials
            replace = item.GetLayer() in (pcb.F_Cu, pcb.F_Mask, pcb.F_SilkS) and any(
                same(xy(item.GetStart()), position) for position in positions)
        else:
            replace = False
        if replace:
            b.Remove(item)
            GRAVE.append(item)
    for label, (position, angle) in labels.items():
        board_text(label, position, angle=angle, width=1.30 if label == 'I2C 3.3V' else None)
    board_text('12 V', (120.6, 67.4))

    # Pad 1 is positive on the MA-series caps and lies opposite the marked
    # negative terminal. VIN is pin 1 in the MPQ4242B top view.
    for ref, (dx, dy) in caps.items():
        positive, negative = pad(ref, 1), pad(ref, 2)
        if negative.GetNetname() != GND or positive.GetNetname() == GND:
            raise ValueError(f'Unexpected capacitor polarity at {ref}')
        x, y = xy(positive.GetPosition())
        board_text('+', (x + dx, y + dy), 1.0)
    for position in dots:
        circle(pcb.F_SilkS, position, 0.20)
    # The generated BOM and position checks require all footprints in parts.csv.
    # Copper and mask graphics keep the optical marks outside that contract.
    for index, position in enumerate(fiducials, 1):
        circle(pcb.F_Cu, position, 0.5)
        circle(pcb.F_Mask, position, 1.0)
        name = f'Fiducial {index} clearance'
        if not any(zone.GetZoneName() == name for zone in b.Zones()):
            keepout = pcb.ZONE(b)
            keepout.SetLayer(pcb.F_Cu)
            keepout.SetIsRuleArea(True)
            keepout.SetZoneName(name)
            keepout.SetDoNotAllowCopperPour(True)
            keepout.SetDoNotAllowVias(True)
            keepout.SetDoNotAllowTracks(True)
            keepout.SetDoNotAllowPads(False)
            keepout.SetDoNotAllowFootprints(False)
            outline = keepout.Outline()
            outline.NewOutline()
            for x, y in list(Point(position).buffer(1.25, 32).exterior.coords)[:-1]:
                outline.Append(nm(x), nm(y))
            b.Add(keepout)


if A.power_only:
    finish_power()
    if not A.check:
        fill(b)
        if not pcb.SaveBoard(PCB, b):
            raise OSError(f'Failed to save {PCB}')
        print('saved power copper and refilled zones')
    sys.exit(0)

# ---------------------------------------------------------------- 1. stage fan-outs (pins 17..21)
for k, dy in ((1, 0.0), (2, 19.3)):
    y0 = 20.375 + dy                                # pin row 16..22 centre line; pads end at y0 + 0.425
    V, IC, PS = f'PDN_PD{k}_VCC', f'PDN_PD{k}_ICOMP', f'PDN_PD{k}_PS'
    Y = lambda y: (y[0], y[1] + dy)
    # old VCC loop W of pin 17, old AGND via between the caps, old ICOMP via
    for a, e in (((106.0, 20.75), (106.0, 20.9)), ((106.0, 20.9), (105.85, 21.05)), ((105.85, 21.05), (105.8, 21.05)),
                 ((105.8, 21.05), (104.25, 22.6)), ((104.25, 22.6), (104.25, 23.55)), ((104.25, 23.55), (105.1, 24.4)),
                 ((105.1, 24.4), (106.05, 24.4))):
        rm_track(V, 'F.Cu', Y(a), Y(e))
    rm_via(GND, Y((105.7, 22.2)))
    rm_track(GND, 'F.Cu', Y((105.3, 22.65)), Y((105.3, 22.6))); rm_track(GND, 'F.Cu', Y((105.3, 22.6)), Y((105.7, 22.2)))
    move(f'C_PD{k}_VCC', 104.74, 23.85 + dy)        # 0.3 mm W: opens the VCC lane between C_VCC and R_PS
    # pin 17 AGND -> C_VCC pad 2 (via-in-pad to the ground planes)
    track(GND, 'F.Cu', [(105.5, y0 + 0.375), (105.5, y0 + 0.525), (105.05, y0 + 0.975), (105.05, 22.75 + dy)], 0.24)
    vip(f'C_PD{k}_VCC', '2', (104.74, 23.075 + dy), GND)
    # pin 18 VCC -> lane x 105.65 -> C_VCC pad 1 and R_PS pad 1
    track(V, 'F.Cu', [(106.0, y0 + 0.375), (106.0, y0 + 0.675), (105.65, y0 + 1.025), (105.65, 24.65 + dy)])
    track(V, 'F.Cu', [(105.0, 24.65 + dy), (106.3, 24.65 + dy)])
    # pin 19 ICOMP: via 1.075 below the pin row, In2 to the C_IC via
    for a, e, ly in (((106.5, 20.75), (106.5, 21.35), 'F.Cu'), ((106.5, 21.35), (107.9, 22.75), 'In2.Cu')):
        rm_track(IC, ly, Y(a), Y(e))
    rm_via(IC, Y((106.5, 21.35)))
    track(IC, 'F.Cu', [(106.5, y0 + 0.375), (106.5, y0 + 1.075)])
    via(IC, (106.5, y0 + 1.075))
    track(IC, 'In2.Cu', [(106.5, y0 + 1.075), (107.8, y0 + 2.375), (107.9, y0 + 2.375)])
    # pin 20 PS -> R_PS pad 2 (stage 1 copper kept as routed), via-in-pad R_PS pad 2
    track(PS, 'F.Cu', [(107.0, y0 + 0.375), (107.0, y0 + 0.625), (107.15, y0 + 0.775), (107.15, y0 + 1.975), (106.85, y0 + 2.275)])
    vip(f'R_PD{k}_PS', '2', (106.5, 23.025 + dy), PS)

# stage 1 only: PS link to stage 2 pin 8 leaves on B.Cu from the via-in-pad (old via W of the pad removed)
rm_track('PDN_PD1_PS', 'F.Cu', (105.9, 23.75), (105.9, 23.6)); rm_track('PDN_PD1_PS', 'F.Cu', (105.9, 23.6), (106.15, 23.35))
rm_track('PDN_PD1_PS', 'B.Cu', (104.3, 25.35), (105.9, 23.75)); rm_via('PDN_PD1_PS', (105.9, 23.75))
track('PDN_PD1_PS', 'B.Cu', [(106.5, 23.025), (106.5, 23.15), (104.3, 25.35)])
rm_track(GND, 'In1.Cu', (105.7, 22.2), (105.75, 22.25))
# stage 1 VCC on B.Cu: from x 106.1 to x 107.75 above the pin 8 via
rm_track('PDN_PD1_VCC', 'B.Cu', (106.1, 13.4), (106.1, 19.5)); rm_track('PDN_PD1_VCC', 'B.Cu', (107.05, 12.45), (106.1, 13.4))
track('PDN_PD1_VCC', 'B.Cu', [(107.05, 12.45), (107.75, 13.15), (107.75, 16.8)])
track('PDN_PD1_VCC', 'B.Cu', [(106.1, 16.8), (106.1, 19.5)])

# stage 2 only: old VCC via S of pin 18, old ICOMP dogleg, ground ties in the R_PS pad gap, ISP via 0.3 SW
rm_track('PDN_PD2_VCC', 'F.Cu', (105.9, 40.55), (105.75, 40.4)); rm_via('PDN_PD2_VCC', (105.9, 40.55))
rm_track('PDN_PD2_VCC', 'In2.Cu', (106.6, 39.85), (105.9, 40.55)); rm_track('PDN_PD2_VCC', 'In2.Cu', (106.6, 37.05), (106.6, 39.85))
for a, e in (((106.5, 40.05), (106.5, 40.2)), ((106.5, 40.2), (107.0, 40.7)), ((107.0, 40.7), (107.0, 41.15))):
    rm_track('PDN_PD2_ICOMP', 'F.Cu', a, e)
rm_track('PDN_PD2_ICOMP', 'In2.Cu', (107.0, 41.15), (107.9, 42.05)); rm_via('PDN_PD2_ICOMP', (107.0, 41.15))
for a, e in (((105.5, 42.65), (105.9, 43.05)), ((105.7, 42.75), (105.7, 41.5)), ((106.0, 43.05), (105.7, 42.75)),
             ((105.9, 43.05), (107.7, 43.05)), ((107.0, 43.05), (106.0, 43.05)), ((107.5, 42.55), (107.0, 43.05)),
             ((107.7, 43.05), (108.2, 42.55))):
    rm_track(GND, 'F.Cu', a, e)
rm_track(GND, 'In4.Cu', (105.7, 41.5), (105.75, 41.5))
# stage 2 VCC reaches pin 18 on In2 down to a via on the VCC lane next to C_VCC (stage 1 does it on B.Cu)
track('PDN_PD2_VCC', 'In2.Cu', [(106.6, 37.05), (106.6, 38.35), (105.65, 39.3), (105.65, 43.1)])
via('PDN_PD2_VCC', (105.65, 43.1))
rm_track('PDN_PD2_ISP', 'F.Cu', (108.45, 43.2), (108.45, 43.45)); rm_via('PDN_PD2_ISP', (108.45, 43.2))
track('PDN_PD2_ISP', 'B.Cu', [(108.45, 43.2), (108.2, 43.42)])
via('PDN_PD2_ISP', (108.2, 43.42))
# PDN_PD2_PS trunk (In2) from R_PD2_PS pad 2 to U_PDN_PD_1 pin 8
track('PDN_PD2_PS', 'F.Cu', [(106.0, 15.5), (106.0, 14.55)])
via('PDN_PD2_PS', (106.0, 14.55))
track('PDN_PD2_PS', 'In2.Cu', [(106.5, 42.325), (106.925, 42.75), (110.2, 42.75), (110.6, 42.35), (110.6, 41.65), (110.95, 41.3),
                               (112.5, 41.3), (113.2, 42.0), (128.7, 42.0), (129.3, 41.4), (129.3, 29.7), (128.7, 29.1),
                               (111.55, 29.1), (110.95, 28.5), (110.95, 18.2), (110.35, 17.6), (106.6, 17.6), (106.0, 17.0), (106.0, 14.55)])

# ---------------------------------------------------------------- 2. LOGIC_IMON
move('C_LOGIC_RTRY', 119.7, 63.4); move('R_LED_12V', 119.7, 65.1)   # 0.1 mm E: 0.65 mm lane for IMON
move('R_LOGIC_ILM_B', 116.6, 63.4); move('R_IMON2', 116.6, 65.1)      # unchanged (W neighbours abut)
for a, e in (((116.5, 63.7), (117.0, 64.2)), ((117.85, 64.2), (117.0, 64.2)), ((118.4, 64.75), (117.85, 64.2))):
    rm_track(SUP, 'F.Cu', a, e)
rm_track(GND, 'F.Cu', (117.65, 65.55), (117.65, 65.65)); rm_track(GND, 'F.Cu', (117.65, 65.65), (118.0, 66.0)); rm_via(GND, (118.0, 66.0))
track(SUP, 'F.Cu', [(116.5, 63.7), (116.5, 67.0), (118.875, 67.0), (118.875, 65.4)], 0.24)
track('LOGIC_IMON', 'F.Cu', [(118.25, 61.75), (118.25, 62.2), (118.15, 62.3), (118.15, 66.2)])
via('LOGIC_IMON', (118.15, 66.2))
track('LOGIC_IMON', 'B.Cu', [(118.15, 66.2), (113.89, 66.2), (113.482, 65.807)])
vip('R_LOGIC_ILM_B', '2', (117.425, 63.4), GND)

# ---------------------------------------------------------------- 3. PDN_ISOB_I2C_SDA
vip('Q_PD2_SDA', '3', (105.45, 32.1), 'PDN_ISOB_I2C_SDA')
track('PDN_ISOB_I2C_SDA', 'In2.Cu', [(105.45, 32.1), (105.45, 31.1), (104.8, 31.1), (102.0, 28.3), (91.2, 28.3), (90.5, 27.6), (90.5, 14.95)])
via('PDN_ISOB_I2C_SDA', (90.5, 14.95)); via('PDN_ISOB_I2C_SDA', (90.5, 13.55))
track('PDN_ISOB_I2C_SDA', 'B.Cu', [(90.5, 14.95), (90.5, 13.55)])
track('PDN_ISOB_I2C_SDA', 'In2.Cu', [(90.5, 13.55), (90.5, 13.85)])

# ---------------------------------------------------------------- 4. ground-island vias in pads
vip('C_EMC2302_DEC', '2', (62.875, 16.0), GND)
vip('D_LOGIC_OUT', '2', (120.45, 54.65), GND); vip('D_LOGIC_OUT', '2', (121.55, 54.65), GND)

# ---------------------------------------------------------------- 5. power via banks and stage necks
finish_power()

# ---------------------------------------------------------------- 6. stage ground and assembly markings
finish_stage_ground()
finish_markings()
for net, start, end in (
    ('AUX_EN', (14.1, 65.8), (13.0, 65.8)),
    ('FAN2_DRV', (62.7, 18.75), (62.7, 19.05)),
    ('USB_CCG', (121.41, 20.4), (119.95, 20.4)),
):
    rm_track(net, 'F.Cu', start, end)

# ---------------------------------------------------------------- clearance check of the new copper
def geo(item, layer):
    """copper shape of a board item on one layer, or None"""
    if item.Type() == pcb.PCB_VIA_T:
        return Point(*xy(item.GetPosition())).buffer(mm(item.GetWidth(layer)) / 2)
    if item.GetLayer() != layer: return None
    return LineString([xy(item.GetStart()), xy(item.GetEnd())]).buffer(mm(item.GetWidth()) / 2)
def report():
    worst = []
    new = [t for t in b.GetTracks() if any((a[0] == 'T' and t.Type() != pcb.PCB_VIA_T and t.GetNetname() == a[1] and LY[a[2]] == t.GetLayer()
              and same(xy(t.GetStart()), a[3]) and same(xy(t.GetEnd()), a[4])) or (a[0] == 'V' and t.Type() == pcb.PCB_VIA_T and
              t.GetNetname() == a[1] and same(xy(t.GetPosition()), a[2])) for a in added)]
    for L, name in zip(LAYERS, LAYER_NAMES):
        obs = []
        for t in b.GetTracks():
            g = geo(t, L)
            if g is not None: obs.append((t.GetNetname(), g, t))
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.IsOnLayer(L): obs.append((p.GetNetname(), pad_shape(p, L), f'{f.GetReference()}.{p.GetNumber()}'))
        for z in b.Zones():
            if z.GetIsRuleArea() and z.IsOnLayer(L) and z.GetDoNotAllowTracks(): obs.append(('<keepout>', shape(z.Outline()), z.GetZoneName()))
        for t in new:
            g = geo(t, L)
            if g is None: continue
            for n, og, o in obs:
                if n == t.GetNetname() or o is t: continue
                d = g.distance(og)
                if d < 0.2 - 1e-4: worst.append((round(d, 3), name, t.GetNetname(), xy(t.GetStart()), n, o if isinstance(o, str) else xy(o.GetPosition())))
    return worst

bad = report()
for r in removed: print("  rm", r)
print(f'removed {len(removed)} items, added {len(added)}; moved {MOVED}')
print(f'clearance < 0.20 mm: {len(bad)}'); [print('  ', w) for w in sorted(set(bad))[:40]]
print('via-in-pad:', [(r, n, net, p) for r, n, net, p in VIP])
if not A.check:
    fill(b); pcb.SaveBoard(PCB, b)
    for path in (f'{TOOLS}/out/pdn2/positions.csv', '/home/sunil/git/oddstride/electronics/layout/pdn2/positions.csv'):
        rows = list(csv.reader(open(path)))
        for r in rows[1:]:
            if r[0] in MOVED: r[1], r[2] = str(MOVED[r[0]][0]), str(MOVED[r[0]][1])
        csv.writer(open(path, 'w', newline='')).writerows(rows)
    print('saved, zones refilled, positions.csv updated')
