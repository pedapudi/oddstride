"""Steady heat conduction in the measured six-layer sheet with radiation to the enclosure."""
from finish_layout import *
from post import K_CU
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve

def solve_sheet(board,sources,emissivity,convection):
    h=.5
    ambient=323.15
    domain=board.raster([board.outline],[],h=h,holes=False)
    inside=domain>.01
    sheet=np.full(domain.shape,.3*(board.st['thickness_mm']-sum(board.st['t_mm']))*.001)
    for layer,thickness in enumerate(board.st['t_mm']):
        fill=board.raster(board.net_geoms(layer,None,('zone',)),board.net_geoms(layer,None,('pad','track','via')),h=h)
        sheet+=K_CU*thickness*.001*fill
    heat=np.zeros_like(sheet)
    for src in sources:
        if 'ref' in src:
            fp=board.b.FindFootprintByReference(src['ref'])
            geom=unary_union([pad_shape(p,F) for p in fp.Pads()])
        else:
            geom=box(*src['rect_mm'])
        area=board.raster([],[geom],h=h,holes=False)*inside
        if area.sum()==0:raise ValueError(src)
        heat+=src['w']*area/area.sum()
    idx=np.full(inside.shape,-1,dtype=int);idx[inside]=np.arange(inside.sum())
    row=[];col=[];values=[]
    for left,right in [((slice(None),slice(None,-1)),(slice(None),slice(1,None))),
                       ((slice(None,-1),slice(None)),(slice(1,None),slice(None)))]:
        edge=inside[left]&inside[right]
        a=sheet[left][edge];b=sheet[right][edge]
        row.extend([idx[left][edge],idx[right][edge]]);col.extend([idx[right][edge],idx[left][edge]])
        conductance=-2*a*b/(a+b);values.extend([conductance,conductance])
    lateral=sparse.coo_matrix((np.concatenate(values),(np.concatenate(row),np.concatenate(col))),shape=(inside.sum(),inside.sum())).tocsc()
    lateral+=sparse.diags(-np.asarray(lateral.sum(axis=1)).ravel())
    surface=2*(h*.001)**2*domain[inside];sigma=5.670374419e-8
    temp=np.full(inside.sum(),ambient);heat=heat[inside]
    for iteration in range(15):
        loss=surface*(convection*(temp-ambient)+emissivity*sigma*(temp**4-ambient**4))
        imbalance=heat-lateral@(temp-ambient)-loss
        derivative=surface*(convection+4*emissivity*sigma*temp**3)
        step=spsolve((lateral+sparse.diags(derivative)).tocsc(),imbalance)
        temp+=step
        if np.abs(step).max()<.0001:break
    else:raise ArithmeticError('Thermal balance did not converge')
    power_out=surface@(convection*(temp-ambient)+emissivity*sigma*(temp**4-ambient**4))
    if abs(power_out-heat.sum())>1e-5:raise ArithmeticError('Global heat balance')
    out=np.full(inside.shape,np.nan);out[inside]=temp-ambient
    return dict(total_heat_w=float(heat.sum()),surface_heat_w=float(power_out),iterations=iteration+1),out
