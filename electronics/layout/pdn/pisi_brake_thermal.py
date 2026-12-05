#!/usr/bin/env python3
"""Estimate brake junction temperature through both copper halves and the heatsink."""
import argparse
import json
from math import pi
from pathlib import Path
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve
from shapely.geometry import box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from post import Board, pad_shape, mm

CELL = .5
AMBIENT = 45
PLATING = 18e-6
K_COPPER = 398
K_FR4 = .3
SINK_R = 1.8
JUNCTION_CASE_R = .38
# Contact stack of 0.5 mm insulating pad and 25 µm solder mask.
CONTACT_AREA_R = .0005/6 + .000025/.2
CHOP_TAB = 'Q_CHOP.3'


def model(board, sink_box):
    cover = board.raster([board.outline], [], h=CELL, holes=False)
    height, width = cover.shape
    domain = cover > .01
    number = int(domain.sum())
    node = np.full(domain.shape, -1)
    node[domain] = np.arange(number)
    sink = 2 * number
    thickness = board.st['thickness_mm']*1e-3
    copper_t = board.st['t_mm']*1e-3
    slab = np.full((2,height,width), K_FR4*(thickness-copper_t.sum())/2)
    for i,t in enumerate(copper_t):
        slab[i//3] += K_COPPER*t*board.raster(
            board.net_geoms(i,None,('zone',)),board.net_geoms(i,None,('pad','track','via')),h=CELL)
    rows,cols,values = [],[],[]

    def link(a,b,g):
        rows.extend((a,b,a,b))
        cols.extend((a,b,b,a))
        values.extend((g,g,-g,-g))

    for j in (0,1):
        for a,d in (((slice(0,-1),slice(None)),(slice(1,None),slice(None))),
                    ((slice(None),slice(0,-1)),(slice(None),slice(1,None)))):
            valid = domain[a] & domain[d]
            left,right = slab[j][a][valid],slab[j][d][valid]
            link(node[a][valid]+j*number,node[d][valid]+j*number,2*left*right/(left+right))
    vertical = K_FR4*(CELL*1e-3)**2*cover/thickness
    for via in board.barrels:
        if via['span']!=(0,5):
            continue
        x,y = via['x'],via['y']
        # Raster's physical origin is the lower-left corner of cell (0, 0).
        ix = int((x-board.x0)/CELL)
        iy = int((y-board.y0)/CELL)
        r = via['drill_mm']*.5e-3
        if 0<=ix<width and 0<=iy<height:
            vertical[iy,ix] += K_COPPER*pi*(2*r*PLATING+PLATING**2)/thickness
    link(node[domain],node[domain]+number,vertical[domain])
    contact = board.raster([box(*sink_box)], [], h=CELL, holes=False)[domain]*(CELL*1e-3)**2/CONTACT_AREA_R
    lower = node[domain]+number
    link(lower,np.full(number,sink),contact)
    ids=np.arange(sink+1)
    rows.append(ids)
    cols.append(ids)
    values.append(np.r_[np.tile(10*(CELL*1e-3)**2*cover[domain],2),1/SINK_R])
    return coo_matrix((np.concatenate(values),(np.concatenate(rows),np.concatenate(cols))),
                      shape=(sink+1,sink+1)).tocsc(),domain


def source(board, ref, domain):
    if ref==CHOP_TAB:
        geometry=pad_shape(board.pads[ref][0])
    else:
        fp=board.b.FindFootprintByReference(ref)
        geometry=unary_union([pad_shape(p) for p in fp.Pads()])
    area=board.raster([], [geometry], h=CELL, holes=False)[domain]
    return area/area.sum()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('brake_w',type=float)
    parser.add_argument('--drive-thermal',type=Path,required=True,
                        help='60 A post.py thermal result for the warm-sink initial condition')
    args=parser.parse_args()
    drive_heat=json.loads(args.drive_thermal.read_text())['thermal']['total_heat_w']
    board=Board(args.board,.25)
    matrix,domain=model(board,(24.5,23.5,85.5,81.5))
    refs=(CHOP_TAB,'D_BRAKE_FREEWHEEL','R_BRAKE_SNUB','Q_VCHOP','R_CHOP_G')
    maps={r:source(board,r,domain) for r in refs}
    ratio=25.834/34.333
    loads={
        'standalone_previous_nominal':(11.34,3.1,.54,.45,.069),
        'standalone_previous_upper':(14.8,3.1,.54,.45,.069),
        'standalone_current_upper':(args.brake_w,3.1*ratio,.54*ratio,.38,.05),
    }
    output={}
    for case,watts in loads.items():
        top=sum(maps[r]*p for r,p in zip(refs,watts))
        rhs=np.r_[top,np.zeros_like(top),0]
        temperature=spsolve(matrix,rhs)
        tab=AMBIENT+max(temperature[:len(top)][maps[CHOP_TAB]>0])
        sink=AMBIENT+temperature[-1]
        # Put all prior drive heat in the sink and hold that sink temperature
        # throughout the braking calculation.
        hot_sink=AMBIENT+drive_heat*SINK_R
        output[case]=dict(tab_c=round(tab,2),sink_c=round(sink,2),
                          junction_c=round(tab+watts[0]*JUNCTION_CASE_R,2),
                          hot_sink_screen_junction_c=round(tab+watts[0]*JUNCTION_CASE_R
                                                         +max(0,hot_sink-sink),2))
        print(case,output[case],flush=True)
    args.output.write_text(json.dumps(output,indent=2)+'\n')


if __name__=='__main__':
    main()
