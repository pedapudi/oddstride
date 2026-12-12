import numpy as np, sys
d=np.load('scratch/delegate/front-inboard/section.npz')
for n in d['names']:
    P=d['b_'+n]; print('%-26s x %6.1f..%6.1f y %6.1f..%6.1f z %6.1f..%6.1f'%(n,*np.r_[P.min(0),P.max(0)][[0,3,1,4,2,5]]))
