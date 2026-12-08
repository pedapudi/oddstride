# Controllers: roles, responsibilities and trade-offs

Tinfox has two onboard computers and up to six small controllers, plus a layer of protection hardware that works without any software. This document defines what each one does, where it sits, when it is powered, how they communicate and what happens when one fails. It also records the trade-offs behind those choices.

**Status.**
- **Adopted:** the Orange Pi, the supervisor and the four limb modules. Decisions D13, D82, D83, D101 and D109 in [DECISIONS.md](DECISIONS.md) cover them.
- **Candidate:** the core power controller. A XIAO ESP32-C5 on the motor core board is under design as `pdn_mcu`, beside the existing core, which does the same jobs with analog circuits. The comparison of the two designs will be in `pdn_mcu/COMPARISON.md`. Until the owner chooses, the analog core stays the reference design.

## Design principle

**Each job runs at the lowest layer that can do it safely, on the board where its wiring and power supply are.**

| Layer | Acts within | Works without firmware | Examples |
|---|---|---|---|
| Protection hardware | microseconds | yes | E-stop, overcurrent latch, overvoltage cutoff, brake chopper |
| Small controllers | about 1 ms | no | Power states, arm decisions, motor loops, fans |
| Onboard computers | tens of milliseconds and more; seconds to boot | no | Gait, perception, network |

A controller may *sense* any protection circuit, but it never holds a protection circuit closed. A crashed or missing controller therefore leaves the robot safe: the motors disarmed, and power either held or released in a stated way.

## The controllers

| Controller | Board | Module | Powered | Main job |
|---|---|---|---|---|
| Orange Pi Zero 3W | Own board, in the cooled bay | Allwinner A733, Linux | When the robot is on | High-level control, perception, network, USB host |
| Jetson (later) | Own carrier | Orin Nano or NX | When the robot is on | Heavier perception; optional (D101) |
| Supervisor | Logic board | Any XIAO ESP32: S3, C5, C6 or C3 (D109) | When the robot is on, or from the optional LiPo | Robot-level coordination and safety decisions |
| Limb modules, four | Logic board | XIAO STM32C5: Cortex-M33 at 144 MHz, two FDCAN controllers, IMU | When the robot is on | Real-time control of one leg's motor bus each |
| Core power controller (candidate) | Motor core board (pdn) | XIAO ESP32-C5 | Always, from the battery, mostly asleep | Power states, sequencing, pack checks, remote on and off |

### Orange Pi Zero 3W (and later the Jetson)

**Responsible for:**
- Gait and motion planning, perception, logging and the network link to the operator.
- Being the only USB host (D82). Through the logic board's hub it reaches the supervisor and the limb modules, and it flashes their firmware.
- Generating the 1 kHz synchronisation tick. The logic board buffers it to all five XIAO sockets.

**Not responsible for:** any safety function. Linux is not real-time, takes tens of seconds to boot and can crash. The robot must stay safe while the Orange Pi is booting, hung or absent.

**The Jetson** talks to the supervisor over local Wi-Fi and is never required for the robot to work (D101).

### Supervisor (logic board)

**Responsible for:**
- **Arm permit.** It decides that the motors may be armed: limbs ready, commanded by the computer, no faults. It sends the permit over CAN to whichever board carries out the arming (the core).
- **Limb coordination.** It is the hub of the internal CAN bus. It can drive all four limbs alone when limb modules are missing (bus joining, D13).
- **Soft-off orchestration.** It brings the motors to zero current through the limb modules, disarms, and asks the Orange Pi and Jetson to shut down their operating systems (D85, D91).
- **Watchdog over the computers.** If the Orange Pi stops responding, the supervisor holds the motors safe.
- **Logic-board peripherals:**
  - both fan headers (PWM and tachometers);
  - the display;
  - the ARGB status LED header;
  - fan duty from the temperatures it reads: the motor core's INA237 die sensor (0x40, pdn P52), PDN2's TMP1075 (0x4A) and the module die sensors (the logic board has no sensor of its own since L76).
- **Battery swap.** It stays alive through a swap only when the optional LiPo is fitted (D17). Without the cell it reboots after the swap; that is harmless because the motors are disarmed during a swap.

**Power:** the logic board's own 5 V, which PDN2 supplies while the robot is on. It is deliberately **not** fed from the core's always-on 5 V; see the trade-offs below.

### Limb modules (logic board, four)

**Responsible for:**
- **The motor control loop for one leg each,** over that leg's isolated CAN-FD motor bus. Each module's FDCAN1 is the only controller that drives an isolated motor bus (D74).
- **Reading the module's IMU.**
- **Exchanging state and commands with the supervisor** on the internal CAN bus, aligned to the 1 kHz tick.

**On a fault:** a limb module that stops answering is reported by the supervisor, which can take over that bus (D13).

### Core power controller (candidate, motor core board)

**Responsible for:**
- **Power states:** off, standby listening, starting, on, arming, armed, soft-off, fault, low-pack sleep.
- **Button handling:** short press and press timing. The long-press hard off stays in hardware.
- **Remote on and off** over Bluetooth LE with paired keys:
  - **Remote on** equals a short press while off. It starts the computers only.
  - **Remote off** is a soft-off request.
- **Power hold:** after start it takes over the hold that the button latch provides today.
- **Arming:** it carries out the supervisor's arm permit by starting the motor-rail precharge. The command passes through the E-stop loop in hardware, so firmware cannot arm past an open E-stop.
- **Pack checks:**
  - automatic 10S or 14S detection (D96) from the INA237 battery monitor's precise reading;
  - undervoltage;
  - balance between the two series packs, from the middle wire, which the ESP32's own ADC can read: the difference it looks for is about 21 V against 12 V.
- **Precharge supervision:** it decides that the rail is ready and reports a slow ramp. The cutoff that protects the precharge MOSFET's safe operating area stays in hardware.
- **Fault reporting over CAN:** E-stop pressed or link pulled, hot-swap trip, overvoltage, brake chopper activity (its on-time estimates the brake resistor's heat), blown fuses, overtemperature.
- **PDN2:** reading its sensors and power-good and fault lines over a local link between the core and PDN2 only. It also writes PDN2's TMP1075 alarm limits at start-up (THIGH 92 °C, TLOW 87 °C); that sensor powers up with an 80 °C limit that would trip at full load (85.5 °C modeled at the 50.3 °C bay ceiling).
- **Low-pack standby cutoff:** when the packs are low it stops listening and sleeps until the button is pressed, so a robot left on a shelf does not over-discharge them.

**Not responsible for:** anything in the protection layer, and not for the decision to arm. The supervisor decides; the core carries it out.

**Power:** one always-on, low-standby 5 V converter (candidate LM5163: 100 V, 0.5 A, about 10 µA no-load per TI) replaces the core's LM5017. It feeds the XIAO directly. The core's other 5 V loads sit behind a load switch that the XIAO turns on at start-up, so they draw nothing while the robot is off.

### Protection hardware (no firmware)

These act on their own, on the motor core and PDN2:

- E-stop loop and link-pull, which open the motor hot-swap at once.
- Hot-swap overcurrent latch (D2).
- Overvoltage cutoff.
- Brake chopper.
- Overtemperature trip.
- The precharge window, which ends a precharge that does not finish (0.86–1.90 s), backed by the TPS2490 fault timer.
- The long press of about 6 s (4.02–8.43 s over temperature and tolerance, D108). It opens the motor hot-swap and releases the computer 12 V stage.
- The service lockout switch, which prevents any power-on, including a remote one.

## Communication

| Link | Between | Carries |
|---|---|---|
| Internal CAN, classic 1 Mbit/s (D83; speed is a firmware choice, D109) | Supervisor, four limb modules, and the core power controller if adopted | Limb state and commands, arm permit, power status and faults |
| Motor buses, CAN-FD, one per leg (D73, D74) | One limb module and its leg's three actuators | Motor commands and feedback |
| USB through the logic board's hub (D82) | Orange Pi to supervisor and limb modules | Data, firmware flashing |
| 1 kHz tick | Orange Pi to all five XIAO sockets | Loop synchronisation |
| Local Wi-Fi | Jetson to supervisor | Data and shutdown requests |
| Core–PDN2 link plugs (D102) | Core and PDN2 | Computer-supply enable (AUX_EN), PDN2 power-good and fault, PDN2 sensors |
| Bluetooth LE | Phone to core power controller | Authenticated remote on and off |

**Today's I2C chain goes away with the core controller.** Today the supervisor reads the core's battery monitor, temperature sensor and I/O expander over an I2C chain that runs core → PDN2 → logic board. With the core controller, the core reads those parts itself and sends results over CAN.

**Cable route to decide.** How the core's CAN wire reaches the logic board, through PDN2's link plug or on its own cable, is part of the `pdn_mcu` design.

## Power-on, arming and power-off

1. **Off.** Only the core power controller is powered, asleep or listening for Bluetooth. With the analog core, only the button latch is powered.
2. **On:** a button press or an authenticated remote command. The core enables PDN2, whose 12 V stage soft-starts (D85). The logic board, Orange Pi, supervisor and limb modules boot.
3. **Arming.** The supervisor reports ready on CAN and sends the arm permit when the computer commands it. The core starts the motor-rail precharge, through the E-stop loop.
   - The core does not wait for the supervisor to power the computers. It waits for the supervisor only to arm the motors.
4. **Soft off:** a short press or a remote off.
   1. The supervisor brings the motors to zero current, then disarms.
   2. The supervisor asks the computers to shut down their operating systems.
   3. The core releases the computer supply when the supervisor confirms, or after a hardware hold-up timeout sized for an OS shutdown (about 30 s, D85).
5. **Hard off:** a long press, done in hardware, as listed under protection hardware.
6. **E-stop:** opens the motor rail at once in hardware. The controllers report it.

## When a controller fails

| Failure | Result |
|---|---|
| Orange Pi hung or booting | The supervisor holds the motors disarmed or brings them to zero current; power stays on |
| Supervisor missing or crashed | No arm permit, so the motors stay off. The computers still power up, and the core reports the fault |
| One limb module missing | The supervisor reports it and can drive that leg's bus itself (D13) |
| Core power controller crashed or rebooting | Power-enabling outputs sit on pins that stay low through boot and reset, with pull-downs, so the motors disarm and nothing arms. Protection hardware, the long-press hard off and the E-stop keep working. A battery sag that resets the ESP32 lands in the same safe state |
| Firmware fault in any controller | It cannot close a protection circuit or arm past an open E-stop |

## Trade-offs

### Analog sequencing or a core microcontroller

| | Analog core (today) | Core with an ESP32-C5 (candidate) |
|---|---|---|
| Circuits | 90 parts: five dual comparators, a voltage reference, about ten 0.1 % resistors | One XIAO module, a CAN transceiver, a load switch and a few passives. The protection layer stays |
| Cost per board | About $4 in parts. With loading fees and board area: about $11–12 at 5 sets, about $10 at 10 sets (JLC catalogue, December 2026) | About the same: the module is about $6–8 (estimate) |
| Works with no firmware | Yes | No: power-on and arming need firmware; protection does not |
| 10S or 14S | Fixed thresholds with tolerance bands | Detected automatically from the INA237 |
| Fault reasons | LEDs; reads over the I2C chain | Reported over CAN with the cause |
| Remote on and off | Not possible | Bluetooth LE |
| Button timing | Analog spread of 4–8.5 s | Precise for the short press. The hardware long press keeps its spread |
| Making changes | Each change needs a new round of timing, leakage and tolerance analysis | Thresholds and timings are firmware constants |

The choice does not turn on money. It turns on remote power, diagnostics and how easy the design is to change, against the cost of writing and testing one firmware image.

### Wired CAN rather than ESP-NOW to the supervisor

ESP-NOW is a radio link: packets can be lost or delayed, and the metal body and motors are electrically noisy. Arm permits, faults and sequencing need a link that is deterministic and whose loss is detected at once. The internal CAN bus already exists, and the core joins it with one transceiver and one cable. The radio is kept for remote wake, where a lost packet only means pressing again.

### Keeping the supervisor beside a core controller

The core controller cannot absorb the supervisor's jobs:
- **Pins:** its XIAO already needs about 10–12 signals, so the fans, display, LEDs and limb bus will not fit.
- **Wiring:** each of those signals would have to cross a cable to the core.
- **Battery swaps:** the core loses power during a swap, because the packs are in series.

The Orange Pi cannot absorb them either: it is not real-time and is down while it boots. The supervisor stays, with a smaller role: the power jobs and the I2C chain move to the core.

### Supervisor on the logic board's own 5 V, not the core's always-on 5 V

- **No standby job.** The supervisor has nothing to do while the robot is off; one listening radio is enough.
- **Converter size.** Feeding the supervisor too would double the standby draw. Two radios transmitting together, at about 400 mA each, exceed a 0.5 A always-on converter, which would then need to be larger, with higher idle draw.
- **No help with battery swaps,** because the always-on rail comes from the same packs.
- **No cross-board 5 V wire.** It would need one from the core, which the CAN change removes.

### Always-on converter

The LM5017 draws about 1.75 mA from the battery with no load (datasheet typical), about 90 mW at 50 V. That is more than a listening ESP32 uses. A converter with about 10 µA no-load current, such as the LM5163, makes continuous standby practical.

**0.5 A sizing:**
- **Peak load:** the ESP32's transmit peaks, about 400 mA (estimate), plus about 15 mA of the core's own parts.
- **What makes it fit:** the analog comparators come off the rail, and the link's 5 V feed to PDN2's I2C translator goes away.
- **Alternatives:** MP9486 if the design needs more. The LM5164 has 1 in stock at JLC.

### Standby modes

| Mode | XIAO current at 3.3 V | Remote on | Battery power, including the converter |
|---|---|---|---|
| Deep sleep, button wake only | About 15 µA (Seeed); 12 µA for the bare chip | No | Under 1 mW |
| Bluetooth LE, slow advertising | About 0.1–1 mA (estimate; confirm from the datasheet) | From a phone nearby | About 1–5 mW |
| Wi-Fi power-save, connected | About 1–3 mA (estimate; confirm from the datasheet) | From the network | About 5–15 mW |

Two FORGE 8.0 packs in series hold about 288 Wh, so even 15 mW lasts about two years. The packs' self-discharge matters more. Bluetooth LE is the first choice: it works in the field without a network and costs the least. Wi-Fi wake can be added in firmware later.

### Pin rules for the ESP32-C5

- **Outputs that enable power** (hold, arm) use pins that stay low through boot and reset, with pull-downs.
- **Strapping pins and the boot log:** nothing that drives power goes on GPIO7 or GPIO25 (D3, D2), the strapping pins, or on D6 and D7, which print the ROM boot log at reset.
- **Edge pins only.** Only the 14 edge pins are used, as on the supervisor socket (D109).
- **Slow status lines** may go through an I/O expander if pins run short.
- **Precise voltages** come from the INA237 over I2C, not from the ESP32's ADC.

## Open items

- **Core power controller:** the `pdn_mcu` design, its comparison and its firmware requirements file are in progress. Adopting it needs the owner's decision.
- **Cable route:** how the core's CAN cable reaches the logic board, and the connector it needs there.
- **Datasheet currents:** the ESP32-C5's Bluetooth LE and Wi-Fi power-save currents, from Espressif's datasheet, replacing the estimates above.
- **PDN2 alarm limit:** the firmware write of PDN2's TMP1075 limits (THIGH 92 °C, TLOW 87 °C). It is done by the core controller if adopted, otherwise by the supervisor.
