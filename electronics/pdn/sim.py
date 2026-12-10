#!/usr/bin/env python3
"""SPICE runs for board 1 (motor power) (uses libngspice). Run: python3 sim.py  Exit 1 if a case fails.

What is modelled: battery + cable, shunt, the three main hot-swap FETs as three HYG015N10NS1TA (the datasheet model of
electronics/sim/circuits/hyg015.py, validated there against the sheet's own curves and Infineon's IPT015N10N5 model),
each behind its own gate resistor, the controller's measured delays, controlled precharge path and failed-FET pulse,
motor rail capacitors, standby load, the soft turn-on.
What is not: the commutation loop's copper inductance (a lumped 10 nH here; electronics/sim/circuits/loop_inductance.py
extracts it and sim4_turnoff.py runs the turn-off at that value), heat spreading in the board, the exact controller
silicon, avalanche (the FET voltage check stays below it).
Heat in a FET is worked out as power x time through the datasheet thermal curve, for ONE FET taking all of it."""
import ctypes as C, csv, json, math, os, re, sys, itertools
from pisi_ratings import (BRAKE_DIODE_V, BRAKE_FET_V, BRAKE_FILTER_TOL, BRAKE_RATE_MAX_HZ, GATE_CHARGE_C,
                          SWITCH_CHARGE_UPPER_C, brake_edges, brake_losses, timer_bounds)
from soft_power import (ACTUATOR_IDLE_A, ARM_LIMIT_S, FAILED_FET_TRANSIENT_S,
                        failed_fet_pulse, fault_timer_s, power_limits, regulated_current, short_limits)
from soft_power_round2 import START_DELAY_S
from rail5 import LO5, HI5   # +5V_PRI band on the stability basis with the LM5017 ripple offset (Neon pin review R3)
import distributed_ripple as d88
from distributed_brake import circuit as brake_circuit
from hand_fit import listed as hand_listed, fitted
HERE=os.path.dirname(os.path.abspath(__file__))
P={p['ref']:p for p in csv.DictReader(open(f'{HERE}/parts.csv'))}
HAND=hand_listed(HERE)   # parts the owner solders (HAND-FIT.md): populate 0, but on the board
_BK=f'{HERE}/breakout/parts.csv'; CB_=660e-6+((220e-6*sum(p['ref']=='C_BRK_BULK' for p in csv.DictReader(open(_BK))) if os.path.exists(_BK) else 0.))   # core 3 x 220 uF; D54: the breakout's far-end 220 uF also charges at start
D88_FITTED = 'L_BRAKE_FEED' in P
if D88_FITTED:
    CB_ = d88.BOARD_NOMINAL
def val(r):
    m=re.match(r'([\d.]+)\s*(p|n|u|m|k|M)?',P[r]['value'].replace('ohm','')); return float(m[1])*{'p':1e-12,'n':1e-9,'u':1e-6,'m':1e-3,'k':1e3,'M':1e6,None:1}[m[2]]+sum(val(r_) for r_ in LEGS.get(r,()) if r_ in P)
LEGS={'R_CHOP_HYS':('R_CHOP_HYS_2',),'C_CB':('C_CB_2',)}   # P54: legs of two parts, values add (series R, parallel C)
TVS_RT={'5.0SMDJ60CA':.447,'SMDJ60CA':.745}[P['D_TVS_IN_1']['mpn']]   # ohm each, as verify.py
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
# P58: the controller's sense pins sit behind an RC on each Kelvin line (R_HS_KP / R_HS_KN, C_HS_KP / C_HS_KN). The short
# comparator then sees the shunt voltage through that lag (slowest: resistor +1 %, capacitor +10 % with no DC-bias loss), and
# the line resistors shift the trip by R_K (I(R_SET) + I(ISCP) - I(CS-)) [TPS4811 section 6.5: I(ISCP) 13.7-17.6 uA,
# I(CS-) 160-200 uA]; at the latest trip I(R_SET) = V_SNS / R_SET.
RTK=.01+100e-6*65+.01+.01   # 1 % thick film on the stability basis (P59, 2026-12-09; verify.py RTK has the sources)
RK=val('R_HS_KP'); TAU_K=RK*(1+RTK)*val('C_HS_KP')*1.1
def isc_latest():
    i0=17.6e-6*(RISCP*(1+RTK)+464)/(RS*.99*.988)
    return i0+RK*(1+RTK)*(i0*RS*1.01/(RSET*(1-RTK))+17.6e-6-160e-6)/(RS*.99*.988)
def sensed(t,i,tau=TAU_K):
    y=[i[0]]
    for j in range(1,len(t)):
        a=math.exp(-(t[j]-t[j-1])/tau); y.append(a*y[-1]+(1-a)*i[j])
    return y
VB=[30,42,58.8]
sense_network = tuple(val(r) for r in ('R_PCH_CS','R_PCH_SENSE_TOP','R_PCH_SENSE'))
RP = sense_network[0]
i_lo, i_nom, i_hi = regulated_current(*sense_network)
RG=val("R_HS_G1")
sys.path.insert(0, os.path.join(HERE, '..', 'sim', 'circuits'))
import hyg015   # three HYG015N10NS1TA, each as its datasheet model (replaces a lumped level-1 switch, Vto 3 V, Kp 150, a 2 ohm + 1 nF snubber that the board does not have)
HS_FET=hyg015.subckt('HYG','fig5')
# C_PROT_DAMP: 330 uF 100 V electrolytic on VBAT_AUX behind F_AUX (about 4 mohm and 10 nH more), damping the input ring.
# Its lowest capacitance and the cold ESR are the least damping: -20 % and 0.45 ohm at -25 C (0.11 ohm max at 20 C,
# 100 kHz by the Aishi RE sheet; about 3x when cold, an estimate). The diode model DX is D_VBUS_NEG, MBRB30150CT: Is is
# 9x lower than for the MBRB30100CT fitted before, so the forward drop is 60 mV higher (0.93 V against 0.87 V at 15 A).
CE_DAMP = .8*val('C_PROT_DAMP') if 'C_PROT_DAMP' in P and fitted(P['C_PROT_DAMP'],HAND) else 1e-12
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
BTV c 0 I={{V(c)>81.1 ? (V(c)-81.1)/{TVS_RT/2:.4f} : 0}}
RSH c d0 {RS}
LSH d0 d 10n IC=0
RLSH d0 d 5
{HS_FET}
X1 d g1 s HYG
X2 d g2 s HYG
X3 d g3 s HYG
{g}
RPD gx g 1.34
RG1 g g1 {RG}
RG2 g g2 {RG}
RG3 g g3 {RG}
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
    ISC=isc_latest()      # latest possible trip level
    t,c,d0,d,s_,g=power(vb,Rb,Lb,'short',rs,150e-6,lsh=ls,hold=100,i0=100)
    i=[(a-b)/RS for a,b in zip(c,d0)]; isn=sensed(t,i)
    k=next((j for j in range(len(t)) if t[j]>20e-6 and isn[j]>ISC),None)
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
# P59: RUN_B releases when VBAT_PROT - VBUS_MOTOR falls under the Q_PR stage's level. Band over -40..85 C, 26-58.8 V packs,
# gain and VBE corners, resistors on the stability basis, R_PR_E 82k (2026-12-09): closed form 2.19-3.48 V, ngspice
# 2.13-3.06 V (sim/circuits/revb/REPORT.md); the hand-off below takes 2.13 V (latest) and 3.48 V (largest step). Rev A's slowest hand-off at 58.8 V was 3.0 V below the pack.
DVR=(2.13,3.48)
CWMIN=.7; IBS=50e-9 if all(P[u]['mpn']=='LM2903BIDR' for u in('U_CMP_MID','U_CMP_A','U_CMP_B','U_CMP_C')) else 400e-9   # one capacitor minimum (-30 %), input current out of each comparator pin (same numbers as verify.py)
_rt=lambda r: (.001+25e-6*65+.005+.005) if '0.1%' in P[r]['value'] else RTK   # stability basis per part (P59)
def winT(kc,v5,ib,vio,sd,st,su,sl): rd,rt,ru,rl=(val(r)*(1+s_*_rt(r)) for r,s_ in (('R_CW_DIS',sd),('R_CW_T',st),('R_WTH_T',su),('R_WTH_B',sl))); k=rl/(ru+rl); return rd*val('C_WIN')*kc*math.log((v5+ib*rt)/(k*v5+ib*ru*k+vio-ib*rd))   # rev B, 555 form: Q_ARM grounds CW_SW and C_WIN falls through R_CW_DIS alone from v5 + ib(rd+rt) toward ib rd; the threshold k v5 is a divider of the same rail
win=[f(winT(kc,v5,ib,vio,*s_) for v5 in (LO5,HI5) for ib in (0,IBS) for vio in (-.004,.004) for s_ in itertools.product((-1,1),repeat=4)) for f,kc in ((min,CWMIN),(max,1.2))]   # capacitor -30/+20 % (tolerance, bias, heat), every resistor on its stability basis, rail LO5-HI5 (rail5.py), LM2903B 4 mV and 0-50 nA
tmin,tmax=min(win),max(win); print(f'   ready {DVR[0]:.2f} to {DVR[1]:.2f} V below the battery; window {tmin*1e3:.0f}..{tmax*1e3:.0f} ms')
# D77 uses two identical breakouts. The protected-input capacitor is upstream
# of the precharge switch. Motor capacitance and standby draw are bench bounds.
with open(f'{HERE}/breakout6/parts.csv') as breakout_file:
    breakout_bulk = next(p for p in csv.DictReader(breakout_file)
                         if p['ref'] == 'C_BRK_BULK' and p['populate'] == '1')
motor_cap = 4e-3
board_bulk = sum(val(r) for r, p in P.items()
                 if r.startswith('C_VBUS_BULK_') and fitted(p, HAND))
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
.tran 50u {ARM_LIMIT_S+.05} UIC
.end""")
    time, voltage = vec('time'), vec('v(s)')
    ready = pack - DVR[0]
    return START_DELAY_S + next((t for t,v in zip(time,voltage) if v >= ready), math.inf)

# Rev B: the slowest ramp under the TPS2490's power limit at its -32 % corner (soft_power.ramp_limited); pcharge()
# above keeps the constant-current model for the fast side and the switch-on step
from soft_power import sense_corner, ramp_limited
_cs = sense_corner('slow', val('R_PCH_CS'), val('R_PCH_SENSE_TOP'), val('R_PCH_SENSE'), val('R_PCH_PROG'))
slow = max(ramp_limited(vb, cap_max, ACTUATOR_IDLE_A, _cs, DVR[0]) for vb in VB)
ck(f'D85: slowest regulated precharge including gate delay (s; our arm allowance {ARM_LIMIT_S} s)',slow,None,min(ARM_LIMIT_S,tmin))
ck('largest voltage step at switch-on (V)',DVR[1],None,6)
print('-- switch-on step: does the overcurrent trip see it? (latest, highest trip level for a real fault is checked above; here the lowest)')
ISCmin=13.7e-6*(RISCP*(1-RTK)+464)/(RS*1.01*1.012)
IOCmin=(11.9*RSET/RIW*(1-_rt('R_HS_SET'))/(1+_rt('R_HS_IWRN'))-.002)/(RS*1.01*1.012)
timer_refs = [r for r in P if r == 'C_HS_TMR' or r.startswith('C_HS_TMR_')]
tOC = timer_bounds(sum(val(r) for r in timer_refs), val('R_HS_TMR'))[0]
print(f'   lowest short trip {ISCmin:.0f} A; lowest overcurrent trip {IOCmin:.0f} A lasting {tOC*1e3:.2f} ms')
pk=0; dur=0; bad_c=None; ok_r=[]
for vb,cb,Rb,(er_,ec_) in itertools.product(VB,(.4e-3,cap_max),(.02,.06),((.02,.03),(.005,.015))):     # second pair: half the listed capacitor resistance (C4). 15 nH inside each leaded capacitor (estimate)
    st=DVR[1]
    t,c,d0,d,s_,g=power(vb,Rb,1e-6,'on',1,4e-3,tstep='1u',cbus=cb,vbus0=vb-st,start_on=False,hold=.48,esr=er_,ecb=ec_,esl=15e-9)
    i=[(x-y)/RS for x,y in zip(c,d0)]; w=[j for j in range(len(t)) if t[j]>20e-6]; m=max(i[j] for j in w); over=sum(t[j]-t[j-1] for j in w[1:] if i[j]>IOCmin)
    pk=max(pk,m); dur=max(dur,over)
    if m>ISCmin or over>tOC: ok_r.append((vb,cb,Rb,er_,round(m),over))
ck('largest switch-on current (A) vs lowest short trip',pk,None,ISCmin); ck('longest time above the lowest overcurrent level (s)',dur,None,tOC)
for o in ok_r: print('      would trip and refuse to start (safe):',o)
print('-- precharge into a short and protection against a shorted Q_PCH')
pack_max = 58.8
normal_hot, hot_margin, edge_time = power_limits(i_hi, RP, cap_max)
fault_short, fault_long = fault_timer_s(val('C_PCH_TIMER')+val('C_PCH_TIMER_2'))
short_time = min(tmax, fault_long)   # the arm window or the TPS2490 fault timer ends a stalled ramp
short_margin, short_hot, short_joules = short_limits(i_hi, short_time)
print(f'   shorted rail: {i_hi:.2f} A for up to {short_time:.2f} s, {short_joules:.0f} J in Q_PCH per try; '
      f'fault timer {fault_short:.2f} to {fault_long:.2f} s')
ck('D85: normal high-current edge duration (s)', edge_time, None, .010)
ck('D85: shortest TPS2490 fault time over the slowest regulated precharge (x)', fault_short/slow, 1.2)
ck('D2, D85: shorted rail, hot DC SOA margin for the whole window (x)', short_margin, 1.15)
ck('D85: normal precharge junction upper bound (C)',normal_hot,None,150)
ck('D2, D85: shorted-rail junction upper bound (C)',short_hot,None,150)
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
ISC=isc_latest(); isn=sensed(tt,i); k=next((j for j in range(len(tt)) if tt[j]>20e-6 and isn[j]>ISC),None); flagged=k is not None
ck('short at turn-on reaches the trip level (1 = yes)',float(flagged),1)
if flagged:
    t,c,d0,d,s_,g=power(58.8,.015,.5e-6,'short',.002,60e-6,lsh=50e-9,start_on=False,vbus0=0,tsh='1u',trip=tt[k]+1.6e-6)
    i=[(x-y)/RS for x,y in zip(c,d0)]; w=[j for j in range(len(t)) if t[j]>19e-6]
    ck('FET heat, short at turn-on (K)',rise([t[j] for j in w],[max(0,(d[j]-s_[j])*i[j]) for j in w]),None,57)
print('-- start/stop logic, built from the real netlist.csv (R, C, diodes, comparators, transistors, E-stop and arm contacts)')
NL={}
for x in csv.DictReader(open(f'{HERE}/netlist.csv')): NL.setdefault(x['ref'],{})[x['pad']]=x['net']
def logic(vb,arm,estop,bus,fault,tstop,k=1.0,off=0.0,mid='auto',v5=5.1,vcw0=5.0,sag=None,link='0 5 99 5',cells='auto',kd=1.0,vz=15,extra='',p0='0 0 99 0',p4=None,button=None,lock='0 0 99 0',kuv=1.0):
    if cells=='auto': cells=int(vb>=50)   # cells=1: identity wire open (14S rules). 0: the adapter ties it to battery -
    if mid=='auto': mid=None if vb>=50 else 1.0   # above 50 V the battery is 14S: two wires
    """arm/estop/bus/fault: PWL text. bus is the motor-rail voltage; fault>0 pulls FAULT_N like an over-current trip."""
    nm=lambda n:'0' if n=='PWR_GND' else {'+5V_PRI':'v5','VBAT_PROT':'vb','BAT_MID_IN':'vm','VBUS_MOTOR':'vbus'}.get(n,n.lower())
    L=['logic','VB vb 0 '+(f'PWL({sag})' if sag else str(vb)),(f'EM vmx 0 vb 0 {.5*mid}\nRMW vmx vm 1k' if mid is not None else 'RMX vm 0 1e9'),f'VBUS vbus 0 PWL({bus})',f'VARM arm 0 PWL({arm})',f'VES es 0 PWL({estop})',f'VFL fl 0 PWL({fault})',
       f'VLK lk 0 PWL({link})','BLINK estop_loop_a estop_loop_l I=V(estop_loop_a,estop_loop_l)*(V(lk)>2.5?20:1e-9)',('BIDX bat_id 0 I=V(bat_id)*(time<9?0.1:1e-9)' if cells=='lost' else f'RIDX bat_id 0 {1e9 if cells else 10}'),'.model D4 D(Is=4n N=1.8 Rs=1)',''+f'.model DZ D(Is=1e-12 BV={vz} IBV=5m)','BARM estop_loop_l arm_loop_b I=V(estop_loop_l,arm_loop_b)*(V(arm)>2.5?20:1e-9)',
       'BARMO arm_loop_b 0 I=V(arm_loop_b)*(V(arm)>2.5?0:20)','BES arm_loop_b loop_sense I=V(arm_loop_b,loop_sense)*(V(es)>2.5?20:1e-9)','BFL fault_n 0 I=V(fault_n)*(V(fl)>2.5?0.01:0)']
    if p0 is not None:  # None keeps P0 high-impedance as at expander reset.
        L.extend([f'VP0OUT p0_out 0 PWL({p0})', 'RP0OUT pdn_soft_disarm_gate p0_out 25'])
    if p4 is not None:
        L.append(f'VP4OUT pc_off 0 PWL({p4})')
    aux_control = ('Q_PCOFF','Q_PCOFF_BLK','R_PCOFF_S','R_PCOFF_PD','R_AUX_EN','D_AUX_OFF') if p4 is not None or button is not None else ()
    master_feed = ()
    if button is None:
        L.extend([f'VMS master_src 0 {min(15,vb)}', f'V5 v5 0 {v5}'])
        L.append('VSYS sys_pwr_en 0 10')   # master on: also gates Q_TOPG, the op amp supply switch (P62)
        if p4 is not None:
            L.append('RAUXLOAD aux_en 0 1MEG')
    else:
        master_feed = ('R_MSTR', 'D_MSTR', 'R_SYS_EN_PD', 'R_LED_MB')
        contact = nm(NL['J_MASTER_PWR']['1'])          # D104 GH-3: 1 contact, 2 lamp, 3 ground
        service = nm(NL['SW_ONBOARD_MASTER_PWR']['2'])
        L.extend([f'VBUTTON button 0 PWL({button})', f'VLOCK lock 0 PWL({lock})',
                  f'BBUTTON {contact} 0 I=V({contact})*(10+10*tanh(8*(V(button)-2.5))+1e-10)',
                  f'BLOCK {service} 0 I=V({service})*(10+10*tanh(9*(V(lock)-2.5))+1e-10)',
                  'BREG reg 0 V=2.55*(1+tanh(30*(V(sys_pwr_en)-1.225)))',
                  'BREGOUT reg v5 I=max(V(reg,v5),0)', 'RREGLOAD v5 0 330',
                  'CGSH off_hold_gate master_src 60p', 'CDSH sys_pwr_en master_src 20p',
                  'CZMASTER master_src 0 100p', 'CREG v5 0 44u', 'DLED_BASE led_m_b 0 D4', 'RAUXLOAD aux_en 0 48k'])
    for r,p in P.items():
        c=NL.get(r,{}); u=[nm(c.get(str(a),'')) for a in range(1,9)]
        use=p['subsystem']=='SEQ' and r not in('C_CMP_MID','C_CMP_A') or r in ('R_DONE_T','R_DONE_B','R_DONE_PU','Q_DONE_SNS','R_SOFT_DISARM_PU','Q_SOFT_DISARM') or r in aux_control or r in master_feed or (button is not None and ('_OFF_' in r or '_BTN_' in r))
        if not use or not fitted(p,HAND): continue
        if r[0]=='R': L.append(f'{r} {u[0]} {u[1]} {val(r)*(k if r=="R_CW_DIS" else 1)}')   # k also scales C_WIN; kd scales C_WIN alone
        elif r[0]=='C' and r!='C_CMP_MID' and r!='C_CMP_A': L.append(f'{r} {u[0]} {u[1]} {val(r)*(k*kd if r=="C_WIN" else kuv if r=="C_UV_FILT" else 1)}'+(f' IC={vcw0}' if r=='C_WIN' else ''))
        elif r in('D_SET','D_CLR','D_AUX_OFF'): L.append(f'{r} {u[1]} {u[0]} D4')
        elif r in('D_LOOP','D_IDZ','D_MSTR'): L.append(f'{r} {u[1]} {u[0]} DZ')
        elif r=='D_OFF_OR':
            L.extend([f'DMASTER_GATE {u[2]} {u[0]} D4', f'DTIMED_GATE {u[2]} {u[1]} D4'])
        elif r in('D_OFF_EDGE','D_OFF_HELD'): L.append(f'{r} {u[1]} {u[0]} D4')
        elif r=='Q_OFF_HOLD' and p['mpn']=='MMBT5401':
            # PNP: collector, base, emitter. BF 48 is the 1 mA minimum (80) at -40 C (about 0.6x).
            L.extend([f'Q{r} {u[2]} {u[0]} {u[1]} QHOLD', '.model QHOLD PNP(IS=2e-14 BF=48 VAF=100 BR=4 RB=20 RC=2 CJE=25p CJC=6p TF=1n)'])
        elif p['mpn'] in ('MMBT5401','MMBT5551') and r!='Q_OFF_HOLD':
            # P59 sense transistors: pads 1 B, 2 E, 3 C. Gummel-Poon at the datasheet's lowest gain (hFE 50/80 at 1 mA) cold
            L.extend([f'Q{r} {u[2]} {u[0]} {u[1]} {"QSP" if p["mpn"]=="MMBT5401" else "QSN"}',
                      '.model QSP PNP(IS=1e-14 BF=30 VAF=100 BR=4 CJE=25p CJC=6p TF=1n)','.model QSN NPN(IS=1e-14 BF=48 VAF=100 BR=4 CJE=20p CJC=4p TF=1n)'])
        elif p['mpn']=='1N4148W' and r.startswith('D_'): L.append(f'{r} {u[1]} {u[0]} D4')
        elif r=='Q_OFF_HOLD':
            L.append(f'B{r} {u[1]} {u[2]} I=V({u[1]},{u[2]})*.1*(.5-.5*tanh(20*(V({u[0]},{u[1]})+2)))')
        elif r=='U_BTN_RESET':
            # TS5A3167 NC channel connects COM to NC when its control is low.
            L.append(f'BRESET {u[0]} {u[1]} I=V({u[0]},{u[1]})*'
                     f'(V(v5)>1.65 && V({u[3]})<0.5*V(v5)?0.83:1e-11)')
        elif p['mpn']=='LBSS84LT1G':
            # P62 upper-pack switch, pads 1 G, 2 S, 3 D: square law from a 1.4 V threshold (LBSS84LT1G 0.8-2.0 V)
            L.append(f'B{r} {u[1]} {u[2]} I=2e-3*pow(max(V({u[1]},{u[0]})-1.4,0),2)+1e-9*V({u[1]},{u[2]})')
        elif r=='U_TOP':
            # P62 LM358B half 1 as a high-gain amplifier within its output range (0 to V+ - 1.5 V); half 2 is tied off
            # gain 1e3 with a 1 ms pole (1 MHz product, as the LM358B's 1.2 MHz typical) for a stable transient
            L.extend([f'BU_TOP top_oi 0 V=max(0,min(V({u[7]})-1.5,1e3*(V({u[2]})-V({u[1]}))))',f'RU_TOP top_oi {u[0]} 10k',f'CU_TOP {u[0]} 0 100n',f'CU_TOPX {u[1]} 0 100p'])
        elif p['mpn']=='BZT52C33': L.extend([f'{r} {u[1]} {u[0]} DZ33','.model DZ33 D(Is=1e-12 BV=33 IBV=1m)'])
        elif r in ('Q_OV_14S', 'Q_OFF_SENSE', 'Q_LWEAK') and p['mpn'].startswith('2N7002DW'):
            for k_, (g_,d_,s_) in enumerate(((u[1],u[5],u[0]),(u[4],u[2],u[3])), 1):
                if d_ == s_: continue
                L.append(f'B{r}{k_} {d_} {s_} I=V({d_},{s_})*0.2*(0.5+0.5*tanh(20*(V({g_},{s_})-1.8)))')
            if r=='Q_LWEAK': L.extend([f'RLW {u[0]} 0 1G',f'CLW {u[0]} 0 20p'])   # the halves' leakage and capacitance: LW_MID floats with both off
        elif r[:2]=='Q_': L.append(f'B{r} {u[2]} {u[1]} I=V({u[2]},{u[1]})*0.2*(0.5+0.5*tanh(20*(V({u[0]},{u[1]})-1.8)))')   # 2N7002 as a 5 ohm switch at 1.8 V
        elif r.startswith('U_CMP') or r == 'U_OFF_CMP':
            for o,n,p_,z in ((1,2,3,'a'),(7,6,5,'b')):
                O,M,Pp=u[o-1],u[n-1],u[p_-1]; L.append(f'B{r}{z} {O} 0 I=V({O})*0.02*(0.5-0.5*tanh(2000*(V({Pp},{M})+{off})))*(V(v5)>1.5?1:0)'+f'\nI{r}{z}m 0 {M} {IBS}\nI{r}{z}p 0 {Pp} {IBS}')
        elif r=='U_REF': L.append(f'BREF {u[4]} 0 V=min(2.5,max(V({u[3]})-0.05,0))')   # P62 REF3425: series reference on +5V_PRI, 50 mV dropout (ours)
        else: 
            if r[:2] not in('SW','J_'): print('   not modelled:',r)
    L+=([extra] if extra else [])+['.options reltol=5e-3 method=gear',f'.tran 200u {tstop} UIC','.end']; run('\n'.join(L)); t=vec('time'); return t,vec('v(done)'),vec('v(win)'),vec('v(fault_n)'),vec('v(latch_x)')
at=lambda t,v,x:v[min(range(len(t)),key=lambda j:abs(t[j]-x))]
print('-- D85: reset inhibit and precharge failure')
arm_request = '0 0 7.99 0 8 5 12 5'
for fault_name, rail in (('discharged rail', '0 0 10 0'),
                         ('rail already live', '0 58 10 58')):
    t,dn,wi,fa,_=logic(58.8,arm_request,'0 5 10 5',rail,'0 0 10 0',9,p0=None)
    ck(f'D85: expander at reset, {fault_name}: FAULT_N (V)',max(fa),None,.8)
    ck(f'D85: expander at reset, {fault_name}: WIN (V)',max(wi),None,.8)
    ck(f'D85: expander at reset, {fault_name}: DONE (V)',max(dn),None,.8)
t,dn,wi,fa,_=logic(58.8,arm_request,'0 5 10 5','0 0 10 0','0 0 10 0',8+tmax+.6)
# C_UV_FILT starts empty, so FAULT_N releases once the filtered battery view passes the cutoff: tau x ln(Vnode/(Vnode-Vth)),
# about 0.03-0.07 s here. The window then runs from that release. 0.5 s is ours: an arm a person waits for.
trel=next((x for x,v in zip(t,fa) if x>8 and v>3.5),99)
ck('D85: granted arm and open precharge path: FAULT_N releases after the UV filter charges (s after arm)',trel-8,0,.5)
ck('D85: granted arm and open precharge path: WIN starts (V)',at(t,wi,trel+.02),2.5)
ck('D85: open precharge path: WIN times out (V)',at(t,wi,trel+tmax+.03),None,.8)
ck('D85: open precharge path: DONE stays low (V)',max(dn),None,.8)

# Starting with the battery attached, close the real ground contact for 200 ms.
start_press = '0 0 .199 0 .200 5 .399 5 .400 0'
running_rail = '0 0 8 0 8.03 57 50 57'
closed_loop = '0 5 50 5'
no_fault = '0 0 50 0'
t,dn,_,_,_=logic(58.8,arm_request,closed_loop,running_rail,no_fault,9,button=start_press,
                  p0='0 0 8.4 0 8.401 5 10 5',p4='0 0 8.2 0 8.201 5 10 5')
aux=vec('v(aux_en)')
ck('D91: P4 cannot interrupt an armed motor (AUX_EN V)',at(t,aux,8.3),1.30)
ck('D91: P0 opens the hot-swap (DONE V)',at(t,dn,8.41),None,.8)
ck('D91: P4 clears the latch after disarm (AUX_EN V)',at(t,aux,8.45),None,.3)
presses = (start_press + ' 9.999 0 10 5 10.179 5 10.18 0'
           ' 11.999 0 12 5 20.299 5 20.3 0 21 0 21.001 5 21.2 5 21.201 0')
t,dn,_,_,_=logic(58.8,arm_request,closed_loop,running_rail,no_fault,22,button=presses)
aux,sys_en,p6=[vec(f'v({n})') for n in ('aux_en','sys_pwr_en','button_pressed')]
ck('D91: battery attached with button released (SYS V)',at(t,sys_en,.15),None,.3)
ck('D91: starting press enables both supplies (SYS V)',at(t,sys_en,.28),3.)
ck('D91: startup release leaves the latch set (AUX_EN V)',at(t,aux,1),1.30)
ck('D91: supervisor sees the short press (P6 V)',at(t,p6,10.16),3.5)
ck('D91: supervisor sees release (P6 V)',at(t,p6,10.2),None,.8)
ck('D91: a short press alone leaves the motor armed (DONE V)',at(t,dn,11),2)
cut=next((x for x,y in zip(t,sys_en) if x>12.05 and y<.3),math.inf)
ck('D91: long press cuts the enable without software (s; owner accepted 8.46)',cut-12,4,8.46)
ck('D91: continued hold leaves AUX off (V)',at(t,aux,20),None,.3)
ck('D91: release after forced shutdown leaves SYS off (V)',at(t,sys_en,20.8),None,.3)
ck('D91: a fresh press restarts after a forced shutdown (AUX_EN V)',at(t,aux,21.6),1.30)
# The same start and long press at a flat 10S pack (30 V): the PNP hold switch has the least base drive here.
t,dn,_,_,_=logic(30,arm_request,closed_loop,running_rail,no_fault,22,button=presses)
aux,sys_en=[vec(f'v({n})') for n in ('aux_en','sys_pwr_en')]
ck('D91: 30 V pack, starting press enables both supplies (SYS V)',at(t,sys_en,.28),3.)
ck('D91: 30 V pack, startup release leaves the latch set (AUX_EN V)',at(t,aux,1),1.30)
cut=next((x for x,y in zip(t,sys_en) if x>12.05 and y<.3),math.inf)
ck('D91: 30 V pack, long press cuts the enable without software (s)',cut-12,4,8.46)
lock='0 0 9.999 0 10 5 11.599 5 11.60 0'
second_press=start_press+' 10.4 0 10.401 5 10.8 5 10.801 0'
t,dn,_,_,_=logic(58.8,arm_request,closed_loop,running_rail,no_fault,12,
                 button=second_press,lock=lock)
aux=vec('v(aux_en)')
ck('D91: service OFF blocks the button and release of lock leaves AUX off (V)',
   max(v for x,v in zip(t,aux) if x>10.1),None,.30)
interrupted = '0 5 10.049 5 10.05 0 50 0'
for name, estop_state, link_state in (('E-stop',interrupted,closed_loop),
                                      ('link loop',closed_loop,interrupted)):
    t,dn,_,_,_=logic(58.8,arm_request,estop_state,running_rail,no_fault,10.2,
                      link=link_state,button=start_press)
    ck(f'D91: {name} opens the motor immediately (DONE V)',at(t,dn,10.07),None,.8)
LV=[33,42,58.8]   # 58.8 V is a full 14S pack; it must always start (D34)
for vb in LV:
    for off in (-.009,0,.009):
        W=.12*vb    # battery present, rail rises to 97 %
        rise_=f'0 0 8 0 8.03 {.97*vb} 20 {.97*vb}'
        t,dn,wi,fa,lx=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',rise_,'0 0 20 0',12,off=off)
        ck(f'{vb} V off {off}: before arming DONE (V) is low',at(t,dn,7.9),None,.8); ck(f'{vb} V off {off}: after a normal start DONE (V)',at(t,dn,11),2.0,20)
        t,dn,wi,fa,lx=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',f'0 0 8 0 8.03 {.5*vb} 20 {.5*vb}','0 0 20 0',12,off=off)
        ck(f'{vb} V off {off}: rail stuck at half: DONE stays low',max(dn[j] for j in range(len(t)) if t[j]>7.5),None,.8); ck(f'{vb} V off {off}: and precharge has stopped (WIN V)',at(t,wi,8+tmax+.03),None,.8)
        t,dn,wi,fa,lx=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 10 5 10.001 0 20 0',rise_,'0 0 20 0',12,off=off)
        ck(f'{vb} V off {off}:   was on just before',at(t,dn,9.9),2.0,20); ck(f'{vb} V off {off}: E-stop opened at 10 s: DONE low 20 ms later',at(t,dn,10.02),None,.8)
        t,dn,wi,fa,lx=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 10 5 10.001 0 10.5 0 10.501 5 20 5',rise_,'0 0 20 0',12,off=off)
        ck(f'{vb} V off {off}:   was on just before',at(t,dn,9.9),2.0,20); ck(f'{vb} V off {off}: E-stop closed again WITHOUT disarming: DONE stays low',max(dn[j] for j in range(len(t)) if t[j]>10.1),None,.8)
        t,dn,wi,fa,lx=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',rise_,'0 0 10 0 10.0001 5 10.001 5 10.0011 0 20 0',12,off=off)
        ck(f'{vb} V off {off}:   was on just before',at(t,dn,9.9),2.0,20); ck(f'{vb} V off {off}: 1 ms over-current pulse latches off (DONE max after)',max(dn[j] for j in range(len(t)) if t[j]>10.1),None,.8)
        t,dn,wi,fa,lx=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',rise_,'0 0 20 0',12,off=off)
        ck(f'{vb} V off {off}: after start, DONE (V) must not exceed the switch chip limit of 20',max(dn),None,20)
for vb in LV:
    rise_=f'0 0 8 0 8.03 {.97*vb} 20 {.97*vb}'; half=f'0 0 8 0 8.03 {.5*vb} 20 {.5*vb}'
    for v5 in (LO5,HI5):
        t,dn,wi,fa,lx=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',half,'0 0 20 0',9,v5=v5); tr=next((x for x,v in zip(t,fa) if x>8 and v>3.5),99); ck(f'{vb} V, 5 V rail {v5}: WIN level while precharging, 20 ms after FAULT_N releases (V; switch chip needs 2.0)',at(t,wi,tr+.02),2.0*1.25)
    for wait,v0 in ((20,5.1*(1-math.exp(-2))),(40,5.1*(1-math.exp(-4)))):     # capacitor voltage after that wait from empty
        t,dn,wi,fa,lx=logic(vb,'0 0 0.02 0 0.03 5 20 5','0 5 20 5',half,'0 0 20 0',1.5,vcw0=v0); w=sum(t[j]-t[j-1] for j in range(1,len(t)) if wi[j]>1.0); print(f'   {vb} V: armed {wait} s after power-on, precharge window {w*1e3:.0f} ms ({slow*1e3:.1f} ms needed with 4 mF of motors)')
t,dn,*_=logic(36,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 35 9 35 9.5 29.2 20 29.2','0 0 20 0',12,sag='0 36 9 36 9.5 30 20 30'); ck('started at 36 V, battery sags to 30 V: was on',at(t,dn,8.9),2.0,20); ck('   and stays on at 30 V',at(t,dn,11.5),2.0,20)
t,dn,*_=logic(36,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 35 9 35 9.5 24 20 24','0 0 20 0',12,sag='0 36 9 36 9.5 24.9 20 24.9'); ck('started at 36 V, battery sags to 24.9 V: was on',at(t,dn,8.9),2.0,20); ck('   and turns off',at(t,dn,11.5),None,.8)
# C_UV_FILT (4.7 uF 25 V X5R 0805 on HS_UVLO_NODE, at 2-4.4 V): 2.7-5.2 uF effective over tolerance (+-10 %),
# temperature (-15 %), ageing (-5 %) and DC bias (0.8-1.0, ours; CHANGES.md), kuv 0.58-1.1 of nominal; with a 10S pack
# (7.52 kohm) 20.5-39 ms. A short sag must not cut the motors at the smallest value; a pack that stays low must still
# cut them at the largest. The cutoff sits near 25.4 V here (nominal parts, P62); both steps go to 23 V, 10 % under it as
# before P62 (26 V against 28.8 V): nearer the threshold the filter's approach is slower than 0.1 s by construction.
t,dn,*_=logic(36,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 35 9 35 9.0001 22 9.02 22 9.0201 35 20 35','0 0 20 0',12,sag='0 36 9 36 9.0001 23 9.02 23 9.0201 36 20 36',kuv=.58)
ck('UV filter: 20 ms sag from 36 V to 23 V, smallest C_UV_FILT: motors stay on (DONE V)',min(dn[j] for j in range(len(t)) if 8.9<t[j]<11.5),2.0,20)
t,dn,*_=logic(36,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 35 9 35 9.0001 22 20 22','0 0 20 0',12,sag='0 36 9 36 9.0001 23 20 23',kuv=1.1)
ck('UV filter: pack steps to 23 V and stays, largest C_UV_FILT: motors off within 0.1 s (DONE V)',at(t,dn,9.1),None,.8)
# The filter holds FAULT_N released for 5-15 ms after the loop opens; the E-stop must still cut DONE at once and latch.
t,dn,*_=logic(42,'0 0 7.99 0 8 5 20 5','0 5 10 5 10.0001 0 10.001 0 10.0011 5 20 5','0 0 8 0 8.03 40.7 20 40.7','0 0 20 0',10.5,kuv=1.1)
ck('UV filter, largest C_UV_FILT: E-stop open for 1 ms cuts DONE at once (V at 0.5 ms)',at(t,dn,10.0006),None,.8)
ck('UV filter, largest C_UV_FILT: and stays latched off after it closes (DONE V)',max(dn[j] for j in range(len(t)) if t[j]>10.01),None,.8)
t,dn,*_=logic(30,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 29.1 20 29.1','0 0 20 0',12); print('   a fresh start at 30 V is',('accepted' if at(t,dn,11)>2 else 'refused (by design: the start level is above the stay-on level)'))
t,dn,*_=logic(25,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 24 20 24','0 0 20 0',12); ck('25 V battery (below cutoff): DONE stays low',max(dn[j] for j in range(len(t)) if t[j]>7.5),None,.8)
t,dn,*_=logic(66,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 64 20 64','0 0 20 0',12); ck('66 V battery (above over-voltage): DONE stays low',max(dn[j] for j in range(len(t)) if t[j]>7.5),None,.8)
print('-- link to board 2: unplugged, shorted (5 V dies), and 5 V shorted to the loop')
for vb in LV:
    rise_=f'0 0 8 0 8.03 {.97*vb} 20 {.97*vb}'; run_=('0 0 7.99 0 8 5 20 5','0 5 20 5',rise_,'0 0 20 0',12)
    t,dn,*_=logic(vb,*run_,link='0 5 10 5 10.001 0 20 0'); ck(f'{vb} V: was on before the link is pulled',at(t,dn,9.9),2.0,20); ck(f'{vb} V: link pulled at 10 s: DONE low 20 ms later',at(t,dn,10.02),None,.8)
    t,dn,*_=logic(vb,*run_,v5='PWL(0 5.1 10 5.1 10.01 0 20 0)'); ck(f'{vb} V: was on before the 5 V rail dies',at(t,dn,9.9),2.0,20); ck(f'{vb} V: 5 V rail dies: DONE low 100 ms later',at(t,dn,10.11),None,.8); ck(f'{vb} V: and stays low',max(dn[j] for j in range(len(t)) if t[j]>10.2),None,.8)
    t,dn,*_=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',rise_,'0 0 20 0',12,link='0 0 99 0'); ck(f'{vb} V: link never plugged: DONE stays low',max(dn),None,.8)
    t,dn,*_=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 10 5 10.001 0 20 0',rise_,'0 0 20 0',12,v5='PWL(0 5.1 10 5.1 20 5.1)'); ck(f'{vb} V: E-stop alone still drops DONE',at(t,dn,10.02),None,.8)
print('-- C1: the armed reading at the expander (inverted: low = motors on), and C2: re-arm wait')
def sns(): return vec('time'),vec('v(done_sns)'),vec('v(done_g)') if 'R_DONE_PU' in P else vec('v(done_sns)')
for vb in(30,33,36,42,50.4,58.8):
    for v5 in(LO5,HI5):
        for vz in(14.25,15.75):
            up=max(vb,33); dn=logic(up,'0 0 7.99 0 8 5 20 5','0 5 20 5',f'0 0 8 0 8.03 {.97*up} 9 {.97*up} 9.5 {.97*vb} 20 {.97*vb}','0 0 20 0',12,sag=f'0 {up} 9 {up} 9.5 {vb} 20 {vb}',v5=v5,vz=vz)
            tt,sn,_=sns(); ck(f'C1: {vb} V (sagged from {up}), 5 V rail {v5}, zener {vz}: motors are on (DONE, V)',at(dn[0],dn[1],11.5),2.0,20); ck('C1:   pin while on reads low (V; 0.3 x supply)',at(tt,sn,11.5),None,.3*v5); ck('C1:   pin before arming reads high (V; 0.7 x supply; 6.0 TCA9534 absolute maximum, SCPS197D 6.1; 5.5 recommended is the owner item R3 in verify.py)',at(tt,sn,7),.7*v5,6.0)
for vb in LV:
    dn=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',f'0 0 8 0 8.03 {.97*vb} 20 {.97*vb}','0 0 20 0',12,v5='PWL(0 5.1 10 5.1 10.01 0 20 0)'); tt,sn,_=sns(); ck(f'C1: {vb} V, the 5 V rail is off: pin voltage (V; nothing is pushed into the unpowered expander)',max(sn[j] for j in range(len(tt)) if tt[j]>10.2),None,.3)
t,dn,*_=logic(58.8,'0 0 7.99 0 8 5 20 5','0 5 10 5 10.001 0 20 0','0 0 8 0 8.03 57 20 57','0 0 20 0',12,extra='RGD done_g done_sns 100\nCGD done_g 0 100p IC=0\nCDN done 0 100p IC=0\nCDS done_sns 0 100p IC=0'); ck('C1: inverter transistor shorted gate to drain: E-stop still drops DONE (V)',at(t,dn,10.02),None,.8)
t,dn,wi,*_=logic(36,'0 0 0.02 0 0.03 5 20 5','0 5 20 5','0 0 8 0 8.03 18 20 18','0 0 20 0',.6,vcw0=(HI5+IBS*(val('R_CW_T')+val('R_CW_DIS')))*(1-math.exp(-3/((val('R_CW_T')*(1-_rt('R_CW_T'))+val('R_CW_DIS')*(1-_rt('R_CW_DIS')))*val('C_WIN')*CWMIN))),v5=HI5,kd=CWMIN); ck('C2: re-arm 3 s after the last try, capacitor -30 %, highest 5 V rail: precharge must not start (WIN peak, V)',max(wi[1:]),None,.8)
print('-- G3: battery settings (all from the real netlist). DONE high means the robot may run')
def start(vb,mid,cells):
    t,dn,*_=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',f'0 0 8 0 8.03 {.97*vb} 20 {.97*vb}','0 0 20 0',11.5,mid=mid,cells=cells); return at(t,dn,11)>2
for nm,vb,mid,cells,want in (('10S, middle wire',36,1.0,0,1),('10S, middle wire, identity wire broken (refuses)',36,1.0,1,0),('10S two wires, adapter with stand-in middle',36,1.0,0,1),('10S two wires, nothing at the middle, identity wire open',42,None,1,0),('10S two wires, nothing, identity wire tied, 33 V',33,None,0,0),
    ('12S two wires, identity wire tied',44,None,0,1),('13S two wires, identity wire tied',46,None,0,1),('12S in the identity wire open, 42 V (refused under the 14S start level; above it, it stops at 3.4-3.5 V/cell)',42,None,1,0),('14S two wires, identity wire open',52,None,1,1),('14S in the identity wire tied',52,None,0,1),('14S empty, 40 V, identity wire open',40,None,1,0),
    ('12S full on an adapter wrongly built for 10S, 50 V',50,1.0,0,0),('14S full on an adapter wrongly built for 10S, 57 V',57,1.0,0,0),('12S nearly empty on an adapter wrongly built for 10S, 40 V (cannot be told from 10S)',40,1.0,0,1)):
    ck(f'{nm}: runs (1 = yes)',float(start(vb,mid,cells)),want,want)
print('-- G7: wait before the motors can start, from power-on, capacitor -30 %, nominal, +20 %')
for kd in (CWMIN,1.0,1.2):
    tt,vv=[],[]; ready=None; w=[]
    for wait in (8,10,12,14):   # each run goes past the slowest precharge and the UV filter's release (0.5 s), so a long enough window shows; the largest C_UV_FILT delays the release most
        x=5.1*(1-math.exp(-wait/((val('R_CW_T')+val('R_CW_DIS'))*val('C_WIN')*kd)))   # rev B: C_WIN charges through both resistors
        t,dn,wi,*_=logic(36,'0 0 0.02 0 0.03 5 20 5','0 5 20 5','0 0 8 0 8.03 18 20 18','0 0 20 0',slow+.6,vcw0=x,kd=kd,kuv=1.1); ww=sum(t[j]-t[j-1] for j in range(1,len(t)) if wi[j]>1.0); w.append((wait,ww*1e3))
    print(f'   C x{kd}: window '+', '.join(f'{a} s: {b:.0f} ms' for a,b in w)+f'   ({slow*1e3:.1f} ms needed)'); ok=[a for a,b in w if b>=slow*1e3]
    ck(f'C x{kd}: wait of at most 14 s gives the slowest-start window (s)',float(min(ok) if ok else 99),None,14)
print('-- rev B arm window: the board netlist in ngspice against the closed form (nominal resistors, full charge, input current on)')
for v5_,kd in ((LO5,CWMIN),(5.1,1.0),(HI5,1.2)):
    t,dn,wi,*_=logic(36,'0 0 0.02 0 0.03 5 20 5','0 5 20 5','0 0 8 0 8.03 18 20 18','0 0 20 0',4.6,vcw0=v5_+IBS*(val('R_CW_T')+val('R_CW_DIS')),kd=kd,v5=v5_)
    vc,vt,sw=vec('v(vcw)'),vec('v(win_th)'),vec('v(cw_sw)')   # from Q_ARM on (CW_SW under 0.5 V) to VCW crossing the threshold
    t0=next(t[j] for j in range(len(t)) if sw[j]<.5); t1=next(t[j] for j in range(len(t)) if t[j]>t0 and vc[j]<vt[j]); ww=t1-t0; cf=winT(kd,v5_,IBS,0,0,0,0,0)
    ck(f'rev B window, {v5_} V rail, C_WIN x{kd}: ngspice {ww*1e3:.0f} ms over the closed form {cf*1e3:.0f} ms (x)',ww/cf,.99,1.01)
# WIN (the TPS2490 enable) is pulled up from FAULT_N, which the undervoltage filter releases only after arming, so the
# precharge gets the comparator window less that release; it is shortest-lived at 58.8 V, where the ramp is slowest
t,dn,wi,*_=logic(58.8,'0 0 0.02 0 0.03 5 20 5','0 5 20 5','0 0 8 0 8.03 29 20 29','0 0 20 0',.6,vcw0=LO5+IBS*(val('R_CW_T')+val('R_CW_DIS')),kd=CWMIN,v5=LO5,kuv=1.1)
sw=vec('v(cw_sw)'); t0=next(t[j] for j in range(len(t)) if sw[j]<.5); WIN_DELAY=next(t[j] for j in range(len(t)) if t[j]>t0 and wi[j]>1.0)-t0
print(f'   WIN rises {WIN_DELAY*1e3:.1f} ms after Q_ARM starts the window (58.8 V, largest C_UV_FILT)')
ck('D85, rev B: shortest precharge window as the TPS2490 sees it (closed form less the FAULT_N release) over the slowest regulated precharge (x; about 1.2)',(tmin-WIN_DELAY)/slow,1.19)
print('-- H6: identity wire plugged or lost while running')
for nm,vb,mid in(('10S with middle wire',36,1.0),('13S two wires',46,None)):
    t,dn,*_=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',f'0 0 8 0 8.03 {.97*vb} 20 {.97*vb}','0 0 20 0',11.5,mid=mid,cells=0); ck(f'{nm}: runs with identity tied',at(t,dn,11),2,20)
    t,dn,*_=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',f'0 0 8 0 8.03 {.97*vb} 20 {.97*vb}','0 0 20 0',11.5,mid=mid,cells='lost'); ck(f'{nm}: was on before the identity wire breaks',at(t,dn,8.95),2,20)
    if vb<41: ck(f'{nm}: identity wire breaks at 9 s: motors off 1 s later (safe side)',at(t,dn,10),None,.8)
print('-- J2: the cutoff in the real start/stop netlist, nominal parts, comparator 9 mV either way')
for off in(-.009,0,.009):
    for vb,want in((58.8,1),(59.1,1),(60.0,1),(62.0,1),(65.0,0)):   # P59: cutoff 61.0-66.4 V, nominal 63.7
        t,dn,*_=logic(vb,'0 0 7.99 0 8 5 20 5','0 5 20 5',f'0 0 8 0 8.03 {.97*vb} 20 {.97*vb}','0 0 20 0',11.5,off=off); ck(f'{vb} V 14S, offset {off}: runs (1 = yes)',float(at(t,dn,11)>2),want,want)
t,dn,*_=logic(58.8,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 57 20 57','0 0 20 0',14,sag='0 58.8 20 58.8'); ck('full 14S pack, 58.8 V, still running 6 s later (V)',at(t,dn,13.9),2.0,20)
print('-- H5: precharge and start with the motor capacitance unknown')
def pre(vb,c,hold,kr):
    Rv_=RP*1.017+.01; current=i_lo if kr>1 else i_hi; v=0.; t=START_DELAY_S; dt=5e-5; t12=t24=tr=None; hi_=1-DVR[0]/vb
    while t<tmax+.02:
        v+=dt*(min(current,(vb-v)/Rv_)-hold*min(1,v/12))/(c+board_cap_max); t+=dt
        if t12 is None and v>=12: t12=t
        if t24 is None and v>=24: t24=t
        if v>=hi_*vb: tr=t; break
    return t12,t24,tr
print('   window: shortest {:.0f} ms, longest {:.0f} ms (a start wait of 14 s or more)'.format(tmin*1e3,tmax*1e3))
for hold in(0,.22,.48,1.0):
    lim=[]
    for c in [k*1e-4 for k in range(1,121)]:
        tr=[pre(vb,c,hold,k) for vb in VB for k in(.95,1.10)]
        if all(x[2] and x[2]<=tmin for x in tr): lim.append(c)
        else: break
    print(f'   standby {hold} A: motor capacitance up to {max(lim)*1e3 if lim else 0:.1f} mF always starts; above that the board may refuse and stay safe'); CL=max(lim) if lim else 0.
    if hold==.48: ck('H5: largest motor capacitance that always starts at 0.48 A standby (F)',CL,.004)
for c in(.1e-3,.4e-3,1e-3,2e-3,4e-3):
    x=[pre(vb,c,.48,k) for vb in VB for k in(.95,1.10)]; print(f'   {c*1e3:.1f} mF: rail at 12 V after {min(y[0] for y in x)*1e3:.1f} to {max(y[0] for y in x)*1e3:.1f} ms, 24 V after {max(y[1] for y in x)*1e3:.1f} ms, ready after {max(y[2] for y in x)*1e3:.0f} ms')
print('   the maker never says how slow a rise breaks the first enable, so no board change can prove it safe; software must send enable again after 1 s and check')
print('-- J2: brake against energy coming back. Brake starts at the battery plus 0.54 V (P59 relative trigger), the fixed level as backup. Rail 0.44 mF + 0.22 mF in front, -20 %, and 4 mF of motors')
# P59: the primary trigger is relative: on at the pack plus 0.70-0.93 V (nominal 0.79), release 0.30-0.41 V lower
# (sim/circuits/revb, closed form and ngspice); the fixed level (backup, 59.5-64.8 V) only acts if it fails. The filter
# is the output RC plus the 22 ohm / 100 nF input filters. HYST is the lowest hysteresis (0.296 V, closed form), which
# gives the highest switching rate; the rail peak hardly depends on it.
BRAKE_FILTER_TOL=.25   # P59: X7R filter capacitors (10 %, -15 % cold) and 1 % resistors, in place of pisi_ratings' C0G figure
DV_ON=(0.661,0.79,0.964); FIXHI=58.8+DV_ON[2]   # verify.py checks this value; the highest trigger at a full 14S pack
RTB=val('R_CB_T1')+val('R_CB_T2'); RBB=1/(1/val('R_CB_B')+1/val('R_CHOP_HYS')); FIX=2.5*(1+RTB/RBB)
HYST=0.296
BRAKE_RC = val('C_BK')/(1/val('R_BK_L')+1/val('R_BK_HYS')) + val('R_BK_FB')*val('C_BK_FB')
RB_=2.2
def brake(vb,cr,ib,fix=FIX,dv=DV_ON[1],tau=BRAKE_RC,td=1.3e-6+.5e-6,rlim=RB_,hys=HYST):
    von=min(vb+dv,fix); v=vb; f=vb; on=False; pend=None; t=0.; dt=1e-7; pk=v; st=0.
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
print(f'   nominal: trigger {DV_ON[1]:.2f} V over the battery, hysteresis {HYST:.2f} V, filter {BRAKE_RC*1e6:.1f} us, backup level {FIX:.2f} V')
for vb in(42,56.4,58.8):
    for cr in(.53e-3,4.5e-3):
        print(f'   pack {vb} V, rail {cr*1e3:.2f} mF: '+', '.join(f'{ib} A back: peak {brake(vb,cr,ib):.2f} V' for ib in(5,10,20,25,27,30,60)))
print('-- B1-2: the brake with the capacitors own resistance, 25 A coming back, 2.2 ohm, resistor 5 uH')
ESRC={'PA100V220M12X17':.030,'VMML1652A221MV':.080}     # ohm each. 30 mohm: LCSC listing; 80 mohm: the old capacitor, assumed (no sheet). Datasheets not read
caps=[P[r] for r in('C_VBUS_BULK_1','C_VBUS_BULK_2','C_VBUS_BULK_3','C_PROT_BULK')]
def brk(ib,n,von=None,hys=HYST,tau=BRAKE_RC,td=1.8e-6,lr=5e-6,Rb=RB_,T=5e-3):
    von=von or 58.8+DV_ON[1]
    if D88_FITTED:
        cases = []
        for link in (.35e-6, 20e-9):
            run(brake_circuit(ib, n == 4, von, hys, tau, td, Rb, lr, T, link_h=link))
            t, gate = vec('time'), vec('v(gate)')
            keep = [i for i, time in enumerate(t) if time > 2e-3]
            rate = sum(gate[i-1] < 2.5 <= gate[i] for i in keep) / (T - 2e-3)
            duty = sum(t[i] - t[i-1] for i in keep if gate[i] >= 2.5) / (T - 2e-3)
            peak = max(max(vec(f'v({node})')) for node in ('core', 'm00', 'm10', 'm11'))
            cases.append((rate, duty, peak, max(vec('v(brake)'))))
        rate, duty, _, _ = max(cases, key=lambda case: case[0])
        return rate, duty, max(c[2] for c in cases), max(c[3] for c in cases)
    e=ESRC[caps[0]['mpn']]/n; cel=n*220e-6*.8; cc=9.4e-6; vc=von-.3; vn=vc; f=vn; on=False; pend=None; t=ir=ton=0.; ed=0; vm=0.; dt=2e-8; t0=2e-3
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
ck('B1-2: chopper supply transistor heat (W; 1.0 W allowed of the PZTA42 1.5 W at 25 C, the same 2/3 of the BCP56-16 1.33 W)',PV,None,{'PZTA42T1G':1.0,'BCP56-16':.89}[P['Q_VCHOP']['mpn']])
ck('B1-2: the chopper supply keeps its 15 V at 30 V rail: collector-to-emitter room at 30 V (V)',30-15-.7,10)
ck('J2: the same, brake resistor 5 % high (V)',brk(25,4,Rb=2.31)[2],None,60.0)
wf=[brk(25,n,von=FIXHI,tau=BRAKE_RC*(1+BRAKE_FILTER_TOL)) for n in(4,3)]
print(f'OPEN B1-2: accepted under D34, bench item: worst parts (trigger {FIXHI:.2f} V at a full 14S pack), '
      f'25 A back: rail peak {wf[0][2]:.2f} V with the main switch on, '
      f'{wf[1][2]:.2f} V with the main switch off. The motors may trip themselves at 60 V.')
peak_rail = max(case[3] for case in wf)
if D88_FITTED:
    peak_rail = max(peak_rail, *(brk(i,n)[3] for i in (10, 13.5, 20) for n in (4, 3)))
gate_r = val('R_CHOP_G')   # 20 ohm since P55 (10 ohm from 2026-12-07, 6.67 ohm with the 20 ohm pair before)
# P55: the edge peaks come from layout/pdn/brake_edge.py (ngspice, fitted diode, HF capacitors, snubber, brake bank and
# choke) at report-4's 27.1 nH routed-loop estimate; the owner's margin (10-20 %, D3) is taken at its top, 1.2.
_be = json.load(open(f'{HERE}/../tools/out/pdn/brake-edge.json'))
_be = next(c_ for c_ in _be['cases'] if c_['fet'] == P['Q_CHOP']['mpn'] and c_['r_chop_g'] == gate_r and c_['loop_nH'] == 27.1)
vds, diode_reverse = _be['peak_vds'], _be['diode_reverse']
losses = [brake_losses(peak_rail, frequency, duty, gate_r)
          for frequency, duty in brake_cases]
conduction, switching = max(losses, key=sum)
conservative = max(sum(brake_losses(peak_rail, f, d, gate_r, SWITCH_CHARGE_UPPER_C))
                   for f,d in brake_cases)
ck(f'Brake: chopper drain peak x 1.2, ngspice at 27.1 nH (V; {BRAKE_FET_V} V part)', 1.2 * vds, None, BRAKE_FET_V)
ck(f'Brake: freewheel reverse peak x 1.2 at turn-on (V; {BRAKE_DIODE_V} V part)', 1.2 * diode_reverse, None, BRAKE_DIODE_V)
ck('Brake: highest brake rate within the rate verify.py uses for the gate resistor (Hz)', f3, None, BRAKE_RATE_MAX_HZ)
ck('Brake: hottest chopper case with upper switching charge (W)',conservative,None,12.5)
print(f'   hottest chopper case has {conduction:.2f} W conduction and {switching:.2f} W switching')
ck('J2: a pack at rest and full: the brake stays off (rail never moves, V)',brake(58.8,.53e-3,0),None,58.81)
ck('J2: more than the brake can take (30 A) is not held: the rail passes 60 V (this must happen)',brake(58.8,.53e-3,30),60)
print('-- B1-3: 10S: the start limit is not a running trip. Built from the netlist')
t,dn,*_=logic(36,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 35 9 35 9.02 52 9.5 52 9.52 35 20 35','0 0 20 0',12,sag='0 36 9 36 9.02 53 9.5 53 9.52 36 20 36',cells=0)
ck('B1-3: 10S running, rail pushed to 53 V for half a second by returned energy: was on just before (V)',at(t,dn,8.9),2.0,20); ck('B1-3: ... and stays on afterwards (V)',at(t,dn,11),2.0,20)
t,dn,*_=logic(36,'0 0 7.99 0 8 5 20 5','0 5 20 5','0 0 8 0 8.03 35 9 35 9.02 65 9.5 65 9.52 35 20 35','0 0 20 0',12,sag='0 36 9 36 9.02 65 9.5 65 9.52 36 20 36',cells=0); ck('B1-3: the over-voltage cutoff (nominal 63.7 V, P59) still acts while running in 10S (DONE, V)',at(t,dn,11),None,.8)
print('RESULT',('all cases pass' if not bad else f'{bad} FAILED'))
sys.exit(bool(bad))
