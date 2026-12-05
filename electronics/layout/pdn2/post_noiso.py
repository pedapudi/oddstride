"""Solve the full-load board and the same case with only copper losses."""
import json
from pathlib import Path
import sys

from build_noiso import OUTPUT, common
import post

original_thermal_check=post.thermal_check
copper_result=None

def thermal_with_copper_case(board,spec,copper_heat,component_heat):
    global copper_result
    copper_spec=dict(spec,thermal=dict(spec['thermal'],sources=[]))
    copper_result,_=original_thermal_check(board,copper_spec,copper_heat,[])
    return original_thermal_check(board,spec,copper_heat,component_heat)

post.fill=lambda board:None
post.thermal_check=thermal_with_copper_case

if __name__ == '__main__':
    status=post.main()
    target=Path(sys.argv[sys.argv.index('--out')+1]) if '--out' in sys.argv else OUTPUT/'post.json'
    if copper_result is not None:
        result=json.loads(target.read_text())
        result['copper_only_thermal']=copper_result
        result['copper_only_thermal']['pass']=copper_result['peak_rise_c']<=20
        target.write_text(json.dumps(result,indent=2)+'\n')
    raise SystemExit(status)
