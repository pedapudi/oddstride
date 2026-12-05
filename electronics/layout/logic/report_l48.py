"""Summarize each unresolved electrical connection and power case from the final checks."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'tools/out/logic'
REPORT=ROOT/'layout/logic/l47-l48-checks'
sys.path.insert(0,str(ROOT/'logic'))

import power_check

def write(name, rows):
    if rows:
        with (REPORT/name).open('w',newline='') as f:
            writer=csv.DictWriter(f,rows[0])
            writer.writeheader()
            writer.writerows(rows)


def open_connections():
    drc=json.loads((REPORT/'final-drc.json').read_text())
    fanout=json.loads((OUT/'fanout-plan.json').read_text())
    blocked={slot[0] for slots in fanout['per_footprint'].values()
             for slot in slots if slot[2]=='blocked planned via'}
    result=json.loads((OUT/'single-route.json').read_text())
    route_reasons={(r['net'],r['ref'],r['pad']):r['reason'] for r in result['failures']}
    copper=power_check.pcb.LoadBoard(str(OUT/'logic.kicad_pcb'))
    caps = {ref:fp for fp in copper.GetFootprints() if (ref:=fp.GetReference()).startswith('C_')}
    byref = {fp.GetReference():fp for fp in copper.GetFootprints()}
    pads = [(fp.GetReference(), p.GetNumber(), p.GetNetname(), (p.GetPosition().x/1e6,p.GetPosition().y/1e6))
            for fp in copper.GetFootprints() for p in fp.Pads() if p.GetNetname()]
    def endpoint(a):
        s=a['description']
        n=re.search(r'\[([^\]]+)\]',s)
        p=re.search(r'(?:Pad|PTH pad) (\S+).* of (\S+)',s)
        return n[1] if n else '',p[2] if p else '',p[1] if p else ''

    def describe(a,b):
        n, ref, pin=endpoint(a)
        if not ref:
            a,b=b,a
            n,ref,pin=endpoint(a)
        n=n or endpoint(b)[0]
        xy=(a['pos']['x'],a['pos']['y'])
        adjacent=[(math.dist(xy,p),r,k) for r,k,nn,p in pads if nn!=n and r!=ref]
        dist,near,near_pin=min(adjacent, default=(100.,'',''))
        route=route_reasons.get((n,ref,pin),'native copper remains disconnected')
        category='Open corridor'
        if n.startswith(('HUB1_UP_','HUB_CASCADE2_','USB_EXP1_','USB_EXP2_')):
            category='High-speed pair launch'
            recommendation='Reserve a coupled top lane and continuous In1 return. Shift the adjacent launch or connector envelope.'
        elif n in ('+12V_LOGIC','+5V_SYS','+5V_USBC_BANK2','+5V_CAN_ISO_BUS','+3V3_CLEAN','LOGIC_GND','CAN_ISO_GND'):
            category='Supply or return'
            recommendation=f'Clear the {ref or "local"} via land and keep it over the appropriate supply or return plane.'
        elif f'{ref}.{pin}' in blocked:
            category='Blocked pad escape'
            recommendation=f'Leave a dedicated outward escape at {ref}.{pin} before occupying the neighbouring via slots.'
        else:
            recommendation=f'Reserve an uninterrupted signal channel from {ref or "the first copper island"} toward the second endpoint.'
        if near and near!=ref and dist<3:
            if near in caps or near.startswith(('R_','Q_','D_')):
                recommendation+=f' Relocate nearby {near} after checking its own short-loop connection.'
            elif near in byref:
                recommendation+=f' Route around {near} or obtain approval to change its position.'
        return {'net':n,'first':a['description'],'first_x_mm':round(xy[0],3),'first_y_mm':round(xy[1],3),
                'second':b['description'],'second_x_mm':b['pos']['x'],'second_y_mm':b['pos']['y'],
                'cause':category,'observed_router_result':route,'nearby_other_pad':f'{near}.{near_pin}' if near else '',
                'nearby_pad_centre_distance_mm':round(dist,3),'required_change':recommendation}
    return [describe(*u['items']) for u in drc['unconnected_items'] if len(u['items']) == 2]


def power_cases():
    data=json.loads((REPORT/'power-final.json').read_text())
    cases={r['case']:r for r in data}
    out=[]
    for case,net,source,loads,*kind in power_check.CASES:
        currents=sum(loads.values())
        t=cases.get(case,{})
        # IPC-2221 screening width at a 20 C rise. Continuous same-layer paths need no transition.
        def width(coefficient,thickness):
            area=(currents/(coefficient*20**.44))**(1/.725)
            return area*.0254**2/thickness
        out.append({'case':case,'net':net,'source':source,'current_a':round(currents,4),
                    'whole_current_transition_min_vias_0_30mm':math.ceil(currents*1.25/.5),
                    'single_outer_width_mm_20c':round(width(.048,.070),3),
                    'single_inner_width_mm_20c':round(width(.024,.035),3),
                    'drop_mv':t.get('drop_mV',''),'rise_c':t.get('rise_C',''),
                    'via':json.dumps(t.get('via',{})),
                    'failure':' | '.join(t['fail']) if 'fail' in t else 'case did not execute'})
    return out


if __name__=='__main__':
    if (REPORT/'final-drc.json').exists():
        write('open-connections.csv',open_connections())
    if (REPORT/'power-final.json').exists():
        write('power-cases.csv',power_cases())
