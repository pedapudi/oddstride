"""Inboard rolling U-fold geometry (same kinematics as harness_crossings.axial_fold): lanes on radius R about the
roll axis, fixed lane at s_F (body), moving lane at s_M = s_F + 2e (carrier), flat U of radius e bulging in the lane
direction g. Clips at alpha_F = alpha_M = B0 - g(Q/2 + L); bight at B0 + phi/2 for carrier rotation phi."""
import math, numpy as np
L=5.; Q=62.
def norm(u,v,a): return u*math.cos(a)+v*math.sin(a)
def fold(P,phi,dw=0.,side=1,n=24,sx=1):
    """P: dict R,e,sF,g,B0. Returns dict member -> (k,3) centreline points in world. side=-1 mirrors for FR."""
    R,e,sF,g,B0=P['R'],P['e'],P['sF'],P['g'],P['B0']; sM=sF+2*e
    o=np.array([0.,68.+dw,0.]); ax=np.array([float(sx),0,0]); u=np.array([0.,1,0]); v=np.array([0.,0,1])
    aF=math.radians(B0-g*(Q/2+L)); B=math.radians(B0+phi/2); aM=aF+math.radians(phi)
    arc=lambda s,a0,a1:np.array([o+s*ax+R*norm(u,v,a) for a in np.linspace(a0,a1,n)])
    lead=o+sF*ax+R*norm(u,v,B); trail=o+sM*ax+R*norm(u,v,B); mid=(lead+trail)/2
    t=-u*math.sin(B)+v*math.cos(B)
    th=np.linspace(0,math.pi,n)
    bight=np.array([mid-e*math.cos(a)*ax+g*e*math.sin(a)*t for a in th])
    out=dict(fixed=arc(sF,aF,B),bight=bight,moving=arc(sM,B,aM))
    if side<0:
        for k in out: out[k]=out[k]*[1,-1,1]
    return out
def arcs(P,phi,dw=0.,side=1,sx=1):
    """Arc tuples (start, centre, end, halfway, radius, angle) for SolidCraft pipes."""
    R,e,sF,g,B0=P['R'],P['e'],P['sF'],P['g'],P['B0']; sM=sF+2*e
    m=np.array([1,side,1.])
    o=np.array([0.,68.+dw,0.]); ax=np.array([float(sx),0,0]); u=np.array([0.,1,0]); v=np.array([0.,0,1])
    aF=math.radians(B0-g*(Q/2+L)); B=math.radians(B0+phi/2); aM=aF+math.radians(phi)
    def wrap(s,a0,a1):
        c=o+s*ax; return (m*(c+R*norm(u,v,a0)),m*c,m*(c+R*norm(u,v,a1)),m*(c+R*norm(u,v,(a0+a1)/2)),R,abs(a1-a0))
    lead=o+sF*ax+R*norm(u,v,B); trail=o+sM*ax+R*norm(u,v,B); mid=(lead+trail)/2; t=-u*math.sin(B)+v*math.cos(B)
    return [wrap(sF,aF,B),(m*lead,m*mid,m*trail,m*(mid+g*e*t),e,math.pi),wrap(sM,B,aM)]
