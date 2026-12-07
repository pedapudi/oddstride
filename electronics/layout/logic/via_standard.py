"""Every via on the logic board becomes the standard 0.3 mm drill, 0.6 mm pad (run from electronics/).

  python via_standard.py <board.kicad_pcb>      (edits in place)

The 172 larger vias (38 sizes, 0.4 to 2.0 mm drill) came from the old via rule (0.5 A per 0.3 mm hole with a
1.25 margin, so 0.4 A) applied as a fixed count at each high-current point, with the size grown where the count
did not fit. power_check.py now rates a 0.3 mm via at 1.0 A steady (IPC-2152, 10 C rise, two thirds taken) and
2.9 A in a fault; the vias stay where they are, so every joint keeps its count, and power_check.py then shows
which field needs more. One size means one drill for the fab and one rule for the router.
"""
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2]/'tools')]
from common import pcb
import collections

def main(path):
    b = pcb.LoadBoard(path); mm = pcb.ToMM
    big = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and (round(mm(t.GetDrillValue()), 2) > .3 or round(mm(t.GetWidth(pcb.F_Cu)), 2) > .6)]
    print('larger vias', len(big), sorted(collections.Counter(t.GetNetname() for t in big).items()))
    for t in big:
        t.SetDrill(pcb.FromMM(.3)); t.SetWidth(pcb.FromMM(.6))
    b.BuildConnectivity(); pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(path, b)

if __name__ == '__main__':
    main(sys.argv[1])
