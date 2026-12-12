import numpy as np
from verify import installation,K
from port_layout import placed_frame
k,_,w=installation()
n="ThighInner (2)";o,v,f=w[n];t=placed_frame("FR","Knee");v=(v-t[:3,3])@t[:3,:3]
for x in (-14,-11,-8,-5):
    for z in (-126,-123,-120,-117):
        intervals=[]
        ready=None
        for y in np.arange(-59,-18,.5):
            within=K.contains(v,f,np.array((x,y,z)))
            if within and ready is None:ready=y
            if not within and ready is not None:
                intervals.append((ready,y));ready=None
        print(x,z,[(float(lo),float(hi)) for lo,hi in intervals])
