# Independent logic-board review

> Local datasheet copies cited below (`ds/`, `evidence/`) were not kept. Their sources, and the revisions where known, are in [DATASHEETS.md](../DATASHEETS.md).

**Do not release for manufacture.** The unchanged `/usr/bin/python3 -B logic/verify.py` reports **212 of 212 checks pass**. Deliberately broken inputs also pass. No CRITICAL fault was established; the MAJOR findings below block sign-off. This review covers the corrected CSVs, supplied footprints, earlier reviews, manufacturer documents and independent arithmetic; no hardware was tested.

## FAULTS — MAJOR

**1. The shared 12 V supply still cannot support the retained loads.** `pdn/netlist.csv` feeds both fans and the logic umbilical from the same converter. Using the verifier's bank loads, conversion efficiency and terminal allowance gives:

`120 W Jetson + 8.388 A × 5.05 V / 0.91 + 9 W terminal + 72 W fans = 247.55 W`.

The [URF4812QB-150WHR3](https://www.mornsun-power.com/index/sitesearch/partlink/keyword/URF4812QB-150WHR3.html) supplies 150 W. Even the reduced 78 W computer allowance requires **205.55 W, or 17.13 A**, against 12.5 A. Neither proposed supply fix is connected. Excluding the fans from a board-local check does not close this system fault.

The computer fuse also prevents the original continuous 120 W allowance: the declared derating gives `10 × 0.75 × 0.93 = 6.98 A`, below the required 10 A. The **78 W Jetson limit reduces an owner-retained function**. See [451 fuse specifications and derating](https://www.littelfuse.com/assetdocs/fuse-451-and-453-datasheet?assetguid=533cd5cc-956c-4243-867f-6ab5a62f6ba1), and `switch_ratings.csv`.

**2. SBC voltage fails before cable resistance is included.** The actual buck divider/reference corners give 4.8804–5.1925 V. At 3 A, the [TPS25947's maximum 45 mΩ resistance](https://www.ti.com/lit/ds/symlink/tps25947.pdf), §6.5, leaves `4.8804 − 3 × 0.045 = 4.7454 V`. This is below the 4.75 V connector minimum illustrated in [TPS25810](https://www.ti.com/lit/ds/symlink/tps25810.pdf), §7.3.3.1. PCB, connector and cable losses worsen it. Check delivered voltage through both SBC paths, over tolerances and temperature; checking the regulator alone misses this failure.

**3. SBC mode still advertises the wrong USB data role.** TPS25810 advertises source/DFP and detects a sink/UFP, while CH334's upstream pins implement a USB device. There is no PD controller or data-role-swap path. Thus ordinary Type-C attachment selects the opposite data roles from the requested powered host connection. [TPS25810 description](https://www.ti.com/lit/ds/symlink/tps25810.pdf), [CH334 pin definitions](https://atta.szlcsc.com/upload/public/pdf/source/20251203/8637D32ED47CF794A9A8B48356F899BC.pdf).

A forced-host Orange Pi with suitable fixed sink wiring might work, but that specific workaround remains **NOT VERIFIED**. The published Y-cable experiment does not validate this board's CC attachment. D14 remains unfulfilled until tested with this circuit and an ordinary C-to-C cable. The separate-power fallback reduces the required one-cable function.

Laptop protection is substantially improved: TPS259470 blocks reverse power, and attach detection gates sourcing. A DRP laptop can attach as a sink and receive power in SBC mode; that does not establish a working host data connection.

**4. Backup operation can drive an unpowered hub.** Moving display, SPI controllers and telemetry onto the supervisor supply fixes their missing power path. However, the battery-powered supervisor's USB pair remains connected directly to hub 2 pins 5/6. An enumerated supervisor can retain its USB pull-up after main power disappears. With a conventional 1.5 kΩ pull-up and 15 kΩ downstream pull-down, unloaded D+ approaches `3.3 × 15/16.5 = 3.0 V`.

The [CH334 absolute limit](https://atta.szlcsc.com/upload/public/pdf/source/20251203/8637D32ED47CF794A9A8B48356F899BC.pdf), §4.1, is **VDD33 + 0.4 V**, only 0.4 V when off. Clamp conduction would instead back-power the hub, approximately 1.9 mA through the pull-up. The firmware instruction covers RGB/buzzer, not USB. Establish safe USB disconnection before hub power collapses, including abrupt removal and reset cases. The verifier's backup scan omits both USB nets.

**5. The CAN supply proof assumes away its current limit.** Its declared five-transceiver envelope is `5 × 73.4 = 367 mA`. The PDN still uses 15 kΩ on SY6280: 453 mA nominal. Applying the published ±25% spread and resistor tolerance gives `6800/(15000 × 1.01) × 0.75 = 337 mA`, below that envelope. Moreover, the tolerance is specified at 6.8 kΩ; 15 kΩ has no stronger published guarantee. [Silergy datasheet, pp.2,4](https://atta.szlcsc.com/upload/public/pdf/source/20180731/C207620_213C4AA0F820DFC4FB18E0BAA3E79F47.pdf).

This invalidates the stated worst-case check, rather than proving failure at every normal bus load. Reconcile the topology-specific maximum with the limiter's guaranteed bounds. Also prove A1's cable-short/braking independence against the shared 600 mA LM5017 supply. `RT_LIMITS` merely assumes the PDN delivers 4.75–5.45 V; the verifier never reads `pdn/`.

**6. The verifier misses functional regressions.** To obey “write only REPORT.md,” I executed copies in memory, substituting CSV contents through `open()`; no `work/` files were created. Each independent mutation below still returned exit 0 and **212 passes**:

| Broken input | Consequence |
|---|---|
| `L_BUCK5_B1` value: 4.7 → 0.47 µH | The check hard-codes 4.7 µH. Its own ripple equation demands 13.05 A peak at 5 A output, exceeding the stated 9 A saturation rating and converter current limit. |
| Swap MCP1 pins 11/12 SPI nets | SDI receives MISO; SDO drives MOSI. SPI cannot work. |
| Ground camera controller 1 pin 6, EN | Port remains disabled; its “advertises 1.5 A” check still passes. |
| Change backup fuse's declared value to 0.05 A | Rating checks still use the independent, unchanged rating row. |

Add tests derived from actual connectivity, component values and cross-board loads. Footprint pad equality cannot validate electrical pin functions.

## FAULTS — MINOR

**7. Supervisor BOOT does not control boot mode.** `SW_BTN_SUP_BOOT` reaches `POGO_SUP_MTMS`, GPIO42. Download mode requires GPIO0; Seeed's schematic shows GPIO0 on the module's own BOOT button, separate from MTMS. The remote button cannot select download mode during reset. [Seeed schematic, p.4](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/new-res/202003751_XIAO%20ESP32S3_v1.4_SCH_260226.pdf.pdf).

**8. RGB logic margin is not guaranteed.** The check assumes ESP32 output high is 0.9×3.3 V. Its [datasheet, Table 4-4](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/res/esp32-s3_datasheet.pdf), guarantees only **0.8×3.3 = 2.64 V**. [Worldsemi's V6 update](https://www.world-semi.com/web/index.php?classid=19&id=587&lanstr=zh_cn&topclassid=19) states 0.6×VDD input level: **3.115 V** at the bank maximum. Even the verifier's older 0.55 factor requires 2.856 V. Its passing comparison proves neither case.

**9. Contact-margin and isolation statements are inaccurate.** D3's 2× contact target is missed by the input XT60 (`20/11.13 = 1.80×`) and upstream USB connector (`5/3 = 1.67×`). The script permits 1.5× for these connector rows. Also, the logic changelog's warning that PD accessories necessarily join motor and logic grounds is stale: the corrected PDN's 24 V output and PD returns use LOGIC_GND.

## Pin, cable and correction audit

Every numbered board-IC pin was compared with manufacturer pin tables: LM76005×2, TLV1117LV, TPS25810×3, TPS259470×2, CH334R×2, MCP2518FD×2, TJA1051T/3, ISO1042×5, SN74LVC1G17 and USBLC6×3. Supplies, grounds, NC pins and signal directions agree; the operating-state exceptions are above. Sources: [LM76005](ds/lm76005.pdf), [TLV1117LV](ds/tlv1117lv.pdf), [ISO1042](ds/iso1042.pdf), [LVC1G17](ds/sn74lvc1g17.pdf), [MCP2518FD Table 1-1](https://ww1.microchip.com/downloads/en/DeviceDoc/External-CAN-FD-Controller-with-SPI-Interface-DS20006027B.pdf), [TJA1051](https://www.nxp.com/docs/en/data-sheet/TJA1051.pdf), [USBLC6](https://www.st.com/resource/en/datasheet/usblc6-2.pdf), and the linked USB documents. Module interfaces were checked against Seeed schematics; pixel pin assignments agree with the declared V6 package.

| Shared cable | Pin-by-pin result |
|---|---|
| CAN, logic OUT → PDN IN | 1 H1, 2 L1, 3 H2, 4 L2, 5 H3, 6 L3, 7 H4, 8 L4; 9 PDN CAN_5V → isolated 5 V; 10 PWR_GND → CAN_ISO_GND. Agrees electrically. |
| Telemetry | 1 LOGIC_GND; 2 supervisor 3.3 V; 3 SDA; 4 SCL. Agrees. Isolator side B now faces INA238; its low-output specification is compatible. |
| 12 V umbilical | 1 positive, 2 LOGIC_GND on both ends. Agrees. |

Earlier isolated-supply reversal, oscillator identity, narrow ISO footprint, TXD bias, split-termination residue and hub-clock omissions are corrected. CH334 includes crystal load capacitors. MCP SPI is correctly limited to 16 MHz. Reset pull-ups no longer drag battery-powered modules toward a dead rail.

Motor termination is 60 Ω with two 120 Ω ends. Three/two-controller modes work resistively with paired buses; one-controller/supervisor mode requires removing two harness terminators, otherwise four ends give **30 Ω**. Internal module JP1 links must be cut. Joined classic CAN at 1 Mbit/s gives the stated approximately 182/109 Hz ceilings for 12/20 motors. Reflection settling remains an assumed model.

Normal bank budgets are 3.888/4.50 A against 5 A. Camera switches now allow **7.5 W each instead of 15 W**: another retained-function reduction. LDO heat arithmetic gives 99°C junction at 50°C air; copper-dependent thermal performance remains unproven.

## PREFERENCES / SIMPLIFY

No unconditional circuit removal is justified. Two single 909 Ω resistors could replace the four eFuse limit resistors: `3334/909 = 3.668 A`, essentially the same limit and tolerance. This removes two parts but adds one Basic type, a D5 trade-off. A single [CH338F seven-port hub](https://www.wch-ic.com/products/productsCenter/mcuInterface?categoryId=1) could remove a hub/crystal stage, but needs supply, heat and routing qualification. Keep the owner-retained ports, backup, debug access, isolation and CAN protection.

The mechanical changes reduce service convenience: replacement modules need JP1 surgery, ties need removal/refitting, and fully joined operation needs harness changes. Ten 120 gf contacts exert about **11.8 N**, exceeding the stated 7 N socket retention; ties are necessary. The stated 10.6–11.7 mm stack fits travel limits conditionally, but does not prove holding force under vibration. Board area grew **18.4%**, from 100×76 to 100×90 mm, without a completed placement proving necessity.

## NOT VERIFIED

- Finished placement/routing, ERC/DRC parity, isolation distances, copper heating, USB/CAN signal integrity and fault simulations.
- Orange Pi powered-host operation, battery runtime/protection/charging corners, USB power-loss sequencing, contact force curves and vibration reliability.
- Harness topology, physical crimp orientation, motor termination and braking continuity during CAN-cable faults.
- Complete procurement sign-off: public catalog checks confirmed [contact stock 330](https://jlcpcb.com/partdetail/part/C54799669) and [ISO1042 stock 364](https://jlcpcb.com/partdetail/part/C1848126), sufficient for two/four sets; eight catalog requests were throttled. Exact contact drawings, assembly acceptance and alternatives remain open.
