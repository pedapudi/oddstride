"""Check the copper and component-heated cases of the saved post-layout solve."""
from pathlib import Path
import hashlib
import json
import sys

from bay_thermal import AMBIENT, FET_JUNCTION_MAX, SURFACE_MAX

def main():
    out=Path(__file__).resolve().parents[2]/'tools/out/pdn2'
    board=out/'pdn2.kicad_pcb'
    result=json.loads((out/'post.json').read_text())
    matches=hashlib.sha256(board.read_bytes()).hexdigest()==result['board_sha256']
    open_paths=[err for net in result['dc'] for err in net['errors']]
    overloads=[{'net':net['net'],**via} for net in result['dc'] for via in net['vias']['over_limit']]
    computed={
        'board_sha256':result['board_sha256'],
        'power_paths_connected':not open_paths,
        'power_path_errors':open_paths,
        'via_overloads':overloads,
        'copper_only_peak_rise_c':result['copper_only_thermal']['peak_rise_c'],
        'copper_only_max_rise_c':20,
        'copper_pass':matches and not open_paths and not overloads and result['copper_only_thermal']['pass'],
        'full_load_peak_rise_c':result['thermal']['peak_rise_c'],
        'board_surface_rise_limit_c':SURFACE_MAX-AMBIENT,
        'fet_junction_limit_c':FET_JUNCTION_MAX,
        'full_load_fet_junction_c':result['thermal']['full_load_junction_max_c'],
        'full_load_thermal_pass':matches and result['thermal']['pass'],
    }
    (out/'copper.json').write_text(json.dumps(computed,indent=2)+'\n')
    print(json.dumps(computed,indent=2))
    return 0 if computed['copper_pass'] and computed['full_load_thermal_pass'] else 1

if __name__=='__main__':
    sys.exit(main())
