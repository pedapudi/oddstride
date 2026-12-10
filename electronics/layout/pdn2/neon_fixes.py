#!/usr/bin/env python3
"""Pre-order fixes from the Neon pin review of pdn2, as checked against TI's sheets (2026-12-09).

R2  12V EXT waits for the output switch. C_USBC_EN 10 nF -> 10 uF (CL10A106KP8NNNC, C19702, 10 V X5R; the node
    sits at 2.28 V at most), so the eFuse enable rises after Q_OVP_FWD has finished its ramp, and a 1 kohm
    R_TEMP_ALERT between the TMP1075 ALERT pin and USBC_EN, which keeps the larger capacitor's discharge into
    ALERT under the 3 mA point where SBOS854F specifies its low level (2.3 mA at most). ALERT moves to TEMP_ALERT.
    R_TEMP_ALERT sits on the existing ALERT track at (29.5, 25.9), just east of the sensor's courtyard: the track
    is cut at the resistor and keeps its route; the 30 mm run to the eFuse stays USBC_EN.
R4  R_OVP_SET 100 ohm (0603WAF1000T5E, C22775) from BUCK_RAW to U_OVP pin 18 (CS+), net OVP_CSP: TPS4811-Q1
    SLUSEE5E Table 5-1 asks for 50-100 ohm across CS+. CS-, ISCP and VS stay on BUCK_RAW. The two stubs that
    joined pin 18 to pins 17 and 19 go. CS- (17) and ISCP (19) must stay at one potential: with ISCP on CS- the
    short-circuit comparator sees no difference and never trips (Table 5-1), but its threshold with no R_ISCP is
    only 464 ohm x 15.6 uA = 7.2 mV (equation 11), so no load current may flow between those two pins. The old
    stub carried some: pin 17 had its own via (65.25, 47.7) to the In2 plane and an In3 track to the BUCK_RAW pour
    at (65.25, 53.75), pin 20 its tracks to C_OVP_IN/C_RAW_3 and R_OVP_OV_T's via, and the field solve put up to
    135 A/mm2 in that 0.2 mm under-chip track. Pin 17 now joins pin 19 under the package, around pin 18's inner
    end, and its via, In3 track and diagonal go: CS-, ISCP and VS meet BUCK_RAW only at pin 20's inner end, where
    the tracks from the raw rail arrive, and the stub to 17 and 19 carries no current. The resistor sits east of
    the pins between C_OVP_IN and C_OVP_BST; pin 18 reaches it by a 1.9 mm track, its BUCK_RAW end joins the
    BUCK_RAW track from C_OVP_IN to C_RAW_3 2 mm north. Its offset current is at most a few hundred uA in either
    sign case (tens of mV of rail drop over 100 ohm) and goes to the grounded IMON: harmless.
R5  D_EXT_CLAMP B5819W (SOD-123) -> SS210 (C14996, D_SMA), the part D_LOGIC_OUT uses. No SMA land fits nearer
    the outlet than the old site: east of the eFuse the free ground area between the XT30 body, the H_MOUNT_2
    copper keepout and C_USBC_DVDT is 3.9 x 4.9 mm, the SMA courtyard 3.6 x 7.1. The SMA takes the old site,
    cathode west over the existing +12V_EXT feed via (70.99, 28.45), which now sits between the two pads under
    the body; two ground vias beside the anode join the return to the planes.

usage (from electronics/): tools/.venv/bin/python layout/pdn2/neon_fixes.py [--adopt]
  Builds tools/out/pdn2/finish-work/pdn2.kicad_pcb with boards_finish.add_parts, refills and runs DRC with parity.
  --adopt copies it over the committed board (boards_finish.adopt), keeping the previous one in
  tools/out/pdn2/superseded/before-neon-fixes/.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import boards_finish as bf

pcb, mm, nm, v = bf.pcb, bf.mm, bf.nm, bf.v
BOARD, TAG = 'pdn2', 'neon-fixes'
SRC = bf.SRC[BOARD]

PARTS = [
    dict(ref='C_USBC_EN', value='10uF 10V X5R', mpn='CL10A106KP8NNNC', lcsc='C19702',
         footprint='Capacitor_SMD:C_0603_1608Metric', subsystem='EXT12', populate='1', **{'class': 'Basic'},
         notes='Holds the 12V EXT enable until the output switch has finished its ramp (Neon review R2: 67 ms at the '
               'fast corner with the capacitor at 50 %, against a 40 ms ramp), and makes the outlet come back slowly, so it '
               'cannot flutter at the cut. 2.28 V at most across it. Fallback: CL10A106MA8NRNC (C96446, Basic, 25 V X5R, '
               '+-20 %: recheck the delay)'),
    dict(ref='R_TEMP_ALERT', value='1kohm 1%', mpn='0603WAF1001T5E', lcsc='C21190',
         footprint='Resistor_SMD:R_0603_1608Metric', subsystem='POWER', populate='1', **{'class': 'Basic'},
         notes='TMP1075 ALERT to the 12V EXT enable: limits the 10 uF discharge into ALERT to 2.3 mA (SBOS854F: low '
               'level specified at 3 mA). Fallback: RC0603FR-071KL (C22548, Same value, size, tolerance and dielectric; drop-in)'),
    dict(ref='R_OVP_SET', value='100ohm 1%', mpn='0603WAF1000T5E', lcsc='C22775',
         footprint='Resistor_SMD:R_0603_1608Metric', subsystem='POWER', populate='1', **{'class': 'Basic'},
         notes='TPS48111 CS+ to the raw rail (SLUSEE5E Table 5-1: 50-100 ohm across CS+; the sense input is unused). '
               'Fallback: RC0603FR-07100RL (C105588, Extended; same value, size and tolerance; drop-in)'),
    dict(ref='D_EXT_CLAMP', value='SS210 100V 2A', mpn='SS210', lcsc='C14996',
         footprint='Diode_SMD:D_SMA', subsystem='EXT12', populate='1', **{'class': 'Basic'},
         notes='outlet to ground at the eFuse output: carries the cable current when the TPS25982 fast-trip cuts it '
               '(TPS25982 8.4.1; 20-25 A for about 12 us into the L2 lead), as D_LOGIC_OUT. Fallback: SS210A (C842787, check leakage)'),
]
PINS = [('C_USBC_EN', '1', '1', 'USBC_EN'), ('C_USBC_EN', '2', '2', 'GND'),
        ('R_TEMP_ALERT', '1', '1', 'TEMP_ALERT'), ('R_TEMP_ALERT', '2', '2', 'USBC_EN'),
        ('R_OVP_SET', '1', '1', 'OVP_CSP'), ('R_OVP_SET', '2', '2', 'BUCK_RAW'),
        ('D_EXT_CLAMP', '1', 'K', '+12V_EXT'), ('D_EXT_CLAMP', '2', 'A', 'GND')]
PLACES = [('C_USBC_EN', 60.0, 25.4, 0.0),        # unchanged place: value only
          ('R_TEMP_ALERT', 29.5, 25.9, 0.0),      # pad 1 (28.675) toward ALERT, pad 2 (30.325) on the USBC_EN diagonal
          ('R_OVP_SET', 71.025, 46.55, 0.0),      # pad 1 (70.2) toward pin 18, pad 2 (71.85) toward BUCK_RAW
          ('D_EXT_CLAMP', 71.0, 28.45, 0.0)]      # K (69.0) west, A (73.0) east
REPIN = {('U_BUCK_TEMP', '3'): 'TEMP_ALERT', ('U_OVP', '18'): 'OVP_CSP'}


def repin():
    rows = bf.rcsv(SRC / 'netlist.csv')
    for r in rows:
        if (r['ref'], r['pad']) in REPIN: r['net'] = REPIN[r['ref'], r['pad']]
    bf.wcsv(SRC / 'netlist.csv', rows, list(rows[0]))


def seg(tracks, net, a, c, layer=None):
    """The one track of this net with these end points (either direction)."""
    def near(p, q): return abs(mm(p.x) - q[0]) < 1e-3 and abs(mm(p.y) - q[1]) < 1e-3
    hits = [t for t in tracks if t.GetClass() == 'PCB_TRACK' and t.GetNetname() == net
            and (layer is None or t.GetLayer() == layer)
            and ((near(t.GetStart(), a) and near(t.GetEnd(), c)) or (near(t.GetStart(), c) and near(t.GetEnd(), a)))]
    assert len(hits) == 1, (net, a, c, len(hits))
    return hits[0]


def via(b, net, x, y):
    t = pcb.PCB_VIA(b); t.SetPosition(v(x, y)); t.SetWidth(nm(0.6)); t.SetDrill(nm(0.3)); t.SetNet(b.FindNet(net)); b.Add(t)


def models(b):
    """add_parts carries the old footprint's models onto the new one; keep only the library footprint's own model."""
    for ref, *_ in PLACES:
        f = b.FindFootprintByReference(ref); name = str(f.GetFPID().GetLibItemName())
        keep = []
        for m in f.Models():
            if m.m_Filename.endswith(f'/{name}.step') and m.m_Filename not in [k.m_Filename for k in keep]: keep.append(m)
        while len(f.Models()): f.Models().pop()
        for m in keep: f.Models().append(m)
        print(f'  {ref}: {name} at ({mm(f.GetPosition().x):.3f}, {mm(f.GetPosition().y):.3f}); model', [m.m_Filename.split("/")[-1] for m in f.Models()])


def build():
    repin()
    b, path = bf.add_parts(BOARD, PARTS, PINS, PLACES, HERE / 'positions.csv')
    models(b)
    tracks = list(b.GetTracks()); gone = []       # one listing: pcbnew's track wrapper fails after a Remove
    # R2: ALERT track cut at R_TEMP_ALERT pad 1; the pin-side stubs change net
    for a, c in (((26.4, 25.5), (26.4, 25.6)), ((26.4, 25.6), (26.7, 25.9))):
        seg(tracks, 'USBC_EN', a, c).SetNet(b.FindNet('TEMP_ALERT'))
    t = seg(tracks, 'USBC_EN', (26.7, 25.9), (30.35, 25.9)); t.SetNet(b.FindNet('TEMP_ALERT'))
    (t.SetEnd if abs(mm(t.GetEnd().x) - 30.35) < 1e-3 else t.SetStart)(v(28.675, 25.9))
    # R4: pin 18 off the BUCK_RAW stub, pin 17's track corner moved clear of it, pin 18 to R_OVP_SET, R_OVP_SET to BUCK_RAW
    for a, c in (((67.6, 45.3), (67.6, 45.6)), ((67.6, 45.8), (67.6, 46.1)), ((66.85, 46.1), (65.25, 47.7))):
        gone.append(seg(tracks, 'BUCK_RAW', a, c))
    gone.append(seg(tracks, 'BUCK_RAW', (65.25, 47.7), (65.25, 53.75), pcb.In3_Cu))
    gone += [t for t in tracks if t.GetClass() == 'PCB_VIA' and t.GetNetname() == 'BUCK_RAW'
             and abs(mm(t.GetPosition().x) - 65.25) < 1e-3 and abs(mm(t.GetPosition().y) - 47.7) < 1e-3]
    assert len(gone) == 5, len(gone)
    t = seg(tracks, 'BUCK_RAW', (67.6, 46.1), (66.85, 46.1)); t.SetStart(v(67.6, 46.25)); t.SetEnd(v(67.05, 46.25))
    bf.track(b, 'BUCK_RAW', [(67.05, 46.25), (67.05, 45.25), (67.6, 45.25)])   # pin 17 to pin 19, 0.33 mm from pin 18
    bf.track(b, 'OVP_CSP', [(68.6, 45.75), (69.4, 45.75), (70.2, 46.55)])
    bf.track(b, 'BUCK_RAW', [(71.85, 46.55), (71.85, 44.5)])
    # R5: the cathode joins the existing feed via; the old stub north to the SOD-123 pad goes
    gone.append(seg(tracks, '+12V_EXT', (70.99, 27.24), (70.99, 28.45), pcb.F_Cu))
    bf.track(b, '+12V_EXT', [(70.99, 28.45), (70.0, 28.45)], w=0.4)
    via(b, 'GND', 74.85, 28.0); via(b, 'GND', 74.85, 28.9)
    for t in gone: b.Remove(t)
    if not pcb.SaveBoard(str(path), b): raise OSError('save failed')
    bf.refill(path)                                    # fresh process: the filler misses items moved in this one


if __name__ == '__main__':
    bf.adopt(BOARD, TAG) if '--adopt' in sys.argv else build()
