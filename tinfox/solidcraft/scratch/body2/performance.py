from slices import *
from shapely.geometry import LineString
from numpy.polynomial.legendre import leggauss
from math import sqrt,pi,log
def layer(mesh,z):
    return union_all(polygons(mesh,2,z))
def compliance(layers,span):
    e,g=69000,26000
    def section(x):
        cut=LineString([(x,-150),(x,150)])
        area=first=second=j=0
        for surface,t in layers:
            seg=surface.intersection(cut)
            for line in ([seg] if seg.geom_type=='LineString' else getattr(seg,'geoms',[])):
                if line.length<1e-8:continue
                y0,y1=sorted([line.coords[0][1],line.coords[-1][1]])
                area+=t*(y1-y0);first+=t*(y1*y1-y0*y0)/2
                second+=t*(y1**3-y0**3)/3
        inertia=second-first**2/area
        return x*x/(e*inertia)+1.2/(g*area)
    # Breaks from rectangular windows, tongues and the plan taper.
    bounds=sorted(u for u in set([-span/2,span/2,-150,-109,-98,-97,-8,8,97,98,109,115,150]) if abs(u)<=span/2)
    nodes,wt=leggauss(20)
    return sum(sum(section((a+b)/2+n*(b-a)/2)*w for n,w in zip(nodes,wt))*(b-a)/2 for a,b in zip(bounds,bounds[1:]))
def check():
    carrier=next(iter(obj(str(D/'carrier.sc')).values()));floor=next(iter(obj(str(D/'floor.sc')).values()))
    Ld=329.9;Lf=309 # floor clamp centroid X (144+165)/2; carrier clamp X164.95
    # 2mm cap in the window ribs and 1.175mm backing on the rails.
    cd=compliance([(layer(carrier,51.8),2.),(layer(carrier,49.75),1.175)],Ld)
    cf=compliance([(layer(floor,-64.3),2.)],Lf)
    h=(49.25+3.175/2)-(-64)
    T=33800;G=26000;E=69000.;krf=50000*4*(10.5**2+14**2);kd_screw=50000*2*(56**2+72**2+88**2)
    res={}
    for depth in (6.45,12):
        band=2*72**2*3*E*(depth*13**3/12)/47**3;krd=1/(1/band+1/kd_screw)
        # Deliberately ignore the central tube and strip torsion to bound the
        # plate-only stick estimate. End clamp could slip; explicitly check.
        total=cd+cf+Ld**2/(2*krd)+Lf**2/(2*krf)
        res[str(depth)]=dict(plate_only_deg=math.degrees(T*total/h**2),floor_moment_Nm=T/h*Lf/2000,
                             floor_slip_capacity_Nm=4*.3*1900*math.hypot(10.5,14)/1000)
    heat={}
    b=.00210;H=.0058;w=.00105;l=.125;N=24;Dhyd=2*b*H/(b+H);cross=(N-1)*b*H
    ht=3.66*.026/Dhyd;eff=.97;a=N*2*l*H*eff+(N-1)*l*b
    rconv=1/(ht*a);rp=.0005/(3*.0584*.0368);rland=.013/(167*.0584*.0368);rsp=log(sqrt(.125*.075/(.0584*.0368)))/(2*pi*167*.003175)
    Qmin=30/(1.13*1007*(80-40-30*rconv-21*(rp+rland+rsp)))
    Q=math.ceil(Qmin*11000)/10000  # 10 percent delivery reserve, next 0.1 L/s
    v=Q/cross;re=1.13*v*Dhyd/1.9e-5
    delta=30/(1.13*1007*Q);temp=40+delta+30*rconv+21*(rp+rland+rsp)
    heat.update(Qmin_Ls=Qmin*1000,Q_Ls=Q*1000,velocity_m_s=v,Re=re,hydraulic_diameter_m=Dhyd,fin_A_eff_m2=a,h_W_m2K=ht,Rconvection_K_W=rconv,R_pad=rp,R_land=rland,R_spread=rsp,air_rise_K=delta,Tplate_C=temp)
    print(res,heat)
    gdata=json.loads((ROOT/'checks/pose_sweep-B-results.json').read_text())['rows']
    sit=next(row['joints_deg'] for row in gdata if row['motion']=='sit')
    def ground(hx,f,r,x,z):
        feet=[]
        for s,q in [(1,f),(-1,r)]:
            roll,hip,knee=map(math.radians,q)
            feet.append((s*hx-170*math.sin(hip)-148*math.sin(hip+knee),71*math.sin(roll)+(-170*math.cos(hip)-148*math.cos(hip+knee))*math.cos(roll)))
        d=np.subtract(*feet);nx,nz=np.array([-d[1],d[0]])/np.linalg.norm(d)
        return -abs(nx)*x+nz*z-(nx*feet[0][0]+nz*feet[0][1]-22)
    clear={}
    for n,f,r in [('level_tuck',(0,80,-150),(0,80,-150)),('sit',sit['FL'],sit['RL'])]:
        before=ground(221.9,f,r,142.5,-53.175);after=ground(247.9,f,r,168.5,-69)
        clear[n]=dict(today_mm=before,proposal_mm=after,delta_mm=after-before)
    print(clear)
    (D/'performance.json').write_text(json.dumps(dict(flange_compliance=[cd,cf],flange_model=res,thermal=heat,ground=clear),indent=2))
if __name__=='__main__':check()
