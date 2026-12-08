# Logic board: microcontroller pin audit

Scope: the five XIAO sockets on the logic board. U_XIAO_1..4 take XIAO STM32C5 limb modules. U_XIAO_SUP_5 takes the supervisor, normally a XIAO ESP32-C5. Each limb socket also has eight pogo contacts. This audit follows every socket pin and pogo contact to whatever its net drives. Other parts are covered only where a pin's net reaches them.

The review checks each pin's function, the voltage its net can reach, its state from power-on through reset and bootloader, how its peripheral is wired, and the module power and socket geometry. It is read-only and uses `logic/netlist.csv` and `logic/parts.csv`, the routed `tools/out/logic/logic.kicad_pcb` (through `reviews/readiness/data/logic-pads.csv`), and the cited datasheets.

Out of scope:
- **pdn_mcu**, the ESP32-C5 motor-core controller, is parked by decision D112 (`electronics/DECISIONS.md`).
- **pdn, pdn2 and breakout6** carry no microcontroller. A search of their `parts.csv` for xiao, esp32, stm32, rp2040, atmega or microcontroller finds nothing.

Machine-readable pin tables: `pins/XIAO_STM32C5.csv` and `pins/XIAO_ESP32__S3__C5__C6_or_C3_.csv`. I ran `check_pins.py logic` on a scratch copy. It reports no FAIL rows for the five sockets. Every REVIEW row is either a pin-name difference ("D0" in the netlist against "D0/PA0" in the table) or a free-text requirement that is judged below.

## Sources

| What | Source | Status |
|---|---|---|
| XIAO STM32C5 pin map | Seeed wiki *XIAO STM32C5 Getting Started* (pin map table) and Seeed's published KiCad design files `XIAO_STM32C5_v1.0_SCH&PCB.zip` (cached at `/home/sunil/git/oddstride/electronics/layout/logic/ref/manufacturer/module.zip`). I parsed the module PCB: header U10 pads 1–14, MCU U4 (STM32C5A3CG, UFQFPN48) pin nets, and every bottom-side exposed pad with its position. | **Verified from a published Seeed source.** The wiki table and the design files agree. |
| STM32C5A3 | ST DS15137 Rev 3: Table 13 (pin definitions), Table 14 (alternate functions, p.58–61), Table 15 (voltages, p.64), Table 48 (I/O static, p.85), Table 52 (NRST, p.89). ST AN2606 Rev 71 §12, Table 27 (bootloader pins); ST AN6274 §5.1 Table 3 and §7 "Boot mode" (BOOT_SEL). All three are cached in `ref/manufacturer/`. | Read |
| XIAO ESP32-C5 pin map | Seeed wiki *XIAO ESP32-C5 Getting Started* (pin table) and the Seeed schematic `Seeed_Studio_XIAO_ESP32C5.pdf` (files.seeedstudio.com). | Verified; the two agree |
| ESP32-C5 | Espressif *ESP32-C5 Series Datasheet* v1.5: §3 and Tables 3-1 to 3-7 (straps, p.33–37), Table 2-1 (reset states, p.19–20), Table 5-1 (p.70), Table 5-4 (p.71) | Read |
| S3, C6 and C3 pin maps | Seeed wiki *Getting Started* pages for XIAO ESP32-S3, ESP32-C6 and ESP32-C3 (pin tables); Espressif *ESP32-C3 Datasheet* v2.5 Table 3-3 | Pin tables read. S3 and C6 strap lists are from the Seeed S3 page and my knowledge of the C6 datasheet; the C6 datasheet was not opened. |
| TCAN1042HGV | TI SLLSES7D (cached in scratch) | Read |
| TPS2116 and TPS22916 (module power path) | TI SLVSFG1A; TI SLVSDO5F (fetched) | Read |

## Findings, ranked by respin risk

### Must fix before ordering

None. I found no pin-map, footprint, orientation, voltage or boot-strap error that would force a carrier respin.

### Should fix (cheap, before ordering or before bring-up)

**S1. The CANL pogo contact lands 0.21 mm from the edge of its module pad (all four limbs).** Medium confidence that this needs fixing.
- **Refs and nets:** POGO_XIAOk_CANL and POGO_XIAOk_CANH; XIAO_INTERNAL_CANFD2_L and _H.
- **Evidence:** In the Seeed module PCB, TP19 (CANH) and TP20 (CANL) are 2.032 × 1.016 mm roundrect pads, 80 × 40 mil, at 1.502 mm pitch. The other six pogos land within 0.001 mm of their test-pad centres. The CAN pair is staggered on purpose (`logic/placement_notes.md` line 45). That note assumes "2.3 mm long pads", but the pads are 2.032 mm long.
- **Margins in carrier coordinates (limb 1):** the CANH contact at (80.050, 8.100) is 0.318 mm from the pad end and 0.332 mm from its side. The CANL contact at (78.550, 6.250) is **0.214 mm** from the pad end and 0.336 mm from its side. Limbs 2–4 use the same offsets.
- **Why it matters:** the module's position depends on how its male headers were soldered and on socket float. A few tenths of a millimetre is plausible, and a missed contact silently drops that limb from the internal CAN bus.
- **Cheapest fix:** place the two contacts symmetrically about the pair. For limb 1, put CANH at (80.042, 8.124) and CANL at (78.662, 6.222); shift limbs 2–4 the same way. The pogo centres stay 2.35 mm apart, leaving 0.25 mm between the 2.1 mm pads, and the worst margin rises from 0.214 to 0.308 mm. Also correct the "2.3 mm" figure in `placement_notes.md`.
- **If not fixed:** check the CAN contact on every limb with a continuity test at bring-up.

**S2. The board's BOOT0 recovery path works only if the STM32 option bit BOOT_SEL = 1.** High confidence in the mechanism. I could not verify how Seeed ships the module.
- **Refs and nets:** Q_REC_BOOT, R_REC_BOOT_1..4, R_XIAO_BOOT0_PD_1..4, POGO_XIAOk_BOOT; XIAOk_BOOT0_PAD.
- **Evidence:**
  - AN6274 §5.1 Table 3: the PH2-BOOT0 pin selects the bootloader only when the BOOT_SEL option bit is 1.
  - AN6274 §7: "On virgin samples … the pads PH2-BOOT0/PB8-BOOT0 are used as GPIO by default."
  - AN2606 Pattern 19 says the same.
  - The Seeed wiki says the module is "factory-preloaded with a UF2-capable bootloader" that is entered by double-tapping Reset. It says nothing about option bytes.
- **Consequence:** on a module as shipped, asserting BOOT through U_RECOVERY P4 may do nothing. The hardware is still correct.
- **Fallbacks:** the per-socket reset lines (P0–P3 through 1 kΩ to NRST) can produce Seeed's double-reset UF2 entry, and USB is wired. Recovery therefore still has a path.
- **Fix (no hardware change):** set BOOT_SEL = 1 once on each module during provisioning, as `layout/logic/NOTES.md` line 347 already asks ("preserve hardware BOOT selection"). Then confirm that ROM DFU enumerates through the hub before relying on it.

**S3. The shared BOOT node couples the four limbs' BOOT0 pins when one module's own BOOT button is pressed.** High confidence in the arithmetic; the risk is low.
- **Refs and nets:** R_REC_BOOT_1..4 (1 kΩ each, joined at SUP_REC_BOOT, which floats while Q_REC_BOOT is off) and R_XIAO_BOOT0_PD_k (10 kΩ). The module side, from the Seeed PCB, is R27 (100 kΩ to GND) and R30 (1 kΩ from the K2 button to 3.3 V).
- **Pressing K2 on one module:**
  - That module's BOOT0 is about 2.46 V, which is 0.747·VDD. The guaranteed VIH is 0.7·VDD (DS15137 Table 48), so this passes with a small margin.
  - The other three BOOT0 pins rise to about 1.71 V, which is 0.52·VDD. That is between the guaranteed VIL (0.3·VDD) and VIH (0.7·VDD), so their level is undefined.
- **When it matters:** only if BOOT_SEL = 1 and another limb resets while the button is held.
- **Board-driven case:** when the board asserts BOOT through Q_REC_BOOT, every BOOT0 is 2.97 V (0.90·VDD), which is clean.
- **Fix:** a procedure rule: do not power-cycle or reset other limbs while holding one module's BOOT button. A hardware fix (a series diode per limb in place of the 1 kΩ) is not worth a footprint change.

**S4. Board signals reach STM32 ROM-bootloader interface pins.** Medium confidence that it matters; it is a procedure issue, not a respin.
- **Evidence:** AN2606 Table 27. In system-memory boot, the ROM listens on USART1 (PA10 = D7), USART2 (PA3 = D3), UART4 (PA1 = D1 = SYNC_k), SPI1/2/3, FDCAN2 (PB5 RX, PB6 TX = D5/SCL) and USB DFU. It commits to the first interface it detects.
- **The sync tick:** SYNC_k carries the Pi's 1 kHz tick into UART4_RX. A noisy or periodic RX line can lock an STM32 ROM loader into UART mode and block DFU. I could not establish whether a 1 kHz square wave is accepted as the 0x7F autobaud byte.
- **Other pins the ROM drives:**
  - It drives FDCAN2_TX push-pull on PB6 (D5, the limb I2C SCL) if FDCAN is enabled.
  - It drives SPI3_MISO on PB0 (D9, J_EXP_B pin 4) high once SPI3 is initialized.
  - If it commits to UART4, it would transmit on PA0 (D0, J_EXP_B pin 7, the "PWM" output).
  - All of this happens only in recovery mode.
- **Fix:** during recovery, the Pi (which is both the DFU host and the sync source) holds the sync line low. Nothing actuating should hang on J_EXP_B pin 7 without a pull-down at the peripheral.

**S5. Limb module supply margin against the module's power-mux threshold.** Low-to-medium confidence that it occurs.
- **Refs and nets:** D_XIAO_VBUS_1..4 (B5819W); XIAOk_VBUS_5V_IN.
- **Module side:** inside the module, U8 TPS2116 runs in priority mode with PR1 = VBUS × 30k/130k. With VREF = 0.92–1.08 V (TI SLVSFG1A §6.5), the module leaves VBUS for VIN2 when VBUS falls below 3.99–4.68 V. With no battery, VIN2 is the SGM40567 charger output.
- **Board side:** the module sees bank-1 +5V_SYS (5.074 V minimum, L73) minus the B5819W drop. That drop is about 0.33 V at roughly 150 mA: the STM32 plus the IMU heater, which is ten 430 Ω resistors from VSYS, about 110 mA when on. The result is about 4.7 V.
- **Margin:** the typical threshold of 4.33 V leaves about 0.4 V. A part with VREF at its maximum, in the cold and at full heater duty, has no margin.
- **Fix if the bench shows switchover:** fit a lower-Vf Schottky in the same SOD-123 land. This is a BOM change, not a respin.
- **Bench check:** measure VBUS at the module pin with the heater on.

**S6. With an ESP32-C3 in the supervisor socket, D0 is GPIO2 and R_RGB_PD (100 kΩ) holds it low.** High confidence; low priority.
- **Evidence:** ESP32-C3 Datasheet v2.5 Table 3-3, note 2: GPIO2 "does not determine SPI Boot … but it is recommended to pull this pin up due to glitches."
- **Status:** D109 already lists this as open. The C5, S3 and C6 are unaffected.
- **Fix:** only if the C3 must be supported. Fit R_RGB_PD as a pull-up or leave it off; with no pull-down, the ARGB line idles at the buffer's input state.

### Firmware and procedure notes (no hardware change)

- **UART0 on the supervisor.** On every supported ESP32, D6 is UART0 TX and D7 is UART0 RX: GPIO11/12 on the C5, GPIO43/44 on the S3, GPIO16/17 on the C6, GPIO21/20 on the C3.
  - D6 carries the fan 2 tach and D7 drives both fan PWM switches.
  - The ROM boot log toggles D6 through R_FAN_2_TACH (10 kΩ), which is harmless.
  - Firmware must move the console off UART0. The ROM log on UART0 can also be disabled with EFUSE_UART_PRINT_CONTROL (C5 DS Table 3-5).
- **U_RECOVERY P0–P4 have push-pull outputs** (TCA9534). Use them only as sink-or-release (output register 0, toggle the direction bit), as the part note says. The expander keeps its state across a supervisor reset, so firmware should rewrite it at boot.
- **No hardware socket identity.** A limb module can read nothing that identifies its socket. The supervisor or Pi must assign identity, using the USB hub port path or the per-socket reset line (reset socket k and see which node drops off CAN). This prevents a swapped module from driving the wrong leg with the wrong parameters.
- **Module termination.** Cut JP1 on each limb module, as already planned (`logic/CHANGES.md` lines 882 and 932). The module PCB shows the termination as R34 ∥ R35 = 360 ∥ 360 Ω = 180 Ω, not the 120 Ω the wiki states. This does not matter once JP1 is cut.
- **Bench use of a module's own USB-C.** Do not plug a cable into a socketed limb module's USB-C while the hub is connected. The pogo D+/D− would put two hosts on one device. There is no power hazard: the module's TPS22916 has always-on reverse-current blocking (SLVSDO5F §8.3.3), and the board's Schottky blocks the reverse direction.

### Checked, fine

- **Socket pin map and orientation.**
  - Carrier pad k sits at the same offset from the socket centre as module header pad k in Seeed's PCB: pin 1 at (+7.62, −7.62), pin 8 at (−7.62, +7.62).
  - The module's USB connector lies toward the pin 1/14 end, as on the module.
  - The footprint is not mirrored and the rotation is the identity. The supervisor socket at −90° uses the same footprint.
  - All four limb sockets and their pogo offsets are identical, so limb modules can be swapped between limb sockets.
- **Pogo landings other than the CAN pair.** These match the module test pads within 0.001 mm:
  - D11 = TP5 (PB8) and D12 = TP6 (PB9): ∅1.6 mm pads.
  - NRST = TP12, BOOT = TP13, USB D− = TP14, USB D+ = TP4: 1.143 mm square pads.
  - No contact touches any other exposed copper on the module underside.
- **STM32C5 functions.** Every needed function is on the right pin with no instance clash:
  - I2C1: PB6/PB7, AF4.
  - USART1: PA9/PA10, AF7.
  - SPI3: SCK on PE2 (AF5), MISO on PB0 (AF5), MOSI on PB15 (AF6).
  - FDCAN1: PB8 RX / PB9 TX, AF9.
  - FDCAN2 (module transceiver): PB5 RX / PB13 TX, AF9.
  - PWM on PA0 (TIM2_CH1 or TIM5_CH1); sync capture on PA1 (TIM2_CH2 or TIM5_CH2, EXTI1).
  - ADC available on PA0–PA3 and PB0.
  - The module's IMU uses I2C2 (PB3/PB4, AF9), not I2C1.
  - Source: DS15137 Table 14.
- **STM32C5 voltages.** Every limb signal net is at most 3.35 V; the pins are FT, with VIN ≤ 4.0 V even when VDD = 0 (DS15137 Table 15). FT pins accept no positive injection, so a powered board cannot back-power an unpowered module through the TXD pull-up, the 1 kΩ RXD resistor, the I2C pull-ups, the 100 Ω sync resistor or the NRST/BOOT resistors.
- **Limb CAN transceivers.** The wiring is right on all four:
  - PB9 (D12) → U_CAN_PHY_k pin 1 TXD.
  - Pin 4 RXD → R_CAN_RX_SER_k (1 kΩ) → PB8 (D11).
  - VIO = +3V3_CLEAN, VCC = +5V_SYS, STB tied to GND (always normal mode).
  - CANH pin 7 → J_CAN_BUS_k pin 1; CANL pin 6 → pin 3.
  - TXD is pulled up 10 kΩ, so it stays recessive while the MCU is in reset, in ROM, or absent. The TCAN1042 TXD dominant timeout (1.2–3.8 ms, SLLSES7D) backs this up.
  - No limb pin can put a frame on a motor bus before firmware runs.
  - Arming is done on the core, not by any pin on this board.
- **Supervisor CAN transceiver.** D9 → U_SUP_CANFD_PHY pin 1 TXD (10 kΩ pull-up, plus the LED to 3.3 V through 470 Ω, which sinks about 2.8 mA when the pin is low). Pin 4 RXD → D8. STB is tied to GND. The ESP32-C5 has two CAN FD controllers (DS §4.2.1.6).
- **ESP32-C5 straps.** The strap pins are GPIO2, 3, 7, 25, 26, 27 and 28.
  - Only GPIO7 (D3) and GPIO25 (D2) reach edge pins.
  - GPIO7 selects the JTAG source only if EFUSE_JTAG_SEL_ENABLE is burned.
  - GPIO25 sets the SDIO clock edge only.
  - Both go only to J_EXP_SUP.
  - The boot-mode straps (GPIO26/27/28) are inside the module.
  - No board load can select a wrong boot mode on the C5. The same holds for the S3 (D2 = GPIO3, JTAG source, eFuse-gated) and the C6 (no strap on an edge pin).
- **ESP32-C5 reset states** (Table 2-1):
  - D7 (GPIO12) has a weak pull-up of about 45 kΩ against R_FAN_PWM_PD (2.2 kΩ). The gates sit at about 0.15 V, so both fan switches are off and the fans run at full speed. That is the safe default.
  - D0 is held low by 100 kΩ, so the ARGB data line idles low.
  - D8 is driven high by the transceiver's RXD.
  - D9 is held high, which is recessive.
  - The other edge pins are inputs at reset.
  - Nothing in the supervisor's boot window drives an eFuse, a power stage or another module's BOOT or NRST.
  - U_RECOVERY powers up with all ports as inputs (TCA9534 §8.4.1, no internal pull-ups). NRST is then released through the module's 100 kΩ, and BOOT is released by R_REC_BOOT_PU holding Q_REC_BOOT off.
- **ESP32-C5 voltages.** Every supervisor signal net is ≤ 3.35 V, against the C5 limit of VDD + 0.3 = 3.6 V (Table 5-4).
  - The fan tach lines enter through 10 kΩ from a 2.2 kΩ pull-up to 3.3 V.
  - D0 drives SN74LV1T34 at VCC = 5 V, whose VIH is 2.0 V (SCLS743E).
  - The module's 3V3 pin is open, as D109 requires.
- **I2C.**
  - Limbs: SDA/SCL on PB7/PB6 with 4.7 kΩ to +3V3_CLEAN.
  - Supervisor: GPIO23/24 through the GPIO matrix with 2.2 kΩ to +3V3_CLEAN.
- **UART crossover at J_EXP_A_k.**
  - Pin 6 "D6_TX_PEER_RX" is on PA9 (USART1_TX).
  - Pin 5 "D7_RX_PEER_TX" is on PA10 (USART1_RX).
  - The net names UARTk_FTDI_RX/TX use the peer's point of view and are consistent.
- **USB.** The limb pogo D− and D+ go to hub port pins DM and DP: TP14 = USB_D−, TP4 = USB_D+ (PA11/PA12). The supervisor's USB is the data-only loop from J_USBC_SUP to the module's own USB-C (D109).
- **Module power.**
  - VBUS (pin 14) is fed from +5V_SYS through B5819W: cathode on the module side, SOD-123 pad 1 = K.
  - With a host on the module's USB and the board off, the diode blocks the host from back-feeding +5V_SYS.
  - With the board on, the module's TPS22916 RCB keeps the board from back-feeding the module's USB-C VBUS.
  - The same TPS22916 + TPS2116 architecture is on the XIAO ESP32-C5.
  - Limb 3V3 (pin 12) is the module's TPS628438 output. It feeds only C_XIAO_3V3_k and J_EXP_B_k pin 2.
- **Wrong-module insertion.**
  - An STM32C5 in the supervisor socket is harmless but non-functional: PE2 and PB0 have no FDCAN.
  - An ESP32 in a limb socket would put the limb pogos against its underside pads (BAT, MTxx, BOOT, EN). Do not do this.
- **pin table checker:** 0 FAIL for U_XIAO_1..4 and U_XIAO_SUP_5. The REVIEW rows are name formatting, and the free-text rows are covered above.

### Could not verify

- **How Seeed ships the STM32C5 option bytes** (BOOT_SEL, RDP level, BL_COM_CFG). This decides whether S2 needs provisioning and which ROM interfaces S4 must avoid. Check on the first module.
- **Whether the STM32 ROM accepts a 1 kHz square wave on UART4_RX as 0x7F** (S4). Bench-test DFU with the sync tick running.
- **Real module registration in the socket**, which decides whether S1 matters. It depends on header soldering and socket float. The pogo stack assumes the module bottom is 10.5–12.5 mm above the board (8.5 mm socket plus the header's 2.5 mm spacer is about 11.0 mm, the contact's working height).
- **The XIAO ESP32-S3, C6 and C3 VBUS paths.** Their schematics were not opened. The board Schottky blocks back-feed into +5V_SYS in any case.
- **TCAN3403 STB default on the limb module.** PB14 has no external pull. I expect an internal pull-up to standby, but the TCAN3403 sheet was not opened. This is module-internal and does not affect the carrier.
- **The module 3V3 regulator's current reserve** for loads on J_EXP_B pin 2. Expansion loads are unknown.

## Per-pin table: limb modules U_XIAO_1..4 (XIAO STM32C5, STM32C5A3CG UFQFPN48)

The nets differ only by index k = 1..4. "Max" means the highest voltage the net reaches against the pin limit: FT and FT_f pins ≤ min(VDD + 4, 6) V, or 4.0 V when unpowered (DS15137 Table 15). "Reset" covers power-on through reset and ROM until firmware configures the pin; DS15137 Table 12 says all I/Os float as inputs during and after reset.

| XIAO pin | Port (QFN48 pin) | Board net | Need | 1. Function available | 2. Electrical | 3. Reset and boot state; what the net drives | 4. Peripheral wiring | Verdict |
|---|---|---|---|---|---|---|---|---|
| 1 D0 | PA0 (10), FT_a | XIAOk_D0_PA0_PWM → J_EXP_B_k.7 | PWM | TIM2_CH1 (AF1) / TIM5_CH1 (AF2); ADC2_IN0 | Expansion device; 3.3 V rails ≤ 3.35 V | Floats. In ROM: UART4_TX, idle until UART4 is selected (S4). Drives only the expansion connector. | none on board | OK (S4 note) |
| 2 D1 | PA1 (11), FT_a | SYNC_k ← R_SYNC_k 100 Ω ← U_SYNC_STAR_BUF | 1 kHz sync input | TIM2_CH2 / TIM5_CH2 capture, EXTI1 | Buffer on +3V3_CLEAN: 3.3 V; FT, no injection when unpowered | Input. In ROM: UART4_RX (S4). The board drives this pin; it drives nothing. | none | OK (S4) |
| 3 D2 | PA2 (12), FT_a | XIAOk_D2_PA2_ADC_CS → J_EXP_B_k.6 | GPIO chip select | GPIO; TIM2_CH3; ADC1_IN2 | ≤ 3.35 V | Floats. In ROM: USART2_TX, held at reset state until 0x7F is seen on PA3. | none | OK |
| 4 D3 | PA3 (13), FT_a | XIAOk_D3_PA3_GPIO → J_EXP_B_k.8 | GPIO | GPIO; ADC1_IN3 | ≤ 3.35 V | Floats. In ROM: USART2_RX input. | none | OK |
| 5 D4 | PB7 (43), FT_f | XIAOk_I2C1_SDA; R_QWIIC_SDA_k 4.7 kΩ to +3V3_CLEAN; J_EXP_A_k.3 | I2C SDA | I2C1_SDA AF4 | 3.3 V pull-up; sinks 0.7 mA | Input, pulled high. | Real SDA pin; pull-up on the board | OK |
| 6 D5 | PB6 (42), FT_f | XIAOk_I2C1_SCL; R_QWIIC_SCL_k 4.7 kΩ; J_EXP_A_k.4 | I2C SCL | I2C1_SCL AF4 | as D4 | Input, high. In ROM with FDCAN enabled: FDCAN2_TX push-pull high (S4). | Real SCL pin | OK (S4) |
| 7 D6 | PA9 (30), FT_f | UARTk_FTDI_RX → J_EXP_A_k.6 "D6_TX_PEER_RX" | UART TX | USART1_TX AF7 | ≤ 3.35 V | Floats. In ROM: USART1_TX, kept at reset until 0x7F. | TX to the peer's RX: crossed correctly | OK |
| 8 D7 | PA10 (31), FT | UARTk_FTDI_TX → J_EXP_A_k.5 "D7_RX_PEER_TX" | UART RX | USART1_RX AF7 | ≤ 3.35 V | Input. In ROM: USART1_RX with pull-up. | RX from the peer's TX | OK |
| 9 D8 | PE2 (1), FT | XIAOk_D8_SPI3_SCK → J_EXP_B_k.3 | SPI SCK | SPI3_SCK AF5 | ≤ 3.35 V | Floats. | none | OK |
| 10 D9 | PB0 (18), FT_a | XIAOk_D9_SPI3_MISO → J_EXP_B_k.4 | SPI MISO | SPI3_MISO AF5 | ≤ 3.35 V | Floats. In ROM: SPI3_MISO driven high once SPI3 is initialized (S4). | none | OK (S4) |
| 11 D10 | PB15 (28), FT | XIAOk_D10_SPI3_MOSI → J_EXP_B_k.5 | SPI MOSI | SPI3_MOSI AF6 (one SPI3 instance with D8 and D9) | ≤ 3.35 V | Floats. In ROM: SPI2_MOSI input. | none | OK |
| 12 3V3 | VOUT_3V3 (TPS628438 output) | XIAOk_3V3_LOCAL_OUT; C_XIAO_3V3_k 1 µF; J_EXP_B_k.2 | power out to expansion B | — | Module rail 3.3 V; not tied to +3V3_CLEAN | Rises with the module | — | OK; load unknown |
| 13 GND | GND | LOGIC_GND | ground | — | — | — | — | OK |
| 14 5V | VBUS (into TPS2116 VIN1, TPS22916 VOUT, charger VIN) | XIAOk_VBUS_5V_IN ← D_XIAO_VBUS_k (B5819W) ← +5V_SYS | module supply | — | About 4.7 V (5.074–5.223 V minus Vf); abs max 6 V | — | Diode direction correct; back-feed blocked both ways | OK (S5) |
| pogo D11 | PB8 (45), FT_f; TP5 | CANk_MCU_RXD ← R_CAN_RX_SER_k 1 kΩ ← U_CAN_PHY_k.4 RXD | FDCAN1 RX | FDCAN1_RX AF9 | RXD at VIO = 3.3 V; 1 kΩ limits current; FT | Input. In ROM: SPI3_NSS input. | RXD → MCU RX: correct | OK |
| pogo D12 | PB9 (46), FT_f; TP6 | CANk_MCU_TXD → U_CAN_PHY_k.1 TXD; 10 kΩ to +3V3_CLEAN | FDCAN1 TX | FDCAN1_TX AF9 | 3.3 V pull-up | Floats; held recessive by the pull-up; the DTO backs it up. No frame before firmware. | MCU TX → TXD pin 1: correct. STB = GND. | OK |
| pogo NRST | NRST (7); TP12 | XIAOk_NRST_PAD ← R_REC_NRST_k 1 kΩ ← U_RECOVERY P0..P3 | supervisor reset | — | Module 100 kΩ pull-up and 100 nF; P0–P3 float at power-on | Released at power-on. The supervisor sinks it to reset one socket. | Push-pull expander: use sink or release only | OK |
| pogo BOOT | PH2-BOOT0 (44); TP13 | XIAOk_BOOT0_PAD; R_XIAO_BOOT0_PD_k 10 kΩ; R_REC_BOOT_k 1 kΩ to shared SUP_REC_BOOT | ROM DFU entry | Effective only with BOOT_SEL = 1 (S2) | Asserted 2.97 V = 0.90·VDD; idle 0 V | Held low at every reset (board 10 kΩ plus module 100 kΩ). Asserted only by Q_REC_BOOT. | Shared node coupling (S3) | OK (S2, S3) |
| pogo USB D− | PA11 (32); TP14 | XIAOk_USB_DM → U_USB_HUB_1/2 DMn | USB FS | USB_DM | USB levels | ROM: not configured until DFU | D− to DM | OK |
| pogo USB D+ | PA12 (33); TP4 | XIAOk_USB_DP → hub DPn | USB FS | USB_DP | — | — | D+ to DP | OK |
| pogo CANH | module TCAN3403 CANH; TP19 | XIAO_INTERNAL_CANFD2_H (all four limbs, U_SUP_CANFD_PHY.7, R_INT_CANFD_TERM_1/2) | internal CAN | FDCAN2 through the module transceiver (PB13 TX, PB5 RX) | Bus | The module transceiver's STB is on PB14 with no external pull (see "could not verify") | JP1 to be cut; two 120 Ω ends on the board | OK (S1) |
| pogo CANL | TCAN3403 CANL; TP20 | XIAO_INTERNAL_CANFD2_L | internal CAN | as CANH | Bus | — | — | **S1: 0.214 mm landing margin** |

The module's other test pads (SWDIO TP11, SWCLK TP1, 3V3 TP3, GND TP2, CAN_STB TP15, FDCAN2 TP7/TP8, VBAT TP9, GND TP10) have no carrier contact and touch no carrier copper.

## Per-pin table: supervisor U_XIAO_SUP_5 (XIAO ESP32-C5; S3/C6/C3 checked for harm only)

ESP32-C5 I/O limit: VDD + 0.3 = 3.6 V; there is no 5 V tolerance. Reset states are from DS v1.5 Table 2-1. Any GPIO can take any matrix function, and all can raise interrupts.

| XIAO pin | C5 GPIO (reset state) | Board net and loads | Need | 1. Function | 2. Electrical | 3. Reset and boot: what the net does | S3 / C6 / C3 GPIO: harm? | Verdict |
|---|---|---|---|---|---|---|---|---|
| 1 D0 | GPIO1 (no pull) | SUP_D0_WS2812_RGB; R_RGB_PD 100 kΩ to GND; U_RGB_BUF (SN74LV1T34, VCC 5 V) input → J_ARGB | ARGB data | RMT or SPI via the matrix | VIH of the buffer is 2.0 V at 5 V; 3.3 V drive is fine | Held low, so the ARGB chain idles low | GPIO1 / GPIO0 / **GPIO2 (C3: pull-up recommended, held low; S6)** | OK (S6 for the C3) |
| 2 D1 | GPIO0 (no pull) | SYNC_SUP ← 100 Ω ← sync buffer (+3V3_CLEAN) | 1 kHz sync input | GPIO interrupt or capture | 3.3 V | Driven by the board; not a strap | GPIO2 / GPIO1 / GPIO3: no straps | OK |
| 3 D2 | GPIO25 (IE, floating) | SUP_D2_GPIO → J_EXP_SUP.5 | expansion GPIO | GPIO | External, 3.3 V rail | SDIO-edge strap only; no effect on SPI boot | GPIO3 (S3 JTAG strap, eFuse-gated) / GPIO2 / GPIO4: harmless | OK |
| 4 D3 | GPIO7 (IE, floating) | SUP_D3_GPIO → J_EXP_SUP.6 | expansion GPIO | GPIO | as D2 | JTAG-source strap, only with EFUSE_JTAG_SEL_ENABLE | GPIO4 / GPIO21 / GPIO5: harmless | OK |
| 5 D4 | GPIO23 (IE) | SUP_I2C_SDA; 2.2 kΩ to +3V3_CLEAN; U_RECOVERY, J_LOGIC_OLED_I2C, J_QWIIC_SUP_PDN (core link), J_EXP_SUP.3 | I2C SDA | I2C0 via the matrix | 3.3 V | Input, high; no bus activity until firmware runs | GPIO5 / GPIO22 / GPIO6: harmless | OK |
| 6 D5 | GPIO24 (IE) | SUP_I2C_SCL; 2.2 kΩ; same loads | I2C SCL | I2C via the matrix | 3.3 V | Input, high | GPIO6 / GPIO23 / GPIO7: harmless | OK |
| 7 D6 | GPIO11 = U0TXD (IE, OE) | SUP_FAN2_TACH ← R_FAN_2_TACH 10 kΩ ← FAN2_TACH (2.2 kΩ to +3V3_CLEAN, fan open collector) | fan 2 tach input | GPIO or PCNT via the matrix | ≤ 3.3 V; 10 kΩ limits current | Output during boot (ROM log); the 10 kΩ and the tach's open collector make it harmless. Firmware must free UART0. | GPIO43 / GPIO16 / GPIO21: all U0TXD, same behaviour | OK (firmware note) |
| 8 D7 | GPIO12 = U0RXD (IE, WPU) | SUP_FAN_PWM → gates of Q_FAN_1/2_PWM (AO3400A), R_FAN_PWM_PD 2.2 kΩ, TP_SUP_D7 | fan PWM output | LEDC via the matrix | 1.5 mA into 2.2 kΩ when high | About 0.15 V with the weak pull-up: switches off, fans at full speed (safe) | GPIO44 / GPIO17 / GPIO20: U0RXD, same | OK |
| 9 D8 | GPIO8 (IE) | SUP_TWAI1_RX_NET ← U_SUP_CANFD_PHY.4 RXD | CAN RX | TWAI0/1 RX via the matrix (CAN FD on the C5) | RXD at VIO 3.3 V | Driven high (recessive) | GPIO7 / GPIO19 / GPIO8 (C3 strap, don't-care in SPI boot): harmless | OK |
| 10 D9 | GPIO9 (IE) | SUP_TWAI1_TX_NET → U_SUP_CANFD_PHY.1 TXD; R_SUP_CANFD_TXD_PU 10 kΩ; LED_CANFD1_ACT cathode (470 Ω to 3.3 V) | CAN TX | TWAI TX via the matrix | Sinks about 2.8 mA when low (limit 28 mA) | Held high (recessive): no frame, LED off | GPIO8 / GPIO20 / **GPIO9 (C3 boot strap: high gives SPI boot, correct; BOOT button still works)** | OK |
| 11 D10 | GPIO10 (IE) | SUP_FAN1_TACH ← 10 kΩ ← FAN1_TACH (2.2 kΩ pull-up) | fan 1 tach | GPIO or PCNT | ≤ 3.3 V | Input, high | GPIO9 / GPIO18 / GPIO10: harmless | OK |
| 12 3V3 | module 3V3_OUT | open (D109) | — | — | Never parallels +3V3_CLEAN | — | same | OK |
| 13 GND | GND | LOGIC_GND | — | — | — | — | — | OK |
| 14 5V | VBUS (behind TPS22916, into the power mux) | XIAO_SUP_VBUS_5V_IN ← D_XIAO_SUP_VBUS ← +5V_SYS | supply | — | About 4.7 V | — | S3/C6/C3 VBUS paths not opened; the board diode blocks back-feed | OK |

Underside pads of the supervisor module (BAT, MTMS/MTDI/MTCK/MTDO, BOOT GPIO28, EN): no carrier contact, as D109 requires.
