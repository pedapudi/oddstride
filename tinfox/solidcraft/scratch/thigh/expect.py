import math, sys
sys.path.insert(0,'.')
from gen import numeric, N
def outline_area(n):
    d=numeric(n)
    def arcpts(c,r,a0,a1,ccw,k=400):
        if ccw:
            while a1<a0: a1+=2*math.pi
        else:
            while a1>a0: a1-=2*math.pi
        return [(c[0]+r*math.cos(a0+(a1-a0)*i/k), c[1]+r*math.sin(a0+(a1-a0)*i/k)) for i in range(k+1)]
    ang=lambda c,p: math.atan2(p[1]-c[1],p[0]-c[0])
    pts=[]
    O=(0,0); C1=(d['cl_x'],d['cl1_z']); C2=(d['cl_x'],d['cl2_z']); K=(0,d['knee_z']); Fc=(d['fc_x'],d['fc_z'])
    pts+=arcpts(O,d['head_r'],ang(O,d['f1']),ang(O,d['T1h']),True)
    pts+=arcpts(C1,d['cl_ro'],ang(C1,d['T1c']),ang(C1,d['V1']),True)
    pts+=arcpts(C2,d['cl_ro'],ang(C2,d['V2']),ang(C2,d['T2c']),True)
    pts+=arcpts(K,d['knee_r'],ang(K,d['T2k']),ang(K,d['KF']),True)
    pts+=arcpts(Fc,d['fil_r'],ang(Fc,d['F2']),ang(Fc,d['f1']),False)
    A=0
    for i in range(len(pts)):
        x0,y0=pts[i]; x1,y1=pts[(i+1)%len(pts)]; A+=x0*y1-x1*y0
    return abs(A)/2, d
A,d=outline_area(N)
pi=math.pi
print('outline area',A)
# outer plate
plate=A*8
fil=1.5**2*(1-pi/4)
perim=None
boss=4*pi*25*(88-61.4)   # bosses y 61.4..88
holes=4*(pi*1.7**2*(96-61.4-3.4)+pi*3.25**2*3.4)
clamp=2*(pi*2.25**2*(8-4.4)+pi*4.25**2*4.4)
knee=pi*4.1**2*8
print('outer w/o fillet',plate+boss-holes-clamp-knee)
# inner
hub=pi*27**2*12
web=pi*44**2*(46-6.8)
cheek=A*8
upper=pi*44**2*(57.4-54)
bore=pi*39.6**2*(57.4-12)
