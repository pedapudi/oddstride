import math
W,Ry,H,z0,z1,gy,gz,ty,tz,rc=42.8,68,97,-46,49.25,30,-34,46,42.8,3
Yw=Ry-math.sqrt(W*W-gz*gz)
def arc(c,p0,p1,cw=True,n=20000):
    a0=math.atan2(p0[1]-c[1],p0[0]-c[0]); a1=math.atan2(p1[1]-c[1],p1[0]-c[0]); r=math.hypot(p0[0]-c[0],p0[1]-c[1])
    if cw:
        while a1>a0: a1-=2*math.pi
    else:
        while a1<a0: a1+=2*math.pi
    return [(c[0]+r*math.cos(a0+(a1-a0)*i/n), c[1]+r*math.sin(a0+(a1-a0)*i/n)) for i in range(n+1)]
P=[(-gy,gz-rc),(-gy,z0),(gy,z0),(gy,gz-rc)]
P+=arc((gy+rc,gz-rc),(gy,gz-rc),(gy+rc,gz))
P+=[(Yw,gz)]+arc((Ry,0),(Yw,gz),(Ry,W))
P+=[(H,W),(H,z1),(ty,z1),(ty,tz+rc)]+arc((ty-rc,tz+rc),(ty,tz+rc),(ty-rc,tz))
P+=arc((rc-ty,tz+rc),(rc-ty,tz),(-ty,tz+rc))+[(-ty,z1),(-H,z1),(-H,W),(-Ry,W)]
P+=arc((-Ry,0),(-Ry,W),(-Yw,gz))+arc((-gy-rc,gz-rc),(-gy-rc,gz),(-gy,gz-rc))
A=0.5*abs(sum(P[i][0]*P[i-1][1]-P[i-1][0]*P[i][1] for i in range(len(P))))
print('Yw',Yw,'area',A,'plate vol',A*13)
pad=30.05*84*8.8; foot=20.45*48*8
print('pad',pad,'foot',foot,'total',A*13+pad+foot)
r=1.65; tapvol=lambda d: math.pi*r*r*d
holes = 4*(math.pi*4.03**2*1.15 + math.pi*r*r*(13-1.15)) + 2*tapvol(8.8)
# deck taps: 9 deep but they break into the window; compute material depth per Y
def strip(y):
    # material from top z1 down to circle top (or W line beyond Ry)
    if y>=Ry: return z1-W
    return z1-math.sqrt(W*W-(y-Ry)**2)
dt=[min(9,strip(y)) for y in (56,72,88)]
print('deck tap material depths',dt)
holes += 2*sum(tapvol(d) for d in dt)
# floor taps: x139 in plate bottom 9 deep; x118 in 8 mm foot (through)
holes += 2*tapvol(9) + 2*tapvol(8)
print('holes',holes,'final',A*13+pad+foot-holes)
