# Motor core (`pdn`): readiness findings before ordering

Board reviewed: `tools/out/pdn/pdn.kicad_pcb` on the `readiness` worktree at main 96f7057, with `pdn/parts.csv` and `pdn/netlist.csv`. Six layers, 130 x 116 mm. Another agent is changing this board on branch `core-cuts` (Extended-part cuts, a third main transistor per stage, the power button moving to a JST GH 3-pin, and the eleven 22 µF polymers moving to hand-fit). Each finding says whether that work is likely to change it.

The pin-by-pin audit trail is in `pins/<MPN>.csv` (39 part types owned by this board), `nets-pdn.csv` and `PIN-AUDIT-pdn.csv` (from `check_pins.py pdn`: 189 PASS, 135 REVIEW, 7 FAIL). Every FAIL and every substantive REVIEW row is judged below. The remaining REVIEW rows are datasheet-versus-netlist name spellings (for example `OUT1` against `1OUT`) and relative limits that are listed under "checked, fine".

Datasheets used are cited in each pins file. TI sheets were fetched from ti.com on 2026-12-08, other parts from their LCSC datasheet links, and the Infineon and JST sheets from the copies cached under `/home/sunil/git/oddstride/electronics/tools/`.

## Must fix before ordering

None found. No pin map, footprint or connection error was found that would force a respin.

## Should fix (cheap, before ordering)

### S1. The XT30(2+2) signal-pin holes are 0.9 mm for 0.6 mm square pins (`J_LINK_PWR`, and the same footprint on pdn2)
- **What:** `board:XT30PW-2P2-M` pads 3 and 4 (`ESTOP_LOOP_L` and `ESTOP_LOOP_A`, the arm loop) are drilled at 0.9 mm. The Amass drawing gives the signal pins as 0.60 x 0.60 mm, and the diagonal of a 0.60 mm square pin is 0.85 mm. A JLC plated hole can finish up to 0.08 mm under nominal (0.82 mm), and a pin that is really 0.64 mm square has a 0.91 mm diagonal. Either case stops the pin entering the hole. The connector is hand-fitted, so the board is not scrapped, but the loop pins would have to be filed down, or the hole drilled out, which strips its plating.
- **Evidence:** Amass XT30PW(2+2)-M specification (LCSC C19268030) p.3, "Installation hole dimensions": `2-0.60*0.60`. The 1.9 mm power holes on the same drawing are 0.3 mm over their 1.6 mm pins. Footprint `tools/out/pdn/lib.pretty/XT30PW-2P2-M.kicad_mod` pads 3 and 4 have `(drill 0.9)`. The file is identical in `tools/out/pdn2/lib.pretty/`.
- **How sure:** medium. Whether a 0.9 mm hole fails depends on the real pin size and the hole tolerance, and neither has been measured.
- **Fix:** drill pads 3 and 4 at 1.0 mm in both boards' copy of the footprint. The 1.42 mm pads keep a 0.21 mm ring, and the 2.0 mm spacing between the two pads is unchanged. Alternatively, measure a pin before ordering.
- **core-cuts:** not affected.

### S2. The TOLL drain tabs carry solid paste, not Infineon's windowed stencil (`Q_ID_1/2`, `Q_HS_1/2`, `Q_CHOP`)
- **What:** The local footprint `board:Infineon_PG-HSOF-8-1` has the same copper as the stock KiCad footprint. When the paste windows were folded into the pads (`pdn/CHANGES.md`, "Local copies of 8 footprints"), the paste became the whole pad: the drain tab is pasted solid at a −0.23 mm margin. The stock footprint uses Infineon's pattern of 42 Ø1 mm apertures. Each tab also has 77 vias of 0.3 mm in the pad. Solid paste on that much area can float or tilt the package and leave the gate or source leads short of solder. This is the "Solid 66.9 mm² TOLL paste" item in `reviews/test-pcb-plan-neon.md`.
- **Evidence:** Infineon IPT025N15NM6 datasheet rev 2.0 p.11, Fig. 2 (stencil apertures 42 x Ø1). `/usr/share/kicad/footprints/Package_TO_SOT_SMD.pretty/Infineon_PG-HSOF-8-1.kicad_mod` against `tools/out/pdn/lib.pretty/Infineon_PG-HSOF-8-1.kicad_mod`.
- **How sure:** medium that it lowers assembly yield. It is not a respin, because only the stencil changes, but the stencil is generated from this board's paste layer.
- **Fix:** give pad 3 a paste ratio of about −50 % in the footprint, or restore the windowed apertures. Order "epoxy filled and capped" vias (POFV, free on six layers at JLC) so the 77 tab vias do not wick solder.
- **core-cuts:** affects the added third transistors too (same footprint).

### S3. The LM5017 exposed pad has no vias (`U_BUCK_5V` pad 9)
- **What:** The F.Cu ground pour covers the exposed pad and connects it, but there is no via in the pad and only one ground via within 4 mm of it. TI asks for the pad to be soldered to the system ground plane, which means vias to the inner ground.
- **Evidence:** LM5017 SNVS783K Table 5-1, "EP: Solder to the system ground plane". A pcbnew query on the routed board found 0 vias in pad 9.
- **How sure:** high that the vias are missing. Low that it matters: the 5 V load is small (the LM5017 is rated 0.6 A), so the chip loses well under 0.5 W.
- **Fix:** add four to six 0.3 mm filled vias in the exposed pad to the In-layer ground.
- **core-cuts:** not affected unless the buck is changed.

### S4. Known and still open: INA237 VBUS and IN± are rated 85 V, and the input TVS clamps at up to 96.8 V (`U_PDN_INA238`)
- **What:** `check_pins.py` fails pins 8, 9 and 10 against the 5.0SMDJ60CA's 96.8 V clamping voltage. The design has already recorded this as open item P08 in `pdn/CHANGES.md`: the modelled plug-in peak is 82.3 V, and the battery resistance, cable and capacitor values behind that model are assumptions. Every other part on `VBAT_PROT` is rated 100 V.
- **How sure:** high that the rating gap exists. The risk depends on the measured plug-in transient.
- **Fix:** none before ordering beyond what P08 already says. Measure the plug-in peak at `TP_VBAT_PROT` during bring-up (BRINGUP step 6).
- **core-cuts:** if the Extended-part cuts replace the INA237, recheck the new part's VBUS rating.

## Checked, fine

### Pin maps against datasheets (footprint pad = datasheet pin, function and net)
- `U_HOTSWAP` TPS48111LQDGXRQ1, VSSOP-19 DGX: pins 1–15 and 17–20 match SLUSEE5E Fig. 5-1 and Table 5-1 (TPS48111 column). Pin 16 is absent in the package and in `board:VSSOP-19_DGX0019A`. The land pattern matches the DGX0019A example: 1.45 x 0.3 mm pads, 0.5 mm pitch, 4.4 mm row span, pin 1 at the top left and 11–20 running upward on the right. Unused-pin treatment follows the datasheet: INP_G is grounded and G is left open (pre-charge drive unused), DIODE and IMON are grounded, FLT_T is left open, PU is tied to PD, BST has 2 x 1 µF to SRC, and CS+ has 100 Ω. EN/UVLO and INP are rated 20 V and see at most 15.75 V.
- `U_PCH_LIMIT` TPS2490DGSR VSSOP-10: all 10 pins match SLVS503F's pin table. PG is unused (open drain). OUT is clamped by BAT46W against going negative (OUT is rated down to −1 V).
- `U_BUCK_5V` LM5017MRX SO PowerPAD-8 (DDA): pins 1–8 match SNVS783K Table 5-1, and the exposed pad (9) is on RTN/PWR_GND. The 2.29 x 3.0 mm pad sits inside the DDA0008B exposed-pad range (2.11–2.71 x 2.8–3.4 mm). UVLO is driven directly by SYS_PWR_EN at up to 15.75 V, against a 100 V rating. The output divider gives 5.06 V.
- `U_IDEAL_DIODE` LM5050MKX-1 TSOT-6: 1 VS, 2 GND, 3 OFF, 4 IN, 5 GATE, 6 OUT match SNVS629F. OFF is tied to the chip's own GND (enabled; OFF is rated 7 V). GND returns through SS210 by design.
- `U_CHOP_DRV` UCC27517DBVR SOT-23-5: 1 VDD, 2 GND, 3 IN+, 4 IN−, 5 OUT match SLUSAY4D. IN+ is tied to VDD (inverting use) and IN− is pulled up by 10 kΩ, so OUT is low until a comparator pulls CHOP_N low.
- `U_CHOP_COMP`, `U_CMP_A/B/C`, `U_CMP_MID`, `U_OFF_CMP` LM2903BIDR SOIC-8: standard pinout per SLCS005AH Table 4-1. Every input is driven (none float). Every output has a pull-up, except `U_OFF_CMP` pin 7 (BUTTON_HOLD_N, the checker's FAIL). That pin only sinks base current through D_OFF_HELD from the Q_OFF_HOLD base network, so it needs no pull-up. Inputs above VCC, and inputs live while VCC is off, are allowed: inputs are rated −0.3 to 38 V regardless of supply, and only one input needs to stay inside the common-mode range.
- `U_REF` LM4040AIM3X-2.5 SOT-23: 1 cathode on REF25, 2 anode on ground, 3 open (SLOS456Q Table 5-1: "must float or connect to anode").
- `U_PDN_INA238` INA237AIDGSR VSSOP-10: all 10 pins match SBOSA20A Table 5-1. IN+ is on the supply side (S+) and IN− on the load side (S−), both through 10 Ω. A1 = A0 = GND gives address **0x40** (Table 7-2).
- `U_PDN_IO_EXP` TCA9534PWR TSSOP-16: all 16 pins match SCPS197D. A2 = A1 = GND and A0 = +5V_PRI give **0x21** (Table 2; the part is not the TCA9534A). The P-ports are push-pull and come up as inputs at power-on. INT is unused.
- `U_PDN_TEMP` TMP1075DGKR VSSOP-8: 1 SDA, 2 SCL, 3 ALERT, 4 GND, 5 A2, 6 A1, 7 A0, 8 V+ match SBOS854F Table 5-1. Address **0x48**. The `board:VSSOP-8_3x3mm_P0.65mm_DGK` pads end at the same outer edge as TI's DGK pattern (2.925 mm) and are 0.175 mm longer inward.
- `U_CHOP_REF` ADR02ARZ SOIC-8: 2 VIN, 4 GND and 6 VOUT are used. TP (1, 8), TEMP (3), TRIM (5) and NC (7) are left open. This is transcribed from memory; see "Could not verify".
- `Q_ID_1/2`, `Q_HS_1/2` HYG015N10NS1TA TOLL: HUAYI sheet V1.0 p.1 gives pin 1 gate, pins 2–8 source and the tab drain. The p.7 outline (top view, leads at the bottom, pin 1 at the left) matches the KiCad HSOF-8-1 orientation. The pitch is 1.2 mm, with 1.225 mm for the outer pairs (8.45 mm overall against Infineon's 8.4 mm), and the exposed pad is 8.1 x 6.95 mm. It fits the footprint. Gate drive is about 12 V against the ±20 V rating.
- `Q_CHOP` IPT025N15NM6 PG-HSOF-8: Infineon rev 2.0 p.1 gives gate pin 1, source pins 2–8 and the drain tab. The footprint copper is identical to Infineon's recommended pattern on p.11.
- `Q_PCH` IPB017N10N5LF PG-TO263-7: the datasheet gives gate pin 1, drain pin 4 and the tab, and source pins 2, 3, 5, 6 and 7. The netlist and `board:TO-263-7_TabPin8` (a copy of the KiCad footprint, pitch 1.27 mm) agree.
- `D_BRAKE_FREEWHEEL`, `D_VBUS_NEG` MBRB30150CT (Baocheng, C3874016) TO-263: the p.1 symbol shows PIN2 (centre lead and tab) as the common cathode and PIN1/PIN3 as anodes. That matches `TO-263-3_TabPin2`. The freewheel cathode is on BRAKE_POS and the anodes on BRAKE_DRAIN; the reverse clamp has its cathode on VBUS and anodes on ground.
- `Q_VCHOP` PZTA42T1G SOT-223: onsemi gives base 1, collector 2 and 4, emitter 3, which matches `SOT-223-3_TabPin2`. Its base–emitter junction can be reverse-biased for a moment when VBUS collapses faster than VCHOP. The current is limited by 10 kΩ and the voltage by the zener, so it is not a defect.
- 2N7002 (C8545, CJ): 1 G, 2 S, 3 D, on 10 parts, all sources grounded, gates at most 15.75 V (±20 V rated).
- 2N7002DW-7-F (`Q_OFF_SENSE`, `Q_OV_14S`): the Diodes top-view schematic reads S1 G1 D2 / S2 G2 D1. Read from either corner this gives 1 S, 2 G, 6 D for one FET and 4 S, 5 G, 3 D for the other, which the netlist follows.
- MMBT5551 (`Q_LED_M`) and MMBT5401 (`Q_OFF_HOLD`): 1 B, 2 E, 3 C (standard SOT-23 BJT). The PNP base can never rise above its emitter, because only diodes pull it, and those pull down.
- Diodes, cathode on pad 1 in every KiCad footprint used, with sensible circuit direction: `D_IDZ`, `D_LOOP`, `D_MSTR`, `D_VCHOP` (15 V zener clamps, cathode on the clamped node); `D_ID_GND` SS210 (LM5050 ground lift); `D_PCH_OUT` BAT46W (negative clamp on TPS2490 OUT); `D_AUX_OFF`, `D_CLR`, `D_SET`, `D_FUSE_BRAKE`, `D_OFF_EDGE`, `D_OFF_HELD` (1N4148W/WS, each pointing the way its circuit needs). `D_TVS_*` 5.0SMDJ60CA are bidirectional.
- LEDs, cathode on pad 1: `LED_5V`, `LED_VBUS`, `LED_CHOP`, `LED_MASTER` and `LED_FUSE_BRAKE` all have the anode toward the supply. `LED_FUSE_BRAKE` has the 1N4148W reversed across it. CPL rotation for JLC is the coordinator's `jlc_rotation.py` check.
- Polarized capacitors: every `+` (pad 1) is on the rail and every `−` on PWR_GND (`C_BRAKE_BULK_1..10`, `C_VBUS_BULK_1..3`, `C_PROT_BULK`, `C_PROT_DAMP`). The lead pitches match the maker tables: PA series 6.3 x 9 mm at 2.5 mm, 8 x 11.5 mm at 3.5 mm and 12.5 x 17 mm at 5.0 mm; ERE1KM331W25OT 12.5 x 25 mm at F 5.0 with d 0.6 mm.
- `R_SHUNT` ASR-M-5-0.2F (Yezhan 3920: W 10.0, terminal A 2.2 ± 0.2, C 5.1 ± 0.4): the 11.0 mm span and 2.7 x 5.6 mm current lands are the maker's pattern. The Kelvin taps (pads 2 and 3) sit 2.85–4.25 mm from the centre and up to 2.30 mm across, under the terminal (inner edge 2.6–3.0 mm, half-width at least 2.35 mm). The sense nets are separate nets from the power pours (DRC parity 0), so the Kelvin connection cannot merge into power copper. S+ goes to VS, ISCP, CS+ (100 Ω) and INA IN+; S− goes to CS− and INA IN−.
- `SW_ONBOARD_ARM`, `SW_ONBOARD_MASTER_PWR` SK12D07VG3: the Shou Han p.4 layout shows 3 pins on 2.0 mm with the common in the centre and frame tabs 8.3 mm apart. The footprint matches (1.0 and 1.4 mm drills). An SPDT is symmetric end to end, so fitting it either way round only swaps which knob position is ARMED or LOCK. Point the knob at the south edge and check the silk legend against the real throw on the first part.
- `J_ESTOP` SM03B, `J_BAT_MID` SM04B, `J_LINK_SIG` SM05B (JST GH side entry): the stock KiCad footprints match JST's PC board layout (circuit 1 at the left of the signal row when viewed from the mounting side, nails toward the mating face). The mating faces point at the board edge.
- `J_MASTER_PWR` HC-GH-2PWT (HCTL GH clone): drawing p.20 has the same land pattern as JST SM02B (0.6 mm pads, 1.25 mm pitch, 5.4/3.7/2.7 and 1.35/1.0 mm), with No. 1 at the left. **core-cuts** replaces it with a genuine JST GH 3-pin.
- `J_LINK_PWR` XT30PW(2+2)-M: holes match the Amass drawing apart from S1. The mirror sense was checked: looking into the socket face with the board below, the drawing's front view puts the signal pins on the right, and so does the footprint. The footprint file is identical on pdn and pdn2, and the link cable is pin n to pin n between two female plugs. Power polarity is therefore consistent board to board, whichever contact Amass marks `+`. Pdn2 joins pins 3 and 4, so their order does not matter.
- `XF_*` T508 clips: the XFCN drawing gives Standard W 13.5 mm, legs 3.4 mm apart and Ø1.60 mm holes. The footprint uses 1.7 mm drills for 1.58 x 0.4 mm legs.
- `J_BRAKE_DUMP` KF950-9.5-2P: 9.5 mm pitch, Ø1.8 mm recommended and 2.0 mm used, for 1.30 x 0.80 mm pins.
- `R_PCH_CS` PAC05: Vishay gives D ≤ 7.5 mm and lead 0.8 mm. The 1.2 mm drills and 7.62 mm spacing take the formed return lead beside the body.
- `L_BUCK5` SMDRH105R (10.4 x 10.4 mm) on `IND_CDRH105` (2.12 x 3.42 mm pads at ±4.98 mm): the pads cover the 7.7/3.0 mm terminals.
- `P_BAT_*`, `P_OUT_*` LINK_M5_STANDOFF: 5.3 mm hole for M5, 14 mm pad, 12 stitch vias.

### Connections (netlist, statically)
- **I²C on this board:** INA237 at 0x40, TCA9534 at 0x21 and TMP1075 at 0x48, with no clash. The pull-ups are R_PDN_PRI_SDA_PU and R_PDN_PRI_SCL_PU, 4.7 kΩ each, to **+5V_LINK**. That is +5V_PRI through 2 x 200 Ω strings in parallel (P13). All three devices run from +5V_PRI, so the bus is a **5 V** bus. pdn2 has a level shifter (`Q_I2C_SDA`) on its side of the link; the coordinator checks the merged bus.
- **Open-drain nets:** FAULT_N (TPS48111 FLT_I, U_CMP_A/C OUT1, INA237 ALERT, TMP1075 ALERT, Q_SOFT_DISARM) is pulled up by 4.7 kΩ to +5V_PRI. INA237 ALERT is rated VS + 0.3 V and VS is the same rail. Pull-ups on the other open-drain nets: CHOP_N 10 kΩ to VCHOP; WIN 22 kΩ to FAULT_N; RUN_B 100 kΩ to WIN; DONE 100 kΩ to LOOP_SENSE; MID_OK and MODE14 10 kΩ; BUTTON_FB 100 kΩ to SYS_PWR_EN. TPS2490 PG and TCA9534 INT are unused, and TPS48111 FLT_T is unused. The defaults keep the alerts quiet at power-up: INA237 limits are at the register extremes, and TMP1075 is in comparator mode with THIGH 80 °C, the intended heatsink trip.
- **Levels at power-up:** with master off, SYS_PWR_EN is pulled down by 22 kΩ, so TPS48111 EN and LM5017 UVLO are low. DONE (INP) is held low by Q_V5_KILL whenever +5V_PRI is absent. WIN (TPS2490 EN) follows FAULT_N, which is at 0 V. When the TCA9534 resets with its ports as inputs, P0 is pulled high by R_SOFT_DISARM_PU, so the board comes up disarmed (P31). P4 is pulled low by R_PCOFF_PD through R_PCOFF_S, so there is no off request. Q_PCOFF_BLK blocks P4 while DONE is high.
- **Pins live while their chip is unpowered** (master off, battery on): MID_SNS (about 2.7 V), the VBAT dividers and HS_UVLO_NODE drive LM2903B inputs with VCC = 0. That is allowed, because LM2903B inputs are rated to 38 V regardless of VCC. INA237 VBUS and IN± are live with VS = 0, and the INA23x inputs do not depend on the supply. No 5 V-domain pin is driven from a live source while +5V_PRI is off. Firmware must leave the TCA9534's P1, P2, P3, P5, P6 and P7 as inputs: P3 is the wired-OR FAULT_N and P7 is grounded.

### Layout
- The thermal tabs have vias: 77 per TOLL drain, 13 per shunt land, 5 under the MBRB30150CT freewheel tab and 2 under the PZTA42 tab. Every pad has paste. POFV is already planned (layout NOTES, "Review layout record").
- No through-hole pad lies inside the 63 x 60 mm underside heatsink area. Every hand-fit part is through-hole and soldered from the bottom. HAND-FIT.md already covers the 30 A pads without thermal relief.
- `pdn/bom.csv` is stale: it lists PCA9536, INA238, TMP1075 in WSON, SW3526 and other removed parts. Nothing reads it; `tools/fab.py` writes the JLC BOM from `parts.csv`. Delete it or mark it superseded so that nobody uploads it by hand.

### Checker FAIL and REVIEW rows judged as false alarms
- `J_BAT_MID` pin 1 at 58.8 V against the GH 50 V rating: the 58.8 V fault value is this review's own unanalysed estimate (the middle wire shorted to pack plus). The normal level is half the pack, 29.4 V or less.
- `U_BUCK_5V` SW minimum of −5 V: the transient is inside the datasheet's −5 V / 100 ns rating.
- `U_CHOP_REF` TRIM floating: the ADR02 TRIM pin may be left open.
- `U_HOTSWAP` PU and PD on one net: the datasheet says to connect PU to PD.
- `U_OFF_CMP` pin 7 without a pull-up: see the LM2903B line above.
- Relative limits checked by hand. Gate–source voltages are at most about 12 V on Q_HS (TPS48111 BST), Q_ID (LM5050) and Q_PCH (TPS2490 gate clamp to OUT, with OUT on the source through 560 Ω), and at most 15.75 V on Q_CHOP and the 2N7002s; all are rated ±20 V. Off-state drain–source voltage on Q_HS is the 96.8 V clamp at most (100 V rated); on Q_CHOP it is at most 102.5 V (150 V). The diodes' reverse voltages are all inside VRRM. The LM5017 BST and the UCC27517 OUT are inside their pin-relative ratings.

## Could not verify
- **ADR02ARZ pinout** (`U_CHOP_REF`): the analog.com download timed out twice and LCSC C34740 has no datasheet. The pin table was written from memory and is marked UNSURE.
- **SS210, 1N4148W/WS, MMBT5551, MMBT5401** sheets were not opened. Their standard SMA, SOD and SOT-23 pinouts are used, marked UNSURE.
- **XT30(2+2) polarity marking:** Amass's drawing shows no `+`. As above, a pin-n-to-pin-n cable makes this harmless. HAND-FIT.md already asks the owner to compare the plug's moulded marking with the silk.
- **MODE14 truth table:** from the netlist, MODE14 (14S thresholds) is high when BAT_ID is open, and also when BAT_ID is tied but MID_SNS is outside the VW_LO–VW_HI window, for example with no middle wire. Check this against P2's intent ("a middle wire counts only when tied") on the bench (BRINGUP step 5).
- **The real XT30 signal-pin size** (S1) and **the SK12D07VG3 knob throw against the silk** need a part in hand.

## 2026-12-10 voltage and current audit

The voltage table now covers all 39 previously unlisted nets in the current motor-core netlist. The ranges use a 30–58.8 V operating pack, the 96.8 V positive fault clamp and the separately modeled reversed pack. D1a lists a 28 V design floor. The added rows that can go to zero already cover it. `CHASSIS_PE` is coupled to ground through a capacitor and has no defined DC voltage. The brake, precharge and both pack-sense circuits use the current P58–P63 values in the [core decisions](../../pdn/DECISIONS.md) and [rev B circuit analysis](../../sim/circuits/revb/REPORT.md).

`python3 reviews/readiness/check_pins.py pdn` changed from 227 PASS, 154 REVIEW and 6 FAIL to 236 PASS, 142 REVIEW and 9 FAIL. The six pre-existing failures remain. No row moved into REVIEW. Three former REVIEW rows became FAIL in the [pin audit](PIN-AUDIT-pdn.csv).

| Pin | New fault comparison | Disposition |
|---|---|---|
| `Q_TOPG` pin 3 (`TOP_SWD`) | 96.8 V clamp vs 60 V drain limit | The two 100 kΩ resistors pull the drain up to the pack with the master off. Even the 82.2 V modeled plug-in peak in P08 can exceed 60 V. The resistors limit avalanche current, but the part has no credited avalanche rating for this service. Qualify a higher-voltage SOT-23 switch or a drain clamp before order. [JCET/CJ 2N7002 datasheet](https://datasheet.lcsc.com/datasheet/pdf/a141b8bd86b14475955ac8c4d3eea0a8.pdf) |
| `U_TOP` pin 3 (`TOP_INP`) | 58.81 V middle lead shorted to pack positive vs 40 V input limit | The 10 kΩ resistor limits current but provides no voltage division into the op amp's high-impedance input. Add input protection compatible with the normal middle-wire range and verify its leakage against the P62 cutoff accuracy. [TI LM358B, SLOS068AB §5.1 and §7.3.4](https://www.ti.com/lit/ds/symlink/lm358b.pdf) |
| `U_TOP` pin 2 (`TOP_X`) | 41.8 V estimated steady fault envelope vs 40 V input limit | This is a screening bound, not a predicted peak. It combines the BZT52C33 upper knee with its published hot drift, takes no credit for the follower drop or op-amp output headroom and adds the MOSFET's 5 V on-state test bias. Check the actual hot and transient voltage with the input protection above. [R+O BZT52C33, Rev. 2.1 p. 2](https://datasheet.lcsc.com/datasheet/pdf/02a7f2c734d5d8407bcaa05ee2a504ab.pdf), [LRC LBSS84, Rev. A p. 2](https://datasheet.lcsc.com/datasheet/pdf/2fce21cac7574851b15aa3a06ace5caa.pdf) |

The checker leaves voltage differences between pins for manual review. The existing rev B brake runs give 61.1 V maximum diode reverse voltage in the modeled single faults, below the 75 V rating. The pack-absent 97 V motor-rail case reaches 91 V across `D_BK_RAW`. The raw-side plug-in surge with an empty motor rail is a separate case for `D_BK_BUS`. Its reverse voltage depends on the 22 Ω / 100 nF filter and surge duration. Check it at the same time as the upper-pack guard. [Rev B analysis §2](../../sim/circuits/revb/REPORT.md#2-brake-relative-trigger-and-backup-level)

### Core reservoir copper

The [D88 ripple model](../../pdn/distributed_ripple.py) uses two 47 µF cans and one 22 µF can off the same 50 mΩ series damper. At each of 200 harmonics, the current through `R_CORE_DAMP` is the bank voltage times the sum of the three complex can admittances. This includes their different capacitance, ESR and ESL. Root-sum-square the harmonic currents from the brake and from the 12 independent PWM sources after taking the bank sum for each source. The model's printed `Damping` power is for `R_BRAKE_DAMP`, on the brake feed.

At the 75.85 µF-per-motor model input, the 0.35 µH cabled link, 1.2 µH choke and 25.833 kHz brake case at 56% duty give 0.515 A RMS in the largest can and 1.272 A RMS through the damper with the model's common −20% capacitance. Putting one 47 µF can at +20% gives 0.683 A RMS in that can. The damper carries 1.360 A RMS from 1.126 A brake and 0.763 A PWM, depositing 0.092 W in the 50 mΩ resistor. Use the bank current in `i_cont_a` because both the outer-layer neck and the single via feed the whole inner-layer bank.

The routed F.Cu neck is 0.20 mm wide and 0.94 mm long on 35 µm copper. At the checker limits of 51.4 °C ambient and 130 °C copper, the external IPC-2221 curve gives 1.84 A for that neck and 3.50 A for the 0.30 mm via with the checker's 18 µm assumed plating. At 1.632 A with 20% current margin, the neck needs 0.169 mm. Its estimated rise at 1.36 A is 39 K using the long-trace curve, which gives no credit for the adjoining copper. Both features clear the screen. `check_current.py` reports `UNSCREENED` on the In1.Cu pour and on the separate `+5V_PRI` pour. The current `layout/pdn/post-spec-*.json` files specify no path through `CORE_CAP_DAMPED`. [IPC-2221 equation as summarized by JLCPCB](https://jlcpcb.com/blog/pcb-trace-width-guide)
