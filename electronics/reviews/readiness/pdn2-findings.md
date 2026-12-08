# pdn2 (computer power board): readiness findings

Board: `tools/out/pdn2/pdn2.kicad_pcb` at main 96f7057; sources `pdn2/`; parts and pads from `reviews/readiness/data/pdn2-*.csv`.
Pin tables behind this review: `pins/*.csv` (this agent wrote the 12 pdn2/breakout6 types; the shared TMP1075, TPS48111, LM2903B, LM4040, SS210, KT-0603R, PA100V220, SM05B and XT30(2+2) tables are the pdn agent's), `nets-pdn2.csv`, and the checker output `PIN-AUDIT-pdn2.csv`.
Datasheets read: TI LM5146-Q1 SNVSB32B (Jun 2021), TI TPS25982 SLVSEI3D (May 2026), TI TPS4811-Q1 SLUSEE5E (Apr 2026), TI TMP1075 SBOS854F (Jun 2024), TI LM4040 SLOS456Q, Amass XT30PW-F spec V1.2, Amass XT30PW(2+2)-M spec (LCSC C19268030), COILMX MTP2915 spec Rev A/0, SMC MBRB20100CT N0791 Rev B, Infineon BSC040N10NS5 Rev 2.3 (same family as BSC070N10NS5), RobStride RS02 manual p.5 (XT30(2+2) port face).

## Must fix before ordering

### 1. U_BUCK (LM5146-Q1) footprint `board:VQFN-20_RGY0020G` has the wrong land pattern: every side pin lands between two pads

- **What is wrong.** The footprint puts nine pads on each long side (pins 1-9 at x = -1.65, pins 12-20 at x = +1.65, y = -2.0 to +2.0 in 0.5 mm steps) and pins 10 and 11 on the bottom at x = ±0.375. The real RGY package has **eight** pins per long side and **two per short side**: pins 1 and 20 on the top short side, pins 10 and 11 on the bottom short side.
- **Evidence.** LM5146-Q1 SNVSB32B Figure 6-1 (p.4) shows 1 and 20 on top and 10 and 11 at the bottom. The RGY0020E land pattern (p.56; RGY0020B p.59 is identical) gives side pads at x = ±1.65 (3.3 span), y = -1.75 to +1.75 (14 × 0.5 pitch), and top/bottom pads at y = ±2.15 (4.3 span), x = ±0.75 ("(0.75) TYP"). KiCad's stock `Package_DFN_QFN:Texas_RGY_R-PVQFN-N20_EP2.05x3.05mm` has the same perimeter: pin 1 (-0.75, -2.15), pins 2-9 (-1.65, -1.75 … +1.75), 10/11 (∓0.75, +2.15), 12-19 (+1.65, +1.75 … -1.75), 20 (+0.75, -2.15). Footprint file: `tools/out/pdn2/lib.pretty/VQFN-20_RGY0020G.kicad_mod` (identical to `pdn2/lib.pretty/`). The EP (1.7 × 2.7) is correct.
- **Consequence.** The side pads are offset 0.25 mm (half the pitch) from the package leads. Each lead sits between two footprint pads, so, for example, real pin 2 (RT) bridges footprint pads 1 (EN) and 2 (RT), and real pin 19 (SW) bridges pads 19 (SW) and 20 (VIN). Pins 1, 20, 10 and 11 have no pad under them at all. The buck cannot work, and it may put SW onto VIN or BST onto HO. A respin is certain.
- **Why the checks missed it.** The netlist pin names are right, the PCB matches the netlist, and DRC passes. `check_pins.py` passes U_BUCK because it compares names, not pad coordinates.
- **Sureness:** high. The datasheet drawing, the TI land pattern and the stock KiCad footprint agree with each other, and the custom footprint disagrees with all three.
- **Cheapest fix.** Replace the 20 perimeter pads with the TI RGY0020E land and keep the 1.7 × 2.7 EP and its four vias. Then reroute the U_BUCK pins. Pins 1 (EN) and 20 (VIN) move to the north short side, and pins 2-9 and 12-19 each shift 0.25 mm. Rerun `layout/pdn2/pin1_buck.py`, which places the pin-1 dot from pad 1, then rerun DRC. Re-check the HO/LO/BST/SW and FB/COMP routing after the move. A pin swap cannot fix this; the copper must change.

## Should fix (cheap, before ordering)

### 2. XT30PW-F outlets (J_UMBILICAL_PDN, J_PDN_EXT_XT30): which contact is + is not established
- The footprint puts + on pad 1 (the square pad, the -x contact) and - on pad 2. Amass's XT30PW-F drawing (spec V1.2 p.2) gives hole sizes and positions but no polarity mark. The footprint description and HAND-FIT.md both say the + side "has not been checked on a real part".
- The convention elsewhere is consistent. The RobStride RS02 port (manual p.5 photo) has VBAT+ at the square end and GND at the chamfered end. The XT30(2+2) footprint follows that (pad 2 = - beside the signal pins).
- **Risk.** The umbilical cable is owner-made between two boards that share this footprint convention, so a mismatch only mislabels it. **12V EXT, however, feeds third-party peripherals on their own XT30 leads.** If the footprint's + is the housing's chamfered end, those devices get -12 V. D_EXT_CLAMP would then conduct, and the eFuse would see a short.
- **Sureness:** medium. It cannot be settled from the drawing.
- **Fix.** Before ordering, look at one XT30PW-F (or a clear maker photo) and confirm that pad 1, at the -x hole viewed from the top with the mating face toward -y, is the square-cornered contact. If it is not, swap the pad numbers in `XT30PW-F.kicad_mod`. That is a net swap on two pads, before routing is frozen.

### 3. No probe points for the stage-by-stage bring-up
- Only TP_12V_LOGIC and TP_GND exist. BUCK_RAW, +12V_SUP, BUCK_EN, BUCK_VCC, BUCK_SS, OVP_INP, CUT_REF and +12V_EXT have no test pad.
- Most of these can be probed on part pads: the C_RAW_x through-hole legs, C_12V_1/2, C_BUCK_VCC, C_BUCK_SS, the R_OVP_INP_PU 0603 pad, U_CUT_REF and the J_PDN_EXT_XT30 pin. BRINGUP-pdn2.md names each one. This is acceptable and not a respin risk.
- Optional: add 1.5 mm pads on BUCK_EN and OVP_INP if room appears during the U_BUCK reroute. These are the two logic nodes that decide whether the buck and the switch are on.

### 4. JLC placement preview for the custom footprints
- U_BUCK (after the fix), U_LOGIC_EFUSE, U_USBC_EFUSE, U_OVP, U_BUCK_TEMP, R_BUCK_CS, L_BUCK and the four PG-TDSON MOSFETs are rotation-sensitive. JLC places them by its own models, so check pin 1 on each in JLC's DFM/placement preview before paying.
- Polarized two-pin parts need the same check: LED_12V, D_*, the SOT-23s and D_RAW_CLAMP.
- This catches CPL rotation errors without a respin (`jlc_rotation.py` exists for this).

## Lower-risk notes (no change needed for the first order)
- **BSS138 shifter back-feed.** If the logic board's +3V3_CLEAN is up while the motor core is off (for example the logic board powered from USB on the bench), the shifter misbehaves. Each BSS138 has its gate at 3.3 V and its source pulled up to 3.3 V, and its drain sits on the core's unpowered 5 V pull-ups. The body diode then conducts and turns the channel on. The 3.3 V telemetry bus is held low, and about 1 mA flows into the core's 5 V rail through its pull-ups. In the robot this cannot happen: the logic board is powered only through pdn2, which runs from the core. On the bench, expect the PDN bus to be stuck in that configuration. Sureness: high (standard BSS138 shifter behaviour).
- **J_PDN_TELEM_QWIIC pin 1 is open by design.** The logic side's pin 1 is LOGIC_GND. pdn2 leaves it unconnected, so the I2C return runs through the XT30 umbilical ground. `pdn2/verify.py` line 611 checks this deliberately. A GH cable with all four wires fitted is fine.
- **Stale decision rows.** DECISIONS.md P22, P29, P33 and P37 still describe the LTC4368-2, the SER2918H inductor, the TCA9534 and a 976 Ω ILIM resistor. The board carries the TPS48111, MTP2915, TMP1075 ALERT and a 680 Ω resistor (D107, P44-P46). The netlist and the newer rows agree with the board. Confusing at bring-up only.

## I2C devices on pdn2
| Device | Bus segment | Address | Straps (TMP1075 SBOS854F Table 7-2) | Supply | Pull-ups |
|---|---|---|---|---|---|
| U_BUCK_TEMP TMP1075DGKR | PDN_I2C_SDA/SCL (3.3 V telemetry segment, J_PDN_TELEM_QWIIC pins 3/4) | **0x4A** (1001 010) | A2 = GND, A1 = V+, A0 = GND | +3V3_TELEM, from the logic board's +3V3_CLEAN | none on pdn2. The logic board has R_SUP_I2C_SDA_PU and R_SUP_I2C_SCL_PU, 2.2 kΩ to +3V3_CLEAN |
| Q_I2C_SDA / Q_I2C_SCL BSS138 (not addressed) | bridge 3.3 V segment ↔ PDN_PRI_I2C_SDA/SCL (5 V, J_LINK_SIG pins 3/4) | — | gate on +3V3_TELEM | — | 5 V side: none on pdn2. They must be on the motor core (P23); the coordinator should confirm |

The TMP1075 is the only addressed device. The TCA9534 at 0x20 was removed on 2026-12-07 (P28). The TMP1075 powers up with THIGH 80 °C and TLOW 75 °C (register defaults 5000h and 4B00h). Its open-drain ALERT drives USBC_EN, the 12V EXT eFuse enable.

## Board-side pin maps for the cross-board links (coordinator checks the other side)
- **J_LINK_PWR**, XT30PW(2+2)-M, right angle. Mating face toward the top edge, about 1 mm proud of it.
  - Pad 1: VBAT_AUX (+, square end).
  - Pad 2: GND (-, chamfered end, beside the signal pins). This agrees with the RobStride port face, GND beside CAN.
  - Pads 3 and 4: LINK_LOOP. They are shorted together on pdn2 and complete the arm loop. Which signal hole is contact 3 is unverified, but it does not matter here because both carry the same net.
- **J_LINK_SIG**, SM05B-GHS-TB, right angle, rotation 180, opening toward the top edge:
  - Circuit 1: AUX_EN, at the +x end of the row.
  - Circuit 2: GND.
  - Circuit 3: PDN_PRI_I2C_SDA (5 V).
  - Circuit 4: PDN_PRI_I2C_SCL (5 V).
  - Circuit 5: +5V_LINK, which feeds PROT_5V through 10 Ω.
  - JST circuit number = KiCad pad number in the stock footprint.
- **J_UMBILICAL_PDN**, XT30PW-F: pad 1 +12V_LOGIC, pad 2 GND, pegs not connected. The logic board's J_UMBILICAL_LOGIC pad 1 is +12V_LOGIC (verify.py line 615).
- **J_PDN_EXT_XT30**, XT30PW-F: pad 1 +12V_EXT, pad 2 GND.
- **J_PDN_TELEM_QWIIC**, BM04B-GHS-TBT, vertical: pin 1 not connected, pin 2 +3V3_TELEM (input), pin 3 PDN_I2C_SDA, pin 4 PDN_I2C_SCL. The logic board's J_QWIIC_SUP_PDN has 1 LOGIC_GND, 2 +3V3_CLEAN, 3 SUP_I2C_SDA, 4 SUP_I2C_SCL, which matches.

## Checked, fine
- **U_BUCK LM5146-Q1, pin functions.** All 21 netlist pin names and nets match Table 6-1:
  - EN, RT (39k + 2.7k to GND), SS (100 nF), FB, COMP, AGND, SYNCIN to GND (diode emulation) and VCC are connected as the table requires.
  - ILIM goes through 680 Ω to the shunt's LS-source Kelvin tap, and PGND goes to the shunt's ground-side tap. This is the table's "shunt in the LS source" option.
  - Pin 15 (EP, electrically isolated) is on GND. NC 9/16, SYNCOUT and PGOOD are open, which is allowed.
  - Abs max: VIN at most 96.8 V against 100 V; BST at most 109 V against 110 V; BST-SW at most VCC 12.2 V against 14 V; VCC fault at most 13.7 V against 14 V. P45 excludes the welded-switch case.
  - Only the footprint geometry is wrong (finding 1).
- **U_LOGIC_EFUSE / U_USBC_EFUSE TPS259827ONRGER on `VQFN-24_RGE0024M`.**
  - Variant: no OVLO, circuit breaker. That suits 12 V, which would trip the 16.9 V-OVLO variant's margin poorly.
  - Pins: all 26 pads match Table 5-1. IN is 1-3, 16 and thermal pad 25; GND is 4, 5, 14 and thermal pad 26; EN 6; ITIMER 7 open (allowed: "fastest"); ILIM 8 to 150 Ω or 220 Ω (the RILIM range is 82-1650 Ω); IMON 9 open (output, no "do not float" note); RETRY_DLY 10 to 10 nF; NRETRY 11 to GND (retry indefinitely); LDSTRT 12 to GND (feature unused, as the table requires); PG 13 open; dVdt 15 to 10 nF; OUT 17-24.
  - Footprint: pad centres ±1.9125, 0.5 pitch, EP 25 2.7 × 1.45 at y -0.625 and EP 26 2.7 × 0.85 at +0.925 all match the RGE0024M land pattern (p.56).
  - EN: the dividers give 2.16-3.07 V against a 7 V abs max.
  - Pads 25 and 26 are soldered and pasted (pad 25 has 3 vias; pad 26 joins the F.Cu GND pour).
  - D_LOGIC_OUT and D_EXT_CLAMP at the outputs are the Schottky clamps TI asks for (SLVSEI3D §8.4).
- **U_OVP TPS48111LQDGXRQ1 on `VSSOP-19_DGX0019A`.**
  - Pins: all 19 match Table 5-1 (TPS48111 column). EN/UVLO = BUCK_EN; INP_G to GND (G unused) and G 11 left floating, both as the table says; INP from the comparator with a 10k pull-up; FLT_T and FLT_I open (open-drain, unused); IMON, IWRN, TMR and DIODE to GND (features disabled, as the table says); BST 470 nF to SRC; PD to the gate; PU through 1 MΩ; CS+ = CS- = ISCP = VS = BUCK_RAW (current sense unused; ISCP tied to CS-, as the table says).
  - Footprint: 4.4 mm row pitch, 1.45 × 0.3 pads, 0.5 pitch, no pin 16. Matches the DGX0019A land pattern (p.48).
  - Gate drive: PD/PU - SRC is about 12 V against 16 V.
- **U_BUCK_TEMP TMP1075DGKR on the custom DGK.**
  - Pins: 1 SDA, 2 SCL, 3 ALERT (USBC_EN, open drain into the 100k/22k divider), 4 GND, 5 A2 = GND, 6 A1 = V+, 7 A0 = GND, 8 V+. Matches Fig 5-2 and Table 5-1. Address 0x4A.
  - Footprint: pads 1-4 run counter-clockwise along one row at 0.65 pitch, rows 4.22 mm apart with 1.625 mm pads. The outer extent is 5.85 mm, the same as TI's land.
- **U_OV_CMP LM2903BIDR SOIC-8.** Pins: 1 OUT1, 2 IN1-, 3 IN1+, 4 GND, 5 IN2+, 6 IN2-, 7 OUT2, 8 VCC. The OV channel pulls INP low when BUCK_RAW × 28/178 exceeds 2.115 V. The UV channel pulls BUCK_EN low when VBAT × 13/163 falls below 2.115 V. Both polarities are correct.
- **U_CUT_REF LM4040AIM3X-2.5 SOT-23.** Pin 1 cathode = CUT_REF, pin 2 anode = GND, pin 3 left open (SLOS456Q Fig 5-1: "*" pin must float or go to pin 2).
- **Q_BUCK_HS, Q_BUCK_LS, Q_OVP_FWD, Q_OVP_FWD_2 BSC070N10NS5.** Pins 1-3 S, 4 G, 5-8 plus the tab D (KiCad pad 5), per the family pin diagram.
  - HS: drain VBAT_AUX, source SW. LS: drain SW, source to the shunt.
  - Disconnect FETs: drain BUCK_RAW, source +12V_SUP. The body diode points from the load back to BUCK_RAW, so the FET blocks forward when off, as an OV cut-off needs.
  - VGS: at most 12.2 V (buck) and about 12 V (TPS48111) against ±20 V.
- **Q_I2C_SDA/SCL BSS138.** SOT-23 1 G, 2 S, 3 D. Gate on +3V3_TELEM, source on the 3.3 V side, drain on the 5 V side: the standard bidirectional shifter.
- **D_RAW_CLAMP MBRB20100CT, TO-263-3_TabPin2.** Pads 1 and 3 are the anodes (BUCK_RAW); pad 2 (lead and tab) is the common cathode (VBAT_AUX). This clamps a raw-rail overshoot into the input. VR is at most 96.8 V against 100 V; verify.py already lists this as an open item.
- **Two-pin diodes.** D_GATE_BIAS (B5819W, +12V_SUP → BUCK_VCC), D_BUCK_VIN (SM4007PL, VBAT_AUX → VIN), D_EXT_CLAMP and D_LOGIC_OUT (cathode on the outlet, anode on GND) all have the cathode on pad 1, as in the KiCad SOD-123/SOD-123F/SMA footprints. The circuit directions make sense.
- **LED_12V.** Cathode (pad 1) to GND, anode through 4.7k from +12V_SUP.
- **Polarized capacitors.** C_BUCK_IN has + on VBAT_AUX and - on the damper branch. C_RAW_1, C_RAW_2 and C_RAW_3 have + on BUCK_RAW (pad 1, square). All match the KiCad CP_Radial convention and HAND-FIT.md.
- **L_BUCK MTP2915-6R8MC.** Two 4.8 × 4.5 terminals 10 mm apart centre to centre, and a 4.8 × 4.5 mounting pad on the opposite face 22.5 mm away. Matches COILMX spec p.3. The mounting pad has no net.
- **R_BUCK_CS Kelvin.** Sense tabs 3 and 4 are F.Cu-only net-tie tabs off the inner corners of pads 1 and 2. BUCK_ILIM_K leaves pad 3 on 0.18 mm tracks to R_BUCK_ILIM; BUCK_PGND_K leaves pad 4 to U_BUCK PGND and C_BUCK_VCC. No pour reaches either tab. The current pads have 2 vias each.
- **U_BUCK EP.** Soldered and pasted, 4 vias, on the F.Cu GND pour.
- **Connector geometry and orientation.**
  - J_LINK_SIG (stock SM05B footprint) at rotation 180: opening faces the top edge, courtyard 0.06 mm from it.
  - J_PDN_TELEM_QWIIC (stock BM04B): vertical, mates square to the component face.
  - J_LINK_PWR: XT30(2+2) holes 2 × 2.0 mm at 5.00 pitch; signal holes 3.85 mm from pad 2, at 1.23 and 3.23 mm toward the face. Matches the Amass installation drawing (p.3).
  - XT30PW-F: 2 × 1.7 mm contacts 5.00 apart; 2 × 1.0 mm pegs 11.00 apart, 5.00 toward the face. Matches Amass p.2. The face is at about y = 0.5, on the edge.
- **Power-up and power-down (the netlist agrees with POWER-SEQUENCE.md).**
  - VBAT_AUX alone: BUCK_EN is held low by the 47k, and by OUT2 once +5V_LINK is up and VBAT is below 27.16 V. The LM5146 is in shutdown; the TPS48111 EN is low.
  - Without +5V_LINK, OVP_INP's pull-up is dead, so INP is low and the output switch stays off even if AUX_EN is high.
  - Pulling J_LINK_SIG drops AUX_EN, BUCK_EN and the switch together.
  - LM5146 VCC is fed from +12V_SUP only after the switch closes (the internal 7.5 V LDO runs at start). VCC is always at most VIN, because VIN comes from VBAT_AUX and back-feed from +12V_SUP reaches it only through two diodes.
  - The logic eFuse EN takes about 0.32 s to reach 1.2 V (22 µF × 18 kΩ), more than the 148 ms P27 asks for.
  - No I/O drives an unpowered chip, except the BSS138 case in the notes above.
- **checker FAIL and REVIEW rows judged** (`PIN-AUDIT-pdn2.csv`: 89 PASS, 91 REVIEW, 6 FAIL). All are false alarms:
  - U_BUCK_TEMP SDA/SCL "pull-up: none": the pull-ups are on the logic board (2.2k to +3V3_CLEAN).
  - U_OVP FLT_I "pull-up": the pin is unused and open drain, so leaving it open is fine.
  - NRETRY (both eFuses) and U_OVP IMON "one driver": both are datasheet-mandated ties to GND.
  - REVIEW rows: pin-name spellings (EN vs EN/UVLO, 1OUT vs OUT1, connector circuit numbers), relative gate and diode limits (checked by hand above) and UNSURE rows (see below).

## Could not verify
- **BSC070N10NS5's own datasheet.** The cached copies are empty and the web mirror refused the download. The pin map and VGS come from BSC040N10NS5 (same OptiMOS 5, same PG-TDSON-8). Sureness: high on the pinout, since every PG-TDSON-8 OptiMOS uses it.
- **BSS138 R+O (C7420339) maker sheet.** Not retrievable. The generic SOT-23 G/S/D pinout is assumed. The parts note says the logic board uses the same type, so any error would be common to both boards.
- **B5819W SL, SM4007PL, HoYLR2512, LKML2502A331MF maker sheets.** Not opened. Their polarity follows the KiCad pad-1 convention; these are standard packages.
- **XT30PW-F + contact.** Not on the drawing (finding 2).
- **TPS25982 IMON left floating.** The datasheet does not say "do not leave floating" for IMON (it does for EN, ILIM and LDSTRT). Treated as allowed; sureness medium-high.
