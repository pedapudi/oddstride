# usbpd firmware (ESP32-C3-MINI-1)

The usbpd board carries the two MPQ4242B USB-C PD ports that left pdn2. The MPQ4242B keeps no settings through a power cycle, so they must be written at every power-up (P11). The CC lines stay open unless a software heartbeat keeps running (F04). On pdn2 the supervisor did this through the expander at 0x20. On usbpd, a local ESP32-C3 does it.

## Toolchain and build

- Use ESP-IDF, the same release as the supervisor (ESP32-S3), with `idf.py set-target esp32c3`.
- Flash and use the console over the PROG USB-C port. The port runs on the C3's native USB Serial/JTAG on IO18 (D−) and IO19 (D+).
  - esptool resets the chip into download mode through USB, so the board has no boot button and no UART pads.
  - GPIO9 is pulled up, so a normal reset boots from flash.
- The PROG port only powers the MCU, through D_PWR and the 3.3 V buck. It never reaches the PD ports' VBUS. Flashing works with or without the 12 V input.
- Radio off:
  - never call `esp_wifi_init` or the Bluetooth controller;
  - set `CONFIG_BT_ENABLED=n` and leave Wi-Fi out of the application.
  - The board's 3.3 V budget assumes this: about 40 mA at 160 MHz with flash access.
- sdkconfig:
  - `CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y`
  - `CONFIG_ESP_TASK_WDT_EN=y` with a 1 s timeout
  - `CONFIG_ESP_BROWNOUT_DET=y`

## Pins

| GPIO | Net | Use |
|---|---|---|
| IO4 | I2C_SDA | I²C data, 100 kHz, 4.7 kΩ pull-up on board |
| IO5 | I2C_SCL | I²C clock |
| IO6 | USB_HB | Heartbeat output into the charge pump (C_USB_HB) |
| IO7 | PDN_PD2_EN | Port 2 chip enable. R_PD2_EN (10 kΩ) holds it low through reset. |
| IO18/IO19 | USB_DN/USB_DP | USB Serial/JTAG |
| IO2, IO8, IO9 | straps | Pulled up. Do not drive them. |

Notes on the pins:

- Configure IO6 and IO7 as push-pull outputs, driven low, before anything else runs.
- At reset, a weak internal pull-up on IO7 against the 10 kΩ pull-down gives about 0.6 V. The chip enable threshold is 1.25 V, so port 2 stays off through reset.

## Power-up sequence

Both chips answer at 0x61 by default. Chip 1's EN is always on. Chip 2 is held off until IO7 goes high.

1. Hold IO6 low, which stops the heartbeat and keeps every CC line open, and hold IO7 low.
2. Set up chip 1 at 0x61:
   - write 0x39 = 0x01 (clock on; it must come first);
   - write 0x1E = 0x02, which moves chip 1 to 0x62;
   - read back from 0x62 to confirm the move.
3. Set IO7 high to enable chip 2. Wait 5 ms, then confirm that chip 2 answers at 0x61.
4. Write the settings to chip 2 at 0x61, then to chip 1 at 0x62:
   - first 0x39 = 0x01 on each chip;
   - then every remaining row of `usb_settings.csv` in file order;
   - skip 0x1E for chip 2;
   - read back each register after writing it.
5. Start the heartbeat only after both chips read back correctly.

| Register | Value | Meaning |
|---|---|---|
| 0x39 | 0x01 | clock on, write first |
| 0x1E | 0x02 | chip 1 only: address becomes 0x62 |
| 0x00 | 0x3F | PDO 2 to 7 on |
| 0x01 | 0x30 | PDO 6 and 7 are PPS |
| 0x03 | 0x96 | 5 V 3.00 A |
| 0x04 / 0x06 | 0x5A / 0x96 | 9 V 3.00 A |
| 0x07 / 0x09 | 0x78 / 0x96 | 12 V 3.00 A |
| 0x0A / 0x0C | 0x96 / 0x96 | 15 V 3.00 A |
| 0x0D / 0x0F | 0xC8 / 0x71 | 20 V 2.26 A |
| 0x10 / 0x11 / 0x12 | 0x21 / 0xA0 / 0x3C | PPS 3.3–16.0 V 3.00 A |
| 0x13 / 0x14 / 0x15 | 0x21 / 0xD2 / 0x2D | PPS 3.3–21.0 V 2.25 A |
| 0x16 | 0x00 | Type-C 3 A without PD (see the load rule) |
| 0x1F | 0x14 | GPIO1 power-share in, GPIO2 attach out |
| 0x20 | 0x30 | 24 W each when both ports are in use |
| 0x21 | 0xF5 | same voltages when sharing |
| 0x23, 0x25, 0x27, 0x29 | 0x30 | reduced modes 24 W |
| 0x24, 0x26, 0x28, 0x2A | 0xF5 | reduced-mode voltages |
| 0x2B | 0x00 | low-input steps 1 and 2 off |

`usb_settings.csv` is the source of these values. The table above copies it for reading only.

## Heartbeat

- Every 5 ms, read one telltale register from each chip. Rotate through every written register so that every one is checked within a few hundred milliseconds.
- If both reads match, drive IO6 high for 1 ms and then low. Each rising edge pumps C_ALIVE through C_USB_HB and D_USB_P1/P2.
- Use one periodic task (an `esp_timer` or a FreeRTOS task with `vTaskDelayUntil`). Do not use a free-running hardware PWM, because the pulse must prove that the checks ran.

Timing at 100 kHz:

- About 0.4 ms of I²C per chip, so the 5 ms period leaves room.
- When the pulses stop, the CC switches open within 85 ms at worst (`verify.py`). That is under the chip's 100 ms attach delay.

## Fault behaviour

| Event | Firmware action | Hardware result |
|---|---|---|
| I²C error, NACK, or a read-back that does not match | Stop the heartbeat. Drive IO7 low. Retry the whole power-up sequence after 1 s. After 5 failures, stay stopped and report on the console. | CC opens within 85 ms. Attached devices see a detach. |
| Task watchdog, panic or brownout reset | (reset) | IO6 stops. CC opens within 85 ms. The sequence reruns from step 1. |
| Port thermistor above about 95 °C | None needed. Log it if USB_ALIVE is sampled. | U_USB_TEMP pulls USB_ALIVE low through D_USB_TEMP. CC opens even while the heartbeat runs. It recovers about 4 °C lower. |
| 12 V input removed or shed by pdn2 (D84, P28, brake) | None. The MCU may stay up on PROG VBUS. | Both chips lose VIN and their settings. On return, rerun the sequence. |
| Load rule (`usb_settings.csv` 0x16) | When one port holds a contract above 37 W, write 0x16 = 0x01 (1.5 A Type-C) to the other, empty port. Write 0x00 again when the contract falls below 37 W. | — |

Notes on the fault rules:

- If the chip resets with VIN still present, a telltale read finds it. Treat it like a read-back mismatch.
- The 12 V input is limited upstream to 4.34–5.17 A by the pdn2 12V EXT eFuse. At the low corner it always delivers 44.7 W to the ports. The offers in `usb_settings.csv` (45 W alone, 24 W each when shared) can exceed that, and the outlet then current-limits and the ports may restart. `verify.py` lists these cases for the D90 amendment.
