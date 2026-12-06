# Onboard computers: Orange Pi Zero 3W first, Jetson later

Owner, 2026-12-06: "Tinfox will likely carry an orange pi. Jetson comes later, so we need compatibility". The Orange Pi Zero 3W is a primary design target, not an accessory (D101).

Researched 2026-12-06. Each fact is marked **verified** (official page, datasheet or owner hardware), **reported** (reviews or third-party sources) or **open** (not found; measure or test). The official orangepi.org pages refused connections, and the user-manual mirror linked in `logic/placement_notes.md` has an expired certificate. Read the manual from the owner's board package before treating any reported value as final.

## Roles

| | Orange Pi Zero 3W | Jetson (Orin Nano / Orin NX) |
|---|---|---|
| When | First build | Later |
| Power | 5 V 3 A from logic bank 2 over one USB-C cable (D14) | 12 V XT60 port, capped at 45 W (D93), fuse F_ORIN 10 A |
| Data to the robot | The only USB host: logic hub upstream, limb modules, supervisor, DFU flashing (D82) | Local Wi-Fi to the supervisor; no USB link to the logic board |
| Shutdown | USB CDC request from the supervisor (POWER-SEQUENCE.md) | Wi-Fi request from the supervisor |
| Cameras | Two MIPI CSI inputs (below) | Carrier not chosen; its CSI inputs take the same cameras |

**Rule:** a feature built for the Orange Pi must keep working when the Jetson is fitted, and nothing on the robot may need the Jetson to work. With both fitted, the Orange Pi stays the USB host. The stereo camera plugs into whichever computer runs perception, so the camera cables must be able to reach both computers' positions.

## Orange Pi Zero 3W facts

| Item | Value | Status |
|---|---|---|
| SoC | Allwinner A733: 2 × Cortex-A76 at 2.0 GHz, 6 × Cortex-A55 at 1.8 GHz, XuanTie E902 RISC-V core at 200 MHz | reported (all sources agree) |
| GPU / NPU | Imagination BXM-4-64 MC1 (Vulkan 1.3, OpenCL 3.0); NPU 3 TOPS INT8 (INT16, FP16, BF16 supported) | reported |
| RAM | LPDDR5 4800 MT/s; 1, 2, 4, 6, 8, 12 GB sold; 16 GB announced | reported (sources list different sizes) |
| Storage | microSD (128 GB listed); eMMC and 2-lane UFS footprints, unpopulated as sold | reported |
| Cameras | 2 × 4-lane MIPI CSI, both connectors on the **bottom** side | reported; connector pin count and pitch **open** |
| Display | Mini HDMI 2.0 (4K60), 4-lane MIPI DSI, DisplayPort alt mode on one USB-C | reported |
| USB | Two USB-C: a power port (5 V 3 A, USB 2.0, host and device) and a USB 3.x port with DisplayPort | reported; sources disagree on the roles. Whether the power port works as host while it receives power is **open**: bench test 16 (D14) |
| PCIe | PCIe 3.0 ×1 on an FPC connector | reported |
| Wireless | Wi-Fi 6 and Bluetooth 5.4 module with an IPEX/MHF4 antenna connector | reported; whether an antenna is fitted on the board is **open** |
| Header | 40 pins: GPIO, UART, I²C (TWI), SPI, PWM; 3.3 V on pins 1 and 17, 5 V on pins 2 and 4 | reported; the third-party pin table has conflicts (pins 19, 21, 23) |
| Fan | 2-pin fan header; the maker sells a heatsink-and-fan kit (about $6) | reported |
| Size and mass | 65 × 32 × 1.2 mm board, 14 g | reported |
| Mounting | Said to match the Raspberry Pi Zero 2W hole pattern (4 holes, 58 × 23 mm, M2.5 on that board) | reported once; **open**: measure the owner's board |
| Power | 2–2.5 W idle, 6.6–7 W at full CPU load (about 1.4 A at 5 V) | reported (two reviews). The D14 port gives 3 A |
| Heat | Without a fan: reaches 90 °C under full load and throttles to 400 MHz. With the fan: 70–80 °C under load in room air | reported. Tinfox's design bay air is about 40 °C, so the fan kit is required and the board belongs in the cooled duct |
| Software | Vendor kernel 6.6.98-sun60iw2; Debian Bookworm and Ubuntu 26.04 images. The SoC has no mainline Linux support. Hardware video decode and parts of the GPU stack are missing in Linux images | reported |
| Price and supply | Amazon US listing B0GX6KZ9C7: about $74 (4 GB), $85 (6 GB), $128 (12 GB) with the cooler, September 2026; AliExpress cheaper | reported; Prime stock **open** |

## Cameras on the Orange Pi

The vendor kernel did not detect Raspberry Pi-type MIPI cameras. A community driver (repository `alin118/allwinner-a733-mipi-csi-diagnostics`, alpha, 2026-11-18) fixes this for the IMX219 and runs **two IMX219 cameras at once**:

- Camera 1: I²C bus 11, MIPI port 0, `/dev/video0`. Camera 2: I²C bus 9, MIPI port 1, `/dev/video8`. Two data lanes per camera.
- Measured with both cameras running: 2 × 59.9 frames/s at 1280 × 720. Single camera: about 41 frames/s at 1640 × 1232 (full field of view, 2 × 2 binning), about 104 frames/s at 640 × 480, about 19 frames/s at full 3280 × 2464.
- Output is raw Bayer only (BG10, BA81) through standard V4L2. There is no image processor, so demosaic and white balance run in software; unpacking costs about 11 % of one core per camera at 60 frames/s. ffmpeg cannot open the devices; GStreamer and OpenCV can.
- IMX219 boards have no frame-sync pin, so the two cameras are synchronized in software (simultaneous start plus timestamps), not in hardware.
- It installs replacement kernel modules and device-tree overlays for that exact vendor kernel. A kernel update can break it.

**For Tinfox:** the Waveshare IMX219-83 stereo camera (two IMX219 sensors, 60 mm baseline, 73° × 50° field of view, 85 × 24 mm board, ICM20948 IMU on a 4-pin I²C cable) works with the Orange Pi using this driver. It also works with the Jetson using NVIDIA's standard driver (Waveshare documents the Jetson). Depth is computed on the host. Stereo throughput on the A733 has not been measured; the 720p stream rate above is an upper bound before any depth work.

A custom stereo board is the owner's fallback. Global-shutter sensors with a hardware frame-sync pin would remove the software-sync and rolling-shutter limits, but each new sensor needs its own driver on the A733.

**Cables:** each IMX219 connects by its own flat cable. Waveshare supplies 15-pin and 22-pin cables (22-pin for the Raspberry Pi 5's small connector). The Orange Pi's CSI connectors are on the bottom side, and their type is open: check the owner's board before choosing cables or a cable route. Route length from the head to the computer must be measured in CAD; stock cables are mostly 15–30 cm.

**Camera IMU:** the ICM20948 cable can go to the Orange Pi header's I²C pins (TWI0 on pins 3 and 5, by the third-party table) since the camera's computer reads it. The logic board's I²C outlets are JST GH (1.25 mm), not Qwiic (JST SH, 1.0 mm): each limb's 8-pin `J_EXP_A_n` carries GND, 3V3, SDA, SCL on pins 1–4, so a GH adapter cable would be needed there; the camera's cable connector type is open.

## Placement needs in the Tinfox body

- Reserve the Orange Pi with its heatsink and fan (about 65 × 32 mm plus the cooler height), mounted so both bottom-side camera connectors and the USB-C power port are reachable by hand (D40).
- Put it in the cooled duct; it adds about 7 W at load to the bay's heat (check against `tinfox/solidcraft/scratch/cooling/REPORT.md`).
- Keep the Wi-Fi antenna away from carbon-filled printed parts and metal plates. Carbon-filled filament attenuates radio signals. If the board's antenna sits inside the shell, fit an external antenna on the IPEX connector at a non-carbon window.
- Keep a second camera-cable route and a mounting position for the Jetson.

## Peripherals the body must route

Owner, 2026-12-06: "I'm interested in routing peripherals eg., GPS, cameras, Wifi Halow / LoRA". No module is chosen; the body reserves the routes, mounts and antenna positions.

| Peripheral | Body need | Likely host link |
|---|---|---|
| Stereo camera (head) | Head module, two ribbons to the computer (above) | MIPI CSI |
| More cameras | The logic board's two USB-C camera ports (D100) | USB |
| GNSS (GPS) | Antenna with open sky view on top of the body, away from metal plates, carbon-filled parts and the lidar's motor | UART or I²C on the Orange Pi header |
| Long-range radio: Wi-Fi HaLow (802.11ah) **or** LoRa, not both (owner, 2026-12-06) | One sub-GHz module bay and one antenna (902–928 MHz in the US, about 80 mm quarter wave), outside metal and carbon | HaLow: USB or SPI; LoRa: SPI, UART or USB |
| Lidar: Slamtec RPLIDAR C1 (default) or Unitree L2, interchangeable (`tinfox/solidcraft/lidars.json`) | One seat for both; placed near the front-right roll actuator | C1: 5 V, TTL UART 460800 baud (XH2.54-5P) to an Orange Pi UART. L2: 12 V 10 W, Ethernet (RJ45) or UART (GH1.25-4); the Orange Pi has no Ethernet port, so the L2 needs its UART or a USB Ethernet adapter, and a 12 V feed |
| Orange Pi Wi-Fi 6 / Bluetooth | 2.4 and 5 GHz antenna (IPEX connector) | on board |

Rules: every antenna sits behind a radio-transparent wall (unfilled plastic, no carbon fill) or outside the shell, with no metal plate in its main direction. Each module gets a mount, a cable route to its host and a place in the cooling air if it runs warm. Count the host ports (USB, UART, SPI, I²C) these use against what the Orange Pi header and the logic hub offer.

## Open items

1. Bench test 16: one-cable power and host operation (D14).
2. CSI connector type and pitch on the owner's board.
3. Hole pattern and cooler height, measured.
4. Thermal check of the board with its fan at 40 °C bay air.
5. Stereo depth frame rate on the A733 (CPU, GPU or NPU).
6. Amazon Prime availability for the chosen RAM size.
7. Read the official user manual for the header pinout and the USB-C port roles.
8. Port budget for the peripherals above against the Orange Pi header and the logic hub.

## Sources

- CNX Software, 2026-04-15: https://www.cnx-software.com/2026/04/15/orange-pi-zero-3w-an-allwinner-a733-sbc-in-raspberry-pi-zero-form-factor/
- LinuxGizmos, 2026-04-16: https://linuxgizmos.com/orange-pi-zero-3w-expands-lineup-with-a733-based-compact-sbc/
- Boiling Steam review, 2026-09-11 (power, heat, Amazon prices): https://boilingsteam.com/orange-pi-zero-3w-review-tiny-yet-powerful/
- AndroidPIMP review, 2026-06-26: https://www.androidpimp.com/embedded/orange-pi-zero-3w-review/
- Play with Circuit getting-started guide (board sides, header table): https://playwithcircuit.com/getting-started-with-orange-pi-zero-3w/
- Official product page (refused connection on 2026-12-06): http://www.orangepi.org/html/hardWare/computerAndMicrocontrollers/details/Orange-Pi-Zero-3W.html
- Dual IMX219 driver for the A733: https://github.com/alin118/allwinner-a733-mipi-csi-diagnostics
- Waveshare IMX219-83 wiki: https://www.waveshare.com/wiki/IMX219-83_Stereo_Camera
