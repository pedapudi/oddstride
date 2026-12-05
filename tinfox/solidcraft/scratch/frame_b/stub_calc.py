import numpy as np, math, json
hx0 = 145.45-221.9
def Rx(a):
    a=math.radians(a); c,s=math.cos(a),math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def Ry(a):
    a=math.radians(a); c,s=math.cos(a),math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
# head surface samples (leg frame, fixed)
pts=[]
for k in range(9):
    a=math.radians(40*k); cy,cz=36.5*math.cos(a),36.5*math.sin(a)
    for x in np.linspace(hx0+24,hx0+27,5):
        for t in np.linspace(0,2*math.pi,48,endpoint=False):
            for rr in (2.75,):
                pts.append((x,cy+rr*math.cos(t),cz+rr*math.sin(t)))
    for rr in np.linspace(0,2.75,4):
        for t in np.linspace(0,2*math.pi,24,endpoint=False):
            pts.append((hx0+27,cy+rr*math.cos(t),cz+rr*math.sin(t)))
H=np.array(pts)
def stubs(phi0):
    out=[]
    for phi in (phi0, phi0+180):
        p=math.radians(phi); r0=38; zc=-39.2
        a=np.array([r0*math.cos(p), zc+57.4, -r0*math.sin(p)])
        d=np.array([math.cos(p),0,-math.sin(p)])
        out.append((a, a+22*d))
    return out
def segdist(P,a,b):
    ab=b-a; t=np.clip(((P-a)@ab)/(ab@ab),0,1); Q=a+t[:,None]*ab; return np.linalg.norm(P-Q,axis=1)
poses=[(44,60),(44,80),(44,-20),(44,0),(-3,60),(-3,80),(-3,-20),(-3,0)]
res={}
for k in range(9):
    phi0=45+40*k
    row=[]
    for roll,hip in poses:
        M=Rx(roll)@Ry(hip)
        g=min((segdist(H,M@a,M@b)-3.5).min() for a,b in stubs(phi0))
        row.append(round(float(g),2))
    res[k]=row
    print(f"clock +{40*k:3d} deg (connectors at {phi0%360}/{(phi0+180)%360}):", row, "min", min(row))
print("poses (roll,hip):", poses)
