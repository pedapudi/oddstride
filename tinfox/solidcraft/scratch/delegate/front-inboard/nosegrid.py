"""N2 nose envelope (scratch/sensor_bay/nose.py: floor Z 80.9, half-widths at Z 80.9/93/108.5/113.4/124 =
38/59/75/81/81 on +Y, the wider side, used for both folds), X 115..242, as an occupancy grid about the FL roll axis."""
import numpy as np, sys
sys.path.insert(0,'scratch/delegate/front-inboard')
ZP=np.array([80.9,93.,108.5,113.4,124.]); HW=np.array([38.,59.,75.,81.,81.])
def nose_grid(m,dw):
    ab,sb,rb=m['ab'],m['sb'],m['rb']
    A,S,R=np.meshgrid(ab[:-1]+2,sb[:-1]+1,rb[:-1]+1,indexing='ij')
    y=(68+dw)+R*np.cos(np.radians(A)); z=R*np.sin(np.radians(A))
    w=np.interp(z,ZP,HW,left=-1,right=81.)
    return (z>=ZP[0])&(np.abs(y)<=w)&(S>=115)&(S<=242)
