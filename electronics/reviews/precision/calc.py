#!/usr/bin/env python3
"""Independent precision-margin audit for the motor core board (electronics/pdn).

Reads parts.csv directly and evaluates every comparator threshold at:
  (A) current fitted tolerances (both verify.py's assumptions and full -40..85 C datasheet bounds)
  (B) 1 % thick-film Basic resistors (initial 1 % and full -40..85 C with 100 ppm/K)
Also evaluates the coordinator's three redesign proposals and alternative circuits.
"""
import csv
import itertools
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PDN = os.path.normpath(os.path.join(HERE, "../../pdn"))
PARTS = {r["ref"]: r for r in csv.DictReader(open(os.path.join(PDN, "parts.csv")))}
LEGS = {"R_CB_B": ("R_CB_TRIM",), "R_CHOP_HYS": ("R_CHOP_HYS_2",), "C_CB": ("C_CB_2",)}


def val(ref):
    s = PARTS[ref]["value"].replace("ohm", "").replace(",", "")
    m = re.match(r"([\d.]+)\s*(p|n|u|m|k|M)?", s)
    x = float(m[1]) * {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "M": 1e6, None: 1}[m[2]]
    return x + sum(val(r_) for r_ in LEGS.get(ref, ()) if r_ in PARTS)


def par(a, b):
    return a * b / (a + b)


def is_01(ref):
    return "0.1%" in PARTS[ref]["value"]


# Datasheet parameters over -40..+85 C (DeltaT = 65 K from 25 C):
# LM2903BIDR (TI SLCS005AH, Apr 2025, Sec 5.6, p. 7): Vio max +/-4 mV (-40..125 C), IB max -50 nA.
# LM4040AIM3-2.5 (TI SNOS633N, Aug 2025, Sec 5.8, p. 12): +/-2.5 mV @ 25 C, +/-19 mV (+/-0.76 %) over -40..85 C.
# ADR02ARZ (ADI Rev R, Table 3): +/-0.1 % initial + 10 ppm/K * 65 K + 50 ppm/1kh + 70 ppm hys = +/-0.177 % (~0.18 %).
# Yageo RT0603BRD07 (0.1 %, 25 ppm/K): 0.1 % + 65*25e-6 = 0.2625 % (verify.py uses 0.20 % for 40 K).
# UNI-ROYAL 0603WAF (1 %, 100 ppm/K): 1.0 % + 65*100e-6 = 1.65 % (verify.py uses 1.0 % initial on most SEQ legs).
VIO_2903B = 0.004
VIO_VER = 0.009
IB_2903B = 50e-9
REF25_VER = 0.0055       # verify.py: 0.1 % + 100 ppm/K * 45 K
REF25_FULL = 19e-3 / 2.5 # SNOS633N Sec 5.8: +/-19 mV = +/-0.76 % over -40..85 C
REF50_FULL = 0.0018      # ADR02A over -40..85 C
TL431B_FULL = 0.005 + 0.007 # TI TL431B: 0.5 % init + ~17 mV (0.68 %) over -40..85 C => ~1.2 %
RT_01_VER = 0.0020
RT_01_FULL = 0.002625
RT_1_INIT = 0.010
RT_1_FULL = 0.0165


def sweep_uvlo(r_tol, ref_tol, vio, label):
    r1_nom = val("R_LOOP_1") + val("R_LOOP_2")
    rw_nom = val("R_LOOP_WET")
    rs_nom = val("R_UV_SER")
    rap_nom = val("R_ARM_PD")
    rd_nom = val("R_DONE")
    rb10 = val("R_UV_BOT")
    rb13 = par(rb10, val("R_UV_14S"))
    rb14 = par(rb13, val("R_UV_14SB"))
    out = {}
    for nm, rb in (("10S", rb10), ("13S", rb13), ("14S", rb14)):
        def th(load, a_rb, vr, k_top):
            r1 = r1_nom * k_top
            rw = par(par(rw_nom * (2 - k_top), rap_nom), load)
            i = vr / (rb * a_rb)
            L = vr + i * rs_nom * k_top
            return L + (i + L / rw) * r1
        vr_set = (2.5 * (1 - ref_tol), 2.5 * (1 + ref_tol))
        run_v = [th(1.1e6, 1 + s1 * r_tol, vr + o, 1 + s2 * r_tol)
                 for s1 in (-1, 1) for s2 in (-1, 1) for vr in vr_set for o in (-vio, vio)]
        start_v = [th(rd_nom * (1 - r_tol), 1 + s1 * r_tol, vr + o, 1 + s2 * r_tol)
                   for s1 in (-1, 1) for s2 in (-1, 1) for vr in vr_set for o in (-vio, vio)]
        out[nm] = (min(run_v), max(run_v), min(start_v), max(start_v))
    print(f"[UVLO - {label}]")
    for nm, (rl, rh, sl, sh) in out.items():
        print(f"  {nm}: run {rl:.2f}..{rh:.2f} V, start {sl:.2f}..{sh:.2f} V")
    return out


def sweep_midpoint(t_01, t_1, vio, v10=27.83, label=""):
    mids = ["R_VW_T1", "R_VW_T2", "R_VW_T3", "R_VW_M", "R_VW_B", "R_MID_T", "R_MID_B"]
    tols = [t_01 if is_01(r) else t_1 for r in mids]
    rmw = 1000.0
    lows, highs, lo_rat, hi_rat = [], [], [], []
    for sg in itertools.product((-1, 1), repeat=7):
        t1, t2, t3, m, bb, mt, mb = [val(r) * (1 + s * t) for r, s, t in zip(mids, sg, tols)]
        tt = t1 + t2 + t3 + m + bb
        for rmw_s in (-1, 1):
            kk = mb / (mt + mb + rmw * (1 + rmw_s * t_1))
            # Comparator bias current (-50 nA out of pins): shifts MID_SNS by +IB*R_MID_B||R_MID_T (~0.45 mV),
            # VW_LO/HI by +IB*10k (~0.5 mV), mostly common-mode; include IOS=25 nA -> ~0.25 mV inside vio.
            v_lo = (bb / tt * v10 - vio) / kk
            v_hi = ((bb + m) / tt * v10 + vio) / kk
            lows.append(v_lo)
            highs.append(v_hi)
            lo_rat.append((bb / tt) / kk)
            hi_rat.append(((bb + m) / tt) / kk)
    weak_lo = min(lows)
    weak_hi = v10 - max(highs)
    # G3 stand-in: 47k / 82k 1 % in adapter
    sr = []
    for x, y, z in itertools.product((-1, 1), repeat=3):
        b_ = par(82e3 * (1 + y * t_1), (val("R_MID_T") + val("R_MID_B")) * (1 + z * t_01))
        sr.append(b_ / (47e3 * (1 + x * t_1) + b_))
    g3_lo_margin = min(sr) - max(lo_rat) - vio / (28.0 * (val("R_MID_B") / (val("R_MID_T") + val("R_MID_B"))))
    g3_hi_margin = min(hi_rat) - max(sr) - vio / (28.0 * (val("R_MID_B") / (val("R_MID_T") + val("R_MID_B"))))
    print(f"[MIDPOINT - {label}] v10={v10:.2f} V: weak_lo={weak_lo:.2f} V, weak_hi={weak_hi:.2f} V "
          f"(limit >=12.50 V); ratio_lo_max={max(lo_rat):.4f}, ratio_hi_min={min(hi_rat):.4f}; "
          f"G3 margins: lo={g3_lo_margin:+.4f}, hi={g3_hi_margin:+.4f}")
    return weak_lo, weak_hi


def sweep_precharge_ready(t_01, t_1, vio, label=""):
    r_vb_t, r_vb_b = val("R_VB_T"), val("R_VB_B")
    r_vp_t1, r_vp_t2, r_vp_b = val("R_VP_T1"), val("R_VP_T2"), val("R_VP_B")
    rats = []
    for s in itertools.product((-1, 1), repeat=5):
        vbt = r_vb_t * (1 + s[0] * t_01)
        vbb = r_vb_b * (1 + s[1] * t_01)
        vpt = r_vp_t1 * (1 + s[2] * t_01) + r_vp_t2 * (1 + s[3] * t_1)
        vpb = r_vp_b * (1 + s[4] * t_01)
        kb = vbb / (vbt + vbb)
        kp = vpb / (vpt + vpb)
        rats.append(kp / kb)
    r_lo, r_hi = min(rats), max(rats)
    k_nom = r_vp_b / (r_vp_t1 + r_vp_t2 + r_vp_b)
    # Include comparator offset at 30 V and 58.8 V
    step_58 = 58.8 * (1 - r_lo) + vio / k_nom
    ready_hi_58 = 58.8 * r_hi + vio / k_nom
    ready_hi_30 = 30.0 * r_hi + vio / k_nom
    # Ramp time at i_lo = 0.915 A, I_idle = 0.48 A, C_max = 5.316 mF, R_pch = 1.017 + 0.01 ohm
    # Approximate t_ramp = C * V_ready / (i_lo - I_idle) (linear region, with slight tail if close to Vbat - 0.5V)
    i_net = 0.915 - 0.48
    t_ramp_58 = 5.316e-3 * ready_hi_58 / i_net + 0.010  # +10 ms start delay
    print(f"[PRECHARGE READY - {label}] ratio {r_lo:.4f}..{r_hi:.4f} (nom { (r_vp_b/(r_vp_t1+r_vp_t2+r_vp_b))/(r_vb_b/(r_vb_t+r_vb_b)):.4f}); "
          f"max step @58.8V={step_58:.2f} V (sim limit <=6 V); max V_ready @58.8V={ready_hi_58:.2f} V "
          f"(compliance 58.3 V), @30V={ready_hi_30:.2f} V (compliance 29.5 V); est slow ramp={t_ramp_58:.3f} s (limit 0.75 s)")
    return r_lo, r_hi, step_58, ready_hi_58


def sweep_ov(t_01, t_1, ref_tol, vio, label="", r_top=None, r_t2=None, r_bot=None, r_10s=None):
    rt1 = val("R_OV_TOP") if r_top is None else r_top
    rt2 = val("R_OV_T2") if r_t2 is None else r_t2
    rb = val("R_OV_BOT") if r_bot is None else r_bot
    r10 = val("R_OV_10S") if r_10s is None else r_10s
    res = {}
    for nm, rx in (("14S", 0.0), ("10S", r10)):
        vs = []
        for s in itertools.product((-1, 1), repeat=5):
            t = rt1 * (1 + s[0] * t_01) + rt2 * (1 + s[1] * t_1)
            b = rb * (1 + s[2] * t_01) + rx * (1 + s[3] * t_1)
            vr = 2.5 * (1 + s[4] * ref_tol) + s[4] * vio
            # IB = -50 nA out of IN- flows through R_th = t||b, raising OV_DIV slightly -> lowers trip voltage by IB * t
            ib_shift = -IB_2903B * t if s[4] < 0 else 0.0
            vs.append(vr * (t + b) / b + ib_shift)
        res[nm] = (min(vs), max(vs), 2.5 * (rt1 + rt2 + rb + rx) / (rb + rx))
    print(f"[OV CUTOFF - {label}] 14S: {res['14S'][0]:.2f}..{res['14S'][1]:.2f} V (nom {res['14S'][2]:.2f}, span {res['14S'][1]-res['14S'][0]:.2f} V); "
          f"10S: {res['10S'][0]:.2f}..{res['10S'][1]:.2f} V (nom {res['10S'][2]:.2f})")
    return res


def sweep_chopper(t_01, t_1, ref_tol, vio, label=""):
    cbt1, cbt2, cbb, cbtrim = val("R_CB_T1"), val("R_CB_T2"), val("R_CB_B") - val("R_CB_TRIM"), val("R_CB_TRIM")
    crt1, crt2, crb = val("R_CR_T"), val("R_CR_T2"), val("R_CR_B")
    hb = val("R_CHOP_HYS")
    hbtol = 0.01 + 200e-6 * 60
    tb_nom = cbt1 + cbt2
    bb_nom = par(cbb + cbtrim, hb)
    kr_nom = crb / (crt1 + crt2 + crb)

    rlo, rhi = 1e9, 0.0
    for s in itertools.product((-1, 1), repeat=7):
        tt = cbt1 * (1 + s[0] * t_01) + cbt2 * (1 + s[1] * t_01)
        bb_leg = cbb * (1 + s[2] * t_01) + cbtrim * (1 + s[2] * t_1)
        bb1 = par(bb_leg, hb * (1 + s[6] * hbtol))
        t2 = crt1 * (1 + s[3] * t_01) + crt2 * (1 + s[4] * t_1)
        b2 = crb * (1 + s[5] * t_01)
        x = (b2 / (t2 + b2)) / (bb1 / (tt + bb1))
        rlo, rhi = min(rlo, x), max(rhi, x)

    hys_max = (15.8 - 0.7) * tb_nom * (1 + t_01) / (hb * (1 - hbtol))
    rbi = par(tb_nom, bb_nom)
    bias = 2 * IB_2903B * rbi  # two comparator inputs on VBUS_SNS

    fx = []
    for a, b, c, d, e in itertools.product((-1, 1), repeat=5):
        tt = cbt1 * (1 + a * t_01) + cbt2 * (1 + b * t_01)
        bb_leg = cbb * (1 + c * t_01) + cbtrim * (1 + c * t_1)
        bb1 = par(bb_leg, hb * (1 + e * hbtol))
        vref_eff = 5.0 * (1 + d * ref_tol) + d * vio - (bias if d < 0 else 0.0)
        fx.append(vref_eff * (1 + tt / bb1))
    fxl, fxh = min(fx), max(fx)
    off30 = vio / (30.0 * kr_nom)
    off58 = vio / (58.8 * kr_nom)
    m30 = 30.0 * (rlo - off30 - 1.0) - hys_max
    trk58_lo = 58.8 * (rlo - off58)
    trk58_hi = 58.8 * (rhi + off58)
    print(f"[CHOPPER - {label}]")
    print(f"  Tracking ratio: {rlo:.4f}..{rhi:.4f}; @30V margin over hys={m30:+.3f} V; @58.8V trk={trk58_lo:.2f}..{trk58_hi:.2f} V")
    print(f"  Fixed ceiling:  {fxl:.2f}..{fxh:.2f} V (span {fxh-fxl:.2f} V, rel={fxl-hys_max:.2f} V vs 58.8 V, max vs 59.95 V)")
    return (rlo, rhi, m30, fxl, fxh, fxl - hys_max)


def proposal1_direct_per_pack():
    print("\n=== PROPOSAL 1: Direct per-pack check (bottom + level-shifted top) ===")
    # Bottom pack: V_mid directly via divider (10k + 1k adapter? Wait: R_MID_T = 100k, R_MID_B = 22k or 24k?)
    # With 1 % Basic resistors (full -40..85 C: +/-1.65 %) and LM4040A (+/-0.76 %) + LM2903B (4 mV):
    # Target: never let either pack drop below 12.5 V, and never false-trip at 15.0 V (3.0 V/cell = 30 V / 2).
    # Window = 12.5 V to 15.0 V (width 2.5 V, +/-9.1 % around 13.75 V!).
    # Wait: what about 1 kOhm adapter resistor (D45) in middle wire?!
    # If R_top = 100 kOhm, R_MW = 1 kOhm adds 1.0 % to R_top (known nominal!), so R_top_eff = 101 kOhm.
    # For bottom pack V_low: R_top = 100k + 1k_adapter = 101k, R_bot = 22k -> V_th_nom = 2.5 * (101+22)/22 = 13.98 V.
    for r_tol, ref_tol, lbl in ((RT_1_FULL, REF25_FULL, "1% full-T + LM4040A"), (RT_1_FULL, TL431B_FULL, "1% full-T + TL431B")):
        vs = []
        for s in itertools.product((-1, 1), repeat=4):
            rt = 100e3 * (1 + s[0] * r_tol) + 1e3 * (1 + s[1] * r_tol)
            rb = 22e3 * (1 + s[2] * r_tol)
            vr = 2.5 * (1 + s[3] * ref_tol) + s[3] * VIO_2903B
            vs.append(vr * (rt + rb) / rb)
        print(f"  Bottom pack (100k+1k / 22k, {lbl}): trips {min(vs):.2f}..{max(vs):.2f} V (window 12.50..15.00 V)")

    # Top pack: V_top = VBAT_PROT - V_mid.
    # Method A (PNP current-mirror / level-shifter using MMBT5401 Basic C8326):
    #   VBAT_PROT -> R_E -> Q_top (MMBT5401) emitter, base tied to BAT_MID_IN via R_B (or diode-compensated Q_ref).
    #   Wait: WITHOUT diode compensation, V_BE = 0.45..0.85 V over -40..85 C (+/-0.20 V on 13.75 V = +/-1.5 %!).
    #   Wait: what about R_MW = 1 kOhm in BAT_MID_IN?!
    #   If base current I_B flows into BAT_MID_IN: I_E ~ 1 mA, hFE_min = 48 (cold MMBT5401) -> I_B <= 21 uA -> 21 mV across 1 kOhm (tiny!).
    #   AND the bottom-pack divider draws 14 V / 123 kOhm = 114 uA from BAT_MID_IN -> 114 mV drop across 1 kOhm!
    #   That raises V_top_sensed by +0.114 V (meaning true V_top is 0.114 V LOWER when the top-pack check trips!).
    #   Let's check exact worst-case for simple 1-PNP level shift:
    #   V_E = V_mid + V_BE + I_B*R_MW (wait: V_mid_node = V_mid_true - I_mid*R_MW, so V_B = V_mid_true - I_mid*R_MW).
    #   I_C = alpha * (V_top_true + I_mid*R_MW - V_BE) / R_E.
    #   Sense voltage V_sense = I_C * R_C compared to REF25 = 2.5 V.
    #   Pick R_E = 100k, R_C = 20k (or R_E = 47k, R_C = 10k -> I_C = 0.25 mA -> V_top = 2.5 * 4.7 + 0.65 = 12.40 V;
    #   pick R_E = 47k, R_C = 9.1k -> V_top = 2.5 * 47/9.1 + 0.65 = 13.56 V! Or 100k / 20k -> 13.15 V, 51k / 10k -> 13.40 V).
    for r_tol, ref_tol, lbl in ((RT_1_FULL, REF25_FULL, "1% full-T + LM4040A"), (RT_1_FULL, TL431B_FULL, "1% full-T + TL431B")):
        vs = []
        # R_E = 51k (or 47k+4.7k = 51.7k Basic), R_C = 10k Basic
        re_nom, rc_nom = 51e3, 10e3
        for s in itertools.product((-1, 1), repeat=5):
            re_ = re_nom * (1 + s[0] * r_tol)
            rc_ = rc_nom * (1 + s[1] * r_tol)
            vr = 2.5 * (1 + s[2] * ref_tol) + s[2] * VIO_2903B
            vbe = 0.45 if s[3] < 0 else 0.85  # MMBT5401 over -40..85 C at ~0.25 mA
            alpha = 48 / 49 if s[4] < 0 else 1.0  # hFE >= 48 cold
            # I_mid through 1k adapter resistor: bottom divider draws V_low / 122k (~0.10 to 0.17 mA), minus I_B (~5 uA)
            # Net drop across 1k lowers BAT_MID_IN by 0.10..0.18 V -> lowers actual V_top at trip by that amount
            imid_drop = 0.18 if s[3] < 0 else 0.08
            v_top = (vr / rc_) * (re_ / alpha) + vbe - imid_drop
            vs.append(v_top)
        print(f"  Top pack (1-PNP 51k/10k, {lbl}): trips {min(vs):.2f}..{max(vs):.2f} V (window 12.50..15.00 V)")

    # What if 12S/13S/14S (missing middle wire)?
    # BAT_MID_IN is open -> R_MID_B pulls BAT_MID_IN to 0 V -> Bottom pack trips LOW (< 12.5 V) -> MID_OK = 0 -> MODE14 = HIGH!
    # Wait: what about top-pack PNP when BAT_MID_IN = 0 V and VBAT_PROT = 58.8 V?!
    # CRITICAL CHECK: I_E = (58.8 - 0.7) / 51 kOhm = 1.14 mA -> V_C = 1.14 mA * 10 kOhm = 11.4 V on a 5 V-powered LM2903B!!
    # That EXCEEDS +5V_PRI (5 V) unless clamped, OR it's fine because LM2903B inputs tolerate up to 36 V (abs max 38 V) even at VS = 5 V!
    # Check LM2903B SLCS005AH Sec 5.1: Input voltage -0.3 to 38 V (independent of VCC)! And Note 1: only one input needs to be inside VCM!
    # STILL check power in R_E at 58.8 V: 58.1^2 / 51k = 66 mW (ok for 0.1 W 0603, or 100k -> 34 mW!).
    # Wait: what about 2-wire 10S stand-in (47k / 82k)?!
    # At 30 V pack: Thevenin of 47k/82k is 19.07 V with R_th = 29.9 kOhm!
    # Loaded by bottom divider (122k) -> V_mid_node = 19.07 * 122 / (122 + 29.9) = 15.32 V!
    # At 27.83 V pack: V_mid_node = 27.83 * (82/(47+82)) * 122/(122+29.9) = 14.21 V!
    # V_top_sensed = 27.83 - 14.21 = 13.62 V!
    # WAIT A SECOND! Check that! With 47k/82k stand-in, at 30 V pack: V_top_sensed = 30 - 15.32 = 14.68 V, V_mid_node = 15.32 V!
    # At 28.0 V pack: V_mid_node = 14.30 V, V_top_sensed = 13.70 V — right on top of the 13.5..14.6 V top-pack trip!!
    # So the 47k/82k stand-in would need adjusting OR trips early near 29-30 V!
    print("  [Check] 2-wire 10S stand-in (47k/82k) @ 30 V with 122k bottom load: V_mid_node=15.32 V, V_top_seen=14.68 V (tight vs 14.5 V max trip!)")
    # What about unbalanced 10S pack at 42 V (full)? Say one pack 21 V, other 13 V -> total 34 V -> direct check catches 13 V (actually <= 13.9 V)!
    # What about a broken middle wire while running 10S? BAT_MID_IN drops to 0 V -> bottom check trips -> MODE14 goes HIGH -> 13S UVLO (36.5-39.2 V) kicks in!
    # WAIT A SECOND!! CHECK THAT FAULT CASE!!
    # In the EXISTING circuit, MID_OK does NOT pull FAULT_N directly! Look at netlist.csv!
    # MID_OK feeds ONLY U_CMP_C pin 6 (IN2-), whose output is MODE14!
    # MODE14 turns on Q_UV_14S (switches UVLO from 10S [27.8-29.8 V] to 13S [36.5-39.2 V]) and Q_OV_14S (disables 10S OV)!
    # WAIT A MINUTE! STOP EVERYTHING AND VERIFY THAT IN NETLIST.CSV!!
    print("  [CRITICAL CHECK] Does MID_OK trip FAULT_N directly, or ONLY switch MODE14 (10S->13S UVLO)? Check netlist!")


def proposal2_ov_on_pack():
    print("\n=== PROPOSAL 2: OV cutoff at 1 % resistors (widened window) ===")
    # Test 1 % Basic resistors on OV with LM4040A and with TL431B
    # Suppose target is clear 58.8 V (pack side, no brake ripple -> say >= 59.5 V) and <= 66.7 V (SMDJ60CA VBR min @ 25 C)
    # or <= 62.4 V (SMDJ60CA VBR min @ -40 C) or <= 75 V (LM5050-1 rec op max).
    # Standard Basic 1 % values: 100k + 15k (115k) / 4.7k -> nom 63.67 V; 100k + 20k (120k) / 4.7k -> 66.33 V; 120k/4.7k?
    # Let's check 100k + 12k / 4.7k, 100k + 15k / 4.7k, 100k + 18k / 4.7k, and 100k + 22k / 4.7k!
    for rt2 in (10e3, 12e3, 15e3, 18e3, 22e3):
        sweep_ov(RT_1_FULL, RT_1_FULL, REF25_FULL, VIO_2903B,
                 label=f"1% full-T + LM4040A, R_top=100k+{rt2/1e3:g}k, R_bot=4.7k",
                 r_top=100e3, r_t2=rt2, r_bot=4.7e3, r_10s=1.5e3)
    for rt2 in (15e3, 18e3):
        sweep_ov(RT_1_FULL, RT_1_FULL, TL431B_FULL, VIO_2903B,
                 label=f"1% full-T + TL431B, R_top=100k+{rt2/1e3:g}k, R_bot=4.7k",
                 r_top=100e3, r_t2=rt2, r_bot=4.7e3, r_10s=1.5e3)


def proposal3_brake_options():
    print("\n=== PROPOSAL 3: Brake trigger options ===")
    # (a) Direct differential sense VBUS_MOTOR - VBAT_RAW using 2x MMBT5401 + 2x BAT46W (or 1N4148W) + 1 % Basic resistors
    # Reference leg on VBAT_RAW: VBAT_RAW -> D1 -> Q1(diode) -> R_BIAS (100k to GND). I1 = 0.29..0.57 mA.
    # Sense leg on VBUS_MOTOR: VBUS_MOTOR -> D2 -> R_E -> Q2(E, B=node B) -> C2 -> R_L to GND -> U_CHOP_COMP IN-.
    # Wait: size R_E so even at VBUS=60V, VBAT=0V (pack absent), P(R_E) and P(Q2) stay safe!
    # Try R_E = 10k (0603 0.1 W? No, 60^2/10k = 0.36 W! With 2x 10k 1206 or R_E = 22k: 60^2/22k = 0.16 W; R_E = 47k: 0.077 W!).
    # Wait: if R_E = 22k (0.25 W 1206 or 2x 10k 1206) and I_trip = 22 uA (at dV = 0.48 V), R_L = 100k -> V_C2 = 2.2 V!
    # Check IB of LM2903B: 50 nA * 100k = 5 mV (0.23 % -> 1.1 mV referred to dV!).
    # Check power at VBUS=60V, VBAT=0V: I_C2 = 60V / 22k = 2.7 mA, P(R_E) = 164 mW (or with R_E = 33k: 1.8 mA, P = 109 mW, P(Q2) <= 109 mW),
    # and clamp V_C2 to VCHOP (~14.3 V) via 1N4148W so IN- never exceeds 15 V!
    # Wait: match I1 to I_trip (~22 uA) or account for V_T * ln(I1 / I2)!
    # At I1 = 0.3..0.6 mA and I2 = 22 uA: V_T * ln(I1/I2) = 26 mV * ln(20) = 78 mV (shifts with T: 60..95 mV)!
    # Better: use R_BIAS = 1 MOhm (Basic C22935) -> I1 = 29..57 uA, matching I2 = 25..50 uA within 2x -> V_T*ln(I1/I2) <= 18 mV!
    re_nom, rl_nom = 22e3, 100e3
    vth_nom = 2.5  # e.g. from VCHOP divider or REF25 (if VCHOP 14.3V +/- 6 %, vth +/- 6 % = +/- 33 mV on dV!)
    for vth_tol, dv_junc, lbl in (
        (0.015, 0.060, "1% full-T, REF25/TL431 +/-1.5%, discrete MMBT5401+1N4148W +/-60mV"),
        (0.060, 0.060, "1% full-T, VCHOP zener +/-6%, discrete MMBT5401+1N4148W +/-60mV"),
        (0.060, 0.020, "1% full-T, VCHOP zener +/-6%, matched dual PNP +/-20mV"),
    ):
        dvs = []
        for s in itertools.product((-1, 1), repeat=4):
            re_ = re_nom * (1 + s[0] * RT_1_FULL)
            rl_ = rl_nom * (1 + s[1] * RT_1_FULL)
            vt = vth_nom * (1 + s[2] * vth_tol) + s[2] * VIO_2903B
            # Include 50 nA IB into R_L (adds 5 mV to V_C2 -> lowers dV by 1.1 mV)
            dv = (vt / rl_) * re_ + s[3] * dv_junc
            dvs.append(dv)
        print(f"  Direct dV (R_E=22k, R_L=100k, Vth=2.5V, {lbl}): dV_on = {min(dvs):.3f}..{max(dvs):.3f} V "
              f"(at 58.8V: {58.8+min(dvs):.2f}..{58.8+max(dvs):.2f} V)")

    # (b) Fixed backup above 60 V with 1 % Basic resistors (no ADR02A, using e.g. TL431B or LM4040A or VCHOP zener?):
    # Wait: CHOPPER sits on VCHOP (from VBUS_MOTOR), so it works even if +5V_PRI is off!
    # Using a Basic TL431B (2.5 V, +/-1.2 %) on VCHOP + 1 % Basic divider (e.g., 100k + 15k / 4.7k -> 63.7 V):
    for r_top, r_bot, vref, rtol, vtol, lbl in (
        (115e3, 4.7e3, 2.5, RT_1_FULL, TL431B_FULL, "Backup 115k/4.7k 1% full-T + TL431B (2.5V +/-1.2%)"),
        (110e3, 4.7e3, 2.5, RT_1_FULL, TL431B_FULL, "Backup 110k/4.7k 1% full-T + TL431B (2.5V +/-1.2%)"),
        (100e3, 4.3e3, 2.5, RT_1_FULL, TL431B_FULL, "Backup 100k/4.3k 1% full-T + TL431B (2.5V +/-1.2%)"),
    ):
        vs = []
        for s in itertools.product((-1, 1), repeat=3):
            rt = r_top * (1 + s[0] * rtol)
            rb = r_bot * (1 + s[1] * rtol)
            vr = vref * (1 + s[2] * vtol) + s[2] * VIO_2903B
            vs.append(vr * (rt + rb) / rb)
        print(f"  (b) {lbl}: {min(vs):.2f}..{max(vs):.2f} V (nom {vref*(r_top+r_bot)/r_bot:.2f} V)")

    # (c) 14S charged to 4.1 V/cell = 57.4 V: window is 57.4 + 0.3 = 57.7 V to 59.95 V (2.25 V = 3.83 % total!)
    # Check if 1 % Basic resistors + ADR02A or TL431B fit 57.7 .. 59.95 V!
    for vref, vtol, lbl in ((5.0, REF50_FULL, "ADR02A (+/-0.18%)"), (2.5, REF25_FULL, "LM4040A (+/-0.76%)"), (2.5, TL431B_FULL, "TL431B (+/-1.2%)")):
        # Center at 58.85 V: ratio = 58.85 / vref - 1
        # At 1 % initial only vs 1 % full-T (+/-1.65 %)
        for rtol, rlbl in ((RT_1_INIT, "1% init"), (RT_1_FULL, "1% full-T")):
            # Worst-case divider gain tolerance for high ratio (~11-23x): ~(1+rtol)/(1-rtol) ~= +/-2*rtol
            # Plus hysteresis 0.28 V (release must be > 57.4 V)
            vnom = 58.85
            lo = (vref * (1 - vtol) - VIO_2903B) * (1 + (vnom / vref - 1) * (1 - rtol) / (1 + rtol))
            hi = (vref * (1 + vtol) + VIO_2903B) * (1 + (vnom / vref - 1) * (1 + rtol) / (1 - rtol))
            ok = (lo >= 57.70) and (hi <= 59.95) and (lo - 0.28 >= 57.40)
            print(f"  (c) 4.1V/cell (57.4V) fixed @58.85V [{rlbl} + {lbl}]: {lo:.2f}..{hi:.2f} V (span {hi-lo:.2f} V) -> {'PASS' if ok else 'FAIL'}")


if __name__ == "__main__":
    print("=== PART 1: ALL CORE COMPARATOR THRESHOLDS ===")
    print("--- 1. UVLO (U_CMP_A half 1) ---")
    sweep_uvlo(RT_1_INIT, REF25_VER, VIO_VER, "verify.py baseline (1% init, LM4040A 0.55%, 9mV)")
    sweep_uvlo(RT_1_FULL, REF25_FULL, VIO_2903B, "full -40..85C (1% full-T, LM4040A 0.76%, 4mV)")
    sweep_uvlo(RT_1_FULL, TL431B_FULL, VIO_2903B, "full -40..85C (1% full-T, TL431B 1.2%, 4mV)")

    print("\n--- 2. Midpoint window (U_CMP_MID halves 1 & 2) ---")
    sweep_midpoint(0.001, RT_1_INIT, VIO_VER, 27.83, "verify.py baseline (0.1% init, 9mV)")
    sweep_midpoint(RT_01_FULL, RT_1_FULL, VIO_2903B, 27.83, "full -40..85C (0.1% full-T, 4mV)")
    sweep_midpoint(RT_1_INIT, RT_1_INIT, VIO_2903B, 27.83, "1% init (4mV)")
    sweep_midpoint(RT_1_FULL, RT_1_FULL, VIO_2903B, 27.83, "1% full-T (4mV)")

    print("\n--- 3. Precharge ready (U_CMP_B half 1) ---")
    sweep_precharge_ready(0.001, RT_1_INIT, VIO_VER, "sim.py baseline (0.1% init, 9mV)")
    sweep_precharge_ready(RT_01_FULL, RT_1_FULL, VIO_2903B, "full -40..85C (0.1% full-T, 4mV)")
    sweep_precharge_ready(RT_1_INIT, RT_1_INIT, VIO_2903B, "1% init (4mV)")
    sweep_precharge_ready(RT_1_FULL, RT_1_FULL, VIO_2903B, "1% full-T (4mV)")

    print("\n--- 4. Over-voltage cutoff (U_CMP_C half 1) ---")
    sweep_ov(RT_01_VER, RT_1_INIT, REF25_VER, VIO_VER, "verify.py baseline (0.1%/0.2%, LM4040A 0.55%, 9mV)")
    sweep_ov(RT_01_FULL, RT_1_FULL, REF25_FULL, VIO_2903B, "full -40..85C (0.1% full-T, LM4040A 0.76%, 4mV)")
    sweep_ov(RT_1_INIT, RT_1_INIT, REF25_VER, VIO_2903B, "1% init + LM4040A 0.55%, 4mV")
    sweep_ov(RT_1_FULL, RT_1_FULL, REF25_FULL, VIO_2903B, "1% full-T + LM4040A 0.76%, 4mV")

    print("\n--- 5. Braking chopper tracking + fixed (U_CHOP_COMP halves 1 & 2) ---")
    sweep_chopper(RT_01_VER, RT_1_INIT, REF50_FULL, VIO_2903B, "verify.py baseline (0.1%/0.2%, ADR02A, 4mV)")
    sweep_chopper(RT_01_FULL, RT_1_FULL, REF50_FULL, VIO_2903B, "full -40..85C (0.1% full-T, ADR02A, 4mV)")
    sweep_chopper(RT_1_INIT, RT_1_INIT, REF50_FULL, VIO_2903B, "1% init + ADR02A, 4mV")
    sweep_chopper(RT_1_FULL, RT_1_FULL, REF50_FULL, VIO_2903B, "1% full-T + ADR02A, 4mV")

    proposal1_direct_per_pack()
    proposal2_ov_on_pack()
    proposal3_brake_options()

    print("\n=== PART 3: REFINED ALTERNATIVES (FULL -40..+85 C, 1 % BASIC RESISTORS) ===")
    # Alt A: Direct VBAT_PROT - VBUS_MOTOR precharge-ready sense (1x MMBT5401 + 1x BAT46W + 1x 1N4148W clamp + 2x 100k Basic)
    # Emitter on VBAT_PROT -> BAT46W -> R_E=100k -> Q_RDY(E); Base on VBUS_MOTOR; Collector -> R_C=100k to GND (clamped to +5V_PRI via 1N4148W).
    # Ready when V_C < REF25 (2.5 V) -> VBAT_PROT - VBUS_MOTOR < 2.5*(R_E/R_C)/alpha + V_BE + V_F(BAT46W).
    # At I_C = 25 uA: V_BE(MMBT5401) ~ 0.40..0.75 V, V_F(BAT46W) ~ 0.15..0.35 V -> sum 0.55..1.10 V; alpha >= 48/49 (0.980).
    alt_a = []
    for s in itertools.product((-1, 1), repeat=5):
        re_ = 100e3 * (1 + s[0] * RT_1_FULL)
        rc_ = 100e3 * (1 + s[1] * RT_1_FULL)
        vr = 2.5 * (1 + s[2] * REF25_FULL) + s[2] * VIO_2903B
        vj = 0.55 if s[3] < 0 else 1.10
        alpha = 48 / 49 if s[4] < 0 else 1.0
        dv = (vr / rc_) * (re_ / alpha) + vj
        alt_a.append(dv)
    print(f"  Alt A (Precharge ready direct dV, 100k/100k Basic): hands off at VBAT - VBUS = {min(alt_a):.2f}..{max(alt_a):.2f} V "
          f"(step <= {max(alt_a):.2f} V vs 6.0 V; @30V ready at {30-max(alt_a):.2f}..{30-min(alt_a):.2f} V vs 29.5 V compliance)")

    # Alt B: Direct VBUS_MOTOR - VBAT_RAW brake trigger (2x MMBT5401 + 2x BAT46W + R_BIAS=1M + R_E=18k + R_L=100k + R_HYS=1.5M + LM4040A on VCHOP)
    # While brake is OFF, CHOP_DRV_OUT = 0 V, so R_HYS (1.5M) parallels R_L (100k) -> R_L_eff = 93.75 kOhm.
    # While brake is ON, CHOP_DRV_OUT = 14.3 V (max 15.1 V), raising V_C2 by V_drv * R_L / (R_L + R_HYS) -> dV_hys = V_drv * R_E / R_HYS.
    for re_nom, rl_nom, rhys_nom, dv_junc, lbl in (
        (18e3, 100e3, 1.5e6, 0.060, "18k/100k, R_HYS=1.5M, discrete MMBT5401+BAT46W +/-60mV"),
        (20e3, 100e3, 1.5e6, 0.060, "20k/100k, R_HYS=1.5M, discrete MMBT5401+BAT46W +/-60mV"),
    ):
        dvs = []
        for s in itertools.product((-1, 1), repeat=5):
            re_ = re_nom * (1 + s[0] * RT_1_FULL)
            rl_ = par(rl_nom * (1 + s[1] * RT_1_FULL), rhys_nom * (1 + s[4] * RT_1_FULL))
            vr = 2.5 * (1 + s[2] * REF25_FULL) + s[2] * VIO_2903B - (IB_2903B * rl_ if s[2] < 0 else 0.0)
            dv = (vr / rl_) * re_ + s[3] * dv_junc
            dvs.append(dv)
        hys_max = (15.8 - 0.7) * (re_nom * (1 + RT_1_FULL)) / (rhys_nom * (1 - RT_1_FULL))
        print(f"  Alt B (Brake direct dV + LM4040A, {lbl}): dV_on = {min(dvs):.3f}..{max(dvs):.3f} V "
              f"(at 58.8V: {58.8+min(dvs):.2f}..{58.8+max(dvs):.2f} V; hys_max={hys_max:.3f} V, release >= +{min(dvs)-hys_max:.3f} V)")

    # Alt C: OV on VBAT_PROT with 100k+15k / 4.7k and R_OV_10S = 1.8k (all 1 % Basic) + LM4040A
    sweep_ov(RT_1_FULL, RT_1_FULL, REF25_FULL, VIO_2903B,
             label="Alt C: VBAT_PROT 100k+15k / 4.7k, R_OV_10S=1.8k (all 1% Basic) + LM4040A",
             r_top=100e3, r_t2=15e3, r_bot=4.7e3, r_10s=1.8e3)

    # Alt D: Direct per-pack midpoint with NPN(MMBT5551) + PNP(MMBT5401) V_BE cancellation
    # Bottom pack: 100k (+ 1k adapter) / 22k -> 13.48..14.49 V (or 100k / 24k -> 12.50..13.55 V? Let's check 22k and 24k!)
    for rb_nom in (22e3, 24e3):
        vs = []
        for s in itertools.product((-1, 1), repeat=4):
            rt = 100e3 * (1 + s[0] * RT_1_FULL) + 1e3 * (1 + s[1] * RT_1_FULL)
            rb = rb_nom * (1 + s[2] * RT_1_FULL)
            vr = 2.5 * (1 + s[3] * REF25_FULL) + s[3] * VIO_2903B
            vs.append(vr * (rt + rb) / rb)
        print(f"  Alt D bottom (100k+1k / {rb_nom/1e3:g}k, 1% full-T + LM4040A): {min(vs):.2f}..{max(vs):.2f} V")
    # Top pack: NPN MMBT5551 emitter follower (base on BAT_MID_IN, emitter -> 100k to GND) drives PNP MMBT5401 base.
    # V_E(PNP) = V_mid - V_BE(NPN) + V_BE(PNP) -> net delta_VBE = +/-60 mV over -40..85 C!
    # R_E = 100k, R_C = 18k (or 20k): V_top_nom = 2.5 * (100/18) = 13.89 V (or 100/20 = 12.50 V -> use 18k!).
    for rc_nom in (18e3, 18.2e3, 20e3):
        vs = []
        for s in itertools.product((-1, 1), repeat=5):
            re_ = 100e3 * (1 + s[0] * RT_1_FULL)
            rc_ = rc_nom * (1 + s[1] * RT_1_FULL)
            vr = 2.5 * (1 + s[2] * REF25_FULL) + s[2] * VIO_2903B
            dvbe = 0.060 * s[3]
            alpha = 48 / 49 if s[4] < 0 else 1.0
            imid_drop = 0.17 if s[3] < 0 else 0.09  # bottom divider current * 1k adapter resistor
            v_top = (vr / rc_) * (re_ / alpha) + dvbe - imid_drop
            vs.append(v_top)
        print(f"  Alt D top (NPN+PNP 100k/{rc_nom/1e3:g}k, 1% full-T + LM4040A): {min(vs):.2f}..{max(vs):.2f} V")

