import sys; sys.path.insert(0,'/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck')
import numpy as np
from world import FREE, FRAME_X, DECK_Z1, PAN_IN, DECK_Z0
import layout as L
print('FRAME_X',FRAME_X,'DECK',DECK_Z0,DECK_Z1,'PAN_IN',PAN_IN,'HAT_TOP',L.HAT_TOP)
for f in L.FENCE: print(f)
X,Z,w=FREE['X'],FREE['Z'],FREE['w78']
print('free keys',list(FREE.keys()), X.min(),X.max(),Z.min(),Z.max())
iz=(Z>=DECK_Z1-2)&(Z<=101)
for x in range(-30,150,4):
    ix=np.abs(X-x)<=2
    if ix.any(): print(x, round(float(w[np.ix_(ix,iz)].min()),1))
