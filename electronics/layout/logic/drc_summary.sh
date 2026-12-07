#!/bin/bash
# usage: drc_summary.sh <board> [json out]   DRC with parity; prints counts, errors, unconnected, parity items
cd "$(dirname "$0")/../.."; source layout/logic/finish-checks/env.sh
B=$1; J=${2:-${B%.kicad_pcb}-drc.json}
kicad-cli pcb drc --severity-all --schematic-parity --format json -o $J $B >/dev/null 2>&1
python3 - $J <<'PY'
import json,collections,sys
d=json.load(open(sys.argv[1]))
print('viol',len(d['violations']),'unc',len(d['unconnected_items']),'parity',len(d['schematic_parity']))
print(dict(collections.Counter((v['severity'][0],v['type']) for v in d['violations'])))
for v in d['violations']:
    if v['severity']=='error': print('E',v['type'], [ (i['description'][:60], round(i['pos']['x'],2), round(i['pos']['y'],2)) for i in v['items']])
for v in d['unconnected_items']: print('UNC', [(i['description'][:60], round(i['pos']['x'],2), round(i['pos']['y'],2)) for i in v['items']])
for v in d['schematic_parity']: print('PAR', v['description'], [i['description'][:60] for i in v['items']])
PY
