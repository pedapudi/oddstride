from performance import *
def flange_section(layers,x):
    cut=LineString([(x,-150),(x,150)]);A=S=I=0.
    for p,t in layers:
        ch=p.intersection(cut)
        for g in ([ch] if ch.geom_type=='LineString' else getattr(ch,'geoms',[])):
            if g.length<1e-8:continue
            lo,hi=sorted([g.coords[0][1],g.coords[-1][1]])
            A+=t*(hi-lo);S+=t*(hi**2-lo**2)/2;I+=t*(hi**3-lo**3)/3
    return A,I-S**2/A
def tangent_stiffness(layers,a,b):
    E,G=69000.,26000.;F=np.zeros((2,2))
    # Exact force-based beam element by complementary energy. Resolve geometric
    # boundaries before integrating the two shear/moment modes.
    stops=sorted({a,b}|{x for x in [-150,-109,-98,-97,-8,8,97,98,109,115,150] if a<x<b})
    nodes,weights=leggauss(14)
    for lo,hi in zip(stops,stops[1:]):
        for node,w in zip(nodes,weights):
            x=(lo+hi)/2+node*(hi-lo)/2;A,I=flange_section(layers,x);mode=np.array([b-x,1.])
            f=np.outer(mode,mode)/(E*I);f[0,0]+=1.2/(G*A);F+=w*(hi-lo)/2*f
    B=np.array([[-1,-(b-a),1,0],[0,-1,0,1]])
    return B.T@np.linalg.inv(F)@B
def run():
    carrier=next(iter(obj(str(D/'carrier.sc')).values()));floor=next(iter(obj(str(D/'floor.sc')).values()))
    t=[(layer(carrier,51.8),2.),(layer(carrier,49.75),1.175)];f=[(layer(floor,-64.3),2.)]
    h=(49.25+3.175/2)+64;T=33800;G=26000;J=json.loads((D/'engineering.json').read_text())['D_section']['J_mm4'];A=json.loads((D/'engineering.json').read_text())['D_section']['area_mm2']
    Cwall=150/(G*J); Cpad=4/(50000*h*h); Cseam=(2*150/40)*40**2/(4*A*A*(50000*(3/4)**2));kt=1/(Cwall+Cpad+Cseam)
    K=np.zeros((16,16))
    for base,layers,span in [(0,t,329.9),(8,f,309)]:
        x=[-span/2,-75,75,span/2]
        for i,(a,b) in enumerate(zip(x,x[1:])):
            idx=np.arange(4)+base+2*i;K[np.ix_(idx,idx)]+=tangent_stiffness(layers,a,b)
    # Rotation of a section equals lateral flange displacement difference / h.
    g=np.zeros(16);g[[4,10]]=1/h;g[[2,12]]=-1/h
    end=np.zeros(16);end[[6,8]]=1/h;end[[0,14]]=-1/h
    out={}
    for d in (6.45,12):
        kb=2*72**2*3*69000*(d*13**3/12)/47**3;kd=1/(1/kb+1/(50000*2*(56**2+72**2+88**2)))
        kf=50000*4*(10.5**2+14**2)
        K0=K.copy()
        for i in [1,7]:K0[i,i]+=kd
        for i in [9,15]:K0[i,i]+=kf
        free=np.array([n for n in range(16) if n not in (0,8)])
        for k in (0,kt):
            K1=K0+k*np.outer(g,g);u=np.zeros(16);u[free]=np.linalg.solve(K1[np.ix_(free,free)],T*end[free])
            out[str((d,bool(k)))]=dict(whole_deg=math.degrees(end@u),spar_Nm=k*g@u/1000,peak_floor_end_moment_Nm=max(abs(u[9]),abs(u[15]))*kf/1000,web_flow_N_mm=k*(g@u)/(2*A),M3_shear_N=k*(g@u)*40/(2*A),web_bearing_MPa=k*(g@u)*40/(2*A*1.6*3),M4_load_N=k*(g@u)/h)
    print(out)
    (D/'whole_twist.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':run()
