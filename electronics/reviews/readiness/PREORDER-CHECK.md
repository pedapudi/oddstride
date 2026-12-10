# Pre-order check: pin maps, footprints, JLC placement and part identity

The owner asked that every chip's pin map, footprint, JLC placement rotation and part identity be proven from the design files against primary sources before any PCB order, rather than left to a bench test. This file records that check for the four boards as they stand on main at ecb5c5f (2026-12-09): the motor core `pdn`, `pdn2`, `logic` and `breakout6`. It builds on the first readiness review (`REPORT.md`) and reruns its tools on the current boards.

**Result in short.** No pin-map, footprint-numbering or part-identity error was found on any board. Two placement-file problems were found, both on `pdn` and both in `pdn/rotation_offsets.csv`, not in copper:

1. The seven HYG015N10NS1TA TOLL transistors would be placed 1.43 mm off along their lead axis. The fix is one origin shift in their row (E1).
2. The two MBRB30150CT rows rest on a wrong argument, and their placement cannot be proven before JLC's own review (E2).

## Scope and method

In scope: every IC, transistor, diode, LED, polarised capacitor, connector, shunt and module socket, fitted or hand-fitted. These are the parts with a table in `pins/`. Two-terminal unpolarised parts (resistors, capacitors, inductors) were checked for identity and placement only.

| Step | What was compared | Tool | Output |
|---|---|---|---|
| 1. Pin map | Maker's datasheet pin table, against the KiCad pad numbers and `netlist.csv` pin-to-net map | `check_pins.py` (existing), pin tables in `pins/` | `PIN-AUDIT-<board>.csv` |
| 2. Footprint geometry | Custom footprints against the maker's land pattern; standard KiCad footprints for the new parts against the maker's suggested pads where the sheet gives them | `check_footprints.py` (existing), by hand for the new parts | `FOOTPRINT-AUDIT.csv`, source column of the pin tables |
| 3a. JLC rotation and origin | Our pads against JLC's EasyEDA footprint for the LCSC number, paired by pad number | `jlc_rotation.py`, `check_cpl.py` (existing) | `data/jlc-rotation.csv`, `CPL-CHECK-<board>.csv` |
| 3b. JLC placement by function | JLC's footprint placed at the CPL point and rotation that `fab.py` writes. Each JLC pad centre must fall on our copper (KiCad's own pad hit test) on a pin of the same function, read from JLC's symbol (G on gate, K on cathode, ...) | `check_cpl_cover.py` (new) | `data/jlc-cover.txt` |
| 4a. Part identity | LCSC's own product record for each LCSC number (maker, maker part number, package, key ratings, datasheet link), against `parts.csv` | `lcsc_identity.py` (new) | `data/lcsc-identity.csv` |
| 4b. JLC's pin names | JLC's symbol pin labels for each LCSC number, against our pin tables | `check_jlc_identity.py` (new) | `data/jlc-identity.csv` |

Why step 3b was added: `check_cpl.py` tests each JLC pad against the nearest pad centre. Where our footprint merges several leads into one pad (the TOLL source comb, the ASR shunt's Kelvin pads), that test fails even for a correct placement. Before this check, those parts were released on a visual judgement in JLC's placement preview. Step 3b judges them on real copper and pin function, and it is also a stronger test for every other part, because it checks which pin lands where, not only that pads overlap. It accepts `KEY=dx,dy[,offset]` to try a fix without editing `rotation_offsets.csv`.

Sources:
- **Datasheets.** LCSC's copies of the makers' PDFs, linked from LCSC's product record for the exact LCSC number. Maker sites were not needed. Every pin-table row names its document, revision and page. Two TI sheets (REF3425, LM358B) are LCSC's copies of TI's Chinese editions (ZHCSGP2A, ZHCSIT6AA). Their pin tables and absolute maximum tables are numeric and agree with the netlist names.
- **JLC data.** JLCEDA/EasyEDA Official Library (https://lceda.cn/, https://easyeda.com), read through the `jlcfootprint` resolver from Bouni/kicad-jlcpcb-tools, as `jlc_rotation.py` documents.
- **Rerun commands** (from `electronics/`, with the vendor folder and EasyEDA cache that `jlc_rotation.py` describes):
  - `python3 reviews/readiness/check_pins.py <board>`
  - `tools/.venv/bin/python -I reviews/readiness/jlc_rotation.py <vendor> <cache>`
  - `tools/.venv/bin/python -I reviews/readiness/check_cpl.py <vendor> <cache> <boards>`
  - `tools/.venv/bin/python -I reviews/readiness/check_cpl_cover.py <vendor> <cache> <board> [KEY=dx,dy[,offset]] <refs>`
  - `python3 -I reviews/readiness/lcsc_identity.py <cache dir>`
  - `python3 -I reviews/readiness/check_jlc_identity.py <vendor> <cache> <boards>`

### Were the earlier audits current?

No, not for `pdn`.
- **`PIN-AUDIT-pdn.csv`** (dbce06c, 2026-12-08) predated the P59–P62 changes made on 2026-12-09. Rerun, it showed six parts with no pin table: U_REF, U_TOP, Q_TOP, Q_BK, Q_BKC and D_TOP.
- **`nets-pdn.csv`** has not been extended for those changes. 31 nets have no voltage range (see "Still unverified").
- **Other boards.** The pdn2, logic and breakout6 pin audits differed only by the logic rename of `+5V_SYS` to `+5V_USBC_BANK2` on port 1 (ef7b2e1).
- **`data/jlc-rotation.csv`** (2026-12-08) predated the new pdn parts. Rerun, every fitted part's row in each board's `rotation_offsets.csv` agrees with it in offset and origin.
- **`CPL-CHECK-*.csv`** were current; the rerun changed nothing.
- **`FOOTPRINT-AUDIT.csv`** changed only because J_USBC_SUP is now unfitted.

All of these are now rerun and committed.

## Errors found

### E1. pdn: the seven HYG015N10NS1TA (TOLL) transistors are placed 1.43 mm off their land

- **Parts:** Q_CHOP, Q_HS_1–3, Q_ID_1–3 (LCSC C2979263). The `rotation_offsets.csv` row is `HYG015N10NS1TA,270,,,1`: the rotation offset is right, and there is no origin shift.
- **Evidence:**
  - **The two origins.** JLC's TOLL footprint is TOLL-8_L10.4-W9.9-P1.20-LS11.7-BL. Its package outline (EasyEDA component-shape layer) is 9.90 × 10.38 mm, the TOLL body (D 10.28–10.58 in Infineon's PG-HSOF-8 outline, IPT025N15NM6 Rev 2.0 p.10). The outline's centre lies 1.430 mm from JLC's footprint origin, towards the tab. Our footprint's origin is the body centre: F.Fab −5.20 to +5.19 along the lead axis, which is also the centre of Infineon's copper (`FOOTPRINT-AUDIT.csv`).
  - **What JLC does with the CPL point.** JLC puts its footprint origin at the CPL point. This is the convention under which `check_cpl.py` lands the other 272 pdn parts, and under which the other origin shifts in `rotation_offsets.csv` (Q_PCH, USB-C, D_RAW_CLAMP) were set. The physical package therefore sits 1.43 mm towards the tab end.
  - **Measured on Q_CHOP.** `check_cpl_cover.py` places JLC's lead lands at board y 33.85. Our lead pads run from y 34.05 to 36.85, so none of JLC's eight lead-land centres is on our copper. JLC's tab land is 1.0 mm off ours.
  - **With the fix.** Trying `HYG015N10NS1TA=-1.44,0` on all seven parts:
    - JLC's pad 1 (G) lands on our gate pad;
    - its pads 2–8 (S) land on our source comb;
    - its pad 9 (D) lands on our tab;
    - the body centres agree within 0.01 mm.

    The output is in `data/jlc-cover.txt`, which holds the run without the shift. Rerun the command with the shift to see these results.
- **Effect if not fixed:** each part would sit 1.43 mm towards its tab. Infineon's lead lands run 1.35 mm under the body, so the lead feet would probably still touch copper, but without toe fillets, with the tab at the end of its land and the drain stencil off centre. On the parts that carry the motor current, this is a solder-joint defect.
- **Why the earlier check passed it:** the release relied on a visual check in JLC's preview ("its 8 leads land on the 8 lead pads"). A 1.4 mm shift along the lead axis still leaves JLC's 3D leads over our long lead pads, so that check cannot see it.
- **Proposed fix:** in `pdn/rotation_offsets.csv`, set the HYG015N10NS1TA row to `dx_mm -1.44, dy_mm 0`, keep `offset_deg 270`, and record the `check_cpl_cover.py` result as evidence. Then rerun `check_cpl_cover.py pdn Q_CHOP Q_HS_1 Q_HS_2 Q_HS_3 Q_ID_1 Q_ID_2 Q_ID_3`, and confirm in JLC's placement preview that the package outline is centred on our courtyard.
- **How sure:**
  - **High** on the geometry and on the fix under JLC's footprint-origin convention.
  - **Medium** on what JLC's line would actually do with the current file: JLC's engineers sometimes correct visible offsets at their DFM review.

### E2. pdn: the MBRB30150CT rows (D_BRAKE_FREEWHEEL, D_VBUS_NEG) rest on a wrong argument, and their placement is unproven

- **The current row:** `MBRB30150CT,,,,1`, released because "Pins 1 and 3 are both anode … so a 180 deg turn is harmless". That is not so. A 180° turn in the board plane moves the tab to the lead side; only a mirror image would swap pins 1 and 3 in place.
- **Evidence:**
  - C3874016 has no EasyEDA footprint, so JLC will build or choose one at order time.
  - The same package and KiCad footprint on pdn2 (MBRB20100CT, C7502751) needs an offset of 180° and dx −2.84 mm in JLC's TO-263-2 library footprint (green fit).
  - Placing that footprint as a stand-in for C3874016 with the current row puts JLC's two anode leads on our cathode tab and leaves JLC's tab off our copper.
  - With `MBRB30150CT=-2.84,0,180`, every JLC pad lands on our pad of the same function, as on D_RAW_CLAMP.
- **Proposed fix:** set the row to `offset_deg 180, dx_mm -2.84, dy_mm 0`, so that the CPL follows the convention of JLC's own TO-263-2 footprint. When ordering, ask JLC's engineer to place the part by our pads (tab on the large pad), and check their DFM placement image. The alternative is an LCSC MBRB30150CT equivalent that already has an EasyEDA footprint.
- **How sure:**
  - **High** that the recorded reasoning is wrong.
  - **Medium** that the proposed row is what JLC will need, because JLC has no footprint for this LCSC number yet.

### Other findings (not errors)

- **1N4148WS (C2128):** the JSCJ sheet gives VRRM, VRWM and VR of 100 V; the old UNSURE table assumed 75 V. The table is corrected, and no check result changes.
- **MMBT5551 (C2145), MMBT5401 (C8326):** LCSC's part is the JSCJ "RANGE:200-300" hFE bin of the MPN. Same part, binned gain.
- **LED_FUSE_BRAKE / NCD0805R1 (C84256):** JLC's symbol is titled FC-2012HRK-620D, a symbol shared between parts. LCSC's record confirms that C84256 is NationStar NCD0805R1, and JLC's footprint puts its cathode on our pad 1.
- **U_EFUSE_FAN_1/2 (TPS259470A, logic):** in JLC's drawing of the RPW0010A, pads 1, 4, 7 and 10 sit off our pads. Our pads match TI's land (`FOOTPRINT-AUDIT.csv`). JLC's package outline is centred on ours to 0.00 mm, and the other six pads land on the same functions, so the placement is right. The difference is in JLC's drawing.
- **Pre-existing `check_pins.py` FAIL rows:** these eight rows are unchanged and were judged in the findings files:
  - pdn: J_BAT_MID pin 1, U_BUCK_5V pin 8, U_OFF_CMP pin 7, and U_PDN_INA238 pins 8–10 (item S4);
  - pdn2: U_BUCK_TEMP pins 1 and 2 (the pull-ups are on the logic board).

## Per board

Counts: "pin-checked" parts are those with a pin table; "placed" parts are those JLC fits.

### pdn (motor core)

- **Pin maps:** 100 parts (40 types, 383 pins; 82 fitted by JLC). Every pad name agrees with the maker's pin table; no part lacks a table.
  - The six new parts were transcribed from the maker's sheets: REF3425, LM358B, LBSS84LT1G, DMMT5401, and BZT52C33 (which covers D_TOP).
  - The pin tables, our netlist and JLC's symbol agree pin for pin, for example DMMT5401: 1 C1, 2 B1, 3 B2, 4 C2, 5 E2, 6 E1 (Diodes DS30437 p.1).
- **Footprints:** custom footprints as in `FOOTPRINT-AUDIT.csv`. The new parts use stock KiCad footprints, whose pads cover the makers' suggested pads:
  - SOT-23-6 0.6 × 1.325 mm at 2.276 mm row pitch, against Diodes' SOT26 0.55 × 0.80 mm at 2.40 mm;
  - SOD-123 0.9 × 1.2 mm at 3.3 mm, against R+O's SOD-123 land.

  JLC's fit grade is "fits" for all of them. The REF3425 and LM358B land patterns were not compared with TI's drawings, which the LCSC copies do not carry as text. Those are KiCad's standard DBV and SOIC-8 footprints.
- **Placement:** 284 parts in total.
  - 274 are confirmed by copper and pin function. Two of these (U_BUCK_5V's EP and the LM4040's +V/−V) differ from JLC's symbol only in label wording.
  - 7 are E1.
  - 5 have no JLC footprint: the 2 MBRB30150CT (E2) and 3 TNPW0603 13.7 kΩ resistors (C2075559, two-terminal, harmless).
- **Identity:** all 96 LCSC numbers fitted on this board match the MPN in LCSC's record.
- **Errors:** E1, E2.

### pdn2

- **Pin maps:** 30 parts (21 types, 186 pins; 23 fitted). BSC070N10NS5 is now checked against its own Infineon sheet (Rev 2.3, 2019-11-13), not the family sheet: S1 S2 S3 G4, D5–8.
- **Placement:** 86 of 86 confirmed by copper and function. The four rows that need judging differ only in label wording: LM4040 +V/K, LM5146 GND/EP, inductor NC/mounting pad, and SM4007PL "C" for cathode.
- **Identity:** all 51 LCSC numbers match.
- **Errors:** none.

### logic

- **Pin maps:** 67 parts (23 types, 543 pins; 56 fitted). The CH334R crystal (X322512MSB4SI) follows YXC's sheet: crystal between pins 1 and 3, pins 2 and 4 to ground, and our 1.4 × 1.2 mm pads equal YXC's suggested layout.
- **Placement:** 226 parts with JLC data, all confirmed. 18 rows needed judging:
  - the 10 socket rows are assembly-only footprints whose holes belong to U_XIAO_n (released earlier from the routed holes);
  - the 2 eFuses are described under "Other findings";
  - the remaining 6 differ only in label wording (USB-C shell, crystal OSC/XI, TLV1117 OUT/VOUT).

  The 32 pogo pins have no JLC data. They were released earlier from the maker's drawing: they are bodies of revolution.
- **Identity:** all 47 LCSC numbers match.
- **Errors:** none.

### breakout6

- **Pin maps:** 26 parts (5 types, 64 pins; all fitted).
- **Outlet polarity is now settled by geometry, not by a moulded mark.** Neither the Amass spec nor LCSC's photos show a + mark.
  - In the Amass drawing, the signal pins sit 3.85 mm from one power contact, and that contact is our pad 2.
  - The RobStride RS02 manual (p.5) puts GND beside CAN-L/CAN-H on the motor's XT30PB(2+2) port, with an XT30(2+2)-F lead.
  - So with 1:1 leads, pad 1 is + and pad 2 is −, as the netlist has it.
- **Placement:** 44 of 44 confirmed by copper and function.
- **Identity:** all 7 LCSC numbers match.
- **Errors:** none.

## Counts

| Board | Pin-checked parts (types) | Placed parts confirmed | Errors | Still unverified |
|---|---|---|---|---|
| pdn | 100 (40) | 274 of 284 | 2 (E1: 7 parts; E2: 2 parts) | MBRB30150CT placement until JLC's review; 31 nets without a voltage range |
| pdn2 | 30 (21) | 86 of 86 | 0 | XT30PW-F polarity (2, hand fit); C_RAW_1 polarity (hand fit) |
| logic | 67 (23) | 226 of 226 with JLC data, plus 32 pogo pins released earlier | 0 | XT30PW-M polarity (hand fit); XIAO VBUS charger rating |
| breakout6 | 26 (5) | 44 of 44 | 0 | none that matters (XT30 signal contacts 3/4 are unconnected) |

## Still unverified, and what would resolve it

| Item | Board | Why it is open | What resolves it |
|---|---|---|---|
| MBRB30150CT placement (D_BRAKE_FREEWHEEL, D_VBUS_NEG) | pdn | JLC has no footprint for C3874016 | E2 fix, then JLC's DFM placement image; or a stocked equivalent with an EasyEDA footprint |
| Voltage limits on 31 nets added in P59–P62: BK_B, BK_BUSF, BK_C, BK_E1, BK_E2, BK_K, BK_N2, BK_OUT, BK_RAWF, BK_S, BK_X, HS_CSN, HS_VS, LW_MID, PRS_G, PR_B, PR_C, PR_E, PR_SNS, TOP_G, TOP_INP, TOP_SNS, TOP_SPARE, TOP_SWB, TOP_SWC, TOP_SWD, TOP_VB, TOP_VCC, TOP_X, WIN_END, WIN_TH | pdn | `nets-pdn.csv` has no range for them. Their pin-to-net map is checked; the absolute-maximum check on those pins is not | Add each net's normal and fault range from the P59–P62 analysis, then rerun `check_pins.py pdn` |
| XT30PW-F power polarity (J_UMBILICAL_PDN, J_PDN_EXT_XT30) and XT30PW-M (J_UMBILICAL_LOGIC) | pdn2, logic | Two-contact XT30s have no signal pin to fix polarity by geometry, and the specs carry no mark. All three are hand-fitted | Look at the moulded + on a part in hand before soldering (BRINGUP-pdn2 already asks this) |
| C_RAW_1 (Ymin LKM 330 µF 100 V) polarity | pdn2 | The Ymin catalogue drawing gives pitch and lead size (5.0 mm, 0.6–0.7 mm, matching the footprint) but labels no polarity | The sleeve's negative stripe at hand fit |
| XIAO pin 14 (VBUS) limit | logic | The 6 V limit is now TI's (TPS22916 SLVSDO5F and TPS2116 SLVSFG1A, both 6.1 p.4). The SGM40567 charger on the same net was not opened | SGMicro SGM40567 sheet; the net's 5.22 V maximum is under 6 V |
| XT30(2+2) signal contacts 3 vs 4 | pdn, pdn2, breakout6 | Not shown in the Amass drawing | Harmless: unconnected on breakout6, joined on pdn2 |
| TNPW0603 13.7 kΩ (C2075559) | pdn | No EasyEDA record | Harmless for a two-terminal 0603; JLC places it by the CPL centre |

## Addendum 2026-12-09: fuse clips facing the wrong way (breakout6)

Neon's pin-by-pin review of breakout6 (E1) found that the six left ATO clips (XF_X30_k_1, XFCN T508, C41355742) had the same placement rotation as their right partners, so JLC would fit them with the closed back toward the fuse, blocking the blade. This check had passed them: a two-leg clip has two identical pads, so the pad test passes either way round. The evidence was already in `data/jlc-cover.txt`: every left clip's JLC body centre sat 1.45 mm from our outline, every right clip 0.05 mm. The left rows now carry offset 270 (`pdn/breakout6/rotation_offsets.csv`), and all twelve bodies sit within 0.05 mm.

**What was wrong underneath, and what changed (same day).**

1. *The clip's direction lived only in a drawing JLC never reads.* breakout6 used a mirrored pair of footprints, FUSE_CLIP_ATO_L and _R, with identical pads; only F.Fab and silk differed. Both were placed at the same KiCad rotation, so the CPL gave JLC the same rotation for both. Now every clip is one footprint drawn as the part is (closed back at +x), and the rail clip is placed turned 180°, so the CPL rotation follows the real orientation and one offset row (`T508`) serves all twelve. `FUSE_CLIP_ATO_RAIL` is the same drawing with the fuse finger-access courtyard turned, because that keep-out stays on one board side for both clips. Pads and copper are unchanged: the swap (`layout/breakout6/clip_footprint.py`) asserts each clip keeps its two holes and copies the board's pad settings. The regenerated Gerbers have the same geometry on every layer, and the CPL is identical to the hand-fixed one above. The L/R files are kept as `.old`. The core board's two hand-fitted clip pairs still use the mirrored pair; you fit those by the silk, so JLC never places them.
2. *The checks reported confidence they did not have.* `jlc_rotation.py` graded the clips "high", because the pad fit was perfect both ways round. Its `conf` column now says when JLC's pads also fit the part turned, which is true of most two-pad parts. The new `check_orientation.py` (shared geometry in `orient.py`) asks, for every fitted part on all four boards, whether any turn that JLC's pads would accept is ruled out by:
   - pin labels;
   - the body outline: JLC's outline within a third of the turn's displacement of our F.Fab centre, turned beyond two thirds, undecided between;
   - JLC's "+" mark on our + pad;
   - or the turn changing nothing that matters.
   It also tightens the pad test: polarity terms must agree by function, and other pins by pad number or function.
   Replayed on the two faults found this week, it fails all twelve clips with the old rotations (JLC body 1.45 mm off, against 1.40 mm for the turned placement) and all seven TOLL parts without their 1.44 mm shift.
3. *Nothing blocked the export.* `tools/fab.py` now refuses to write order files unless every fitted part has a row in `data/orientation.csv` for its exact LCSC number, CPL point and rotation, with a verdict of shown, irrelevant or manual. Any placement change therefore needs the check rerun. The 22 parts that only a person can judge are recorded in `data/orientation-manual.csv` with the evidence from this report:
   - the MBRB30150CT and TNPW0603, which have no JLC footprint;
   - the XIAO socket rows, eFuse and TLV1117 tab, and USB-C shell (drawing and wording differences, above);
   - the buck inductor (unpolarised).

   Current result: pdn 72 shown, 206 irrelevant, 6 manual; pdn2 22 / 64 / 0; logic 48 / 194 / 16; breakout6 38 / 6 / 0. None unproven.

   The EasyEDA data the check reads is now kept in `data/easyeda-cache.json` rather than a scratch folder.

**Limits.**
- The body test trusts our F.Fab outline as the statement of the real part. A wrong outline would pass a wrong placement, as the pad test once did.
- Order-time alternates (`fab.py --alternates`) are not yet evaluated by `check_orientation.py`. Selecting one blocks the export until it is.
- JLC's **Confirm Parts Placement** option (about $0.45 an order) shows their placement before assembly. It is worth taking on every board, and especially for the six manual-judged pdn parts without JLC footprints.
