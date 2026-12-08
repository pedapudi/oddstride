# Logic board: readiness findings

Board `logic`, routed board `tools/out/logic/logic.kicad_pcb` at main 96f7057 (DRC 0/0/0). The review covered footprint pin maps against datasheets, static connections, power-up, layout spot checks and bring-up. Circuit margins were not re-derived.

The pin-by-pin audit trail is in `pins/*.csv` (16 part types owned by this board), `nets-logic.csv` and `PIN-AUDIT-logic.csv` (`check_pins.py logic`: 248 PASS, 215 REVIEW, 10 FAIL, 5 NOFILE). All 10 FAIL rows are false alarms (see "Checked, fine"). The 5 NOFILE rows are the XIAO module tables, which the MCU agent owns.

## Must fix before ordering

No defect found that would force a respin with high confidence. One item must be **verified** before ordering, because if it is wrong the board needs a respin:

**V1. CH334R pin map (U_USB_HUB_1, U_USB_HUB_2): not checked against the maker's datasheet.**

- The netlist order is: 1 DM4, 2 DP4, 3 DM3, 4 DP3, 5 DM2, 6 DP2, 7 DM1, 8 DP1, 9 RESET/CDP, 10 DMU, 11 DPU, 12 V5, 13 VDD33, 14 GND, 15 XO, 16 XI.
- This order matches the flux.ai CH334R library entry, which is a secondary source.
- WCH's CH334DS1 could not be downloaded: the wch-ic.com and wch.cn pages served no PDF, and LCSC served an HTML shell.
- Neither does any earlier review in the repository quote the pin table. `parts.csv` cites "CH334 datasheet 6.2" only for the crystal capacitors.
- Two other points are open: whether RESET#/CDP has an internal pull-up (Q_USB_RESET only pulls it low; nothing on the board pulls it high), and whether the crystal really needs no load capacitors.
- Confidence: medium that the map is right. The impact if it is wrong is high: the whole USB tree, the Pi link and DFU flashing of all modules.
- Cheapest action: open CH334DS1 (WCH download "CH334DS1.PDF") and check these three points before ordering. A pull-up footprint on USB_HUB_TREE_RST_N costs nothing if the pin has none.

## Should fix

**S1. J_USBC_SUP cannot take a standard USB-C cable (high confidence).**

- The receptacle is a top-mount part (TYPE-C-31-M-12) placed mid-board at (49.8, 62.3), mouth facing south at y = 65.95. The board has no cutout there; the Edge.Cuts are the 110 × 112 mm rectangle only.
- The plug tongue sits about 1.6 mm above the board. A USB-C overmold is 5.5–6.5 mm thick, so it reaches 1.1–1.6 mm below the board surface and cannot get in line with the mouth.
- The parts right in front of the mouth also block the plug body: LED_CANFD1_ACT at 1.7 mm, R_SUP_CANFD_TXD_PU at 2.1 mm, and U_SUP_CANFD_PHY (SOIC, 1.75 mm tall) at 3.7 mm.
- This does not force a respin: the supervisor can be flashed by a C-to-C cable from camera port USB 1 or USB 2 (hub 2) into the module's own USB-C.
- Cheapest fixes, in order:
  1. Accept, and document that workaround in place of the loop cable.
  2. Delete J_USBC_SUP and its route; Q_SUP_USB_DM/DP then also go.
  3. Move it to a board edge.
- `placement_notes.md` exempts the part from the edge check (`"exempt": ["J_USBC_SUP"]`), so no checker saw this.

**S2. The three west USB-C receptacles sit 0.95 mm inside the board edge (medium confidence it matters).**

- The F.Fab body front of J_USBC_UPSTREAM_DATA, J_USBC_DATA_15W_1 and J_USBC_DATA_15W_2 is at x = 0.95 mm.
- `placement_notes.md` "Edges" says the mouths "must reach the board edge" and are left 0.5 mm inside. The real figure is 0.95 mm.
- With a top-mount receptacle, the lower half of the plug overmold meets the 0.95 mm board lip before full insertion. The XT30 next to them was deliberately put 0.5 mm past the edge (D103) for this reason.
- I could not get the HRO drawing to confirm how far back the plug overmold face sits at full mating. Hence medium confidence.
- Cheapest action, either:
  - try a real cable on any board with a TYPE-C-31-M-12 about 1 mm in from an edge; or
  - move the three receptacles 0.95 mm west, so the mouth is flush, or 0.5 mm further so it overhangs like the XT30. That is a small move of the pads, the pairs and the shell vias.

**S3. TPS25810 exposed pad: paste is printed over open via holes (U_USBC_PORT_1, U_USBC_PORT_2, U_USBC_UP_CC). Medium confidence.**

- `board:WQFN-20_RVC0020A_3x4mm_P0.5mm` puts six 0.3 mm through-hole pads in the thermal pad with mask openings on both sides (`*.Mask`).
- Four of its six paste apertures (0.65 × 0.7 mm at x ±0.4, y 0 and ±0.85) cover the via holes at (±0.5, 0) and (±0.5, ±1.0).
- TI note 5 on the land pattern (SLVSCR1C p.37) recommends that vias under paste be filled, plugged or tented. Solder wicking into the holes thins the thermal-pad joint, and each switch dissipates 0.495 W at 3 A (L71).
- This is unlikely to stop the board working; it is a yield and thermal risk.
- Cheapest fix: in the footprint, either remove F.Mask from the via pads (tent them on top) or move the paste apertures between the vias. JLC's via-plugging option does not apply, because these are footprint pads, not board vias.

**S4. Limb modules must have JP1 cut, or the internal CAN bus is loaded to 20 Ω (bring-up action, high confidence).**

- In the Seeed module design (`layout/logic/ref/manufacturer/module.kicad_pcb`), JP1 is a solder jumper closed by a copper bridge on B.Cu. It connects CANH to three 360 Ω resistors to CANL, which makes 120 Ω per module.
- Four uncut modules plus R_INT_CANFD_TERM_1/2 give 20 Ω.
- This is already decided (CHANGES.md L9: "Cut link JP1 on every limb module"). It is repeated here because nothing on the board enforces it. It is step 9 of `BRINGUP-logic.md`.

## XIAO modules (short; the MCU agent owns the full audit)

- **Edge pins.** The edge-pin map of U_XIAO_1..4 matches Seeed's XIAO STM32C5 design file (`layout/logic/ref/manufacturer/module.kicad_pcb`, footprint U10):
  - pins 1–7: D0/PA0, D1/PA1, D2/PA2, D3/PA3, D4 SDA/PB7, D5 SCL/PB6, D6 TX/PA9;
  - pins 8–14: D7 RX/PA10, D8/PE2, D9/PB0, D10/PB15, 3V3, GND, VBUS.
- **Orientation.** The row spacing is 15.24 mm. Pin 1 is at the module's +x, the USB end, on the north row. The module therefore seats component side up with its USB end to the east, as the footprint assumes.
- **Spring contacts.** All eight contacts per limb module land on the module's bottom test pads. Offsets from the module centre, board against module file:
  - BOOT TP13, NRST TP12, USB_DM TP14, USB_DP TP4, D11 RX TP5 and D12 TX TP6 match to 0.001 mm.
  - CANH TP19 and CANL TP20 are pins 7 and 6 of the module's transceiver (U3). Both contacts are inside their 2.03 × 1.02 mm pads, but POGO_XIAOn_CANL sits only 0.21 mm from the pad's west end. That is tight against the module's float in its socket; the bench test will show it.

## Checked, fine

- **U_BUCK_5V_BANK1/2, RT6243BGQVF on Package_DFN_QFN:Texas_RNN0018A.**
  - Pins: all 18 match Richtek DS6243A/B-01 p.2 (1 BOOT, 2/11 VIN, 3–5/8–10 PGND, 6–7 SW, 12 AGND, 13 FB, 14 SS, 15 EN, 16 PGOOD, 17 VCC, 18 MODE).
  - Pad geometry against the outline (p.30) and land (p.31), within 0.05 mm: e = 0.5; e1 = 0.575 (pin 1 to 2); e2 = 0.65; e3 = 0.55; SW pads 0.3 × 2.6 at ±0.3 (e4 = 0.6), running to the package edge; VIN pads 0.4 wide, ending 0.8 from centre; corner pins 1 and 12 at L = 0.4.
  - The package has no exposed pad. VIN and SW carry separate paste pads.
  - Circuit: MODE is 200 k/10 k from VCC, which is Table 1 mode 2 (FCCM, ILIM_1 11.73–15.87 A, 400 kHz). BOOT has 100 nF to SW. SS is 100 nF. EN is 2.16 V from the divider (VENH max 1.3 V; EN rated 20 V). PGOOD is open drain, wire-ANDed, with 10 k to +3V3_CLEAN.
- **U_USBC_PORT_1/2 and U_USBC_UP_CC, TPS25810RVCR on board:WQFN-20_RVC0020A.**
  - Pins: all 20 plus the thermal pad match SLVSCR1C Pin Functions p.3. Pins 1–6 run down the left side, 7–10 along the bottom, 11–16 up the right side and 17–20 along the top. The pad is 21, on LOGIC_GND.
  - Geometry matches the RVC0020A land (p.37): rows 2.8 and 3.8 mm apart, pads 0.6 long (0.65 in the footprint), thermal pad 1.6 × 2.6, vias at ±0.5 / 0 / ±1.0.
  - Circuit: EN, CHG, CHG_HI, AUX and IN2 are tied to IN1, giving 3 A Rp, one supply and always on. REF to REF_RTN is 100 k 1 %. FAULT, DEBUG, AUDIO, POL, UFP and LD_DET are open-drain outputs and may stay open.
- **U_EFUSE_FAN_1/2, TPS259470ARPWR on board:VQFN-HR-10_RPW0010A.**
  - Pins: all 10 match SLVSFC9C Table 5-1.
  - Geometry matches the RPW0010A land (p.73): L-shaped corner pins 1, 4, 7 and 10 (0.6 × 0.3 at ±0.9/±0.7, legs 0.25 × 0.65 at ±0.725/±0.875); pins 2, 3, 8 and 9 at ±0.225; IN and OUT 0.3 × 2.4 at ±0.25.
  - Circuit:
    - EN/UVLO: 470 k from 12 V. The datasheet's 6.3 note 2 recommends 350 k or more for supplies above 5 V, so this is the allowed use.
    - OVLO: grounded, which is the active-low enable.
    - FLT and AUXOFF: open drain, left open.
    - ITIMER: left open, which the datasheet allows ("fastest response").
    - ILM: 1.2 k, inside the 549–6650 Ω range. DVDT: 10 nF.
- **U_CAN_PHY_1..4 and U_SUP_CANFD_PHY, TCAN1042HGVDRQ1 SOIC-8.**
  - Pins match SLLSES7D Table 6-1, HGV column: 1 TXD, 2 GND, 3 VCC, 4 RXD, 5 VIO, 6 CANL, 7 CANH, 8 STB.
  - STB is grounded, which selects normal mode. VCC is +5V_SYS and VIO is +3V3_CLEAN.
  - TXD driven by a module powered from its own USB while VIO = 0 is covered by the unpowered-leakage specification (TXD = 5.5 V, VCC = VIO = 0: ±1 µA).
- **U_LDO_3V3_CLEAN, TLV1117LV33DCYR SOT-223.** Pin 1 GND, pin 2 and the tab OUT, pin 3 IN (SBVS160C Table 5-1). VIN is 5.22 V maximum against the 6 V absolute maximum.
- **U_RGB_BUF and U_SYNC_STAR_BUF, SN74LV1T34DCKR on SOT-353.** Pins: 1 NC, 2 A, 3 GND, 4 Y, 5 VCC, counter-clockwise (SCLS743E Table 5-1). U_RGB_BUF's NC pin on ground is harmless ("not internally connected").
- **U_RECOVERY, TCA9534PWR on TSSOP-16** (the pins table is owned by another board agent). The pin order matches TI SCPS197D.
  - The address is 0x22 (A2 = L, A1 = H, A0 = L; Table 2).
  - The I/Os have no internal pull-ups (SCPS197D 8.1: "identical to the TCA9554 except for the removal of the internal I/O pullup resistors"). At power-on reset all pins are inputs, so:
    - P0–P3 float and the module's R26 100 k holds NRST high;
    - P4 is held high by R_REC_BOOT_PU, so Q_REC_BOOT stays off;
    - P5 has a pull-down, P7 a pull-up, and P6 reads PGOOD through its pull-up.
- **U_USBC_15W_ESD_1/2 and U_USB_ESD, USBLC6-2SC6Y.**
  - Pins: 1 and 6 are I/O1, 3 and 4 are I/O2 (each pair joined inside), 2 GND, 5 VBUS (ST Doc 023201 Fig. 1). The connector side is on pins 1 and 3, the hub side on 6 and 4, so the parts are used flow-through.
  - VBUS is the port VBUS, at most 5.22 V against the 5.25 V stand-off.
- **Q_FAN_1/2_PWM, Q_USB_RESET and Q_USB_VBUS_SENSE (AO3400A); Q_REC_BOOT (AO3401A).**
  - SOT-23 pins 1 G, 2 S, 3 D (AOS Rev 3.1 p.1), matching the netlist.
  - VGS is at most 5.22 V (VBUS_SENSE) and −3.3 V (REC_BOOT), against ±12 V. VDS is at most 12 V against 30 V.
- **Q_SUP_USB_DM/DP, BSS138 (table owned elsewhere).** Pins 1 G (+5V_SYS), 2 S (hub side), 3 D (module side). VGS is 5.2 V or less.
- **D_XIAO_VBUS_1..4 and D_XIAO_SUP_VBUS, B5819W.** Pad 1 is the cathode, on the module VBUS; the anode is on +5V_SYS. This direction blocks a module's USB from back-feeding +5V_SYS.
- **LED_* (KT-0603R).** Pad 1 is the cathode, on ground or (for LED_CANFD1_ACT) on the TX net. Each anode goes through its resistor to its rail, giving about 2–3 mA. The direction is correct.
- **Y_USB_HUB1/2, 12 MHz 3225 crystal.** Pads 1 and 3 go to XI and XO, pads 2 and 4 to GND; this is the standard 3225 4-pad assignment. The YXC sheet was not obtained.
- **USB-C footprint, board:USB_C_HRO_TYPE-C-31-M-12_WideShellPads.**
  - The 16 signal pads are identical to KiCad's stock HRO TYPE-C-31-M-12. Only the shell ring sizes differ (1.12 × 2.22 against 1 × 2.1).
  - All four receptacles map A6/B6 to D+, A7/B7 to D−, A5 and B5 to the TPS25810 CC1 and CC2, all VBUS pads to port VBUS, and shell plus A1/A12/B1/B12 to ground.
  - On J_USBC_SUP, CC, SBU and VBUS are open by design (see S1).
- **J_EXP_*, J_CAN_BUS_*, J_LOGIC_OLED_I2C and J_QWIIC_SUP_PDN on KiCad JST_GH BM0xB-GHS-TBT footprints.** Contact 1 is at −x with the tabs at −y. The tabs (MP) go to LOGIC_GND, per L68.
- **J_FAN_1/2, board:FanPinHeader_1x04.** Identical to KiCad's stock part for Molex 47053-1000, with the polarizing hole at pin 3. Pin order is 1 GND, 2 12 V (eFuse output), 3 TACH, 4 PWM, as in the Intel 4-wire specification.
- **L_BUCK5_B1/B2, board:IND_SRP1265_Border025.** Pads 3.5 × 5.0 mm at ±5.75 mm give an 8.0 mm gap and 15.0 mm overall, against Bourns' SRP1265A recommended 8.0 mm gap, 14.2 mm overall and 5.0 mm pad length. The pads are 0.4 mm longer outward, which is fine.
- **Exposed and thermal pads.** The TPS25810 pads are on LOGIC_GND with 6 vias each (see S3). The TLV1117 tab is on +3V3_CLEAN. No other IC on the board has an exposed pad.
- **check_pins FAIL rows, all false alarms.**
  - "one driver" on U_BUCK_5V_BANK1/2 pins 6–7: both SW pins of the same part, which share one node.
  - "one driver" on U_USBC_PORT_1/2 and U_USBC_UP_CC pins 14–15: both OUT pins of the same switch, which share one node.
  - The checker counts two pins of one part as two drivers.
- **check_pins REVIEW rows.** These are of five kinds:
  - Relative limits, checked by hand above: MOSFET VGS and VDS; BOOT−SW ≤ 6 V, where BOOT is held at SW + about 4.7 V by the 100 nF from VCC; TCAN1042 TXD/RXD ≤ VIO + 0.3 V, with both sides on 3.3 V rails.
  - Free-text requirements. Each one is met in the netlist above: capacitors present, divider present, REF resistors 100 k.
  - Connector pin-name mismatches. These are expected, since the datasheet numbers the contacts and the netlist names them.
  - Netlist names that differ only in wording from the datasheet: VREG5 against VCC, VOUT against OUT, EP against Thermal Pad.
  - UNSURE rows: CH334R, the crystal and the XT30 polarity. These are listed under "Could not verify".
- **Kelvin sense.** The board has no current-sense shunts since L54.
- **Power-up order, per the netlist.**
  1. The board needs 12 V from pdn2.
  2. Both fan eFuses enable at once through 470 k. The fans run at full speed, because the 2.2 k pull-down holds the PWM FETs off.
  3. The buck EN divider starts both stages above about 7.2 V input; the soft-start is about 10 ms.
  4. +5V_SYS feeds the TLV1117, which has no enable, then the hubs, the CAN PHYs, the modules (through Schottky diodes) and port 1.
  5. The hubs are held in reset by Q_USB_RESET, through the 100 k pull-up on +3V3_CLEAN, until the Pi presents Rd and U_USBC_UP_CC sources USB_HOST_VBUS_RAW.
  6. For a few milliseconds, before +3V3_CLEAN rises, the hub reset line is undriven. That is a harmless early start, which the reset then repeats.
  7. No I/O drives an unpowered chip during normal start. Every supply derives from +5V_SYS.
- **Back-feed.**
  - A module powered from its own USB-C while the board is off is blocked by its B5819W. Its I2C, TX and NRST lines then feed +3V3_CLEAN through 4.7 k, 10 k and 100 k + 1 k: under 1 mA in total, which is harmless.
  - Operating rule: do not plug a cable into a limb module's own USB-C while it is in its socket. Its D+/D− are also wired to the hub through the spring contacts.
- **I2C on this board.**

| Bus | Device | Address | Pull-ups | Bus voltage |
|---|---|---|---|---|
| SUP_I2C (supervisor D4/D5) | U_RECOVERY TCA9534PWR | 0x22 (A2 L, A1 H, A0 L) | R_SUP_I2C_SDA_PU and _SCL_PU, 2.2 k to +3V3_CLEAN | 3.3 V; TCA9534 VCC +3V3_CLEAN |
| SUP_I2C | Off-board through J_LOGIC_OLED_I2C (display, typically 0x3C; display not chosen) | — | same | 3.3 V on pin 2 |
| SUP_I2C | Off-board through J_QWIIC_SUP_PDN to pdn2 J_PDN_TELEM_QWIIC; the notes name TMP1075 0x4A (pdn2), and INA237 0x40 (its die sensor is the core temperature since P52, replacing TMP1075 0x48) and expander 0x21 (motor core) | coordinator merges | same | 3.3 V on pin 2; pin 1 GND here (L68) |
| SUP_I2C | Off-board through J_EXP_SUP pins 3–4 | — | same | 3.3 V |
| XIAOn_I2C1, n = 1..4 (limb D4/D5) | No device on the board; only J_EXP_A_n pins 3–4 | — | R_QWIIC_SDA_n and _SCL_n, 4.7 k to +3V3_CLEAN; the module has none (module file) | 3.3 V |

- **Cross-board pin map, this board's side.** The coordinator checks the other end.
  - J_UMBILICAL_LOGIC (XT30PW-M): pad 1 is +12V_LOGIC, pad 2 is LOGIC_GND, and the pegs are unconnected.
  - J_QWIIC_SUP_PDN (GH4): 1 GND, 2 +3V3_CLEAN, 3 SDA, 4 SCL.
  - J_EXP_A_n (GH8): 1 GND, 2 3V3_CLEAN, 3 SDA, 4 SCL, 5 D7 (module RX), 6 D6 (module TX), 7 NC, 8 GND.
  - J_EXP_B_n (GH8): 1 GND, 2 module 3V3, 3 D8 SCK, 4 D9 MISO, 5 D10 MOSI, 6 D2, 7 D0, 8 D3.
  - J_EXP_SUP (GH8): 1 GND, 2 3V3_CLEAN, 3 SDA, 4 SCL, 5 D2, 6 D3, 7 expander P5, 8 GND.
  - J_CAN_BUS_n (GH3): 1 CANH, 2 NC, 3 CANL. The tabs are ground.
- Known verify.py D40 items (hand space at J_FAN_2/J_ARGB; screw distance at J_CAN_BUS_2/J_EXP_A_2) are not re-reported.

## Could not verify

| Item | Reason |
|---|---|
| CH334R pin table, RESET/CDP pull-up, crystal load capacitors | WCH CH334DS1 not downloadable (see V1). |
| XT30PW-M30.G.Y: which moulded contact is + | The cached Amass sheet's drawing is not legible at the cached resolution. The footprint itself says "CHECK the moulded polarity marks on the first part". The cross-board mapping is the coordinator's; polarity is preserved if pdn2's XT30PW-F and this XT30PW-M both put + on the same keyed position and the cable runs straight through. |
| HRO TYPE-C-31-M-12 drawing (mouth position, S2) | No copy of the maker's drawing obtained. The pad match to KiCad's stock footprint stands. |
| X322512MSB4SI pinout | YXC sheet not obtained. The standard 3225 assignment is used. |
| JST GH circuit-1 position from the maker's PCB layout figure | Only the catalogue front view was read. The KiCad generator's numbering is used, and both ends of each harness use the same footprint family. |
| Molex 47053-1000 drawing | Not obtained. The footprint is KiCad's stock part for that number. |
| YZ02615125R-01 spring contact land | No drawing. The MCU agent owns the module contacts. |
| CPL rotations for JLC | Left to the coordinator's `jlc_rotation.py`. |
