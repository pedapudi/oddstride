# First-pass readiness review of the robot PCBs

Review of the four boards as they stand on main at 96f7057: motor core `pdn`, computer power `pdn2`, `logic` and `breakout6`. The aim is to find what would force a respin (about $800 and weeks) or stop bring-up, ranked by that risk. It does not redo the margin work in `verify.py`, the simulations or earlier layout reviews.

**Which breakout is current:** `breakout6` (D77, two per robot, D97 stackup). Do not order the old `pdn/breakout`. Order breakout6 from the committed `tools/out/breakout6/breakout6.kicad_pcb`. Its generator size block is stale (91 x 69; the board is 95.95 x 67), so a fresh `gen.py` run does not reproduce it.

**Branch `core-cuts`:** another agent is changing `pdn` on that branch. This review covers `pdn` as it is on main. Items that branch may change are marked [core-cuts].

## Files

| What | Where |
|---|---|
| Per-board findings with evidence | `pdn-findings.md`, `pdn2-findings.md`, `logic-findings.md`, `breakout6-findings.md` |
| Microcontroller audit | `MCU-PINS.md`: XIAO STM32C5 limb modules and the XIAO ESP32-C5 supervisor, pin by pin |
| Bring-up plans | `BRINGUP-pdn.md`, `BRINGUP-pdn2.md`, `BRINGUP-logic.md`, `BRINGUP-breakout6.md` |
| Declarative pin audit | `pins/<MPN>.csv` (70 part types), `pins/PROVENANCE.csv`, `nets-<board>.csv`, `check_pins.py` -> `PIN-AUDIT-<board>.csv` |
| Routing audit | `check_routing.py` -> `ROUTING-AUDIT-<board>.csv`, plus power-stage renders in `renders/` |
| Assembly files | `jlc_rotation.py` -> `data/jlc-rotation.csv` (CPL rotation and origin per part, from JLC's own footprints); `extract.py` -> `data/<board>-parts.csv`, `data/<board>-pads.csv` |

The pin audit is a set of plain tables that a third party can check against the datasheets.
- Each `pins/` row gives the datasheet pin, its name, type, absolute limits, required connection and source (document, revision, page and table).
- Rows the extractor was unsure of start with `UNSURE:`.
- `PROVENANCE.csv` records who made each table and how.

To rerun the checks from `W/electronics`:
- `python3 reviews/readiness/check_pins.py <board>`
- `tools/.venv/bin/python reviews/readiness/check_routing.py <board> [render]`

## Must fix before ordering

1. **pdn2 `U_BUCK` (LM5146-Q1): the footprint had the wrong land pattern.** This alone would have forced a respin.
   - **Fixed in c900439.** The footprint is TI's RGY0020E land pattern. The part moved 0.25 mm so that the 16 long-side pads and their copper stay where they were; only EN, VIN, ILIM and the unconnected PGOOD pad moved. Its pads match TI's numbers exactly. JLC's footprint for C1850329 now overlays green at 270°. DRC with parity is 0/0/0, `verify.py`, `sim.py` and the pin checker pass, and the heatsink features are unchanged (`pdn2/CHANGES.md`, 2026-12-08). `check_footprints.py` (65971f6) compares every other custom footprint on the four boards with the maker's land pattern, without fitting a shift, and writes the result to `FOOTPRINT-AUDIT.csv`. It fails all 20 lead pads of the old RGY. No other footprint has a count, pitch, order or pin-1 error. The XT30(2+2) signal holes fail the clearance check; this is the known should-fix S1. The fan header's polarising peg is unverified.
   - **Footprint:** `board:VQFN-20_RGY0020G` puts 9 pads on each long side, has pins 10/11 at ±0.375 and has no pads on the top short side.
   - **Real package:** TI SNVSB32B Fig. 6-1 and the RGY0020E/B land pattern (p.56/59) show 8 pins per long side at y = ±1.75, with pins 1/20 and 10/11 on the short sides at x = ±0.75. KiCad's stock `Texas_RGY` footprint and JLC's EasyEDA footprint for the LCSC part agree with TI.
   - **Effect:** every side lead lands between two pads (for example SW onto VIN, RT onto EN), and four leads land on no pad. The buck cannot work.
   - **Confidence:** high. This was found independently by the coordinator (0 % pad overlap against JLC's footprint) and by the pdn2 reviewer.
   - **Why other checks passed it:** DRC, netlist parity and `check_pins.py` all pass, because none of them compares footprint geometry with the package.
   - **Fix:** use TI's land pattern and keep the 1.7 x 2.7 mm exposed pad and its vias. Then reroute the U_BUCK pins (EN and VIN move to the north short side), rerun `layout/pdn2/pin1_buck.py` and rerun DRC. Re-check the HO/LO/BST/SW and FB/COMP routing after the move.
2. **All boards: the CPL origin did not match the Gerbers.** This is an assembly-file error, not a bare-board respin.
   - **Fixed in 834362e.** `fab.py` writes Mid X = x and Mid Y = -y, the Gerber frame. `check_cpl.py` (7052501) places JLC's own footprints at the CPL on the exported Gerbers, as JLC's preview does. Every part with JLC data lands on pdn2 (86 of 86), logic (229 of 229; 32 pogo pins have no JLC data) and breakout6 (44 of 44). No board has bottom-side parts. Results: `CPL-CHECK-<board>.csv`.
   - `tools/fab.py` writes CPL Mid Y as `size_mm[1] - y`. Gerbers and drill files come from `kicad-cli` in absolute page coordinates (Y = -y).
   - Every part is therefore offset by +H in Y: pdn 116 mm, pdn2 64 mm, logic 112 mm, breakout6 69 mm plus 1 mm. The breakout6 outline runs from y = 1 to 68, while `size_mm` says 69.
   - **Fix:** write Mid Y = -y (and Mid X = x), or export Gerbers and drill files relative to a bottom-left aux origin. Confirm in JLC's placement preview.
   - **Confidence:** high. The breakout6 Edge.Cuts Gerber was checked directly and spans Y -1 to -68.
3. **All boards: CPL rotations needed per-part offsets.**
   - **Fixed in 7052501.** `write_offsets.py` writes each board's `rotation_offsets.csv` from `data/jlc-rotation.csv`, keyed by MPN, with the offset, JLC's origin shift, `verified` and `evidence`. `fab.py` applies both. It now refuses to write the BOM, CPL and Gerber zip while any fitted part lacks a verified row (a green overlay or a recorded manual check).
   - **Blocked today:** breakout6 writes its order files.
     - pdn2 is held by LED_12V. **Released in 60d04e6** from JLC's EasyEDA data, as logic's KT-0603R.
     - logic is held by 49 parts: 32 pogo pins, 10 XIAO sockets, 5 KT-0603R LEDs and U_EFUSE_FAN_1/2. **Released in cdbdbc5**, each with evidence: the KT-0603R and TPS259470 from JLC's EasyEDA data, the socket rows from JLC's footprint on the routed holes, and the pogo pins from the maker's drawing (a body of revolution).
     - pdn on main is held by 14 parts: 4 HYG015 TOLL, the ASR shunt, 2 MBRB30150CT, R_CHOP_HYS, R_CB_T2, D_PCH_OUT and 4 KT-0603R LEDs.
     - pdn after core-cuts (branch `core-finish`, 3947ffb) is held by 15 parts: Q_CHOP, Q_HS_1–3, Q_ID_1–3 (HYG015 TOLL: JLC's record draws 9 pads against the footprint's 3), R_SHUNT, D_BRAKE_FREEWHEEL and D_VBUS_NEG (MBRB30150CT, no EasyEDA record), D_PCH_OUT, and LED_5V, LED_CHOP, LED_MASTER, LED_VBUS (KT-0603R). R_CHOP_HYS and R_CB_T2 now resolve. Before that gate, `fab.py pdn` stops at `tools/check.py`: its IPC via-barrel and track-width screens, and five edge connectors whose courtyards pass the outline (J_BAT_MID, J_ESTOP, J_LINK_SIG, J_LINK_PWR, J_MASTER_PWR).
       - **Since 2369351 and da1ce21**, `check.py` reports: 0 rows.
         - Its manifest is regenerated, and the four load cases plus a new aux case (VBAT_AUX 20 A at its fuse, PCH_DRAIN 1.3 A precharge) are solved on the current board, in `tools/out/pdn/post/`.
         - +5V_PRI is rated at the LM5017's 1.3 A current limit and +5V_LINK at 0.1 A.
         - Edge connectors pass by their mating face at the edge.
         - The worst copper is main100 held steady: 117 °C at the 51.4 °C ceiling.
   - To release a part, check it in JLC's placement preview, then set `verified` 1 and record the check in `evidence`.
   - No `rotation_offsets.csv` exists, so `fab.py` writes KiCad's rotation unchanged and lists every part for "rotation review".
   - `data/jlc-rotation.csv` aligns each KiCad footprint to JLC's footprint for the LCSC part. It finds 99 parts that need a non-zero offset (logic 41, pdn 32, pdn2 14, breakout6 12):
     - 270°: SOIC, TSSOP, QSOP, VSSOP, SOT-23-6/TSOT-23-6, QFN/VQFN/WQFN, TDSON-8, and the four HYG015 TOLL parts (hand fit);
     - 180°: SOT-23, SOT-23-5, SC-70-5, SOT-223, TO-263-3 and the vertical JST GH connectors;
     - 90°: the T508 fuse clips.
   - **Key offsets by LCSC part, not by footprint:** D_PCH_OUT (BAT46W, C7420332) needs 180° while the other SOD-123 parts need 0°.
   - **Origin offsets:** these parts also need a Mid X/Y change because JLC's package origin is not KiCad's anchor:
     - USB-C, 1.57 mm;
     - Q_PCH, 2.37 mm;
     - D_RAW_CLAMP, 2.84 mm;
     - Q_CHOP, (-0.68, -1.81);
     - XT30(2+2), 1.61 mm;
     - radial capacitors, 1.25 or 2.5 mm.
   - **Fix:** write `rotation_offsets.csv` from the `cpl_rot_needed` column and use the origin columns. Then check pin 1 of every IC, diode and connector in JLC's preview.
   - [core-cuts] Regenerate this file after that branch lands. **Done in 3947ffb** on `core-finish`: 82 part numbers, 77 resolved; overlay 227 of 236 land.

## Should fix (cheap, before ordering)

**pdn (4).**
- **S1, link connector signal holes.** `XT30PW-2P2-M` signal holes are 0.9 mm for 0.60 mm square pins, whose diagonal is 0.85 mm. A pin may not enter at the low end of the drill tolerance. Drill 1.0 mm. This footprint is shared with pdn2.
  - **Fixed in 1800732** (pdn): 1.0 mm drill on 1.52 mm pads, ring 0.26 mm, checked in the exported copper and Excellon. pdn2 should take the same pads.
- **S2, TOLL drain-tab paste.** The drain tabs have solid paste instead of Infineon's windowed stencil, which risks float or tilt. Use about -50 % paste and filled, capped vias. [core-cuts: the third transistors use the same footprint.]
  - **Fixed in ca62699**: Infineon's stencil, 42 × 1.0 mm openings, 33.0 of 75.3 mm² (44 %) on each of the seven tabs, measured in the F.Paste Gerber (`renders/pdn-toll-paste.png`). The tab vias rely on JLC's six-layer POFV default.
- **S3, LM5017 exposed pad.** It has no vias; add 4-6.
  - **Fixed in 6f35767**: four 0.3 mm ground vias in the quarter no inner track crosses, joining all six layers (`renders/pdn-buck5-ep-vias.png`).
- **S4, INA237 85 V rating.** The INA237 is rated 85 V against the 96.8 V TVS clamp. This is the known item P08: measure the plug-in peak at bring-up. [core-cuts: if the INA237 is replaced, recheck the new part.]
  - **Closed in 53a0615 without a part**: the modelled peak passes 85 V only for battery loops under about 10 mΩ (88.0 V at 5 mΩ, 2 µH). The battery rule now sets a 15 mΩ floor (82.2 V, 2.8 V margin), checked by `verify.py` P08 and measured before first plug-in (BRINGUP-pdn step 6).

**pdn2 (3).**
- **XT30PW-F polarity.** Confirm which contact is + on a real part. 12V EXT feeds third-party leads.
  - **Fixed in 29b8008**: + is on the east contact, beside the + that Amass moulds on the part, from the LCSC listing photos and KiCad's AMASS_XT30PW-F footprint (medium confidence). BRINGUP-pdn2 checks the moulded mark before soldering.
- **Link connector signal holes.** The same XT30(2+2) 0.9 mm holes as pdn S1.
  - **Fixed in 7f8e62f** (pdn2 and breakout6): 1.0 mm on 1.52 mm pads, ring 0.26 mm.
- **Test pads.** Add test pads on BUCK_EN and OVP_INP during the U_BUCK reroute. The other nodes can be probed on part pads, as BRINGUP-pdn2.md lists.
  - **Fixed in 22d5d73**: TP_BUCK_EN and TP_OVP_INP, 1.5 mm unpopulated pads.

**logic (5 board changes, plus the two known D40 items).**
- **J_USBC_SUP cannot mate.** It is top-mounted mid-board with parts 1.7-3.7 mm in front of its opening. The workaround is to flash through USB 1/2.
  - **Closed in a45f184 and 601a57e**: the supervisor is flashed by a C-to-C cable from USB 1 or 2 into its own USB-C. J_USBC_SUP and Q_SUP_USB_DM/DP are not fitted; their footprints stay for a later layout.
- **West-edge USB-C inset.** The three west USB-C connectors sit 0.95 mm inside the edge (the notes say 0.5 mm). Confidence is medium that the cable overmould hits the board.
  - **Fixed in 33b0302**: HRO's layout puts the PCB edge 5.79 mm from the locating holes, so the lip was 1.41 mm. The edge now has a 1.41 mm deep, 12.4 mm wide notch in front of each receptacle; the Edge.Cuts Gerber and drill file give 5.79 mm on all six holes.
- **TPS25810 thermal pads.** Paste is printed over open via holes. Use filled vias (POFV).
  - **Fixed in 42662eb** with windowed paste: a centre column and four squares between the six vias, 0.10 mm clear of every hole in the paste Gerber and Excellon.
- **CANL pogo contact.** The CANL pogo lands 0.21 mm from its pad end. Place the CANH/CANL contacts symmetrically about the pair, which gives 0.31 mm (MCU-PINS S1).
  - **Fixed in 2e93865**: 0.279 mm to both pad edges on every limb. The symmetric 0.308 mm layout would put the CANL pogo base into the socket row.
- **Module supply.** Each limb module gets about 4.7 V after the B5819W, which is at the edge of the module's power-mux switchover range. If switchover shows on the bench, a lower-drop diode in the same footprint fixes it (MCU-PINS S5).
- **Known D40 items, still open:** no hand space at J_FAN_2/J_ARGB, and no screw near J_CAN_BUS_2/J_EXP_A_2.
  - **Closed in d71b333 and bf8a2f7** without a board change. FAN 2 has the open board edge to its north, and `verify.py` now counts an open edge as access. The screws are 40.3 and 40.5 mm away against a 40 mm heuristic; `verify.py` judges board flex (F × L³) within 10 %. Moving the screw would move the chassis standoff. logic `verify.py` passes 547 of 547.

**breakout6 (1).**
- **Link post polarity.** There is no + or - silk at the link posts P_IN_PLUS, P_IN_MINUS and P_IN_MINUS_2. A reversed lug puts -58.8 V on six motor ports. Add "+ VBUS" and "- GND". The core's P_OUT posts are already labelled.
  - **Fixed in 207d756**: `+ VBUS` and `- GND` beside each post, outside the 7.5 mm ring.

**Procedure, no hardware change:**
- Cut JP1 on every XIAO STM32C5 module. Otherwise the internal CAN bus reads 20 Ω.
- Set the STM32C5 BOOT_SEL option bit once per module before relying on the BOOT0 line.
- Do not reset other limbs while holding one module's BOOT button.
- Keep the 1 kHz sync tick low during ROM recovery.

## Checked, fine

- **Netlist and DRC.** On every board the PCB nets equal `netlist.csv`. A scratch DRC with parity gave 0 errors, 0 unconnected items and 0 parity errors on all four boards.
- **Pin maps.** Every IC, transistor, diode, connector, LED, polarized capacitor, shunt, fuse clip and module socket was checked against its datasheet. Nothing else is wrong. The per-part lines are in the findings files. Custom footprints checked against the maker's land pattern:
  - TPS48111 DGX;
  - TPS259827 RGE;
  - TPS25810, TPS259470, TMP1075 DGK;
  - RT6243 on RNN0018A;
  - the HYG015 and Infineon TOLL parts;
  - TO-263-7;
  - ASR-M shunt Kelvin pads, T508 clips, XT30 and the XIAO spring contacts.
- **CH334R USB hub.** The logic reviewer had only a secondary source for this. The coordinator closed it from WCH's own CH334DS1 (Chinese edition, LCSC mirror), §1.1 and the pin table:
  - the pin order 1 DM4 ... 16 XI matches the netlist;
  - RESET#/CDP has an internal pull-up (here it is driven by Q_USB_RESET, an open drain);
  - XI/XO have about 16 pF built in, and the datasheet recommends no external load capacitors.
- **XIAO modules.** The XIAO STM32C5 pin map comes from Seeed's published module files, so it is not unpublished. The ESP32-C5 strapping pins are inside the module; no board load can select a wrong boot mode or arm, switch or latch anything at reset (MCU-PINS.md).
- **Supervisor antenna.** The ESP32-C5 uses a U.FL lead to an FPC antenna on the cover (`logic/placement_notes.md`), so its keep-out is not a PCB item.
- **I2C buses.**
  - **Supervisor bus (pdn, pdn2 and logic).** It spans the core and logic boards through the BSS138 shifter on pdn2:

    | Device | Board | Address | Supply |
    |---|---|---|---|
    | INA237 | pdn | 0x40 | 5 V |
    | TCA9534, A0 high | pdn | 0x21 | 5 V |
    | TMP1075 | pdn2 | 0x4A | 3.3 V |
    | TCA9534 | logic | 0x22 | 3.3 V |
    | OLED | external connector | 0x3C, typical | — |

    No two devices share an address. The core's TMP1075 at 0x48 left with P52 (2026-12-08); the INA237's die sensor at 0x40 replaces it, and the logic board's fan control reads it there. The pull-ups are 4.7 kΩ to +5V_LINK on the core and 2.2 kΩ to +3V3_CLEAN on logic. pdn2's only 3.3 V source is the logic board, over the GH cable. No back-power reaches an unpowered device in the robot.
  - **Bench caveat.** With logic powered from USB and the core off, the shifter holds the 3.3 V segment low.
  - **Limb buses.** These are the four internal buses on logic. Each has 4.7 kΩ pull-ups to +3V3_CLEAN and goes only to its expansion connector.
- **Cross-board connectors.**
  - J_LINK_PWR (XT30 2+2, pin n to pin n): 1 VBAT_AUX, 2 GND, 3/4 loop. pdn2 joins pins 3 and 4, so their order does not matter.
  - J_LINK_SIG (GH5): 1 AUX_EN, 2 GND, 3 SDA, 4 SCL, 5 +5V_LINK on both boards.
  - Umbilical XT30PW: pin 1 is +12V_LOGIC and pin 2 is GND on both boards.
  - QWIIC GH4: the pdn2 side has pin 1 unconnected, by design; ground returns through the umbilical. Use a 1:1 cable.
  - The breakout6 posts match the core's P_OUT posts in order and spacing.
  - The breakout6 outlets match the RS02 port: + at the square end, GND beside the signal pins.
- **Power-up and power-down order.** On each board the netlist agrees with POWER-SEQUENCE.md. Enables are held at defined levels at power-on, every open-drain output has a pull-up, and no I/O back-feeds an unpowered chip (see the findings files).
- **Routing** (`ROUTING-AUDIT-*.csv`). No routing defect was found that forces a respin.
  - **Clearance:** no FAIL on any board. The REVIEW rows are exposed pads below IPC-2221B A6, which is a long-term contamination guideline for uncoated terminations, or pairs short only at the fault transient. A conformal coat meets A7 (0.13 mm to 100 V); worth considering for the 58 V boards.
  - **Kelvin:** all Kelvin nets reach separate shunt sense pads without pour; the INA, TPS48111 and TPS2490 taps go through their filter resistors.
  - **pdn2 buck hot loop:** the area through C_BUCK_HF_4 is 0.4 mm².
  - **pdn brake commutation loop:** the per-capacitor geometric estimate is 31.8-33.1 nH, against the 27.1 nH in P35. Even at 33 nH the 14.6 ns edge gives about 124 V against the 150 V rating, so a bench scope check is enough (BRINGUP-pdn step 4).
  - **Via current:** the vias over the post.py screen on pdn2 (BUCK_RAW 3.77 A, +12V_SUP 2.14 A) are judged in `pdn2/CHANGES.md` (0.55 K rise).
  - **Narrow sections:** the narrow-section rows over the screen on logic are pad entries (an RT6243 VIN pin, USB-C VBUS pins).
  - **Coupling:** two REVIEW rows on pdn. BUCK5_FB runs 2.1 mm near the LM5017 switch copper at 0.25 mm. HS_SENSE_KELVIN runs 3.1 mm near the static hot-swap gate. Neither is respin-relevant; watch the 5 V ripple at bring-up.

## Board checker (`tools/check.py`), 2026-12-08

It passes or fails for stated reasons:
- **Plane and pour nets** are judged by each board's `post.py` load cases, matched to the board file by hash. The copper's own heating at the D92 ambient ceiling must stay under 130 °C. That is **our working limit**: below the Tg 135–140 °C that JLC gives for its standard FR-4, and not a laminate rating.
- **Plain tracks and their vias** are judged by IPC-2221's external curve at the rise to that same limit.
- **PTH rings** are judged at JLC's multilayer figure for the board's copper: 0.15 mm at 1 oz, 0.254 mm at 2 oz.
- **Close rules** measure the copper gap on the shared net.
- **No-connect pins drawn as touching pads** carry one net.
- **Edge connectors** may overhang when their mating face is at the edge.

| Board | `check.py` | Commit |
|---|---|---|
| pdn | 0 failures | da1ce21 |
| pdn2 | 0 failures | 2369351 |
| breakout6 | 0 failures | 2369351 |
| logic | 0 failures. The two RT6243B layout findings are fixed: bank 1's boot capacitor now uses bank 2's arrangement (3.9 mm of F.Cu, no vias), and bank 2's FB_TOP uses bank 1's (FB_DIV 5.2 mm of F.Cu, no vias); logic CHANGES | 5cb494a |

## Could not verify

**Superseded in part by `PREORDER-CHECK.md` (2026-12-09).** The ADR02 is on no board (its table is in `pins/superseded/`). The SS210, 1N4148W/WS, MMBT5551/5401, BSS138, B5819W, SM4007PL and BSC070N10NS5 rows are now checked against their own sheets, as is the XT30(2+2) outlet polarity. That check also finds two `pdn/rotation_offsets.csv` errors (TOLL origin, MBRB30150CT row). The table below is the state at the first review.

| Item | Why | What resolves it |
|---|---|---|
| ADR02ARZ pinout (pdn `U_CHOP_REF`) | Written from memory; analog.com refused the download and LCSC has no sheet | Check against the ADI sheet before ordering |
| XT30PW-F + contact; XT30(2+2) real pin size | The Amass drawings carry no polarity mark and no pin tolerance | Look at a part in hand |
| BSC070N10NS5 | Its own sheet could not be retrieved, so the family sheet was used | Same PG-TDSON-8 pinout across the family; high confidence |
| SS210, 1N4148W/WS, MMBT5551/5401, BSS138, B5819W, SM4007PL and LED sheets | Not opened; standard pinouts assumed and the rows marked UNSURE | Second extraction |
| pdn and breakout6 current capacity | No `post.py` result exists for the current copper (latest results predate the last commits), and heavy solves were kept off the shared machine | Run `post.py` on both boards before ordering. **breakout6 done in 2369351**: the copper peaks at 79.4 °C at the 51.4 °C ceiling, with 25 A held on each of two outlets. pdn done in da1ce21: 117 °C worst, main100 held steady (130 °C is our working limit, below JLC FR-4 Tg 135–140 °C) |
| STM32C5 shipped option bytes; ROM UART with the sync tick running; the module's CAN standby default | Need a module in hand | Check on the bench |
| MODE14 with BAT_ID tied and no middle wire | The netlist gives 14S; whether that is decision P2's intent needs the owner | Owner decision; bench step 6 |
| IPC-2221B Table 6-1 values | Transcribed second-hand | Medium confidence |
