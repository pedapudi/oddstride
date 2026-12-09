#!/usr/bin/env python3
"""Adversarial check of the 0.1 % -> 1 % resistor moves on the motor core (rev B), pdn2 and logic.

Independent closed forms, written from the datasheets, evaluated at every corner over -40..+85 C.
Circuit values are read from git so the check sees the exact revisions under review:
  core rev B   core-revb:electronics/pdn/parts.csv        (commit c7cb883)
  pdn2, logic  main:electronics/{pdn2,logic}/parts.csv     (Neon's proposals, onepct-neon dc3d606, are value swaps on these)
Run from this directory:  .../electronics/tools/.venv/bin/python calc.py

Inputs (each is a bound; sources in REPORT.md, section "Basis"):
  0603WAF / 0805W8F thick film   1 % + 100 ppm/K x 65 K = +-1.65 %          (UNI-ROYAL, JLC C25803)
  RT0603 / RP0603 thin film      0.1 % + 25 ppm/K x 65 K = +-0.2625 %        (Yageo RT series)
  LM4040AIM3-2.5                 +-19 mV over -40..85 C at 100 uA, +1 mV to 1 mA, +0.08 % thermal hysteresis,
                                 120 ppm/1000 h  ->  +-0.9 %                  (TI SNOS633N 5.8, p.12)
  LM2903B (SOIC)                 VIO +-4 mV, IB 50 nA out of the pin          (TI SLCS005AH 5.6, p.7)
  LM5146-Q1                      VREF 0.792-0.808 V, IFB +-0.1 uA; VCC 14 V abs, 8-13 V external bias
                                                                              (TI SNVSB32B 7.1, 7.3, 7.5)
  RT6243B                        VFB 0.594-0.606 V, stated at 25 C only       (Richtek DS6243A/B-01 p.10)
  TPS25810                       RDS(on) 46 mohm max, TJ -40..85 C, 3 A       (TI SLVSCR1C 6.5)
  MMBT5401 / MMBT5551            onsemi models (IS, NF, XTI, EG) for VBE shape, +-30 mV part spread (ours);
                                 hFE >= 50 at 1 mA 25 C (DMMT5401 DS30437 Rev 9-2 p.2), cold/low-current shape
                                 from revb.py's table (onsemi model), highest 300
  DMMT5401 pair match            VBE(sat) within 2 % max at 10 mA (DS30437 note 9) -> +-20 mV, used at 1 mA
"""
import csv, io, itertools, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, '../../..'))


def git_parts(rev, path):
    txt = subprocess.run(['git', '-C', REPO, 'show', f'{rev}:{path}'], capture_output=True, text=True, check=True).stdout
    return {r['ref']: r for r in csv.DictReader(io.StringIO(txt))}


def value(parts, ref):
    import re
    m = re.match(r'([\d.]+)\s*(p|n|u|m|k|M)?', parts[ref]['value'].replace('ohm', '').replace(',', ''))
    return float(m[1]) * {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3, 'k': 1e3, 'M': 1e6, None: 1}[m[2]]


CORE = git_parts('core-revb', 'electronics/pdn/parts.csv')
PDN2 = git_parts('main', 'electronics/pdn2/parts.csv')
LOGIC = git_parts('main', 'electronics/logic/parts.csv')
R = lambda ref: value(CORE, ref)

T1 = 0.01 + 100e-6 * 65        # 1 % thick film over 65 K
T01 = 0.001 + 25e-6 * 65       # 0.1 % thin film over 65 K
REFT = 0.009                   # LM4040A, see header
VIO, IB = 4e-3, 50e-9
PM = (-1, 1)
k_B = 8.617333e-5
VT = lambda T: k_B * (T + 273.15)
TEMPS = (-40, 25, 85)


def par(*rs):
    return 1 / sum(1 / r for r in rs)


def band(f, n):
    """min and max of f over every sign corner of n factors"""
    v = [f(*s) for s in itertools.product(PM, repeat=n)]
    return min(v), max(v)


def show(name, lo, hi, wlo=None, whi=None, unit='V'):
    m = []
    if wlo is not None: m.append(f'{lo - wlo:+.3f} over {wlo}')
    if whi is not None: m.append(f'{whi - hi:+.3f} under {whi}')
    print(f'  {name:58s} {lo:7.3f} .. {hi:7.3f} {unit}   ' + '; '.join(m))
    return lo, hi


# ----------------------------------------------------------------- transistor VBE from the onsemi models
MODELS = {'5401': dict(IS=8.9173e-13, NF=1.11247, XTI=1, EG=1.05),     # MMBT5401LT1.LIB (onsemi, MODPEX 2003)
          '5551': dict(IS=3.46149e-13, NF=0.973913, XTI=1, EG=1.05)}   # MMBT5551LT1.LIB


def vbe(kind, i, T, s=0, vaf=None, vce=0.0):
    m = MODELS[kind]; t = T + 273.15; tn = 298.15
    ist = m['IS'] * (t / tn) ** (m['XTI'] / m['NF']) * math.exp(m['EG'] / (m['NF'] * k_B * t) * (t / tn - 1))
    early = 1 + vce / vaf if vaf else 1
    return m['NF'] * k_B * t * math.log(i / (ist * early)) + s * 0.030


BTAB_I = (25e-6, 50e-6, 100e-6, 500e-6, 1e-3, 10e-3)   # revb.py: onsemi model shape, typical part
BTAB = {-40: (17.1, 21.9, 27.9, 46.9, 57.4, 91.6), 25: (35.0, 43.8, 54.3, 84.5, 99.1, 134.6),
        85: (54.0, 66.0, 79.7, 116.3, 132.4, 163.2)}


def beta(i, T, lowest):
    b = float(__import__('numpy').interp(math.log(i), [math.log(x) for x in BTAB_I], BTAB[T]))
    return b * 50 / 99.1 if lowest else 300.0


# ================================================================= motor core rev B
def core():
    print('\n=== MOTOR CORE rev B (core-revb c7cb883) ===')
    out = {}
    # --- over-voltage cutoff on VBAT_PROT; comparator IN- is OV_DIV, bias current flows out of the pin into it
    rt = R('R_OV_TOP') + R('R_OV_T2')
    def ov(rb_nom, a, b, c, d, e):
        vr = 2.5 * (1 + a * REFT) + b * VIO
        top = R('R_OV_TOP') * (1 + c * T1) + R('R_OV_T2') * (1 + c * T1)
        bot = rb_nom * (1 + d * T1)
        return vr * (top + bot) / bot - (e > 0) * IB * top
    out['ov14'] = show('OV cutoff, 12-14S (V on VBAT_PROT)', *band(lambda *s: ov(R('R_OV_BOT'), *s), 5), 59.1 + 1.0, 66.7)
    out['ov10'] = show('OV cutoff, 10S before start', *band(lambda *s: ov(R('R_OV_BOT') + R('R_OV_10S'), *s), 5), 43.0, 49.4)
    # --- brake backup level: R_CB_T1 + R_CB_T2 over R_CB_B against REF_CHOP, 6.1M from the driver output
    rh = R('R_CHOP_HYS') + R('R_CHOP_HYS_2')
    def cb(drv, a, b, c, d, e, f):
        vr = 2.5 * (1 + a * REFT) + b * VIO
        top = (R('R_CB_T1') + R('R_CB_T2')) * (1 + c * T1); bot = R('R_CB_B') * (1 + d * T1); h = rh * (1 + e * T1)
        gt, gb, gh = 1 / top, 1 / bot, 1 / h
        return (vr * (gt + gb + gh) - drv * gh - (f > 0) * IB) / gt
    on = band(lambda *s: cb(0.0, *s), 6)
    off = [cb(v, *s) for v in (12.5, 16.0) for s in itertools.product(PM, repeat=6)]
    out['bk_on'] = show('Brake backup on (V on VBUS_MOTOR)', *on, 58.8)
    out['bk_off'] = show('Brake backup release (VCHOP 12.5-16.0 V)', min(off), max(off), 58.8)
    # --- undervoltage cutoff (U_CMP_A 1): VBAT_PROT -> R_LOOP_1+2 -> LOOP_SENSE (R_LOOP_WET, R_ARM_PD, DONE path)
    #     -> R_UV_SER -> HS_UVLO_NODE (R_UV_BOT, R_UV_14S when MODE14, R_UV_14SB when ID_OPEN) vs REF25
    def uv(rbot_refs, load, a, b, c, d, e, f, g):
        vr = 2.5 * (1 + a * REFT) + b * VIO
        r1 = (R('R_LOOP_1') + R('R_LOOP_2')) * (1 + c * T1)
        rw = par(R('R_LOOP_WET') * (1 + d * T1), R('R_ARM_PD'), load)
        rs = R('R_UV_SER') * (1 + e * T1)
        rb = par(*[R(x) * (1 + f * T1) for x in rbot_refs])
        i = vr / rb - (g > 0) * IB          # bias current out of IN+ into the node
        L = vr + i * rs
        return L + (i + L / rw) * r1
    run, start = R('R_DONE') + R('R_LATCH'), R('R_DONE')
    for nm, rb, lo, hi, shi in (('10S', ('R_UV_BOT',), 26.0, 30.0, 33.0),
                                ('12/13S', ('R_UV_BOT', 'R_UV_14S'), 36.4, None, 42.0),
                                ('14S', ('R_UV_BOT', 'R_UV_14S', 'R_UV_14SB'), 39.2, None, None)):
        out['uv' + nm] = show(f'UV cutoff running, {nm}', *band(lambda *s: uv(rb, run, *s), 7), lo, hi)
        s_ = show(f'UV start level, {nm}', *band(lambda *s: uv(rb, start, *s), 7), 42.0 if nm == '14S' else None, shi)
        out['uvs' + nm] = s_
    # re-centred 10S cutoff: candidate R_UV_SER values
    for rs_alt in (23.2e3, 22e3 + 1.0e3):
        def uv2(load, a, b, c, d, e, f, g):
            vr = 2.5 * (1 + a * REFT) + b * VIO
            r1 = (R('R_LOOP_1') + R('R_LOOP_2')) * (1 + c * T1)
            rw = par(R('R_LOOP_WET') * (1 + d * T1), R('R_ARM_PD'), load)
            rs = rs_alt * (1 + e * T1); rb = R('R_UV_BOT') * (1 + f * T1)
            i = vr / rb - (g > 0) * IB; L = vr + i * rs
            return L + (i + L / rw) * r1
        show(f'  10S running with R_UV_SER {rs_alt/1e3:.1f}k', *band(lambda *s: uv2(run, *s), 7), 26.0, 30.0)
        show(f'  10S start with R_UV_SER {rs_alt/1e3:.1f}k', *band(lambda *s: uv2(start, *s), 7), None, 33.0)
    # --- weak-pack check, lower pack: BAT_MID_IN -> R_MID_T / R_MID_B vs REF25 (IN- of U_CMP_MID 1).
    #     Trips are found at the board pin BAT_MID_IN; a wired pack sees them through the 1 kohm adapter resistor (D45).
    def lower_pin(a, b, c, d, e):
        vr = 2.5 * (1 + a * REFT) + b * VIO
        rt_, rb_ = R('R_MID_T') * (1 + c * T1), R('R_MID_B') * (1 + d * T1)
        return vr * (rt_ + rb_) / rb_ - (e > 0) * IB * rt_
    lp = band(lower_pin, 5)
    imid = lambda v: v / (R('R_MID_T') + R('R_MID_B')) + 2e-6          # divider plus Q_TOPN base current
    out['low'] = show('Weak lower pack trips below (V per 5S pack, wired)', lp[0] + 1e3 * imid(lp[0]), lp[1] + 1e3 * imid(lp[1]), 12.5, 15.0)
    # --- weak-pack check, upper pack: Q_TOPN follower, Q_TOP emitter from VBAT_PROT through R_TOP_E+R_TOP_E2,
    #     collector into R_TOP_L vs REF25 (IN+ of U_CMP_MID 2). Trip in VBAT_PROT - BAT_MID_IN.
    ups = []
    for T, lowb, vaf, a, b, c, d, sp, sn in itertools.product(TEMPS, (True, False), (10, 100), PM, PM, PM, PM, PM, PM):
        vr = 2.5 * (1 + a * REFT) + b * VIO
        ic = vr / (R('R_TOP_L') * (1 + d * T1)) - IB
        bp = beta(ic, T, lowb); ie = ic * (1 + 1 / bp)
        for vmid in (12.5, 15.0):
            ien = (vmid - 0.6) / R('R_TOP_BIAS') + ic / bp
            vce_p = 14 - 2.5 + 0.1           # emitter about 14 V over the base, collector 2.5 V: Early term only
            ups.append((ie * (R('R_TOP_E') + R('R_TOP_E2')) * (1 + c * T1) + vbe('5401', ic, T, sp, vaf, vce_p)
                        - vbe('5551', ien, T, sn), 1e3 * (vmid / (R('R_MID_T') + R('R_MID_B')) + ien / (beta(ien, T, lowb) + 1))))
    up_pin = (min(u for u, _ in ups), max(u for u, _ in ups))
    out['up'] = show('Weak upper pack trips below (V per 5S pack, wired)', min(u - d for u, d in ups), max(u - d for u, d in ups), 12.5, 15.0)
    # stand-in (G3 two-wire 10S adapter, 51k from +, 82k to -) at 30 V, read at the pin, with and without a 1k in series
    # CONTRACT.md: a two-wire adapter carries the stand-in "instead" of the 1k; the 1k case is shown for reference
    for tol_s, rser, lab in ((0.01, 0.0, '1 %'), (T1, 0.0, '1 % + 100 ppm/K'), (0.01, 1e3, '1 %, 1k in series')):
        sh = []
        for x, y, z in itertools.product(PM, PM, PM):
            vth = 30 * 82e3 * (1 + y * tol_s) / (51e3 * (1 + x * tol_s) + 82e3 * (1 + y * tol_s))
            rth = par(51e3 * (1 + x * tol_s), 82e3 * (1 + y * tol_s)) + rser
            rl = (R('R_MID_T') + R('R_MID_B')) * (1 + z * T1)
            mid = vth * rl / (rl + rth) - 2e-6 * rth
            sh.append((mid, 30 - mid))
        print(f'  G3 stand-in at 30 V ({lab}): lower share {min(s_[0] for s_ in sh):.3f} V, over the highest lower trip by '
              f'{min(s_[0] for s_ in sh) - lp[1]:+.3f} V; upper share {min(s_[1] for s_ in sh):.3f} V, over the highest upper trip by '
              f'{min(s_[1] for s_ in sh) - up_pin[1]:+.3f} V')
    # --- precharge-ready: Q_PR emitter from VBAT_PROT through R_PR_E, base from VBUS_MOTOR through R_PR_B, collector
    #     current into R_PR_C + R_PR_L; PR_SNS on IN- of U_CMP_B 1 against REF25.
    rd = []
    for T, lowb, vaf, vpk, a, b, c, d, sp in itertools.product(TEMPS, (True, False), (10, 100), (26.0, 58.8), PM, PM, PM, PM, PM):
        vr = 2.5 * (1 + a * REFT) + b * VIO
        ic = vr / (R('R_PR_L') * (1 + d * T1)) - IB
        bp = beta(ic, T, lowb); ie = ic * (1 + 1 / bp)
        vce = vpk - 3.5 - vr * (R('R_PR_C') + R('R_PR_L')) / R('R_PR_L')
        rd.append(vbe('5401', ic, T, sp, vaf, vce) + ie * R('R_PR_E') * (1 + c * T1) + ic / bp * R('R_PR_B'))
    out['ready'] = show('Precharge ready, V below the pack', min(rd), max(rd), 3.0, 6.0)
    # --- brake relative trigger (pair Q_BK, cascode Q_BKC, sink Q_BK_SINK). Loop:
    #     dV = IE2*RE + (NF + nD)*VT*ln(IE2/I1) + dQ + dD + RF*(IE2 - I1); output alpha^2*IE2 into RL || RH (+drive)
    trg, rel, hys = [], [], []
    RE, RS, RL, RHB, RF = R('R_BK_E'), R('R_BK_S'), R('R_BK_L'), R('R_BK_HYS'), R('R_BK_FR')
    for T, lowb, nD, vch, a, b, c, d, e, f, g, h, k in itertools.product(
            TEMPS, (True, False), (1.8, 2.5), (12.5, 13.1, 15.3, 16.0), PM, PM, PM, PM, PM, PM, PM, PM, PM):
        vr = 2.5 * (1 + a * REFT); vio = b * VIO
        re_, rs_, rl_, rh_ = RE * (1 + c * T1), RS * (1 + d * T1), RL * (1 + e * T1), RHB * (1 + f * T1)
        vbn = vbe('5551', 1e-3, T, k)
        i_s = (vr - vbn) / rs_
        lev = []
        for drv in (0.0, vch):
            iout = (vr + vio) * (1 / rl_ + 1 / rh_) - drv / rh_ - IB
            bb = beta(iout, T, lowb); al = bb / (bb + 1)
            ie2 = iout / al ** 2
            i1 = i_s - ie2 / (bb + 1) - ie2 * al / (bb + 1) - 15e-6     # base currents and the two 100k holding resistors
            lev.append(ie2 * re_ + (MODELS['5401']['NF'] + nD) * VT(T) * math.log(ie2 / i1) + g * 0.020 + h * 0.010 + RF * (ie2 - i1))
        trg.append(lev[0]); rel.append(lev[1]); hys.append((lev[0] - lev[1], T))
    out['trg'] = show('Brake relative trigger, V above the pack', min(trg), max(trg), 0.0, None)
    out['rel'] = show('Brake release, V above the pack (VCHOP 12.5-16 V)', min(rel), max(rel), 0.0)
    out['hys'] = show('Brake hysteresis (VCHOP 12.5-16 V)', min(h for h, t in hys), max(h for h, t in hys), 0.29)
    print(f'  hysteresis at 85 C only (where the chopper heat limit applies): {min(h for h, t in hys if t == 85):.3f} V')
    return out


# ================================================================= pdn2
def pdn2():
    print('\n=== PDN2 (main) ===')
    sys.path.insert(0, os.path.join(REPO, 'electronics/pdn2'))
    import buck_loop
    from buck_analysis import FSW, L_TYP, L_TOL, RATED_A
    P = lambda ref: value(PDN2, ref)
    C = P
    fsw_lo = FSW * 0.95 / 1.0175
    pp = 12.0 * (1 - 12.0 / 58.8) / (L_TYP * (1 - L_TOL) * 0.9 * fsw_lo)
    rip = pp / 2 * (0.045 / 2 + 1 / (8 * fsw_lo * 2 * 220e-6 * 0.8))       # as pdn2/verify.py
    rel = buck_loop.load_release(P, C, RATED_A)
    print(f'  raw ripple peak {rip:.3f} V, full 12.5 A release {rel:.3f} V (pdn2 buck_loop model)')

    def buck(rt, rb, tt, tb):
        lo = 0.792 * (1 + rt * (1 - tt) / (rb * (1 + tb))) - 0.1e-6 * rt
        hi = 0.808 * (1 + rt * (1 + tt) / (rb * (1 - tb))) + 0.1e-6 * rt
        return lo, hi

    def ovb(rsr, rsg, rot, rob, tsr, tsg, tot, tob, reft=0.0076):
        v = []
        for a, b, c, d, e, o, i in itertools.product(PM, PM, PM, PM, PM, PM, (0, 1)):
            vr = 2.5 * (1 + a * reft); r1 = rsr * (1 + b * tsr); r2 = rsg * (1 + c * tsg)
            th = vr * r2 / (r1 + r2) + i * IB * par(r1, r2)
            rt, rb = rot * (1 + d * tot), rob * (1 + e * tob)
            v.append((th + o * VIO - i * IB * par(rt, rb)) * (rt + rb) / rb)
        return min(v), max(v)

    ov01 = ovb(5.1e3, 28e3, 150e3, 28e3, T1, T01, T1, T01)
    show('OV trip as fitted (5.1k/28k 0.1 %, 150k/28k 0.1 %)', *ov01, None, 14.1)
    for name, rt, rb, tt, tb, rl in (('FB 28k/2k both 0.1 % (fitted)', 28e3, 2e3, T01, T01, rel),
                                     ('FB 28k 0.1 % / 2k 1 % (Neon swap now)', 28e3, 2e3, T01, T1, rel)):
        lo, hi = buck(rt, rb, tt, tb)
        pk = hi + rip + rl
        print(f'  {name:44s} raw {lo:.3f}..{hi:.3f} V, release peak {pk:.3f} V, under lowest OV trip by {ov01[0] - pk:+.3f} V')
    # the same with the stability term pdn2/verify.py applies (0.2 % thin, 1 % thick) at 100 C
    tv01, tv1 = 0.001 + 25e-6 * 75 + 0.002, 0.01 + 100e-6 * 75 + 0.01
    ovl = ovb(5.1e3, 28e3, 150e3, 28e3, tv1, tv01, tv1, tv01, reft=0.007)
    lo, hi = buck(28e3, 2e3, tv01, tv1)
    print(f'  verify.py basis (life terms): OV {ovl[0]:.3f}..{ovl[1]:.3f} V; swapped FB peak {hi + rip + rel:.3f} V -> {ovl[0] - hi - rip - rel:+.3f} V')
    lo, hi = buck(28e3, 2e3, 0.001 + 25e-6 * 75, 0.001 + 25e-6 * 75)
    print(f'  verify.py basis, as fitted: peak {hi + rip + rel:.3f} V -> {ovl[0] - hi - rip - rel:+.3f} V')
    # Neon's rev-B option: VCC clamp + 51k/3.6k FB (C_BUCK_COMP_Z 100 nF, release 0.510 V per Neon) + 15k/82k, 150k/27k OV
    lo, hi = buck(51e3, 3.6e3, T1, T1); pk = hi + rip + 0.510
    ovc = ovb(15e3, 82e3, 150e3, 27e3, T1, T1, T1, T1)
    print(f'  Neon clamp option: FB 51k/3.6k raw {lo:.3f}..{hi:.3f}, peak {pk:.3f} V; OV 15k/82k,150k/27k {ovc[0]:.3f}..{ovc[1]:.3f} V'
          f' -> nuisance margin {ovc[0] - pk:+.3f} V; held-fault rail up to {ovc[1]:.2f} V')
    # value-centred alternative: what OV band would fit between the 51k/3.6k peak and 14.6 V
    return ov01


# ================================================================= logic
def logic():
    print('\n=== LOGIC (main) ===')
    drop85 = 3.0 * (0.046 + 0.040)   # TPS25810 46 mohm max (TJ <= 85 C) + 40 mohm board and connector (logic/verify.py)
    def rail(rt, rb, tt, tb, vfb=(0.594, 0.606)):
        return (vfb[0] * (1 + rt * (1 - tt) / (rb * (1 + tb))), vfb[1] * (1 + rt * (1 + tt) / (rb * (1 - tb))))
    for name, rt, rb, tt, tb in (('Bank 2 fitted 47k/6.2k 0.1 %', 47e3, 6.2e3, T01, T01),
                                 ('Bank 2 Neon 30k/3.9k 1 %', 30e3, 3.9e3, T1, T1),
                                 ('Bank 2 39k/4.99k 1 % (Neon alt)', 39e3, 4.99e3, T1, T1),
                                 ('Bank 1 fitted 46.4k/6.2k 0.1 %', 46.4e3, 6.2e3, T01, T01),
                                 ('Bank 1 Neon rev B 20k/2.7k 1 %', 20e3, 2.7e3, T1, T1)):
        lo, hi = rail(rt, rb, tt, tb)
        print(f'  {name:36s} {lo:.3f}..{hi:.3f} V; port at 3 A {lo - drop85:.3f} V ({lo - drop85 - 4.75:+.3f} over 4.75);'
              f' no load {5.5 - hi:+.3f} under 5.5; bank-1 window 4.85-5.25: {lo - 4.85:+.3f} / {5.25 - hi:+.3f}')
    # best possible centring with 1 % parts in the bank-2 window [4.75 + drop, 5.5]
    span = (1 + 0.01) * (1 + T1) / (1 - T1) - (1 - 0.01) * (1 - T1) / (1 + T1)
    w = 5.5 - (4.75 + drop85)
    print(f'  1 % divider spread about {span * 5.25:.3f} V at 5.25 V (VFB +-1 % at 25 C only); bank-2 window {w:.3f} V;'
          f' best-centred margin {(w - span * 5.25) / 2 * 1e3:.0f} mV each side before regulation, ripple and VFB drift')


if __name__ == '__main__':
    core(); pdn2(); logic()
