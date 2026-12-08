#!/usr/bin/env python3
"""Load release 12.5 A -> 0 (2026-12-07): the buck_loop.step_model equations integrated directly (RK4, 4 ns) over its
corners, adding the two large-signal limits the linear model lacks: switch-node average at or above 0 V (duty cannot
go below zero) and, optionally, no negative inductor current (diode emulation). Result on 2026-12-07: 0.516 V raw-rail
rise in all three runs (0.458 V with the liquid capacitor present), the same as buck_loop.load_release.

usage (from electronics/pdn2): ../tools/.venv/bin/python ../layout/pdn2/release_check.py"""
import sys, csv, re, os
HERE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','pdn2'); sys.path.insert(0,HERE)
import numpy as np
from itertools import product
import buck_loop as bl
from buck_analysis import FSW, FSW_LO_RATIO, FSW_HI_RATIO, L_TYP, L_TOL, L_DCR
P={r['ref']:r for r in csv.DictReader(open(os.path.join(HERE,'parts.csv')))}
def val(ref):
    s=P[ref]['value'].replace('ohm','').replace(',',''); m=re.match(r'([\d.]+)\s*(p|n|u|m|k|M)?',s)
    return float(m[1])*{'p':1e-12,'n':1e-9,'u':1e-6,'m':1e-3,'k':1e3,'M':1e6,None:1}[m[2]]
(R,Cz,Cp,Rff,Cff),_=bl.compensation(val,val)
I0=12.5; VOUT=12.
rows=list(product((L_TYP*(1-L_TOL), L_TYP*(1+L_TOL)), (FSW*FSW_LO_RATIO, FSW*FSW_HI_RATIO), bl.CAP_TOL, bl.POLY_ESR,
        ((.8*bl.LIQUID, .047), (1.2*bl.LIQUID, .047), (.8*bl.LIQUID, 5*.047), (0., 0.)), bl.PROT_TOL, bl.PROT_ESR, bl.DISCONNECT_R))
a=np.array([(L,clk,p*bl.POLY,max(ep,1e-4)/bl.POLY_COUNT,liq[0],liq[1] or 1e-4,rs,o*bl.PROTECTED,max(eo,1e-4)/bl.PROTECTED_COUNT)
            for L,clk,p,ep,liq,o,eo,rs in rows]).T
L,clk,pc,pe,lc,le,rs,oc,oe=a; liqpresent=lc>0; lc=np.where(liqpresent,lc,1.); gl=np.where(liqpresent,1/le,0.); gp=1/pe
tau=1/(2*clk); lser=5e-9
def f(x,u,clampsw):
    iL,vp,vl,iser,vpc,vcff,vcp,vcz,z=x
    vraw=(iL-iser+vp*gp+vl*gl)/(gp+gl); vsup=vpc-oe*(u-iser)
    iff=(vraw-vcff)/Rff; iin=vraw/bl.FB_TOP+iff
    usw=-15*vcp
    if clampsw: usw=np.maximum(usw,-VOUT)     # average switch node cannot fall below 0 V
    return np.array([(-usw+z-L_DCR*iL-vraw)/L,(vraw-vp)*gp/pc,np.where(liqpresent,(vraw-vl)*gl/lc,0.),
                     (vraw-rs*iser-vsup)/lser,(iser-u)/oc,iff/Cff,(iin-(vcp-vcz)/R)/Cp,(vcp-vcz)/(R*Cz),(2/tau)*(2*usw-z)]),vraw,vsup
def run(clampsw,dem,dt=4e-9,T=300e-6):
    x=np.zeros((9,len(L))); u=-I0; hi_raw=np.zeros(len(L)); hi_sup=np.zeros(len(L))
    for _ in range(int(T/dt)):
        k1,r,s=f(x,u,clampsw); k2,_,_=f(x+dt/2*k1,u,clampsw); k3,_,_=f(x+dt/2*k2,u,clampsw); k4,_,_=f(x+dt*k3,u,clampsw)
        x=x+dt/6*(k1+2*k2+2*k3+k4)
        if dem: x[0]=np.maximum(x[0],-I0)
        hi_raw=np.maximum(hi_raw,r); hi_sup=np.maximum(hi_sup,s)
    return hi_raw,hi_sup
for name,cs,dem in (('linear (as buck_loop)',False,False),('duty floor',True,False),('duty floor + diode emulation',True,True)):
    hr,hs=run(cs,dem)
    print(f'{name:30s} raw overshoot: all corners {hr.max():.3f} V, liquid present {hr[liqpresent].max():.3f} V; protected rise from loaded level {hs.max():.3f} V')
