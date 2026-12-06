"""Pour table for NOTES.md: filled copper area per high-current net and layer, the narrowest filled
cross-section across the main current direction (scanned every 0.25 mm), and via counts per net."""
import sys, os, collections
TOOLS = '/home/sunil/git/oddstride/electronics/tools'; sys.path.insert(0, TOOLS); os.chdir(TOOLS)
from common import *
from shapely.geometry import box
from shapely.ops import unary_union
b = pcb.LoadBoard(f'{TOOLS}/out/pdn2/pdn2.kicad_pcb')
# net: (scan axis, span) -- the axis the current crosses; span = the stretch of the main run
NETS = {'VBAT_AUX': ('y', 30.5, 58.0), '+12V_SUP': ('x', 88.0, 112.0), '+12V_LOGIC': ('x', 114.0, 138.0), 'ISO_VINN': ('y', 55.0, 73.0),
        'PWR_GND': ('x', 2.0, 33.0), 'LOGIC_GND': ('x', 40.0, 138.0), '+12V_USBC': ('y', 22.0, 45.0),
        'PDN_PD1_VBUS': ('x', 129.0, 133.0), 'PDN_PD2_VBUS': ('x', 129.0, 133.0), 'FAN1_12V': ('y', 3.0, 7.5), 'FAN2_12V': ('y', 3.0, 7.5)}
vias = collections.Counter(t.GetNetname() for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T)
for n, (ax, a0, a1) in NETS.items():
    by = collections.defaultdict(list)
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != n: continue
        for li, l in enumerate(LAYERS):
            if z.IsOnLayer(l):
                g = shape(z.GetFilledPolysList(l))
                if not g.is_empty: by[b.GetLayerName(l)].append(g)
    cells = []
    for ln, gs in by.items():
        g = unary_union(gs); widths = []
        x0, y0, x1, y1 = g.bounds; t = a0
        while t <= a1:
            cut = box(t, y0 - 1, t + .01, y1 + 1) if ax == 'x' else box(x0 - 1, t, x1 + 1, t + .01)
            w = g.intersection(cut).area / .01
            if w > 0: widths.append(w)
            t += .25
        cells.append(f'{ln} {g.area:.0f} mm2, min {min(widths) if widths else 0:.1f} mm' )
    print(f'{n} | ' + '; '.join(cells) + f' | {vias[n]} vias')
