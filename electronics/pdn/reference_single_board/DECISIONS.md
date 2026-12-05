# Power board decisions

| ID | Decision | Source | Reopen if |
|---|---|---|---|
| P1 | (S1) LM5050 diode, TPS48111 switch controller and resistor precharge | evidence | a bench short test damages the FETs |
| P2 | The middle wire selects 10S; no wire means 14S | evidence | the owner wants a switch |
| P3 | Brake compares rail and battery, 0.1 % resistors | evidence | a lower-error sensor allows 58.8 V |
| P4 | USB-C power comes from the isolated 12 V, on logic ground. Each port offers 12.5 W (25 W in total), fixed in the chip once; ports are off until then | owner (D23, D24) and evidence | the owner picks other watts |
| P5 | One IPB017N10N5LF and four 10 Ohm resistors for precharge | evidence | standby load drops enough for 10 Ohm |
| P6 | EMC2302 with a transistor per fan | evidence | the chip is unavailable |
| P7 | Brake heat limit is a thermostat contact in the E-stop loop | provisional | braking tests show it is too slow |
| P9 | Trip near 72 A; solder jumper raises it to 88 A | provisional (D21; trip values are ours) | heat test passes |
| P10 | MPQ4242B for USB-C | evidence | stock runs out |
| P8 | 12 V: one 300 W supply; each fan and the USB-C branch has its own electronic fuse. No hard limit on the logic board branch | D16 (owner) and evidence | the logic board gets a limiter, or the seller check fails |

## Rejected

- **P1:** TPS48111 alone, with no diode: braking current could enter the packs. LM5069: cannot guard 60 A, because its sense voltage is under 5 mV. The diode chip stays.
- **P2:** A slide switch. A wrong position could feed the wrong cutoff.
- **P3:** A fixed brake voltage. It is always on for some batteries or too late for others. 1 % resistors: the limit became 55 V and the low end could trigger at rest.
- **P4:** A 23 V buck on motor ground. Overloaded, off when disarmed, and joins isolated grounds.
- **P5:** One 10 Ohm resistor. Standby current stops the rail near 84 %.
- **P6:** EMC2305. Two fans do not need five channels; a direct PWM pin would see 5 V while unpowered.
- **P7:** A timer. Time alone does not show resistor heat.
- **P8:** Sensor that drops the fans. Removes cooling at full load.
