#!/usr/bin/env python3
"""SPICE runs for board 1 (motor power) (uses libngspice). Run: python3 sim.py  Exit 1 if a case fails.

What is modelled: battery + cable, shunt, three main FETs as one level-1 switch, the controller's measured
delays, controlled precharge path and failed-FET pulse, motor rail capacitors, standby load, the soft turn-on.
What is not: the real FET die, trace inductance, heat spreading in the board, the exact controller silicon.
Heat in a FET is worked out as power x time through the datasheet thermal curve, for ONE FET taking all of it."""
import ctypes as C, csv, math, os, re, sys, itertools
from pisi_ratings import (BRAKE_DIODE_V, BRAKE_FET_V, BRAKE_FILTER_TOL, GATE_CHARGE_C,
                          SWITCH_CHARGE_UPPER_C, brake_edges, brake_losses, gate_parallel, timer_bounds)
from soft_power import (ACTUATOR_IDLE_A, FAILED_FET_TRANSIENT_S, TIMER_C_F, TIMER_CURRENT_A,
                        failed_fet_pulse, healthy_tracking_slope, power_limits,
                        regulated_current, stalled_cutoff_s)
from soft_power_round2 import START_DELAY_S
import distributed_ripple as d88
from distributed_brake import circuit as brake_circuit
HERE=os.path.dirname(os.path.abspath(__file__))
P={p['ref']:p for p in csv.DictReader(open(f'{HERE}/parts.csv'))}
_BK=f'{HERE}/../pdn/breakout/parts.csv'; CB_=660e-6+((220e-6*sum(p['ref']=='C_BRK_BULK' for p in csv.DictReader(open(_BK))) if os.path.exists(_BK) else 0.))   # core 3 x 220 uF; D54: the breakout's far-end 220 uF also charges at start
D88_FITTED = 'L_BRAKE_FEED' in P
if D88_FITTED:
    CB_ = d88.BOARD_NOMINAL
def val(r):
    m=re.match(r'([\d.]+)\s*(p|n|u|m|k|M)?',P[r]['value'].replace('ohm','')); return float(m[1])*{'p':1e-12,'n':1e-9,'u':1e-6,'m':1e-3,'k':1e3,'M':1e6,None:1}[m[2]]
class V(C.Structure): _fields_=[('n',C.c_char_p),('t',C.c_int),('f',C.c_short),('r',C.POINTER(C.c_double)),('c',C.c_void_p),('l',C.c_int)]
L=C.CDLL('libngspice.so.0'); L.ngGet_Vec_Info.restype=C.POINTER(V); out=[]
F=C.CFUNCTYPE(C.c_int,C.c_char_p,C.c_int,C.c_void_p); X=C.CFUNCTYPE(C.c_int,C.c_int,C.c_bool,C.c_bool,C.c_int,C.c_void_p)
_pr=F(lambda s,i,u:(out.append(s.decode(errors='replace')),0)[1]); _st=F(lambda s,i,u:0); _ex=X(lambda *a:0)
L.ngSpice_Init(_pr,_st,_ex,None,None,None,None)
def run(net):
    out.clear(); ls=[x for x in net.strip().split('\n')]; a=(C.c_char_p*(len(ls)+1))(*[x.encode() for x in ls],None)
    assert L.ngSpice_Circ(a)==0,out[-6:]
    L.ngSpice_Command(b'run'); err=[o for o in out if 'Timestep too small' in o or 'simulation(s) aborted' in o or 'singular' in o.lower() or o.startswith('stderr Error:')]
    if err: raise RuntimeError(err[0])
def vec(n):
    p=L.ngGet_Vec_Info(n.encode()); assert p,n; v=p.contents; return [v.r[i] for i in range(v.l)]
bad=0
def ck(name,v,lo=None,hi=None):
    global bad; ok=math.isfinite(v) and (lo is None or v>=lo) and (hi is None or v<=hi); bad+=not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}: {v:.4g} [{'' if lo is None else lo}..{'' if hi is None else hi}]")
# max transient thermal impedance, K/W, single pulse, the higher of two curves read by eye and rounded UP:
# IPT015N10N5 diagram 4 (the part fitted until 2026-12-07) and HYG015N10NS1TA figure 4 (fitted now; 0.35 K/W x normalised
# curve: 0.0037 at 10 us, 0.019 at 100 us, 0.07 at 1 ms, 0.23 at 10 ms, 0.33 at 100 ms). The HYG curve sits below the
# Infineon one under 3 ms although the dies are alike (Ciss 12.3 vs 12 nF), so the Infineon curve stays there.
# IPB017N10N5LF diagram 4 is the same or lower.
ZT=[(1e-6,.0018),(1e-5,.008),(1e-4,.031),(1e-3,.11),(1e-2,.23),(1e-1,.39),(10,.40)]
def Z(t):
    t=max(t,1e-6); 
    for (a,x),(b,y) in zip(ZT,ZT[1:]):
        if t<=b: return math.exp(math.log(x)+(math.log(y)-math.log(x))*(math.log(t)-math.log(a))/(math.log(b)-math.log(a)))
    return ZT[-1][1]
def rise(t,p,n=500):
    """peak junction rise: power averaged into n equal time bins (keeps the energy), then superposed on the curve"""
    cum=[0.]
    for j in range(1,len(t)): cum.append(cum[-1]+(p[j]+p[j-1])/2*(t[j]-t[j-1]))
    thr=cum[-1]*1e-3; a=next(j for j in range(len(t)) if cum[j]>thr)-1; b=next(j for j in range(len(t)) if cum[j]>=cum[-1]-thr)
    t0,t1=t[max(a,0)],t[b]; h=(t1-t0)/n; e=[]; j=0
    for k in range(n+1):
        x=t0+k*h
        while j<len(t)-2 and t[j+1]<x: j+=1
        e.append(cum[j]+(cum[j+1]-cum[j])*(x-t[j])/(t[j+1]-t[j]))
    pw=[(e[k+1]-e[k])/h for k in range(n)]; zs=[0]+[Z0(k*h) for k in range(1,n+1)]
    return max(sum(pw[m]*(zs[k-m]-zs[k-m-1]) for m in range(k)) for k in range(1,n+1))
def Z0(t): return ZT[0][1]*math.sqrt(t/1e-6) if t<1e-6 else Z(t)
RS=val('R_SHUNT'); RISCP=val('R_HS_ISCP'); RIW=val('R_HS_IWRN'); RSET=val('R_HS_SET')
VB=[30,42,58.8]
sense_network = tuple(val(r) for r in ('R_PCH_CS','R_PCH_SENSE_TOP','R_PCH_SENSE'))
RP = sense_network[0]
i_lo, i_nom, i_hi = regulated_current(*sense_network)
RG=val("R_HS_G1")
MOS="VDMOS(nchan Vto=3.0 Kp=150 Rd=0.27m Rs=0.133m Cgdmin=0.24n Cgdmax=6n Cgs=36n Lambda=0.001 Rds=1e7)"   # three HYG015N10NS1TA: threshold 3 V typical, 5 V plateau at 100 A (figure 10) gives Kp 50 each; 1.5 mohm max; Qgs 60 nC, Qgd 50 nC at 80 V (the IPT015N10N5 values were Vto 2.7, Kp 90 each)
# C_PROT_DAMP: 330 uF 100 V electrolytic on VBAT_AUX behind F_AUX (about 4 mohm and 10 nH more), damping the input ring.
# Its lowest capacitance and the cold ESR are the least damping: -20 % and 0.45 ohm at -25 C (0.11 ohm max at 20 C,
# 100 kHz by the Aishi RE sheet; about 3x when cold, an estimate). The diode model DX is D_VBUS_NEG, MBRB30150CT: Is is
# 9x lower than for the MBRB30100CT fitted before, so the forward drop is 60 mV higher (0.93 V against 0.87 V at 15 A).
CE_DAMP = .8*val('C_PROT_DAMP') if P.get('C_PROT_DAMP',{}).get('populate')=='1' else 1e-12
RE_DAMP = .45+.004
def power(vb,Rb,Lb,evt,rl_on,t_stop,trip=None,tstep='20n',cbus=CB_,vbus0=None,start_on=True,hold=0,esr=.01,ecb=.03,esl=0,lsh=100e-9,i0=0,tsh='20u'):
    """evt: 'short' puts rl_on ohm across the rail at 20 us. trip=(time the gate is pulled)"""
    g=('VG gx s PULSE(11.7 0 %g 10n 10n 1 2)'%trip if start_on else 'VG gx s PWL(0 0 20u 0 20.1u 11.7 %g 11.7 %g 0)'%(trip,trip+1e-8)) if trip else ('VG gx s 11.7' if start_on else 'VG gx s PULSE(0 11.7 20u 100n 100n 1 2)')
    sw=f'LS s sx {lsh} IC=0\nRLS s sx 20\nVT t 0 PULSE(0 1 {tsh} 100n 100n 1 2)\nBS sx 0 I=V(sx)*(V(t)/{rl_on}+1e-6)' if evt=='short' else ''
    v0=vb if vbus0 is None else vbus0
    run(f'''x
VB a 0 {vb}
RB a b {Rb}
LB b c {Lb} IC={i0}
CB c cb 220u IC={vb}
RCB cb cbl {ecb}
LCBL cbl 0 {esl+1e-12} IC=0
CC c cc1 9.4u IC={vb}
CE c ce1 {CE_DAMP} IC={vb}
RCE ce1 ce2 {RE_DAMP}
LCE ce2 0 30n IC=0
RCC cc1 cc2 0.004
LCC cc2 0 10n IC=0
BTV c 0 I={{V(c)>81.1 ? (V(c)-81.1)/0.2235 : 0}}
RSH c d0 {RS}
LSH d0 d 10n IC=0
RLSH d0 d 5
M1 d g s s MX
COSS d s 4.5n
RSN d sn 2
CSN sn s 1n
.model MX {MOS}
{g}
RG gx g {RG/3+1.34}
CO s co {cbus} IC={v0}
RCO co col {esr}
LCOL col 0 {esl/3+1e-12} IC=0
BH s 0 I={hold}*(V(s)>5?1:V(s)>0?V(s)/5:0)
DN 0 s DX
.model DX D(Is=1.1e-7 Rs=4m N=1.05)
{sw}
.options reltol=2e-3 abstol=1e-6 vntol=1e-4 itl4=200 gmin=1e-9 method=gear
.tran {tstep} {t_stop} UIC
.end''')
    return vec('time'),vec('v(c)'),vec('v(d0)'),vec('v(d)'),vec('v(s)'),vec('v(g)')
VS_MAX=0
print('-- hard short on the motor rail while running (one trip per case; shunt current, FET heat for ONE of the three FETs carrying all)')
worstE=0; hi=lambda c:15.6e-6*1.0
res=[]
for vb,Rb,Lb,rs,ls in itertools.product(VB,(.015,.06),(.5e-6,1.5e-6),(.002,.05),(50e-9,500e-9)):
    ISC=17.6e-6*(RISCP*1.01+464)/(RS*.99*.988)      # latest possible trip level
    t,c,d0,d,s_,g=power(vb,Rb,Lb,'short',rs,150e-6,lsh=ls,hold=100,i0=100)
    i=[(a-b)/RS for a,b in zip(c,d0)]
    k=next((j for j in range(len(t)) if t[j]>20e-6 and i[j]>ISC),None)
    if k is None: ck(f'trip level reached in case {vb,Rb,Lb,rs,ls}',max(i),ISC); continue
    t,c,d0,d,s_,g=power(vb,Rb,Lb,'short',rs,150e-6,trip=t[k]+1.6e-6,lsh=ls,hold=100,i0=100)
    i=[(a-b)/RS for a,b in zip(c,d0)]; w=[j for j in range(len(t)) if t[j]>19e-6]
    p=[max(0,(d[j]-s_[j])*i[j]) for j in w]
    res.append((rise([t[j] for j in w],p),max(i[j] for j in w),max(c[j] for j in w),max(d[j]-s_[j] for j in w),min(s_[j] for j in w),(vb,Rb,Lb,rs,ls)))
for n,k,lo,hi_ in (('worst FET heat rise, hard short (K; 90 C start, 175 C limit, 1.5x margin = 57)',0,None,57),('worst shunt current (A; FET pulse rating 1200)',1,None,1200),
  ('worst VBAT_PROT overshoot at cut-off, hot clamps (V; supply bricks 80 max; P08: INA237 85)',2,None,80),('worst FET voltage (V; 100 rated)',3,None,90)): 
    w=max(res,key=lambda r:r[k]); ck(n,w[k],lo,hi_); print('      case V,Rb,Lb,Rshort,Lshort =',w[5])
w=min(res,key=lambda r:r[4]); ck('worst motor-rail undershoot (V; switch chip -30)',w[4],-30); print('      cases run:',len(res))
ck('D85: TPS2490 OUT clamp current upper bound (A, 100 V diode)',
   abs(w[4])/(val('R_PCH_OUT')*.99),None,.010)
print('-- controlled precharge and hot-swap hand-off')
T1,B1=val('R_VB_T'),val('R_VB_B')
# Controller version: the rail is ready when the TPS2490 power-good releases (rail within 0.8 to 1.7 V of the battery, TI SLVS503 PG thresholds;
# slowest case 0.8 V) after its 5 to 15 ms deglitch. The firmware window (FIRMWARE.md) replaces the analog RC window.
PG_DV=0.8; PG_DV_MAX=1.7; PG_DEGLITCH=15e-3; FW_PCH_WINDOW=1.0
tmin=tmax=FW_PCH_WINDOW; print(f'   ready when the rail is within {PG_DV} V of the battery, plus {PG_DEGLITCH*1e3:.0f} ms; firmware window {FW_PCH_WINDOW:.1f} s')
# D77 uses two identical breakouts. The protected-input capacitor is upstream
# of the precharge switch. Motor capacitance and standby draw are bench bounds.
with open(f'{HERE}/../pdn/breakout6/parts.csv') as breakout_file:
    breakout_bulk = next(p for p in csv.DictReader(breakout_file)
                         if p['ref'] == 'C_BRK_BULK' and p['populate'] == '1')
motor_cap = 4e-3
board_bulk = sum(val(r) for r, p in P.items()
                 if r.startswith('C_VBUS_BULK_') and p['populate'] == '1')
breakout_cap = float(re.match(r'([\d.]+)uF', breakout_bulk['value'])[1])*1e-6
board_cap_max = 1.2*(board_bulk + 2*breakout_cap)
if D88_FITTED:
    board_cap_max = d88.BOARD_MAX
cap_max = motor_cap + board_cap_max

def pcharge(pack, load, current):
    # Model the regulator in current limit, with loss of compliance at
    # R × I headroom. Gate-charge delay is charged against the window.
    run(f"""Controlled precharge
VB b 0 {pack}
BC b s I=min({current},max(0,V(b,s)/{RP*1.017+.01}))
CO s 0 {cap_max} IC=0
BH s 0 I={load}*min(1,max(0,V(s)/12))
.tran 100u 1.05 UIC
.end""")
    time, voltage = vec('time'), vec('v(s)')
    ready = pack - PG_DV
    return START_DELAY_S + PG_DEGLITCH + next((t for t,v in zip(time,voltage) if v >= ready), math.inf)

slow = max(pcharge(vb, ACTUATOR_IDLE_A, i_lo) for vb in VB)
ck('D85: slowest regulated precharge including gate delay and power-good deglitch, inside the firmware window (s)',slow,None,FW_PCH_WINDOW/1.2)
ck('largest voltage step at switch-on: the power-good upper threshold (V; TPS2490 1.7 max)',PG_DV_MAX,None,6)
print('-- switch-on step: does the overcurrent trip see it? (latest, highest trip level for a real fault is checked above; here the lowest)')
ISCmin=13.7e-6*(RISCP*.99+464)/(RS*1.01*1.012); IOCmin=(11.9*RSET/RIW*.98-.002)/(RS*1.01*1.012)
timer_refs = [r for r in P if r == 'C_HS_TMR' or r.startswith('C_HS_TMR_')]
tOC = timer_bounds(sum(val(r) for r in timer_refs), val('R_HS_TMR'))[0]
print(f'   lowest short trip {ISCmin:.0f} A; lowest overcurrent trip {IOCmin:.0f} A lasting {tOC*1e3:.2f} ms')
pk=0; dur=0; bad_c=None; ok_r=[]
for vb,cb,Rb,(er_,ec_) in itertools.product(VB,(.4e-3,cap_max),(.02,.06),((.02,.03),(.005,.015))):     # second pair: half the listed capacitor resistance (C4). 15 nH inside each leaded capacitor (estimate)
    st=PG_DV_MAX   # the main switch closes once power-good releases: the rail is at most 1.7 V below the battery
    t,c,d0,d,s_,g=power(vb,Rb,1e-6,'on',1,4e-3,tstep='1u',cbus=cb,vbus0=vb-st,start_on=False,hold=.48,esr=er_,ecb=ec_,esl=15e-9)
    i=[(x-y)/RS for x,y in zip(c,d0)]; w=[j for j in range(len(t)) if t[j]>20e-6]; m=max(i[j] for j in w); over=sum(t[j]-t[j-1] for j in w[1:] if i[j]>IOCmin)
    pk=max(pk,m); dur=max(dur,over)
    if m>ISCmin or over>tOC: ok_r.append((vb,cb,Rb,er_,round(m),over))
ck('largest switch-on current (A) vs lowest short trip',pk,None,ISCmin); ck('longest time above the lowest overcurrent level (s)',dur,None,tOC)
for o in ok_r: print('      would trip and refuse to start (safe):',o)
print('-- precharge into a short and protection against a shorted Q_PCH')
pack_max = 58.8
bias_ohm = val('R_PCH_BIAS')
normal_hot, short_hot, hot_margin, short_joules, edge_time, short_margin = (
    power_limits(i_hi, RP, bias_ohm, cap_max))
ck('D85: normal high-current edge duration (s)', edge_time, None, .010)
ck('D85: hot stalled-ramp pulse SOA margin', short_margin, 1.15)
ck('D85: healthy rail score beats the fastest tracking timer (V/s)',
   healthy_tracking_slope(cap_max,i_lo,bias_ohm), TIMER_CURRENT_A[1]/TIMER_C_F[0])
ck('D85: full-voltage hard short cutoff in current regulation (s)',stalled_cutoff_s(bias_ohm),None,.010)
ck('D85: normal precharge junction upper bound (C)',normal_hot,None,150)
ck('D85: stalled precharge junction upper bound (C)',short_hot,None,150)
ck('D85: normal-ramp hot SOA margin',hot_margin,1.15)
_, _, _, qualified_i2t, _ = failed_fet_pulse(*sense_network)
run(f"""Q_PCH failed drain to source
VB b 0 {pack_max}
RCS b s {RP*.983}
CO s 0 {cap_max} IC=0
ILOAD s 0 {ACTUATOR_IDLE_A}
.tran 1u {FAILED_FET_TRANSIENT_S} UIC
.end""")
time, volts = vec('time'), vec('v(s)')
i2t = sum((pack_max-(v1+v2)/2)**2/(RP*.983)**2*(t2-t1)
          for t1,t2,v1,v2 in zip(time,time[1:],volts,volts[1:]))
ck('D85: failed-short Q_PCH shunt pulse (A2s)',i2t,None,qualified_i2t)

# Same stored-lead-energy and capacitor model as the P08 cut-off check.
lead = 1.5e-6
input_cap = .8*val('C_PROT_BULK') + 4*4.7e-6*.5
def cut_peak(current):
    return math.sqrt(pack_max**2 + lead*current**2/input_cap) + current*.03
print(f'   D85: protected input at a 60 A cut {cut_peak(60):.2f} V '
      f'({cut_peak(60)-pack_max:.2f} V rise); at 0 A {cut_peak(0):.2f} V')
print('-- rail already shorted when the main FETs turn on')
t0=power(58.8,.015,.5e-6,'short',.002,60e-6,lsh=50e-9,start_on=False,vbus0=0,tsh='1u'); i=[(x-y)/RS for x,y in zip(t0[1],t0[2])]; tt=t0[0]
ISC=17.6e-6*(RISCP*1.01+464)/(RS*.99*.988); k=next((j for j in range(len(tt)) if tt[j]>20e-6 and i[j]>ISC),None); flagged=k is not None
ck('short at turn-on reaches the trip level (1 = yes)',float(flagged),1)
if flagged:
    t,c,d0,d,s_,g=power(58.8,.015,.5e-6,'short',.002,60e-6,lsh=50e-9,start_on=False,vbus0=0,tsh='1u',trip=tt[k]+1.6e-6)
    i=[(x-y)/RS for x,y in zip(c,d0)]; w=[j for j in range(len(t)) if t[j]>19e-6]
    ck('FET heat, short at turn-on (K)',rise([t[j] for j in w],[max(0,(d[j]-s_[j])*i[j]) for j in w]),None,57)
print('-- start/stop logic: digital in this version (permit flip-flop, hold-off, power hold); levels and timing are in verify.py, behaviour in FIRMWARE.md')
print('-- H5: precharge and start with the motor capacitance unknown')
def pre(vb,c,hold,kr):
    Rv_=RP*1.017+.01; current=i_lo if kr>1 else i_hi; v=0.; t=START_DELAY_S+PG_DEGLITCH; dt=2e-4; t12=t24=tr=None; hi_=1-PG_DV/vb
    while t<tmax+.02:
        v+=dt*(min(current,(vb-v)/Rv_)-hold*min(1,v/12))/(c+board_cap_max); t+=dt
        if t12 is None and v>=12: t12=t
        if t24 is None and v>=24: t24=t
        if v>=hi_*vb: tr=t; break
    return t12,t24,tr
print('   firmware window {:.0f} ms'.format(tmin*1e3))
for hold in(0,.22,.48,1.0):
    lim=[]
    for c in [k*1e-4 for k in range(1,121)]:
        tr=[pre(vb,c,hold,k) for vb in VB for k in(.95,1.10)]
        if all(x[2] and x[2]<=tmin/1.2 for x in tr): lim.append(c)
        else: break
    print(f'   standby {hold} A: motor capacitance up to {max(lim)*1e3 if lim else 0:.1f} mF always starts; above that the board may refuse and stay safe'); CL=max(lim) if lim else 0.
    if hold==.48: ck('H5: largest motor capacitance that always starts at 0.48 A standby (F)',CL,.004)
for c in(.1e-3,.4e-3,1e-3,2e-3,4e-3):
    x=[pre(vb,c,.48,k) for vb in VB for k in(.95,1.10)]; print(f'   {c*1e3:.1f} mF: rail at 12 V after {min(y[0] for y in x)*1e3:.1f} to {max(y[0] for y in x)*1e3:.1f} ms, 24 V after {max(y[1] for y in x)*1e3:.1f} ms, ready after {max(y[2] for y in x)*1e3:.0f} ms')
print('   the maker never says how slow a rise breaks the first enable, so no board change can prove it safe; software must send enable again after 1 s and check')
print('-- J2: brake against energy coming back. Brake starts at the lower of (battery x 1.0187) and the fixed level. Rail 0.44 mF + 0.22 mF in front, -20 %, and 4 mF of motors')
FIXHI=59.90   # verify.py J2 highest fixed level with the ADR02A reference (59.85 with the REF5050I)
RTB=val('R_CB_T1')+val('R_CB_T2'); RBB=1/(1/val('R_CB_B')+1/val('R_CHOP_HYS')); FIX=5*(1+RTB/RBB); KT=(val('R_CR_B')/(val('R_CR_T')+val('R_CR_T2')+val('R_CR_B')))/(RBB/(RTB+RBB))
HYST=14.3*RTB/val('R_CHOP_HYS')
BRAKE_RC = val('C_CB') / (1/RTB + 1/RBB)
RB_=2.2
def brake(vb,cr,ib,fix=FIX,kx=KT,tau=BRAKE_RC,td=1.3e-6+.5e-6,rlim=RB_,hys=HYST):
    von=min(vb*kx,fix); v=vb; f=vb; on=False; pend=None; t=0.; dt=1e-7; pk=v; st=0.
    while t<4e-3:
        i_=ib-(v/rlim if on else 0); v+=dt*i_/cr; f+=dt*(v-f)/tau; t+=dt
        want=f>(von-(hys if on else 0))
        if want!=on:
            pend=(t+td) if pend is None else pend
            if t>=pend: on=want; pend=None
        else: pend=None
        pk=max(pk,v)
        if v>75: break
    return pk
print(f'   nominal: tracking level {KT:.4f} x battery, fixed level {FIX:.2f} V')
for vb in(42,56.4,58.8):
    for cr in(.53e-3,4.5e-3):
        print(f'   pack {vb} V, rail {cr*1e3:.2f} mF: '+', '.join(f'{ib} A back: peak {brake(vb,cr,ib):.2f} V' for ib in(5,10,20,25,27,30,60)))
print('-- B1-2: the brake with the capacitors own resistance, 25 A coming back, 2.2 ohm, resistor 5 uH')
ESRC={'PA100V220M12X17':.030,'VMML1652A221MV':.080}     # ohm each. 30 mohm: LCSC listing; 80 mohm: the old capacitor, assumed (no sheet). Datasheets not read
caps=[P[r] for r in('C_VBUS_BULK_1','C_VBUS_BULK_2','C_VBUS_BULK_3','C_PROT_BULK')]
def brk(ib,n,von=None,hys=HYST,tau=BRAKE_RC,td=1.8e-6,lr=5e-6,Rb=RB_,T=5e-3):
    if D88_FITTED:
        cases = []
        for link in (.35e-6, 20e-9):
            run(brake_circuit(ib, n == 4, von or FIX, hys, tau, td, Rb, lr, T, link_h=link))
            t, gate = vec('time'), vec('v(gate)')
            keep = [i for i, time in enumerate(t) if time > 2e-3]
            rate = sum(gate[i-1] < 2.5 <= gate[i] for i in keep) / (T - 2e-3)
            duty = sum(t[i] - t[i-1] for i in keep if gate[i] >= 2.5) / (T - 2e-3)
            peak = max(max(vec(f'v({node})')) for node in ('core', 'm00', 'm10', 'm11'))
            cases.append((rate, duty, peak, max(vec('v(brake)'))))
        rate, duty, _, _ = max(cases, key=lambda case: case[0])
        return rate, duty, max(c[2] for c in cases), max(c[3] for c in cases)
    von=von or FIX; e=ESRC[caps[0]['mpn']]/n; cel=n*220e-6*.8; cc=9.4e-6; vc=von-.3; vn=vc; f=vn; on=False; pend=None; t=ir=ton=0.; ed=0; vm=0.; dt=2e-8; t0=2e-3
    while t<T:
        iel=(vn-vc)/e; ir=max(0.,ir+dt*(((vn if on else -.6)-ir*Rb)/lr)); ibr=ir if on else 0.; vn+=dt*(ib-iel-ibr)/cc; vc+=dt*iel/cel; f+=dt*(vn-f)/tau; t+=dt
        want=f>(von-(hys if on else 0))
        if want!=on:
            pend=(t+td) if pend is None else pend
            if t>=pend: on=want; pend=None; ed+=t>t0
        else: pend=None
        if t>t0: ton+=dt*on; vm=max(vm,vn)
    return ed/2/(T-t0),ton/(T-t0),vm,vm
pkv=0; fmax=0
drive_voltage=14.3
static_current=1.2e-3+.8e-3+1.0e-3  # reference, dual comparator and driver
pullup=val('R_CHOP_PULLUP')
driver_current=0
brake_cases = []
for n,tag in((4,'main switch on'),(3,'main switch off')):
    for ib in(5,10,13.5,20,25):
        fz,d,v,local_peak=brk(ib,n); pkv=max(pkv,v) if n==4 else pkv
        f_fast, duty_fast, _, _ = brk(ib,n,tau=BRAKE_RC*(1-BRAKE_FILTER_TOL))
        fmax=max(fmax,f_fast)
        brake_cases.append((f_fast,duty_fast))
        driver_current=max(driver_current,GATE_CHARGE_C*f_fast+static_current+duty_fast*drive_voltage/pullup)
        print(f'   {tag}, {ib} A back: {fz/1e3:.1f} kHz, on {d*100:.0f} %, rail peak {v:.2f} V'
              + (f', at the brake {local_peak:.2f} V' if D88_FITTED else ''))
        if n==3: pkv2=max(globals().get('pkv2',0),v)
f3=fmax; IG=driver_current; PV=(59.5-drive_voltage)*IG
print(f'   highest brake rate {f3/1e3:.0f} kHz: chopper supply {IG*1e3:.1f} mA, heat in the supply transistor {PV:.2f} W')
ck('B1-2: rail peak, nominal parts, main switch on (V; motors trip at 60)',pkv,None,60.0)
ck('B1-2: rail peak, nominal parts, main switch off (V; motors trip at 60)',pkv2,None,60.0)
ck('B1-2: chopper supply transistor heat (W; 1.5 W at 25 C, 1.0 W allowed)',PV,None,1.0 if P['Q_VCHOP']['mpn']=='PZTA42T1G' else .2)
ck('B1-2: the chopper supply keeps its 15 V at 30 V rail: collector-to-emitter room at 30 V (V)',30-15-.7,10)
ck('J2: the same, brake resistor 5 % high (V)',brk(25,4,Rb=2.31)[2],None,60.0)
wf=[brk(25,n,von=FIXHI,tau=BRAKE_RC*(1+BRAKE_FILTER_TOL)) for n in(4,3)]
print(f'OPEN B1-2: accepted under D34, bench item: worst parts (fixed level {FIXHI:.2f} V), '
      f'25 A back: rail peak {wf[0][2]:.2f} V with the main switch on, '
      f'{wf[1][2]:.2f} V with the main switch off. The motors may trip themselves at 60 V.')
peak_rail = max(case[3] for case in wf)
if D88_FITTED:
    peak_rail = max(peak_rail, *(brk(i,n)[3] for i in (10, 13.5, 20) for n in (4, 3)))
gate_r = gate_parallel(*(val(r) for r in ('R_CHOP_G','R_CHOP_G_A','R_CHOP_G_B')))
vds, diode_reverse = brake_edges(peak_rail, gate_r)
losses = [brake_losses(peak_rail, frequency, duty, gate_r)
          for frequency, duty in brake_cases]
conduction, switching = max(losses, key=sum)
conservative = max(sum(brake_losses(peak_rail, f, d, gate_r, SWITCH_CHARGE_UPPER_C))
                   for f,d in brake_cases)
ck('Brake: 150 V chopper peak at modeled edge (V)', vds, None, .8 * BRAKE_FET_V)
ck('Brake: 150 V freewheel reverse peak (V)', diode_reverse, None, .8 * BRAKE_DIODE_V)
ck('Brake: hottest chopper case with upper switching charge (W)',conservative,None,12.5)
print(f'   hottest chopper case has {conduction:.2f} W conduction and {switching:.2f} W switching')
ck('J2: a pack at rest and full: the brake stays off (rail never moves, V)',brake(58.8,.53e-3,0),None,58.81)
ck('J2: more than the brake can take (30 A) is not held: the rail passes 60 V (this must happen)',brake(58.8,.53e-3,30),60)
print('RESULT',('all cases pass' if not bad else f'{bad} FAILED'))
sys.exit(bool(bad))
