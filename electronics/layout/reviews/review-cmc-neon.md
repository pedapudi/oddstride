# Motor-Bus CAN Common-Mode Choke and TVS Review

## 1. Choke requirements and relevance
- **Emissions (EME):** Suppresses 1–100 MHz harness radiation from driver asymmetry. Not needed: no EMC test is planned, harnesses are <0.5 m inside one chassis, and `TCAN1042HGV` passes IEC 62228-3 / SAE J2962-2 chokeless (TI `SLLSES7` §1, §12.1; TI *Chokeless CAN* white paper, 2016).
- **Common-mode offset:** Not served. At 100 µH, |Z_CM| is 0 Ω (DC), 13 Ω (20 kHz), and 63 Ω (100 kHz), blocking none of the DC/PWM IR drop on battery negative (shared in XT30(2+2), no CAN GND). `ISO7721` isolation and `TCAN1042HGV`'s ±30 V VCM handle offset (`SLLSES7` §7.6).
- **HF immunity (EMI):** Only plausible role—blocking 1–100 MHz BLDC switching noise (60 A continuous) coupled onto adjacent CAN wires. Without split-termination ground caps (omitted per L3/L51), low-MHz attenuation into high receiver impedance is weak, while adding short-circuit flyback risk (TI `SLLA271`, pp. 1–6).

## 2. 100 µH (`ACT1210L-101-2P-TL00`) at 5 Mbit/s CAN-FD
- **Family mismatch:** While 51–100 µH is common for CAN-FD, `ACT1210L-101-2P-TL00` (100 µH, 1.5 Ω max DCR/line, 150 mA, 80 V) targets A2B/C2B buses, not CAN-FD (TDK `cmf_automotive_signal_act1210l_en.pdf`, p. 1). TDK's 2–8 Mbit/s CAN-FD line is `ACT1210D` (51/100 µH), wound for low leakage inductance, stray capacitance, and Scd21 mode conversion against 200 ns bit ringing (`cmf_automotive_signal_act1210d_en.pdf`, p. 1).
- **SI and transient risks:** Uncharacterized leakage inductance rings with bus capacitance at 5 Mbit/s; winding imbalance adds bit asymmetry (Δt_Bit) TDC cannot fix. Loop delay is already tight for a 200 ns bit (`TCAN1042HGV` t_LOOP 110 ns typ/~175 ns max, `SLLSES7` §7.9; `ISO7721` round-trip 22 ns typ/34 ns max, `SLLSEU0`), plus 3 Ω loop DCR into a 58.6 Ω bus. TI `SLLA271` warns of >65 V inductive kickback between choke and PHY on short-to-supply switching (unclamped with `D_CAN_TVS` connector-side). TI marks the choke optional (`SLLSES7` §12.1).

## 3. Recommendation for `L_CAN_CMC_1..4`
- **Drop** all four chokes (DNP pads + 8× 0 Ω bridges save 0 mm² and add a new part type).
- **Savings:** 4 parts, 1 Extended type (`C307643`), 58.9 mm² courtyard (4×4.6×3.2 mm) in the 13.3 mm isolated strip.
- **Risk:** Lower 10–100 MHz common-mode rejection under motor PWM coupling.
- **Bench trigger:** Under full 12-motor dynamic/regen load, log FDCAN errors (TEC/REC, CRC/stuff/form) and scope CANH/CANL to `CAN_ISO_GND` and CANH–CANL at `U_CAN_PHY` (≥100 MHz). Add a 51 µH CAN-FD choke (`ACT1210D-510-2P` + split cap) only if PWM-correlated errors clear with a clip-on ferrite on the GH3 pair, HF common-mode exceeds ±15–20 Vpk (near ±30 V VCM), or eye margin drops below 0.9 V dominant / 0.5 V recessive.

## 4. TVS check (`D_CAN_TVS_1..4`: `PESD2CANFD24V-TR`)
- **Ratings vs. bus:** `parts.csv` fits `TCAN1042HGV` ("H": **±70 V** bus fault, not ±58 V non-H) with **±15 kV unpowered / ±8 kV powered IEC 61000-4-2 contact ESD** (`SLLSES7` §7.1–7.3). `PESD2CANFD24V-T` has V_RWM=24 V, V_BR=25.5–35.5 V (30 V typ at 10 mA), I_PPM=2.6 A, and C_d=5.2 pF typ/6 pF max (Nexperia `PESD2CANFD24V-T`, Tables 5–6, pp. 3–4).
- **Verdict — Drop:** 6 pF is negligible at 5 Mbit/s, but 24 V standoff / 25.5 V min breakdown fails on a 30–42 V pack (58.8 V max per D1a) sharing XT30(2+2): a CAN-to-VBAT short destroys the TVS and negates the PHY's ±70 V rating. Dropping saves 4 parts, 1 Extended type (`C552486`), and 52.5 mm².

**Recommendation:** Drop `L_CAN_CMC_1..4` and `D_CAN_TVS_1..4` (saving 8 parts, 2 Extended types, 111.4 mm²), relying on `TCAN1042HGV`'s chokeless ±70 V / ±15 kV ESD ratings and adding a 51 µH CAN-FD choke only if bench load tests trigger it.
