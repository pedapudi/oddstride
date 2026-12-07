"""LOGIC_5V_PGOOD without its detour (Pass B; run from electronics/).

  python pgood_route.py <board.kicad_pcb> <reference board with the old route>     (edits the board in place)

The old route (107 mm against a 62.7 mm pad tree) wandered on In3 between the two bucks. After motif_route.py rip
and motif_finish.py signal laid the short buck-side tree (TP, pull-up, both PGOOD pins), the finisher found no path
out of the supervisor's MTCK pogo contact, which sits inside the module socket. So the old run from that contact to
the via at (31.6, 82.1) (F.Cu, B.Cu and In2, all items east of x 31.4 off In3) comes back unchanged, and
motif_finish.py signal joins that via to the buck-side tree (endpoint @31.6/82.1).
"""
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2]/'tools')]
from common import pcb

def main(path, ref):
    r = pcb.LoadBoard(ref); b = pcb.LoadBoard(path); mm = pcb.ToMM; net = b.FindNet('LOGIC_5V_PGOOD'); n = 0
    for t in r.GetTracks():
        if t.GetNetname() != 'LOGIC_5V_PGOOD': continue
        if t.Type() == pcb.PCB_VIA_T:
            if mm(t.GetPosition().x) < 31.4: continue
            v = pcb.PCB_VIA(b); v.SetPosition(t.GetPosition()); v.SetWidth(t.GetWidth(pcb.F_Cu)); v.SetDrill(t.GetDrillValue())
            v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(net); b.Add(v); n += 1
        elif t.GetLayer() != pcb.In3_Cu and min(mm(t.GetStart().x), mm(t.GetEnd().x)) >= 31.4:
            u = pcb.PCB_TRACK(b); u.SetStart(t.GetStart()); u.SetEnd(t.GetEnd()); u.SetWidth(t.GetWidth()); u.SetLayer(t.GetLayer())
            u.SetNet(net); b.Add(u); n += 1
    print('restored', n)
    b.BuildConnectivity(); pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(path, b)

if __name__ == '__main__':
    main(*sys.argv[1:3])
